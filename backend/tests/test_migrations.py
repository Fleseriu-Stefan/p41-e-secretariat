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


@pytest.mark.parametrize("legacy_number, compatible", [(2, True), (1, False), (3, False)])
def test_upgrade_preserves_compatible_annual_register_or_stops(
    mysql_engine, migration_config, request_id, legacy_number, compatible
):
    from sqlalchemy import MetaData, Table, delete, insert, select

    year = 2040
    command.downgrade(migration_config, "0002")
    metadata = MetaData()
    counters = Table("doc_counters", metadata, autoload_with=mysql_engine)
    documents = Table("documents", metadata, autoload_with=mysql_engine)
    with mysql_engine.begin() as connection:
        for kind, number in (("certificate", 1), ("decision", legacy_number)):
            connection.execute(insert(counters).values(
                document_type=kind, registration_year=year, last_number=number
            ))
            connection.execute(insert(documents).values(
                request_id=request_id, document_type=kind, registration_year=year,
                registration_number=number, verification_code=f"migration-{kind}"
            ))

    def saved_documents(connection):
        return connection.execute(
            select(documents.c.id, documents.c.document_type, documents.c.registration_number,
                   documents.c.verification_code).where(documents.c.registration_year == year)
            .order_by(documents.c.id)
        ).all()

    with mysql_engine.connect() as connection:
        original_documents = saved_documents(connection)

    try:
        if compatible:
            command.upgrade(migration_config, "head")
            assert inspect(mysql_engine).get_pk_constraint("doc_counters")["constrained_columns"] == [
                "registration_year"
            ]
            with mysql_engine.connect() as connection:
                assert saved_documents(connection) == original_documents
                assert connection.scalars(
                    select(counters.c.last_number).where(counters.c.registration_year == year)
                ).all() == [2]
        else:
            with pytest.raises(RuntimeError, match=str(year)):
                command.upgrade(migration_config, "head")
            assert inspect(mysql_engine).get_pk_constraint("doc_counters")["constrained_columns"] == [
                "document_type", "registration_year"
            ]
            with mysql_engine.connect() as connection:
                assert saved_documents(connection) == original_documents
    finally:
        with mysql_engine.begin() as connection:
            connection.execute(delete(documents).where(documents.c.registration_year == year))
            connection.execute(delete(counters).where(counters.c.registration_year == year))
        command.upgrade(migration_config, "head")
