from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from config import Settings


@asynccontextmanager
async def database_lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine = create_engine(Settings().database_url.get_secret_value(), pool_pre_ping=True)
    app.state.engine = engine
    try:
        yield
    finally:
        engine.dispose()


async def get_engine(request: Request) -> Engine:
    return request.app.state.engine
