import pytest
from alembic import command
from sqlalchemy import inspect

pytestmark = pytest.mark.mysql


def test_initial_schema_can_be_recreated(mysql_engine, migration_config):
    expected_tables = {
        "users", "students", "request_types", "requests", "request_events",
        "documents", "doc_counters", "holidays", "auth_sessions", "alembic_version",
    }
    command.check(migration_config)
    command.downgrade(migration_config, "0001")
    assert set(inspect(mysql_engine).get_table_names()) == expected_tables

    command.downgrade(migration_config, "base")
    assert set(inspect(mysql_engine).get_table_names()) == {"alembic_version"}

    command.upgrade(migration_config, "0001")
    assert set(inspect(mysql_engine).get_table_names()) == expected_tables
    command.upgrade(migration_config, "head")
    command.check(migration_config)
