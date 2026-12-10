from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, status
from pwdlib import PasswordHash
from pydantic import BaseModel, EmailStr, Field, SecretStr, field_validator
from sqlalchemy import text
from sqlalchemy.engine import Engine

from db import get_engine


router = APIRouter(prefix="/api/auth")
password_hash = PasswordHash.recommended()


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


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(registration: Registration, engine: Annotated[Engine, Depends(get_engine)]) -> Account:
    values = {
        "email": registration.email.lower(),
        "time_zone": registration.time_zone,
        "password_hash": password_hash.hash(registration.password.get_secret_value()),
    }

    with engine.begin() as connection:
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
