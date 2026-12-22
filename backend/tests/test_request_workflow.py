from datetime import datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from test_requests import PROFILE, portal, submit

pytestmark = pytest.mark.mysql


@pytest.mark.parametrize(("method", "path", "roles"), [
    ("GET", "/api/staff/requests", {"secretary", "approver"}),
    ("GET", "/api/staff/requests/123", {"secretary", "approver"}),
    ("POST", "/api/staff/requests/123/actions", {"secretary", "approver"}),
    ("POST", "/api/staff/requests/bulk-approve", {"secretary"}),
    ("GET", "/api/staff/exam-schedule", {"secretary"}),
    ("POST", "/api/staff/exam-schedule", {"secretary"}),
    ("POST", "/api/staff/exam-schedule/123", {"secretary"}),
    ("POST", "/api/staff/exam-schedule/123/delete", {"secretary"}),
])
def test_staff_routes_check_roles(portal, method, path, roles):
    assert portal["anonymous"].request(method, path).status_code == 401
    for role in {"student", "secretary", "approver", "admin"} - roles:
        assert portal[role].request(method, path).status_code == 403


def get_detail(client, request_id):
    response = client.get(f"/api/staff/requests/{request_id}")
    assert response.status_code == 200
    return response.json()


def act(client, request_id, action, *, reason=None, version=None):
    if version is None:
        version = get_detail(client, request_id)["version"]
    return client.post(f"/api/staff/requests/{request_id}/actions", json={
        "action": action, "version": version, "reason": reason,
    })


def submit_exam(student, entry):
    return submit(student, "reexamination", {"exam_id": entry["id"], "exam_date": entry["exam_date"]})


def create_exam(secretary, **overrides):
    day = datetime.now(ZoneInfo("Europe/Bucharest")).date() + timedelta(days=14)
    return secretary.post("/api/staff/exam-schedule", json={
        "discipline": f"Demo {uuid4().hex}", "exam_date": day.isoformat(), **overrides,
    })


def test_exam_normalization_and_schedule_changes(portal):
    secretary, student = portal["secretary"], portal["student"]
    assert student.post("/api/student/profile", json=PROFILE).status_code == 200
    suffix = uuid4().hex
    exam = create_exam(secretary, discipline=f"  BAZE   DE DATE {suffix} ").json()
    assert exam["discipline"] == f"BAZE DE DATE {suffix}"
    assert create_exam(secretary, discipline=f"baze de DATE   {suffix.upper()}").status_code == 409
    assert create_exam(secretary, exam_date="2000-01-01").status_code == 422
    assert any(entry["id"] == exam["id"] for entry in student.get("/api/student/exam-schedule").json())
    first = submit_exam(student, exam)
    assert first.status_code == 201
    request_id = first.json()["id"]
    moved = secretary.post(f"/api/staff/exam-schedule/{exam['id']}", json={
        "discipline": exam["discipline"],
        "exam_date": (datetime.fromisoformat(exam["exam_date"]) + timedelta(days=7)).date().isoformat(),
    }).json()
    assert submit_exam(student, exam).status_code == 422
    assert submit_exam(student, moved).status_code == 201
    assert secretary.post(f"/api/staff/exam-schedule/{exam['id']}/delete").status_code == 204
    assert submit_exam(student, moved).status_code == 422
    assert student.get(f"/api/student/requests/{request_id}").json()["fields"]["exam_date"] == exam["exam_date"]


def test_certificate_dean_decision_and_rejection_history(portal):
    student, secretary, approver = (portal[role] for role in ("student", "secretary", "approver"))
    assert student.post("/api/student/profile", json=PROFILE).status_code == 200
    request_id = submit(student, "certificate", {"purpose": "Transport", "academic_year": "2026/2027"}).json()["id"]
    assert approver.get(f"/api/staff/requests/{request_id}").status_code == 403
    assert act(secretary, request_id, "start_review").status_code == 200
    assert act(secretary, request_id, "approve").status_code == 403
    detail = get_detail(secretary, request_id)
    assert detail["allowed_actions"] == ["reject", "forward"]
    assert detail["profile"]["name"] == "Demo student"
    assert act(secretary, request_id, "forward").status_code == 200
    assert act(approver, request_id, "reject", reason=" ").status_code == 422
    assert act(approver, request_id, "reject", reason="Date incomplete.").status_code == 200
    history = student.get(f"/api/student/requests/{request_id}").json()["events"]
    assert [event["action"] for event in history] == ["submit", "start_review", "forward", "reject"]
    assert history[-1]["reason"] == "Date incomplete."
    assert history[-1]["actor"] == "Demo approver"
    assert act(secretary, request_id, "issue").status_code == 409


def test_bulk_approval_is_atomic_and_rejects_stale_versions(portal):
    student, secretary = portal["student"], portal["secretary"]
    assert student.post("/api/student/profile", json=PROFILE).status_code == 200
    exam = create_exam(secretary).json()
    ids = [submit_exam(student, exam).json()["id"] for _ in range(2)]
    for request_id in ids:
        assert act(secretary, request_id, "start_review").status_code == 200
    entries = [{"id": request_id, "version": get_detail(secretary, request_id)["version"]} for request_id in ids]
    endpoint = "/api/staff/requests/bulk-approve"
    invalid = [entries[0], {**entries[1], "version": entries[1]["version"] - 1}]
    assert secretary.post(endpoint, json={"items": invalid}).status_code == 409
    assert get_detail(secretary, ids[0])["status"] == "review"
    assert secretary.post(endpoint, json={"items": entries}).status_code == 200
    assert secretary.post(endpoint, json={"items": entries}).status_code == 409
    listing = secretary.get("/api/staff/requests", params={"type": "reexamination", "status": "approved"}).json()
    assert [entry["id"] for entry in listing if entry["id"] in ids] == ids
    assert act(secretary, ids[0], "issue").json()["status"] == "issued"
