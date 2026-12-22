"""Administrator-managed pilot accounts."""

from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from typing import Annotated

from fastapi import Depends, HTTPException
from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator
from sqlalchemy import delete, insert, select, update
from sqlalchemy.exc import IntegrityError

from app.auth import PASSWORDS
from app.models import auth_sessions, students, users
from app.request_routes import authorize
from app.settings import Role, normalize_email


class NewAccount(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    email: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=254)]
    role: Role

    @field_validator("email")
    @classmethod
    def validate_email(cls, value):
        return normalize_email(value)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        return " ".join(value.split())


def temporary_password():
    secret = token_urlsafe(24)
    expires = datetime.now(UTC) + timedelta(days=7)
    values = {"password_hash": PASSWORDS.hash(secret), "temporary_password_expires_at": expires.replace(tzinfo=None)}
    result = {"temporary_password": secret, "temporary_password_expires_at": expires}
    return values, result


def install_account_routes(app, database, current_account, require_origin):
    admin = authorize(current_account, "admin")
    origin = [Depends(require_origin)]
    public_columns = (users.c.id, users.c.display_name.label("name"), users.c.email, users.c.role)

    @app.get("/api/admin/accounts")
    def list_accounts(_=Depends(admin)):
        with database.connect() as connection:
            return [dict(row) for row in connection.execute(
                select(*public_columns).order_by(users.c.display_name, users.c.id)
            ).mappings()]

    @app.post("/api/admin/accounts", status_code=201, dependencies=origin)
    def create_account(payload: NewAccount, _=Depends(admin)):
        values, result = temporary_password()
        try:
            with database.begin() as connection:
                uid = connection.execute(insert(users).values(
                    display_name=payload.name, email=payload.email, role=payload.role, **values,
                )).inserted_primary_key[0]
                if payload.role == "student":
                    connection.execute(insert(students).values(user_id=uid))
        except IntegrityError:
            raise HTTPException(409, detail="account_already_exists") from None
        return {"id": uid, **payload.model_dump(), **result}

    @app.post("/api/admin/accounts/{account_id}/temporary-password", dependencies=origin)
    def reissue(account_id: int, _=Depends(admin)):
        values, result = temporary_password()
        with database.begin() as connection:
            record = connection.execute(select(*public_columns).where(
                users.c.id == account_id
            ).with_for_update()).mappings().one_or_none()
            if record is None:
                raise HTTPException(404, detail="account_not_found")
            connection.execute(update(users).where(users.c.id == account_id).values(**values))
            connection.execute(delete(auth_sessions).where(auth_sessions.c.user_id == account_id))
        return {**record, **result}
