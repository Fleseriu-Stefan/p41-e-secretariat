from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import insert, text


@pytest.fixture
def production_storage():
    from base64 import b64encode
    from secrets import token_bytes

    key = b64encode(token_bytes(48)).decode()
    return {
        "azure_storage_connection_string": f"DefaultEndpointsProtocol=https;AccountName=p41test;AccountKey={key};",
        "azure_storage_container": "p41-request-files",
        "azure_storage_browser_origin": "",
    }


@pytest.fixture(scope="session")
def mysql_engine():
    from app.db import DatabaseSettings, create_database_engine

    settings = DatabaseSettings()
    if not settings.mysql_database.endswith("_test"):
        pytest.fail("Use a disposable MySQL database with a name ending in _test.")
    engine = create_database_engine(settings, pool_size=20, max_overflow=0)
    try:
        with engine.connect() as connection:
            assert connection.scalar(text("SELECT VERSION()")).startswith("8.4.")
        yield engine
    finally:
        engine.dispose()


@pytest.fixture(scope="session")
def migration_config(mysql_engine):
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(config, "head")
    return config


@pytest.fixture(scope="module")
def request_id(mysql_engine, migration_config):
    from app.models import request_types, requests, students, users

    key = uuid4().hex
    with mysql_engine.begin() as connection:
        user = connection.execute(
            insert(users).values(
                email=f"{key}@example.invalid", password_hash="fixture", role="student"
            )
        ).inserted_primary_key[0]
        student = connection.execute(insert(students).values(user_id=user)).inserted_primary_key[0]
        request_type = connection.execute(
            insert(request_types).values(
                code=key, name="Test request type", form_schema={}, workflow={}, rules={}
            )
        ).inserted_primary_key[0]
        return connection.execute(
            insert(requests).values(
                student_id=student, request_type_id=request_type, status="submitted", form_data={}
            )
        ).inserted_primary_key[0]
