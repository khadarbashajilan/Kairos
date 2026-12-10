from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pwdlib import PasswordHash
from pydantic import BaseModel, EmailStr, Field, SecretStr, field_validator
from sqlalchemy import create_engine, text

from server.config import Settings


class Registration(BaseModel):
    email: EmailStr
    password: Annotated[SecretStr, Field(min_length=15, max_length=128)]
    time_zone: Annotated[str, Field(max_length=255)] = "UTC"

    @field_validator("time_zone")
    @classmethod
    def validate_time_zone(cls, time_zone: str) -> str:
        try:
            ZoneInfo(time_zone)
        except (ValueError, ZoneInfoNotFoundError):
            raise ValueError("Use a valid IANA time zone.") from None
        return time_zone


class Account(BaseModel):
    id: UUID
    email: EmailStr
    time_zone: str


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine = create_engine(Settings().database_url.get_secret_value(), pool_pre_ping=True)
    app.state.engine = engine
    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(title="Kairos API", lifespan=lifespan)
password_hash = PasswordHash.recommended()


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, error: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "detail": [
                {key: issue[key] for key in ("loc", "msg", "type")}
                for issue in error.errors()
            ],
        },
    )


@app.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register(registration: Registration, request: Request) -> Account:
    values = {
        "email": registration.email.lower(),
        "time_zone": registration.time_zone,
        "password_hash": password_hash.hash(registration.password.get_secret_value()),
    }

    with request.app.state.engine.begin() as connection:
        account = connection.execute(
            text("""
                INSERT INTO users (email, time_zone, password_hash)
                VALUES (:email, :time_zone, :password_hash)
                ON CONFLICT (email) DO NOTHING
                RETURNING id, email, time_zone
            """),
            values,
        ).mappings().one_or_none()

    if account is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "An account already uses this email.")

    return Account.model_validate(account)
