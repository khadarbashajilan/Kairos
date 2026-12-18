"""Database startup and connection behavior."""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app import app


def test_startup_refuses_a_database_without_migrations(database_env: None) -> None:
    """Verify startup fails when the database reports no applied migration."""
    with (
        patch("kairos.db.MigrationContext.get_current_heads", return_value=()),
        pytest.raises(RuntimeError, match="Database schema is out of date"),
        TestClient(app),
    ):
        pass


def test_database_statement_timeout_and_connection_recovery(
    database_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify PostgreSQL cancels a slow query and the next query succeeds."""
    monkeypatch.setenv("DATABASE_STATEMENT_TIMEOUT_MS", "100")

    with TestClient(app):
        engine = app.state.engine
        with pytest.raises(DBAPIError) as raised, engine.connect() as connection:
            connection.execute(text("SELECT pg_sleep(1)"))
        assert raised.value.orig.sqlstate == "57014"

        with engine.connect() as connection:
            timeout = connection.execute(text("SHOW statement_timeout")).scalar_one()
            assert timeout == "100ms"
            assert connection.execute(text("SELECT 1")).scalar_one() == 1
