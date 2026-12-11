from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import insert, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.document_numbers import next_document_number

pytestmark = pytest.mark.mysql


def insert_document(session, request_id, document_type, year, number, verification_code):
    from app.models import documents

    session.execute(
        insert(documents).values(
            request_id=request_id,
            document_type=document_type,
            registration_year=year,
            registration_number=number,
            verification_code=verification_code,
        )
    )


def register(engine, request_id, document_type, year, verification_code):
    with Session(engine) as session, session.begin():
        number = next_document_number(document_type, year, session=session)
        insert_document(session, request_id, document_type, year, number, verification_code)
    return number


def test_twenty_writers_allocate_gap_free_numbers_on_first_use(mysql_engine, request_id):
    from app.models import doc_counters, documents

    document_type = uuid4().hex
    year = 2026
    counter_key = (
        (doc_counters.c.document_type == document_type)
        & (doc_counters.c.registration_year == year)
    )
    with mysql_engine.connect() as connection:
        assert connection.scalar(select(doc_counters.c.last_number).where(counter_key)) is None

    start = Barrier(20, timeout=30)

    def worker():
        with Session(mysql_engine) as session, session.begin():
            session.connection()
            start.wait()
            number = next_document_number(document_type, year, session=session)
            insert_document(session, request_id, document_type, year, number, uuid4().hex)

    with ThreadPoolExecutor(max_workers=20) as executor:
        futures = [executor.submit(worker) for _ in range(20)]
        for future in futures:
            future.result(timeout=60)

    with mysql_engine.connect() as connection:
        rows = connection.scalars(
            select(documents.c.registration_number)
            .where(documents.c.document_type == document_type, documents.c.registration_year == year)
            .order_by(documents.c.registration_number)
        ).all()
        assert rows == list(range(1, 21))
        assert connection.execute(
            select(doc_counters.c.last_number).where(counter_key)
        ).scalar_one() == 20
    assert register(mysql_engine, request_id, document_type, year, uuid4().hex) == 21


def test_failed_document_write_does_not_consume_number(mysql_engine, request_id):
    document_type = uuid4().hex
    verification_code = uuid4().hex
    assert register(mysql_engine, request_id, document_type, 2026, verification_code) == 1

    with pytest.raises(IntegrityError):
        register(mysql_engine, request_id, document_type, 2026, verification_code)

    assert register(mysql_engine, request_id, document_type, 2026, uuid4().hex) == 2


def test_rollback_of_first_allocation_and_independent_scopes(mysql_engine, request_id):
    document_type = uuid4().hex
    with Session(mysql_engine) as session:
        session.begin()
        assert next_document_number(document_type, 2026, session=session) == 1
        insert_document(session, request_id, document_type, 2026, 1, uuid4().hex)
        session.rollback()

    assert register(mysql_engine, request_id, document_type, 2026, uuid4().hex) == 1
    assert register(mysql_engine, request_id, document_type, 2027, uuid4().hex) == 1
    assert register(mysql_engine, request_id, uuid4().hex, 2026, uuid4().hex) == 1
