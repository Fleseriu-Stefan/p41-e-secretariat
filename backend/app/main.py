from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Cookie, Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Receive, Scope, Send

from app.auth import (
    SESSION_COOKIE,
    SESSION_SECONDS,
    PasswordChangeRequired,
    new_session,
    replace_temporary_password,
    revoke_session,
    seed_accounts,
    session_account,
)
from app.account_routes import install_account_routes
from app.attachments import BlobStorage
from app.request_routes import install_request_routes
from app.staff_routes import install_staff_routes
from app.db import create_database_engine
from app.rate_limits import login_retry_after
from app.settings import AppSettings, Role


class Credentials(BaseModel):
    email: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=1024)


class ChangePassword(BaseModel):
    email: str = Field(min_length=1, max_length=254)
    temporary_password: str = Field(min_length=1, max_length=1024)
    new_password: str = Field(min_length=12, max_length=1024)


class SecurityHeaders:
    def __init__(self, app: ASGIApp, *, production: bool):
        self.app = app
        self.production = production

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["Content-Security-Policy"] = (
                    "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
                )
                headers["X-Content-Type-Options"] = "nosniff"
                headers["Cache-Control"] = "no-store"
                if self.production:
                    headers["Strict-Transport-Security"] = "max-age=31536000"
            await send(message)

        await self.app(scope, receive, send_with_headers)


def create_app(settings: AppSettings | None = None, engine: Engine | None = None) -> ASGIApp:
    settings = settings if settings is not None else AppSettings()
    database = engine if engine is not None else create_database_engine(settings)
    storage = BlobStorage(settings) if settings.azure_storage_connection_string.get_secret_value() else None
    production = settings.app_env == "production"
    cookie_options = {"path": "/api", "secure": settings.cookie_secure, "httponly": True, "samesite": "lax"}

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        try:
            seed_accounts(database, settings)
            yield
        finally:
            if storage is not None:
                storage.close()
            if engine is None:
                database.dispose()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, __: RequestValidationError):
        return JSONResponse({"detail": "Invalid request."}, status_code=422)

    def require_origin(request: Request) -> None:
        if request.headers.getlist("origin") != [settings.app_origin]:
            raise HTTPException(403, detail="Origin not allowed.")

    def current_account(token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None):
        account = session_account(database, token) if token else None
        if account is None:
            raise HTTPException(401, detail="Authentication required.")
        return account

    def current_role(account=Depends(current_account)) -> str:
        return account.role

    @app.get("/api/health")
    def health():
        try:
            with database.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return JSONResponse({"status": "unavailable"}, status_code=503)
        return {"status": "ok"}

    def limit_authentication(email: str, request: Request):
        host = request.client.host if request.client else ""
        retry = login_retry_after(
            database, email, host, account_limit=settings.login_account_limit, ip_limit=settings.login_ip_limit
        )
        if retry:
            raise HTTPException(429, detail="Too many login attempts.", headers={"Retry-After": str(retry)})

    def set_session(session, response: Response):
        if session is None:
            raise HTTPException(401, detail="Invalid email or password.")
        token, role = session
        response.set_cookie(SESSION_COOKIE, token, max_age=SESSION_SECONDS, **cookie_options)
        return {"role": role}

    @app.post("/api/auth/login", dependencies=[Depends(require_origin)])
    def login(payload: Credentials, request: Request, response: Response):
        email = payload.email.strip().lower()
        limit_authentication(email, request)
        try:
            session = new_session(database, email, payload.password)
        except PasswordChangeRequired:
            raise HTTPException(409, detail="password_change_required") from None
        return set_session(session, response)

    @app.post("/api/auth/change-temporary-password", dependencies=[Depends(require_origin)])
    def change_password(payload: ChangePassword, request: Request, response: Response):
        email = payload.email.strip().lower()
        limit_authentication(email, request)
        if payload.new_password == payload.temporary_password or not payload.new_password.strip():
            raise HTTPException(422, detail="invalid_replacement_password")
        session = replace_temporary_password(database, email, payload.temporary_password, payload.new_password)
        return set_session(session, response)

    @app.get("/api/auth/me")
    def me(role: Annotated[str, Depends(current_role)]):
        return {"role": role}

    @app.post("/api/auth/logout", dependencies=[Depends(require_origin)], status_code=204)
    def logout(token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None):
        if token:
            revoke_session(database, token)
        response = Response(status_code=204)
        response.delete_cookie(SESSION_COOKIE, **cookie_options)
        return response

    @app.get("/api/dashboard/{role}")
    def dashboard(role: Role, user_role: Annotated[str, Depends(current_role)]):
        if role != user_role:
            raise HTTPException(403, detail="Role not allowed.")
        return {"role": role}

    install_request_routes(app, database, current_account, require_origin, storage)
    install_staff_routes(app, database, current_account, require_origin)
    install_account_routes(app, database, current_account, require_origin)

    cors = CORSMiddleware(
        app,
        allow_origins=[settings.app_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    return SecurityHeaders(cors, production=production)
