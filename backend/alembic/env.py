from alembic import context

from app.db import DatabaseSettings, create_database_engine
from app.models import metadata


def run_migrations() -> None:
    if context.is_offline_mode():
        context.configure(dialect_name="mysql", target_metadata=metadata, literal_binds=True)
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = create_database_engine(DatabaseSettings())
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


run_migrations()
