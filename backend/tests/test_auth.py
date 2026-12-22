from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from os import getenv
from secrets import token_urlsafe
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, select, text, update

from app.main import create_app
from app.models import auth_sessions, students, users
from app.settings import AppSettings

pytestmark = pytest.mark.mysql

ORIGIN = "http://localhost:5173"
ROLES = ("student", "secretary", "approver", "admin")


@pytest.fixture(scope="module")
def environment(mysql_engine):
    return {
        "app_env": "development",
        "app_origin": ORIGIN,
        "cookie_secure": False,
        "admin_email": f"{uuid4().hex}@example.invalid",
        **{
            f"{role}_password": getenv(f"{role.upper()}_PASSWORD") or token_urlsafe(24)
            for role in ROLES
        },
    }


@pytest.fixture
def api_database(mysql_engine, migration_config):
    if "login_rate_limits" in inspect(mysql_engine).get_table_names():
        with mysql_engine.begin() as connection:
            connection.execute(text("DELETE FROM login_rate_limits"))
    return mysql_engine


@pytest.fixture
def api(environment, api_database):
    app = create_app(AppSettings(**environment), api_database)
    with TestClient(app, base_url=ORIGIN) as client:
        yield client


def email_for(role, environment):
    return environment["admin_email"] if role == "admin" else f"{role}@example.invalid"


def login(client, email, password, origin=ORIGIN):
    return client.post(
        "/api/auth/login", headers={"Origin": origin}, json={"email": email, "password": password}
    )


@pytest.mark.parametrize("route_role", ROLES)
@pytest.mark.parametrize("user_role", (*ROLES, "anonymous"))
def test_role_by_route_matrix(api, environment, user_role, route_role):
    if user_role != "anonymous":
        response = login(api, email_for(user_role, environment), environment[f"{user_role}_password"])
        assert response.status_code == 200
        assert response.json() == {"role": user_role}

    response = api.get(f"/api/dashboard/{route_role}")
    expected = 401 if user_role == "anonymous" else 200 if user_role == route_role else 403
    assert response.status_code == expected
    if expected == 200:
        assert response.json() == {"role": route_role}


def test_seed_hashes_passwords_and_creates_student_profile(api, api_database, environment):
    with api_database.connect() as connection:
        for role in ROLES:
            user = connection.execute(
                select(users).where(users.c.email == email_for(role, environment))
            ).one()
            assert user.role == role
            assert user.password_hash.startswith("$argon2id$")
            if role == "student":
                assert connection.scalar(select(students.c.id).where(students.c.user_id == user.id))


def test_seed_preserves_password_on_restart_and_rejects_role_collision(
    api, api_database, environment
):
    changed = {**environment, "admin_password": token_urlsafe(24)}
    with TestClient(create_app(AppSettings(**changed), api_database), base_url=ORIGIN) as restarted:
        assert login(restarted, environment["admin_email"], changed["admin_password"]).status_code == 401
        assert login(restarted, environment["admin_email"], environment["admin_password"]).status_code == 200

    colliding = {**environment, "admin_email": email_for("student", environment)}
    with pytest.raises(RuntimeError, match="different role"):
        with TestClient(create_app(AppSettings(**colliding), api_database), base_url=ORIGIN):
            pytest.fail("A role collision must stop startup.")


def test_login_logout_and_session_expiry(api, environment, api_database):
    email = f"  {environment['admin_email'].upper()}  "
    password = environment["admin_password"]
    response = login(api, email, password)
    assert response.status_code == 200
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=lax" in cookie and "Max-Age=28800" in cookie
    assert api.get("/api/auth/me").json() == {"role": "admin"}

    token = api.cookies["p41_session"]
    logout = api.post("/api/auth/logout", headers={"Origin": ORIGIN})
    assert logout.status_code == 204
    assert "Max-Age=0" in logout.headers["set-cookie"]
    assert api.get("/api/auth/me", headers={"Cookie": f"p41_session={token}"}).status_code == 401

    assert login(api, email, password).status_code == 200
    with api_database.begin() as connection:
        user_id = select(users.c.id).where(users.c.email == environment["admin_email"]).scalar_subquery()
        connection.execute(
            update(auth_sessions).where(auth_sessions.c.user_id == user_id).values(
                expires_at=(datetime.now(UTC) - timedelta(hours=1)).replace(tzinfo=None)
            )
        )
    assert api.get("/api/auth/me").status_code == 401


def test_bad_password_and_unknown_email_share_the_same_response(api, environment):
    invalid = token_urlsafe(24)
    first = login(api, environment["admin_email"], invalid)
    second = login(api, "unknown@example.invalid", invalid)
    assert first.status_code == second.status_code == 401
    assert first.json() == second.json()


def test_invalid_login_payload_does_not_echo_password(api, environment):
    response = login(api, environment["admin_email"], "x" * 1025)
    assert response.status_code == 422
    assert response.json() == {"detail": "Invalid request."}


def test_mysql_collation_does_not_allow_an_alternate_account_key(api, environment):
    email = "stúdent@example.invalid"
    assert login(api, email, environment["student_password"]).status_code == 401


@pytest.mark.parametrize("extra_headers", ({}, {"Origin": "https://other.invalid"}))
def test_login_and_logout_check_origin(api, environment, extra_headers):
    payload = {"email": environment["admin_email"], "password": environment["admin_password"]}
    assert api.post("/api/auth/login", headers=extra_headers, json=payload).status_code == 403
    assert api.post("/api/auth/logout", headers=extra_headers).status_code == 403


def test_ip_limit_survives_app_restart_and_ignores_forwarded_headers(api, api_database, environment):
    for index in range(50):
        assert login(api, f"unknown-{index}@example.invalid", token_urlsafe(24)).status_code == 401
    with TestClient(create_app(AppSettings(**environment), api_database), base_url=ORIGIN) as restarted:
        response = restarted.post(
            "/api/auth/login",
            headers={"Origin": ORIGIN, "X-Forwarded-For": "203.0.113.1"},
            json={"email": environment["admin_email"], "password": environment["admin_password"]},
        )
        assert response.status_code == 429
        assert 0 < int(response.headers["Retry-After"]) <= 900


def test_account_limit_spans_ips_and_resets_after_expiry(api, api_database, environment):
    app = create_app(AppSettings(**environment), api_database)
    for index in range(5):
        with TestClient(app, base_url=ORIGIN, client=(f"192.0.2.{index + 1}", 3000)) as client:
            assert login(client, environment["admin_email"].upper(), token_urlsafe(24)).status_code == 401
    with TestClient(app, base_url=ORIGIN, client=("192.0.2.10", 3000)) as client:
        assert login(client, environment["admin_email"], environment["admin_password"]).status_code == 429
        with api_database.begin() as connection:
            connection.execute(text("UPDATE login_rate_limits SET window_started_at = 0"))
        assert login(client, environment["admin_email"], environment["admin_password"]).status_code == 200


def test_parallel_requests_cannot_exceed_the_configured_ip_budget(api_database, environment, monkeypatch):
    monkeypatch.setenv("LOGIN_IP_LIMIT", "7")
    app = create_app(AppSettings(**environment), api_database)
    with TestClient(app, base_url=ORIGIN) as client:
        def attempt(number):
            response = login(client, f"parallel-{number}@example.invalid", token_urlsafe(24))
            return response.status_code

        with ThreadPoolExecutor(max_workers=10) as workers:
            assert sorted(workers.map(attempt, range(10))) == [401] * 7 + [429] * 3


def test_configured_account_budget_is_independent_of_ip(api_database, environment, monkeypatch):
    monkeypatch.setenv("LOGIN_ACCOUNT_LIMIT", "2")
    app = create_app(AppSettings(**environment), api_database)
    email = "unknown@example.invalid"
    for index, expected in enumerate((401, 401, 429), start=1):
        with TestClient(app, base_url=ORIGIN, client=(f"192.0.2.{index}", 3000)) as client:
            assert login(client, email, token_urlsafe(24)).status_code == expected


def test_health_headers_and_cors(api):
    healthy = api.get("/api/health", headers={"Origin": ORIGIN})
    assert healthy.status_code == 200
    assert healthy.json() == {"status": "ok"}
    assert healthy.headers["Access-Control-Allow-Origin"] == ORIGIN
    assert healthy.headers["Access-Control-Allow-Credentials"] == "true"
    assert healthy.headers["X-Content-Type-Options"] == "nosniff"
    assert "frame-ancestors 'none'" in healthy.headers["Content-Security-Policy"]
    assert "Strict-Transport-Security" not in healthy.headers

    request_headers = {"Access-Control-Request-Method": "POST"}
    for origin, expected in ((ORIGIN, 200), ("https://other.invalid", 400)):
        response = api.options("/api/auth/login", headers={**request_headers, "Origin": origin})
        assert response.status_code == expected
        assert response.headers.get("Access-Control-Allow-Origin") == (ORIGIN if expected == 200 else None)
        assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_production_hsts_and_secure_cookie(api_database, environment, production_storage):
    origin = "https://p41.example.invalid"
    settings = AppSettings(**{**environment, **production_storage, "app_env": "production", "app_origin": origin, "cookie_secure": True})
    with TestClient(create_app(settings, api_database), base_url=origin) as client:
        response = login(client, environment["admin_email"], environment["admin_password"], origin=origin)
        assert response.status_code == 200
        assert "Secure" in response.headers["Set-Cookie"]
        assert response.headers["Strict-Transport-Security"] == "max-age=31536000"


def test_health_returns_503_when_database_fails_after_startup(api_database, environment, monkeypatch):
    from sqlalchemy.exc import OperationalError

    engine = create_engine(api_database.url, pool_pre_ping=True)
    try:
        with TestClient(create_app(AppSettings(**environment), engine), base_url=ORIGIN) as client:
            def unavailable():
                raise OperationalError("SELECT 1", None, ConnectionError())

            monkeypatch.setattr(engine, "connect", unavailable)
            response = client.get("/api/health")
            assert response.status_code == 503
            assert response.json() == {"status": "unavailable"}
    finally:
        engine.dispose()
