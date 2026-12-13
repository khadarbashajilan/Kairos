"""Translate validation and database failures into safe HTTP responses."""

import logging

from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError, SQLAlchemyError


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


async def database_error(_request: Request, error: SQLAlchemyError) -> JSONResponse:
    """Log the database error type and SQLSTATE and return a generic 503 response."""
    sqlstate = getattr(error.orig, "sqlstate", None) if isinstance(error, DBAPIError) else None
    logger.error(
        "Database operation failed (%s, SQLSTATE %s).",
        type(error).__name__,
        sqlstate or "unavailable",
    )
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": "Database temporarily unavailable."},
    )
