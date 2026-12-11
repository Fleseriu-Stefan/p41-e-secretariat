from sqlalchemy.orm import Session


def next_document_number(document_type: str, year: int, *, session: Session) -> int:
    raise NotImplementedError
