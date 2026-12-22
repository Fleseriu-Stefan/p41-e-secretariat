"""Request catalog, submission, student views, and attachment access."""

import re
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any
from zoneinfo import ZoneInfo

from fastapi import Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StringConstraints, ValidationError
from sqlalchemy import insert, select, update

from app.attachments import random_blob_name, read_attachment
from app.models import exam_schedule, request_attachments, request_events, request_types, requests, students, users
from app.request_catalog import PROFILE_OPTIONS, UNIT3_CATALOG

BUCHAREST = ZoneInfo("Europe/Bucharest")
TYPE_CODES = tuple(item["code"] for item in UNIT3_CATALOG)
Text32 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)]
Text64 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
Grade = Annotated[str, StringConstraints(pattern=r"^(?:[1-9](?:\.[0-9]{1,2})?|10(?:\.0{1,2})?)$")]


class ProfileInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    faculty: Text64
    program: Text64
    study_cycle: Text64
    field: Text64
    study_year: StrictInt
    group: Text32
    matriculation_number: Text64
    average: Grade
    credits: Annotated[StrictInt, Field(ge=0, le=2_147_483_647)]


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Text64
    fields: dict[str, Any]


def today():
    return datetime.now(BUCHAREST).date()


def authorize(current_account, *roles):
    def authorized(account=Depends(current_account)):
        if account.role not in roles:
            raise HTTPException(403, detail="Role not allowed.")
        return account

    return authorized


def get_profile(connection, account, lock=False):
    query = select(students).where(students.c.user_id == account.id)
    row = connection.execute(query.with_for_update() if lock else query).mappings().one_or_none()
    if row is None:
        raise HTTPException(403, detail="Student profile required.")
    return row


def profile_values(row, name):
    profile = {key: row[key] for key in ProfileInput.model_fields}
    if profile["average"] is not None:
        profile["average"] = format(profile["average"], ".2f")
    return {"name": name, **profile}


def schedule_query():
    return select(exam_schedule.c.id, exam_schedule.c.discipline, exam_schedule.c.exam_date)


def field_values(schema, rules, values, connection, attachment):
    expected = {field["key"] for field in schema["fields"]}
    expected.update(rule["date_field"] for rule in rules if rule["kind"] == "scheduled_exam")
    if set(values) != expected or (attachment and "attachment" not in schema):
        raise HTTPException(422, detail="invalid_form_fields")
    result = {}
    for field in schema["fields"]:
        key, kind = field["key"], field["kind"]
        value = values[key]
        if kind in {"text", "textarea", "academic_year", "decimal"}:
            limit = 500 if kind == "textarea" else 160
            value = value.strip() if isinstance(value, str) else ""
            valid = 0 < len(value) <= limit
            if kind == "academic_year":
                valid = bool(re.fullmatch(r"[0-9]{4}/[0-9]{4}", value)) and int(value[5:]) == int(value[:4]) + 1
            if kind == "decimal":
                valid = bool(re.fullmatch(r"(?:[1-9](?:\.[0-9]{1,2})?|10(?:\.0{1,2})?)", value))
        elif kind in {"integer", "exam"}:
            valid = type(value) is int and 0 <= value <= (2**63 - 1 if kind == "exam" else 2_147_483_647)
        elif kind == "confirmation":
            valid = value is True
        elif kind == "flag":
            valid = type(value) is bool
        elif kind == "multi_select":
            choices = {option["value"] for option in field["options"]}
            valid = (isinstance(value, list) and 0 < len(value) <= len(choices)
                     and all(isinstance(item, str) and item in choices for item in value)
                     and len(value) == len(set(value)))
        else:
            valid = False
        if not valid:
            raise HTTPException(422, detail="invalid_form_fields")
        result[key] = value
    for rule in rules:
        if rule["kind"] == "scheduled_exam":
            exam = connection.execute(schedule_query().where(
                exam_schedule.c.id == result[rule["id_field"]]
            ).with_for_update()).one_or_none()
            if exam is None or exam.exam_date < today() or values[rule["date_field"]] != exam.exam_date.isoformat():
                raise HTTPException(422, detail="exam_not_scheduled")
            result[rule["date_field"]] = exam.exam_date.isoformat()
            result["discipline"] = exam.discipline
        elif rule["kind"] == "require_attachment" and result[rule["when_field"]] == rule["equals"] and not attachment:
            raise HTTPException(422, detail="attachment_required")
    return result


def request_query():
    return select(requests, request_types.c.code, request_types.c.name).join(request_types)


def request_row(connection, request_id):
    row = connection.execute(request_query().where(requests.c.id == request_id)).mappings().one_or_none()
    if row is None:
        raise HTTPException(404, detail="request_not_found")
    return row


def check_request_access(connection, row, account):
    if account.role == "secretary":
        return
    if account.role == "student":
        owner = connection.scalar(select(students.c.user_id).where(students.c.id == row["student_id"]))
        if owner == account.id:
            return
    if account.role == "approver" and (row["workflow_snapshot"] or {}).get("approver"):
        if row.get("workflow_step") == "decision":
            return
        if connection.scalar(select(request_events.c.id).where(
            request_events.c.request_id == row["id"], request_events.c.action == "forward",
        ).limit(1)) is not None:
            return
    raise HTTPException(403, detail="Role not allowed.")


def summary(row):
    return {key: row[key] for key in ("id", "code", "name", "status", "created_at")}


def request_detail(connection, row):
    history = connection.execute(select(request_events, users.c.display_name, users.c.role)
        .join(users, users.c.id == request_events.c.actor_user_id)
        .where(request_events.c.request_id == row["id"]).order_by(request_events.c.id)).mappings()
    files = connection.execute(select(
        request_attachments.c.id, request_attachments.c.filename,
        request_attachments.c.content_type, request_attachments.c.size,
    ).where(request_attachments.c.request_id == row["id"]).order_by(request_attachments.c.id)).mappings()
    profile = row["profile_snapshot"] or {}
    labels = {
        key: choice["label"] for key, choices in PROFILE_OPTIONS.items()
        for choice in choices if choice["value"] == profile.get(key)
    }
    return {
        **summary(row), "fields": row["form_data"], "profile": profile, "profile_labels": labels,
        "form_schema": row["form_schema_snapshot"] or {},
        "approver": (row["workflow_snapshot"] or {}).get("approver"),
        "events": [{
            "action": event["action"] or ("submit" if event["previous_status"] is None else event["new_status"]),
            "reason": event["reason"], "actor": event["display_name"], "role": event["role"],
            "status": event["new_status"], "occurred_at": event["occurred_at"],
        } for event in history],
        "attachments": [dict(file) for file in files],
    }


def install_request_routes(app, database, current_account, require_origin, storage):
    student = authorize(current_account, "student")
    request_viewer = authorize(current_account, "student", "secretary", "approver")

    @app.get("/api/account")
    def account_details(account=Depends(current_account)):
        return {"id": account.id, "role": account.role, "name": account.display_name}

    @app.get("/api/student/profile")
    def read_profile(account=Depends(student)):
        with database.connect() as connection:
            row = get_profile(connection, account)
            return {"profile": profile_values(row, account.display_name), "options": PROFILE_OPTIONS}

    @app.post("/api/student/profile", dependencies=[Depends(require_origin)])
    def save_profile(payload: ProfileInput, account=Depends(student)):
        data = payload.model_dump()
        for key, options in PROFILE_OPTIONS.items():
            if data[key] not in {option["value"] for option in options}:
                raise HTTPException(422, detail="invalid_profile_choice")
        if payload.study_cycle == "master" and payload.study_year > 2:
            raise HTTPException(422, detail="invalid_profile_choice")
        with database.begin() as connection:
            row = get_profile(connection, account, lock=True)
            data["average"] = Decimal(payload.average)
            connection.execute(update(students).where(students.c.id == row["id"]).values(**data))
            return {"profile": profile_values(data, account.display_name), "options": PROFILE_OPTIONS}

    @app.get("/api/student/request-types")
    def catalog(_=Depends(student)):
        with database.connect() as connection:
            return [dict(row) for row in connection.execute(select(
                request_types.c.code, request_types.c.name, request_types.c.form_schema, request_types.c.rules,
            ).where(request_types.c.code.in_(TYPE_CODES)).order_by(request_types.c.id)).mappings()]

    @app.get("/api/student/exam-schedule")
    def student_schedule(_=Depends(student)):
        with database.connect() as connection:
            return [dict(row) for row in connection.execute(schedule_query().where(
                exam_schedule.c.exam_date >= today()
            ).order_by(exam_schedule.c.exam_date, exam_schedule.c.discipline)).mappings()]

    @app.get("/api/student/requests")
    def own_requests(account=Depends(student)):
        with database.connect() as connection:
            profile = get_profile(connection, account)
            entries = connection.execute(request_query().where(requests.c.student_id == profile["id"])
                .order_by(requests.c.created_at.desc(), requests.c.id.desc())).mappings()
            return [summary(row) for row in entries]

    @app.post("/api/student/requests", status_code=201, dependencies=[Depends(require_origin)])
    def submit_request(payload: Annotated[str, Form(max_length=8192)], account=Depends(student),
                       attachment: Annotated[UploadFile | None, File()] = None):
        try:
            submission = Submission.model_validate_json(payload)
        except ValidationError:
            raise HTTPException(422, detail="invalid_form_fields") from None
        uploaded = None
        try:
            with database.begin() as connection:
                profile = get_profile(connection, account, lock=True)
                snapshot = profile_values(profile, account.display_name)
                if any(value is None for value in snapshot.values()):
                    raise HTTPException(422, detail="profile_required")
                entry = connection.execute(select(request_types).where(
                    request_types.c.code == submission.type, request_types.c.code.in_(TYPE_CODES),
                )).mappings().one_or_none()
                if entry is None or entry["code"] != submission.type:
                    raise HTTPException(422, detail="invalid_request_type")
                schema, rules, workflow = entry["form_schema"], entry["rules"], entry["workflow"]
                fields = field_values(schema, rules, submission.fields, connection, attachment)
                file = read_attachment(attachment) if attachment else None
                if file and storage is None:
                    raise HTTPException(503, detail="attachment_storage_unavailable")
                result = connection.execute(insert(requests).values(
                    student_id=profile["id"], request_type_id=entry["id"], status="submitted",
                    form_data=fields, profile_snapshot=snapshot, workflow_snapshot=workflow, workflow_step=workflow["initial"],
                    form_schema_snapshot=schema,
                ))
                request_id = result.inserted_primary_key[0]
                connection.execute(insert(request_events).values(
                    request_id=request_id, actor_user_id=account.id, new_status="submitted", action="submit",
                ))
                if file:
                    blob_name = random_blob_name()
                    uploaded = blob_name
                    storage.upload(file, blob_name)
                    connection.execute(insert(request_attachments).values(
                        request_id=request_id, blob_name=blob_name, filename=file.filename,
                        content_type=file.content_type, size=len(file.data),
                    ))
        except Exception:
            if uploaded:
                storage.discard(uploaded)
            raise
        return {"id": request_id, "status": "submitted"}

    @app.get("/api/student/requests/{request_id}")
    def own_request_detail(request_id: int, account=Depends(student)):
        with database.connect() as connection:
            row = request_row(connection, request_id)
            check_request_access(connection, row, account)
            return request_detail(connection, row)

    @app.get("/api/requests/{request_id}/attachments/{attachment_id}")
    def download(request_id: int, attachment_id: int, account=Depends(request_viewer)):
        with database.connect() as connection:
            row = request_row(connection, request_id)
            check_request_access(connection, row, account)
            attachment = connection.execute(select(request_attachments).where(
                request_attachments.c.id == attachment_id, request_attachments.c.request_id == request_id,
            )).mappings().one_or_none()
        if attachment is None:
            raise HTTPException(404, detail="attachment_not_found")
        if storage is None:
            raise HTTPException(503, detail="attachment_storage_unavailable")
        return {"url": storage.download_url(attachment["blob_name"], attachment["filename"])}
