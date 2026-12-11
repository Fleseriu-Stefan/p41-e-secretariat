from secrets import token_urlsafe

import pytest
from pydantic import ValidationError

from app.settings import AppSettings

ROLE_PASSWORDS = ("ADMIN_PASSWORD", "STUDENT_PASSWORD", "SECRETARY_PASSWORD", "APPROVER_PASSWORD")


@pytest.fixture
def settings_env(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("APP_ORIGIN", "http://localhost:5173")
    monkeypatch.setenv("COOKIE_SECURE", "false")
    monkeypatch.setenv("ADMIN_EMAIL", "admin@example.invalid")
    for name in (*ROLE_PASSWORDS, "MYSQL_PASSWORD"):
        monkeypatch.setenv(name, token_urlsafe(24))


@pytest.mark.parametrize("secret", (*ROLE_PASSWORDS, "MYSQL_PASSWORD"))
@pytest.mark.parametrize("empty", (False, True))
def test_development_settings_reject_missing_and_blank_secrets(settings_env, monkeypatch, secret, empty):
    if empty:
        monkeypatch.setenv(secret, "")
    else:
        monkeypatch.delenv(secret)
    with pytest.raises(ValidationError):
        AppSettings(_env_file=None)


def test_production_rejects_an_insecure_cookie(settings_env, monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("APP_ORIGIN", "https://p41.example.invalid")
    with pytest.raises(ValidationError):
        AppSettings(_env_file=None)
