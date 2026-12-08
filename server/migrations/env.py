from os import environ

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool


def run_migrations_offline() -> None:
    context.configure(dialect_name="postgresql", literal_binds=True)

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    database_url = environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("Set DATABASE_URL to run migrations against PostgreSQL.")

    engine = create_engine(database_url, poolclass=NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
