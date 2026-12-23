"""Translate validation and database failures into safe HTTP responses."""

import logging

from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError, OperationalError, SQLAlchemyError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError


logger = logging.getLogger(__name__)


async def validation_error(_request: Request, error: RequestValidationError) -> JSONResponse:
    """Return field validation errors with submitted values omitted."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "detail": [
                {key: issue[key] for key in ("loc", "msg", "type")}
                for issue in error.errors()
            ],
        },
    )


def _database_unavailable(error: SQLAlchemyError, sqlstate: str | None) -> bool:
    if isinstance(error, PoolTimeoutError):
        return True
    if not isinstance(error, DBAPIError):
        return False
    if error.connection_invalidated:
        return True
    if sqlstate is None:
        # Initial connection failures from psycopg often have no server SQLSTATE.
        return isinstance(error, OperationalError)
    # Connection exceptions, read-only writes, exhausted connections, and server shutdown.
    return sqlstate.startswith("08") or sqlstate in {"25006", "53300", "57P01", "57P02", "57P03"}


async def database_error(request: Request, error: SQLAlchemyError) -> JSONResponse:
    """Report database failures without logging SQL, parameters, or raw request paths."""
    sqlstate = getattr(error.orig, "sqlstate", None) if isinstance(error, DBAPIError) else None
    logger.error(
        "Database operation failed on %s %s (%s, SQLSTATE %s).",
        request.method,
        getattr(request.scope.get("route"), "name", "<unknown route>"),
        type(error).__name__,
        sqlstate or "unavailable",
    )
    if _database_unavailable(error, sqlstate):
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "Database temporarily unavailable."},
        )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error."},
    )
