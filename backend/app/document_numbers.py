from sqlalchemy import select, update
from sqlalchemy.dialects.mysql import insert
from sqlalchemy.orm import Session

from app.models import doc_counters


def next_document_number(document_type: str, year: int, *, session: Session) -> int:
    """Allocate within the caller's transaction, which must also insert the document."""
    if not session.in_transaction():
        raise ValueError("Document registration requires an active transaction.")

    # A unique-key upsert serializes the first writers even when the row is absent.
    create_counter = insert(doc_counters).values(
        document_type=document_type, registration_year=year, last_number=0
    )
    session.execute(create_counter.on_duplicate_key_update(last_number=doc_counters.c.last_number))

    scope = (
        doc_counters.c.document_type == document_type,
        doc_counters.c.registration_year == year,
    )
    last_number = session.execute(
        select(doc_counters.c.last_number).where(*scope).with_for_update()
    ).scalar_one()
    number = last_number + 1
    session.execute(update(doc_counters).where(*scope).values(last_number=number))
    return number
