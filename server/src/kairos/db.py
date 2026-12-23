"""PostgreSQL engine configuration and startup migration checks."""

from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from psycopg import Connection
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import ConnectionPoolEntry, Pool

from kairos.config import SERVER_ROOT, Settings


def create_database_engine(
    settings: Settings,
    *,
    poolclass: type[Pool] | None = None,
    statement_timeout_ms: int | None = None,
) -> Engine:
    """Build a PostgreSQL engine with an optional per-connection statement timeout."""
    engine = create_engine(
        settings.database_url.get_secret_value(),
        poolclass=poolclass,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 5},
    )
    if statement_timeout_ms is None:
        return engine

    @event.listens_for(engine, "connect")
    def set_statement_timeout(connection: Connection, _entry: ConnectionPoolEntry) -> None:
        """Set the statement timeout when the pool opens a PostgreSQL connection."""
        # Commit the session setting so pool rollbacks leave it in effect.
        with connection.transaction(), connection.cursor() as cursor:
            cursor.execute(
                "SELECT set_config('statement_timeout', %s, false)",
                (str(statement_timeout_ms),),
            )

    return engine


def check_database_schema(engine: Engine) -> None:
    """Raise a startup error if the database is unreachable or behind the code's migrations."""
    config = Config(str(SERVER_ROOT / "alembic.ini"))
    migrations = ScriptDirectory.from_config(config)
    expected_heads = set(migrations.get_heads())
    try:
        with engine.connect() as connection:
            current_heads = set(MigrationContext.configure(connection).get_current_heads())
    except SQLAlchemyError:
        raise RuntimeError("Database connection failed during startup.") from None

    if current_heads != expected_heads:
        raise RuntimeError("Database schema is out of date. Run Alembic migrations before starting.")
