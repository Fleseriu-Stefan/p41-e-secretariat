"""Configured workflow transitions and secretary exam schedule operations."""

from datetime import date
from typing import Annotated, Literal
from unicodedata import normalize

from fastapi import Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StringConstraints
from sqlalchemy import case, delete, insert, select, update
from sqlalchemy.exc import IntegrityError

from app.models import exam_schedule, request_events, request_types, requests
from app.request_routes import (
    authorize, check_request_access, request_detail, request_query, request_row, schedule_query, summary, today,
)

Action = Literal["start_review", "forward", "approve", "reject", "issue"]
Status = Literal["submitted", "review", "approved", "rejected", "issued"]
Version = Annotated[StrictInt, Field(gt=0)]


class Transition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Action
    version: Version
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None


class BulkItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: Version
    version: Version


class BulkApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: Annotated[list[BulkItem], Field(min_length=1, max_length=100)]


class ExamInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    discipline: Annotated[str, StringConstraints(min_length=1, max_length=160)]
    exam_date: date


def version_for(connection, request_id):
    return connection.scalar(select(request_events.c.id).where(
        request_events.c.request_id == request_id
    ).order_by(request_events.c.id.desc()).limit(1))


def available_actions(row, role):
    workflow = row["workflow_snapshot"] or {}
    step = workflow.get("steps", {}).get(row["workflow_step"], {})
    return {action: transition for action, transition in step.items() if transition["role"] == role}


def transition_for(connection, row, role, action, version, reason=None):
    if version != version_for(connection, row["id"]):
        raise HTTPException(409, detail="stale_request")
    transition = available_actions(row, role).get(action)
    if transition is None:
        workflow = row["workflow_snapshot"] or {}
        steps = workflow.get("steps", {})
        allowed_roles = {step[action]["role"] for step in steps.values() if action in step}
        if allowed_roles and role not in allowed_roles:
            raise HTTPException(403, detail="Role not allowed.")
        raise HTTPException(409, detail="transition_not_available")
    if transition.get("reason") and not reason:
        raise HTTPException(422, detail="rejection_reason_required")
    if not transition.get("reason") and reason:
        raise HTTPException(422, detail="transition_not_available")
    return transition


def apply_transition(connection, row, account, action, transition, reason=None):
    connection.execute(update(requests).where(requests.c.id == row["id"]).values(
        workflow_step=transition["next"], status=transition["status"],
    ))
    connection.execute(insert(request_events).values(
        request_id=row["id"], actor_user_id=account.id, previous_status=row["status"],
        new_status=transition["status"], action=action, reason=reason,
    ))


def exam_values(payload):
    discipline = " ".join(normalize("NFKC", payload.discipline).split())
    key = discipline.casefold()
    if not discipline or len(discipline) > 160 or len(key) > 190 or payload.exam_date < today():
        raise HTTPException(422, detail="invalid_exam")
    return {"discipline": discipline, "discipline_key": key, "exam_date": payload.exam_date}


def install_staff_routes(app, database, current_account, require_origin):
    staff = authorize(current_account, "secretary", "approver")
    secretary = authorize(current_account, "secretary")
    origin = [Depends(require_origin)]

    @app.get("/api/staff/requests")
    def staff_queue(account=Depends(staff), type_code: Annotated[str | None, Query(alias="type")] = None,
                    status: Status | None = None):
        version = select(request_events.c.id).where(request_events.c.request_id == requests.c.id).order_by(
            request_events.c.id.desc()
        ).limit(1).correlate(requests).scalar_subquery().label("version")
        query = request_query().add_columns(version).where(requests.c.workflow_snapshot.is_not(None))
        if type_code:
            query = query.where(request_types.c.code == type_code)
        if status:
            query = query.where(requests.c.status == status)
        if account.role == "approver":
            forwarded = select(request_events.c.id).where(
                request_events.c.request_id == requests.c.id, request_events.c.action == "forward",
            ).exists()
            query = query.where(forwarded)
        closed = case((requests.c.status.in_(("issued", "rejected")), 1), else_=0)
        query = query.order_by(closed, requests.c.created_at, requests.c.id)
        with database.connect() as connection:
            entries = connection.execute(query).mappings().all()
            return [{
                **summary(row), "student": (row["profile_snapshot"] or {}).get("name"),
                "approver": (row["workflow_snapshot"] or {}).get("approver"),
                "allowed_actions": list(available_actions(row, account.role)),
                "version": row["version"],
            } for row in entries]

    @app.get("/api/staff/requests/{request_id}")
    def staff_detail(request_id: int, account=Depends(staff)):
        with database.connect() as connection:
            row = request_row(connection, request_id)
            check_request_access(connection, row, account)
            return {
                **request_detail(connection, row), "version": version_for(connection, request_id),
                "allowed_actions": list(available_actions(row, account.role)),
            }

    @app.post("/api/staff/requests/{request_id}/actions", dependencies=origin)
    def advance(request_id: int, payload: Transition, account=Depends(staff)):
        with database.begin() as connection:
            row = connection.execute(select(requests).where(
                requests.c.id == request_id
            ).with_for_update()).mappings().one_or_none()
            if row is None:
                raise HTTPException(404, detail="request_not_found")
            check_request_access(connection, row, account)
            transition = transition_for(connection, row, account.role, payload.action, payload.version, payload.reason)
            apply_transition(connection, row, account, payload.action, transition, payload.reason)
            return {"id": request_id, "status": transition["status"]}

    @app.post("/api/staff/requests/bulk-approve", dependencies=origin)
    def bulk_approve(payload: BulkApproval, account=Depends(secretary)):
        versions = {item.id: item.version for item in payload.items}
        if len(versions) != len(payload.items):
            raise HTTPException(422, detail="invalid_selection")
        with database.begin() as connection:
            rows = connection.execute(select(requests).where(requests.c.id.in_(versions))
                .order_by(requests.c.id).with_for_update()).mappings().all()
            if len(rows) != len(versions):
                raise HTTPException(409, detail="stale_selection")
            transitions = []
            for row in rows:
                try:
                    transitions.append(transition_for(connection, row, account.role, "approve", versions[row["id"]]))
                except HTTPException:
                    raise HTTPException(409, detail="stale_selection") from None
            for row, transition in zip(rows, transitions, strict=True):
                apply_transition(connection, row, account, "approve", transition)
            return {"approved": len(rows)}

    @app.get("/api/staff/exam-schedule")
    def staff_schedule(_=Depends(secretary)):
        with database.connect() as connection:
            return [dict(row) for row in connection.execute(schedule_query().order_by(
                exam_schedule.c.exam_date, exam_schedule.c.discipline
            )).mappings()]

    @app.post("/api/staff/exam-schedule", status_code=201, dependencies=origin)
    def create_exam(payload: ExamInput, _=Depends(secretary)):
        values = exam_values(payload)
        try:
            with database.begin() as connection:
                exam_id = connection.execute(insert(exam_schedule).values(**values)).inserted_primary_key[0]
                return dict(connection.execute(schedule_query().where(exam_schedule.c.id == exam_id)).mappings().one())
        except IntegrityError:
            raise HTTPException(409, detail="duplicate_discipline") from None

    @app.post("/api/staff/exam-schedule/{exam_id}", dependencies=origin)
    def change_exam(exam_id: int, payload: ExamInput, _=Depends(secretary)):
        values = exam_values(payload)
        try:
            with database.begin() as connection:
                if not connection.execute(update(exam_schedule).where(exam_schedule.c.id == exam_id).values(**values)).rowcount:
                    raise HTTPException(404, detail="exam_not_found")
                return dict(connection.execute(schedule_query().where(exam_schedule.c.id == exam_id)).mappings().one())
        except IntegrityError:
            raise HTTPException(409, detail="duplicate_discipline") from None

    @app.post("/api/staff/exam-schedule/{exam_id}/delete", status_code=204, dependencies=origin)
    def remove_exam(exam_id: int, _=Depends(secretary)):
        with database.begin() as connection:
            if not connection.execute(delete(exam_schedule).where(exam_schedule.c.id == exam_id)).rowcount:
                raise HTTPException(404, detail="exam_not_found")
