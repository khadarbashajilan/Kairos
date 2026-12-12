from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from kairos.auth.limits import RegistrationLimits
from kairos.auth.routes import router as auth_router
from kairos.config import Settings
from kairos.db import check_database_schema, create_database_engine
from kairos.errors import database_error, validation_error


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = Settings()
    engine = create_database_engine(
        settings, statement_timeout_ms=settings.database_statement_timeout_ms
    )
    try:
        await run_in_threadpool(check_database_schema, engine)
        app.state.engine = engine
        app.state.registration_limits = RegistrationLimits(
            requests_per_minute=settings.registration_requests_per_minute,
            concurrency=settings.registration_concurrency,
        )
        yield
    finally:
        await run_in_threadpool(engine.dispose)


app = FastAPI(title="Kairos API", lifespan=lifespan)
app.include_router(auth_router)
app.add_exception_handler(RequestValidationError, validation_error)
app.add_exception_handler(SQLAlchemyError, database_error)
