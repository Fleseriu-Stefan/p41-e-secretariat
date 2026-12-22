import json
from datetime import datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import insert, inspect

from app.main import create_app
from app.models import auth_sessions, students, users
from app.settings import AppSettings

pytestmark = pytest.mark.mysql
ORIGIN = "http://localhost:5173"
PROFILE = {
    "faculty": "engineering", "program": "multimedia", "study_cycle": "bachelor",
    "field": "systems_engineering", "study_year": 3, "group": "DEMO",
    "matriculation_number": "DEMO-1", "average": "9.40", "credits": 60,
}


@pytest.fixture
def portal(mysql_engine, migration_config):
    settings = AppSettings(
        app_env="development", app_origin=ORIGIN, cookie_secure=False,
        admin_email="portal-test@example.invalid",
        **{f"{role}_password": token_urlsafe(24) for role in ("admin", "student", "secretary", "approver")},
    )
    app = create_app(settings, mysql_engine)
    clients = {}
    named = "display_name" in {column["name"] for column in inspect(mysql_engine).get_columns("users")}
    for key, role in (("student", "student"), ("other", "student"), ("secretary", "secretary"),
                      ("approver", "approver"), ("admin", "admin"), ("anonymous", None)):
        client = TestClient(app, base_url=ORIGIN, headers={"Origin": ORIGIN})
        clients[key] = client
        if role is None:
            continue
        token = token_urlsafe(32)
        with mysql_engine.begin() as conn:
            uid = conn.execute(insert(users).values(
                email=f"{uuid4().hex}@example.invalid", password_hash="fixture", role=role,
                **({"display_name": f"Demo {key}"} if named else {}),
            )).inserted_primary_key[0]
            if role == "student":
                conn.execute(insert(students).values(user_id=uid))
            conn.execute(insert(auth_sessions).values(
                token_digest=sha256(token.encode()).digest(), user_id=uid,
                expires_at=datetime.now() + timedelta(days=1),
            ))
        client.cookies.set("p41_session", token)
    yield clients
    for client in clients.values():
        client.close()


def submit(client, code, fields, files=None):
    return client.post("/api/student/requests", data={
        "payload": json.dumps({"type": code, "fields": fields}),
    }, files=files)


@pytest.mark.parametrize(("method", "path", "allowed"), [
    ("GET", "/api/account", {"student", "secretary", "approver", "admin"}),
    ("GET", "/api/student/profile", {"student"}),
    ("POST", "/api/student/profile", {"student"}),
    ("GET", "/api/student/request-types", {"student"}),
    ("GET", "/api/student/exam-schedule", {"student"}),
    ("GET", "/api/student/requests", {"student"}),
    ("POST", "/api/student/requests", {"student"}),
    ("GET", "/api/student/requests/123", {"student"}),
    ("GET", "/api/requests/123/attachments/123", {"student", "secretary", "approver"}),
])
def test_request_route_permissions(portal, method, path, allowed):
    assert portal["anonymous"].request(method, path).status_code == 401
    for role in {"student", "secretary", "approver", "admin"} - allowed:
        assert portal[role].request(method, path).status_code == 403


def test_catalog_and_profile_snapshot(portal):
    student = portal["student"]
    catalog = student.get("/api/student/request-types").json()
    assert {item["code"] for item in catalog} == {
        "certificate", "social", "performance", "reexamination", "equivalence"
    }
    assert student.post("/api/student/profile", json=PROFILE).status_code == 200
    fields = {"purpose": "Transport", "academic_year": "2026/2027"}
    assert submit(student, "certificate", {**fields, "name": "Demo other"}).status_code == 422
    response = submit(student, "certificate", fields)
    assert response.status_code == 201
    request_id = response.json()["id"]
    assert student.post("/api/student/profile", json={**PROFILE, "average": "7.20"}).status_code == 200
    detail = student.get(f"/api/student/requests/{request_id}").json()
    assert detail["profile"]["name"] == "Demo student"
    assert detail["profile"]["average"] == "9.40"
    assert detail["status"] == "submitted"
    assert [event["action"] for event in detail["events"]] == ["submit"]
    assert portal["other"].get(f"/api/student/requests/{request_id}").status_code == 403


@pytest.mark.parametrize("change", [
    {"average": "0.99"}, {"average": "10.01"}, {"average": "9.123"}, {"average": 9.40},
    {"credits": -1}, {"credits": 60.5}, {"program": "free text"}, {"study_cycle": "invalid"},
])
def test_profile_validates_configured_choices_and_decimal(portal, change):
    assert portal["student"].post("/api/student/profile", json={**PROFILE, **change}).status_code == 422


def test_request_data_rules_reject_missing_inputs(portal):
    student = portal["student"]
    assert student.post("/api/student/profile", json=PROFILE).status_code == 200
    assert submit(student, "reexamination", {"exam_id": 0, "exam_date": "2027-01-15"}).status_code == 422
    fields = {"discipline": "Baze de date", "origin_institution": "Example University",
              "origin_program": "Computing", "external_origin": True, "credits": 5, "grade": "9.00"}
    assert submit(student, "equivalence", fields).status_code == 422
    assert submit(student, "equivalence", {**fields, "external_origin": False}).status_code == 201
    fields["external_origin"] = True
    assert submit(student, "equivalence", fields, {"attachment": ("fake.pdf", b"not a PDF", "application/pdf")}).status_code == 422


def test_private_attachment_sas(portal):
    from datetime import UTC
    from io import BytesIO
    from os import getenv
    from urllib.parse import parse_qs, urlsplit, urlunsplit

    import httpx
    from PIL import Image

    if "azurite:" not in getenv("AZURE_STORAGE_CONNECTION_STRING", ""):
        pytest.skip("This test requires the disposable Compose Azurite service.")
    student = portal["student"]
    assert student.post("/api/student/profile", json=PROFILE).status_code == 200
    png = BytesIO()
    Image.new("RGB", (4, 4)).save(png, "PNG")
    fields = {"discipline": "Baze de date", "origin_institution": "Example University",
              "origin_program": "Computing", "external_origin": True, "credits": 5, "grade": "9.00"}
    response = submit(student, "equivalence", fields, {"attachment": ("course.png", png.getvalue(), "image/png")})
    assert response.status_code == 201
    request_id = response.json()["id"]
    attachment = student.get(f"/api/student/requests/{request_id}").json()["attachments"][0]
    endpoint = f"/api/requests/{request_id}/attachments/{attachment['id']}"
    assert portal["other"].get(endpoint).status_code == 403
    assert portal["approver"].get(endpoint).status_code == 403
    signed = student.get(endpoint).json()["url"]
    url = urlsplit(signed)
    sas = parse_qs(url.query)
    assert sas["sp"] == ["r"] and sas["sr"] == ["b"]
    expires = datetime.fromisoformat(sas["se"][0])
    assert 295 <= (expires - datetime.now(UTC)).total_seconds() <= 300
    assert url.path.rsplit("/", 1)[1] != "course.png"
    internal = ("http", "azurite:10000", url.path)
    with httpx.Client(timeout=5) as client:
        assert client.get(urlunsplit((*internal, "", ""))).status_code in {403, 404}
        assert client.get(urlunsplit((*internal, url.query, ""))).content == png.getvalue()
