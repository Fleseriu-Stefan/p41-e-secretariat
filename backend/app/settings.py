from pydantic import SecretStr

from app.db import DatabaseSettings


class AppSettings(DatabaseSettings):
    app_env: str = "production"
    app_origin: str
    cookie_secure: bool = True
    admin_email: str
    admin_password: SecretStr | None = None
    student_password: SecretStr | None = None
    secretary_password: SecretStr | None = None
    approver_password: SecretStr | None = None
