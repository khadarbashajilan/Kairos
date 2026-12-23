"""Configure how Alembic generates SQL and applies migrations to PostgreSQL."""

from alembic import context
from sqlalchemy.pool import NullPool

from kairos.config import Settings
from kairos.db import create_database_engine


def run_migrations_offline() -> None:
    """Generate migration SQL using the PostgreSQL dialect."""
    context.configure(dialect_name="postgresql", literal_binds=True)

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Apply migrations to the configured PostgreSQL database and release the engine."""
    engine = create_database_engine(Settings(), poolclass=NullPool)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection)

            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
