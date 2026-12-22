import re
from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator

from app.db import DatabaseSettings

Role = Literal["student", "secretary", "approver", "admin"]


def normalize_email(value: str) -> str:
    email = value.strip().lower()
    parts = email.split("@")
    if len(email) > 254 or len(parts) != 2 or not all(parts) or any(c.isspace() or ord(c) < 32 for c in email):
        raise ValueError("A valid email address is required.")
    return email


class AppSettings(DatabaseSettings):
    app_env: Literal["development", "production"] = "production"
    app_origin: str
    cookie_secure: bool = True
    admin_email: str
    admin_password: SecretStr = Field(min_length=1, max_length=1024)
    student_password: SecretStr = Field(min_length=1, max_length=1024)
    secretary_password: SecretStr = Field(min_length=1, max_length=1024)
    approver_password: SecretStr = Field(min_length=1, max_length=1024)
    azure_storage_connection_string: SecretStr = SecretStr("")
    azure_storage_container: str = ""
    azure_storage_browser_origin: str = ""
    login_account_limit: int = Field(default=5, gt=0)
    login_ip_limit: int = Field(default=50, gt=0)

    @field_validator("admin_email")
    @classmethod
    def normalize_admin_email(cls, value: str) -> str:
        return normalize_email(value)

    @model_validator(mode="after")
    def validate_security_settings(self) -> Self:
        origin = urlsplit(self.app_origin)
        if (
            origin.scheme not in {"http", "https"} or not origin.hostname or origin.username is not None
            or self.app_origin != f"{origin.scheme}://{origin.netloc}"
        ):
            raise ValueError("APP_ORIGIN must be an HTTP origin without a path or credentials.")
        if self.app_env == "production" and (origin.scheme != "https" or not self.cookie_secure):
            raise ValueError("Production requires an HTTPS APP_ORIGIN and secure cookies.")
        if not self.cookie_secure and (
            origin.scheme != "http" or origin.hostname not in {"localhost", "127.0.0.1", "::1"}
        ):
            raise ValueError("Insecure cookies are allowed only for development on localhost over HTTP.")

        storage = self.azure_storage_connection_string.get_secret_value()
        if self.app_env == "production" and (not storage.strip() or not self.azure_storage_container):
            raise ValueError("AZURE_STORAGE_CONNECTION_STRING and AZURE_STORAGE_CONTAINER are required in production.")
        if self.azure_storage_container and not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", self.azure_storage_container):
            raise ValueError("AZURE_STORAGE_CONTAINER must be a container name.")
        if self.azure_storage_container and not 3 <= len(self.azure_storage_container) <= 63:
            raise ValueError("AZURE_STORAGE_CONTAINER must have 3 to 63 characters.")
        if self.azure_storage_browser_origin:
            browser = urlsplit(self.azure_storage_browser_origin)
            if (self.app_env != "development" or browser.hostname not in {"localhost", "127.0.0.1", "::1"}
                    or self.azure_storage_browser_origin != f"{browser.scheme}://{browser.netloc}"
                    or browser.scheme not in {"http", "https"} or browser.username is not None):
                raise ValueError("The Azure storage browser origin is only available on loopback in development.")

        for role, _, password in self.seed_accounts():
            if not password.get_secret_value().strip():
                raise ValueError(f"{role.upper()}_PASSWORD is required.")
        return self

    def seed_accounts(self) -> list[tuple[Role, str, SecretStr]]:
        return [
            ("admin", self.admin_email, self.admin_password),
            ("student", "student@example.invalid", self.student_password),
            ("secretary", "secretary@example.invalid", self.secretary_password),
            ("approver", "approver@example.invalid", self.approver_password),
        ]
