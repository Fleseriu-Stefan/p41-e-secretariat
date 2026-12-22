from secrets import token_urlsafe

import pytest
from pydantic import ValidationError

from app.settings import AppSettings

ROLE_PASSWORDS = ("ADMIN_PASSWORD", "STUDENT_PASSWORD", "SECRETARY_PASSWORD", "APPROVER_PASSWORD")
PRODUCTION_ORIGIN = "https://p41.example.invalid"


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


def test_production_configures_all_four_seed_accounts(settings_env, monkeypatch, production_storage):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("APP_ORIGIN", PRODUCTION_ORIGIN)
    monkeypatch.setenv("COOKIE_SECURE", "true")
    settings = AppSettings(_env_file=None, **production_storage)
    assert {role for role, _, _ in settings.seed_accounts()} == {
        "student", "secretary", "approver", "admin"
    }


@pytest.mark.parametrize("secret", ROLE_PASSWORDS)
@pytest.mark.parametrize("empty", (False, True))
def test_production_rejects_missing_role_secrets(settings_env, monkeypatch, secret, empty):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("APP_ORIGIN", PRODUCTION_ORIGIN)
    monkeypatch.setenv("COOKIE_SECURE", "true")
    if empty:
        monkeypatch.setenv(secret, "")
    else:
        monkeypatch.delenv(secret)
    with pytest.raises(ValidationError):
        AppSettings(_env_file=None)


def test_rate_limit_defaults(settings_env, monkeypatch):
    monkeypatch.delenv("LOGIN_ACCOUNT_LIMIT", raising=False)
    monkeypatch.delenv("LOGIN_IP_LIMIT", raising=False)
    settings = AppSettings(_env_file=None)
    assert (settings.login_account_limit, settings.login_ip_limit) == (5, 50)


@pytest.mark.parametrize("setting", ("LOGIN_ACCOUNT_LIMIT", "LOGIN_IP_LIMIT"))
def test_rate_limit_settings_must_be_positive(settings_env, monkeypatch, setting):
    monkeypatch.setenv(setting, "0")
    with pytest.raises(ValidationError):
        AppSettings(_env_file=None)


@pytest.mark.parametrize("setting", ("azure_storage_connection_string", "azure_storage_container"))
def test_production_requires_blob_settings(settings_env, production_storage, monkeypatch, setting):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("APP_ORIGIN", PRODUCTION_ORIGIN)
    monkeypatch.setenv("COOKIE_SECURE", "true")
    with pytest.raises(ValidationError, match="required in production"):
        AppSettings(_env_file=None, **{**production_storage, setting: ""})
