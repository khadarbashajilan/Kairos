"""FastAPI application setup and shared resource lifecycle."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from kairos.auth.routes import router as auth_router
from kairos.config import Settings
from kairos.db import check_database_schema, create_database_engine
from kairos.errors import database_error, validation_error


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Validate startup configuration and release the database pool on shutdown."""
    settings = Settings()
    if settings.auth_allowed_origin is not None and settings.auth_jwt_signing_key is None:
        raise RuntimeError("Set AUTH_JWT_SIGNING_KEY to enable login.")
    engine = create_database_engine(
        settings, statement_timeout_ms=settings.database_statement_timeout_ms
    )
    try:
        await run_in_threadpool(check_database_schema, engine)
        app.state.engine = engine
        app.state.settings = settings
        yield
    finally:
        await run_in_threadpool(engine.dispose)


app = FastAPI(title="Kairos API", lifespan=lifespan)
app.include_router(auth_router)
app.add_exception_handler(RequestValidationError, validation_error)
app.add_exception_handler(SQLAlchemyError, database_error)


class HealthStatus(BaseModel):
    status: Literal["ok"]


@app.get("/health", tags=["health"])
async def health() -> HealthStatus:
    """Report that the API is serving HTTP requests."""
    return HealthStatus(status="ok")
