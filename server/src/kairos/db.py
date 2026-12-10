from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import Pool

from kairos.config import SERVER_ROOT, Settings


def create_database_engine(settings: Settings, *, poolclass: type[Pool] | None = None) -> Engine:
    return create_engine(
        settings.database_url.get_secret_value(),
        poolclass=poolclass,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 5},
    )


def check_database_schema(engine: Engine) -> None:
    migrations = ScriptDirectory.from_config(Config(str(SERVER_ROOT / "alembic.ini")))
    expected_heads = set(migrations.get_heads())
    try:
        with engine.connect() as connection:
            current_heads = set(MigrationContext.configure(connection).get_current_heads())
    except SQLAlchemyError:
        raise RuntimeError("Database connection failed during startup.") from None

    if current_heads != expected_heads:
        raise RuntimeError("Database schema is out of date. Run Alembic migrations before starting.")
