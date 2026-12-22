from datetime import UTC, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import Engine, delete, insert, select, update
from sqlalchemy.dialects.mysql import insert as mysql_insert

from app.models import auth_sessions, students, users
from app.settings import AppSettings

SESSION_COOKIE = "p41_session"
SESSION_SECONDS = 8 * 60 * 60
PASSWORDS = PasswordHasher()
DUMMY_HASH = PASSWORDS.hash(token_urlsafe(32))
SEED_NAMES = {"student": "Student demo", "secretary": "Secretar demo", "approver": "Aprobator demo", "admin": "Administrator demo"}


def seed_accounts(engine: Engine, settings: AppSettings) -> None:
    with engine.begin() as connection:
        for role, email, password in settings.seed_accounts():
            statement = select(users.c.id, users.c.role).where(users.c.email == email)
            account = connection.execute(statement).one_or_none()
            if account is None:
                create = mysql_insert(users).values(
                    email=email, role=role, display_name=SEED_NAMES[role], password_hash=PASSWORDS.hash(password.get_secret_value())
                )
                connection.execute(create.on_duplicate_key_update(id=users.c.id))
                account = connection.execute(statement.with_for_update()).one()
            if account.role != role:
                raise RuntimeError(f"Cannot seed {role} account: its email has a different role.")
            connection.execute(update(users).where(
                users.c.id == account.id, users.c.display_name.is_(None)
            ).values(display_name=SEED_NAMES[role]))
            if role == "student":
                create_profile = mysql_insert(students).values(user_id=account.id)
                connection.execute(create_profile.on_duplicate_key_update(id=students.c.id))


def _utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _digest(token: str) -> bytes:
    return sha256(token.encode()).digest()


def new_session(engine: Engine, email: str, password: str) -> tuple[str, str] | None:
    with engine.connect() as connection:
        account = connection.execute(
            select(users.c.id, users.c.role, users.c.password_hash).where(
                users.c.email == email,
                users.c.email.collate("utf8mb4_bin") == email,
            )
        ).one_or_none()
    try:
        PASSWORDS.verify(account.password_hash if account else DUMMY_HASH, password)
    except (InvalidHashError, VerificationError):
        return None
    if account is None:
        return None
    token = token_urlsafe(32)
    with engine.begin() as connection:
        connection.execute(
            insert(auth_sessions).values(
                token_digest=_digest(token),
                user_id=account.id,
                expires_at=_utc_now() + timedelta(seconds=SESSION_SECONDS),
            )
        )
    return token, account.role


def session_account(engine: Engine, token: str):
    with engine.connect() as connection:
        return connection.execute(
            select(users.c.id, users.c.role, users.c.display_name)
            .join(auth_sessions, auth_sessions.c.user_id == users.c.id)
            .where(auth_sessions.c.token_digest == _digest(token), auth_sessions.c.expires_at > _utc_now())
        ).one_or_none()


def revoke_session(engine: Engine, token: str) -> None:
    with engine.begin() as connection:
        connection.execute(delete(auth_sessions).where(auth_sessions.c.token_digest == _digest(token)))
