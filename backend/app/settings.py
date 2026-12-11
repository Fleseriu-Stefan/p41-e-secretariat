from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator

from app.db import DatabaseSettings

Role = Literal["student", "secretary", "approver", "admin"]


class AppSettings(DatabaseSettings):
    app_env: Literal["development", "production"] = "production"
    app_origin: str
    cookie_secure: bool = True
    admin_email: str
    admin_password: SecretStr = Field(min_length=1, max_length=1024)
    student_password: SecretStr = Field(min_length=1, max_length=1024)
    secretary_password: SecretStr = Field(min_length=1, max_length=1024)
    approver_password: SecretStr = Field(min_length=1, max_length=1024)
    login_account_limit: int = Field(default=5, gt=0)
    login_ip_limit: int = Field(default=50, gt=0)

    @field_validator("admin_email")
    @classmethod
    def normalize_admin_email(cls, value: str) -> str:
        email = value.strip().lower()
        parts = email.split("@")
        if len(email) > 254 or len(parts) != 2 or not all(parts) or any(c.isspace() for c in email):
            raise ValueError("ADMIN_EMAIL must be a valid email address.")
        return email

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
