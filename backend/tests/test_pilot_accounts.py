from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from uuid import uuid4

import pytest
from sqlalchemy import select, update

from app.models import users
from test_requests import portal

pytestmark = pytest.mark.mysql
CREATE = "/api/admin/accounts"
CHANGE = "/api/auth/change-temporary-password"


def make_student(admin):
    email = f"{uuid4().hex}@example.invalid"
    response = admin.post(CREATE, json={"name": "Student demo", "email": email.upper(), "role": "student"})
    assert response.status_code == 201
    return email, response.json()


def sign_in(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


@pytest.mark.parametrize(("method", "path"), [
    ("GET", CREATE), ("POST", CREATE), ("POST", CREATE + "/1/temporary-password"),
])
def test_account_management_requires_admin(portal, method, path):
    assert portal["anonymous"].request(method, path).status_code == 401
    for role in ("student", "secretary", "approver"):
        assert portal[role].request(method, path).status_code == 403
    if method == "POST":
        assert portal["admin"].request(method, path, headers={"Origin": "https://other.invalid"}).status_code == 403


def test_temporary_password_is_single_use_and_account_has_name(portal, mysql_engine):
    admin, user = portal["admin"], portal["anonymous"]
    email, created = make_student(admin)
    temporary = created["temporary_password"]
    permanent = token_urlsafe(24)
    assert created["email"] == email
    expires = datetime.fromisoformat(created["temporary_password_expires_at"])
    assert timedelta(days=6, hours=23) < expires - datetime.now(UTC) <= timedelta(days=7)
    with mysql_engine.connect() as connection:
        assert connection.scalar(select(users.c.password_hash).where(users.c.id == created["id"])) != temporary
    assert all("temporary_password" not in account for account in admin.get(CREATE).json())
    attempt = sign_in(user, email, temporary)
    assert attempt.status_code == 409
    assert attempt.json()["detail"] == "password_change_required"
    assert user.get("/api/student/profile").status_code == 401
    payload = {"email": email, "temporary_password": temporary, "new_password": permanent}
    assert user.post(CHANGE, json=payload, headers={"Origin": "https://other.invalid"}).status_code == 403
    assert user.post(CHANGE, json={**payload, "temporary_password": token_urlsafe(24)}).status_code == 401
    assert user.post(CHANGE, json=payload).status_code == 200
    assert user.get("/api/account").json()["name"] == "Student demo"
    assert user.get("/api/student/profile").json()["profile"]["name"] == "Student demo"
    assert user.post(CHANGE, json=payload).status_code == 401


def test_temporary_password_expires_and_reissue_revokes_sessions(portal, mysql_engine):
    admin, user = portal["admin"], portal["anonymous"]
    email, created = make_student(admin)
    root = f"{CREATE}/{created['id']}/temporary-password"
    with mysql_engine.begin() as connection:
        connection.execute(update(users).where(users.c.id == created["id"]).values(
            temporary_password_expires_at=(datetime.now(UTC) - timedelta(seconds=5)).replace(tzinfo=None)
        ))
    assert sign_in(user, email, created["temporary_password"]).status_code == 401
    second = admin.post(root)
    assert second.status_code == 200
    secret = second.json()["temporary_password"]
    assert secret != created["temporary_password"]
    permanent = token_urlsafe(24)
    assert user.post(CHANGE, json={"email": email, "temporary_password": secret, "new_password": permanent}).status_code == 200
    assert user.get("/api/auth/me").status_code == 200
    assert admin.post(root).status_code == 200
    assert user.get("/api/auth/me").status_code == 401
    assert sign_in(user, email, permanent).status_code == 401
    assert sign_in(user, email, secret).status_code == 401


def test_duplicate_account_and_public_registration(portal):
    admin, user = portal["admin"], portal["anonymous"]
    email, _ = make_student(admin)
    payload = {"name": "Alt student demo", "role": "student", "email": email.upper()}
    assert admin.post(CREATE, json=payload).status_code == 409
    assert user.post("/api/auth/register", json=payload).status_code == 404


def test_only_one_concurrent_first_login_can_consume_temporary_password(portal):
    from concurrent.futures import ThreadPoolExecutor

    email, created = make_student(portal["admin"])
    browsers = (portal["anonymous"], portal["other"])
    for browser in browsers:
        browser.cookies.clear()

    def replace_password(browser):
        return browser.post(CHANGE, json={
            "email": email, "temporary_password": created["temporary_password"], "new_password": token_urlsafe(24),
        }).status_code

    with ThreadPoolExecutor(max_workers=2) as workers:
        assert sorted(workers.map(replace_password, browsers)) == [200, 401]
