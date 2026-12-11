from hashlib import sha256
from time import time

from sqlalchemy import Connection, Engine, select, update
from sqlalchemy.dialects.mysql import insert

from app.models import login_rate_limits

WINDOW_SECONDS = 15 * 60


def _consume(connection: Connection, key: bytes, now: int, limit: int) -> int:
    bucket = login_rate_limits
    create = insert(bucket).values(bucket_key=key, window_started_at=now, attempts=0)
    connection.execute(create.on_duplicate_key_update(bucket_key=bucket.c.bucket_key))
    predicate = bucket.c.bucket_key == key
    started, attempts = connection.execute(
        select(bucket.c.window_started_at, bucket.c.attempts).where(predicate).with_for_update()
    ).one()
    if now - started >= WINDOW_SECONDS:
        started, attempts = now, 0
    if attempts >= limit:
        return started + WINDOW_SECONDS - now
    connection.execute(
        update(bucket).where(predicate).values(window_started_at=started, attempts=attempts + 1)
    )
    return 0


def login_retry_after(engine: Engine, email: str, host: str, *, account_limit: int, ip_limit: int) -> int:
    now = int(time())
    with engine.begin() as connection:
        # Always acquire IP before account. Blocked IPs cannot create new account buckets.
        retry = _consume(connection, sha256(f"ip:{host}".encode()).digest(), now, ip_limit)
        if retry:
            return retry
        return _consume(connection, sha256(f"account:{email}".encode()).digest(), now, account_limit)
