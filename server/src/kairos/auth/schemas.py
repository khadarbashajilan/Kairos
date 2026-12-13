"""Request and response schemas for the authentication API."""

from importlib.resources import files
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, SecretStr, TypeAdapter, field_validator


email_address = TypeAdapter(EmailStr)
time_zones = frozenset(files("tzdata").joinpath("zones").read_text(encoding="utf-8").splitlines())


class AccountEmail(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, email: str) -> str:
        """Lowercase the email for account lookup and validate the normalized value."""
        return email_address.validate_python(email.lower())


class Registration(AccountEmail):
    password: Annotated[SecretStr, Field(min_length=15, max_length=128)]
    time_zone: Annotated[str, Field(max_length=255)] = "Asia/Kolkata"

    @field_validator("time_zone")
    @classmethod
    def validate_time_zone(cls, time_zone: str) -> str:
        """Require a time zone from the bundled IANA time zone database."""
        if time_zone not in time_zones:
            raise ValueError("Use a valid IANA time zone.")
        return time_zone


class Login(AccountEmail):
    password: Annotated[SecretStr, Field(min_length=1, max_length=128)]


class Account(BaseModel):
    id: UUID
    email: EmailStr
    time_zone: str
