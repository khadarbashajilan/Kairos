"""Request and response schemas for the authentication API."""

from importlib.resources import files
from re import fullmatch
from typing import Annotated
from unicodedata import category
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    EmailStr,
    Field,
    SecretStr,
    TypeAdapter,
    field_validator,
)


email_address = TypeAdapter(EmailStr)
time_zones = frozenset(files("tzdata").joinpath("zones").read_text(encoding="utf-8").splitlines())


class AccountEmail(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, email: str) -> str:
        """Lowercase the email for account lookup and validate the normalized value."""
        return email_address.validate_python(email.lower())


def validate_new_password(password: SecretStr) -> SecretStr:
    """Require a decimal digit and a punctuation or symbol character."""
    value = password.get_secret_value()
    if not any(character.isdecimal() for character in value):
        raise ValueError("Include at least one digit in the password.")
    if not any(category(character).startswith(("P", "S")) for character in value):
        raise ValueError("Include at least one special character, such as ! or @.")
    return password


NewPassword = Annotated[
    SecretStr,
    Field(
        min_length=8,
        max_length=128,
        description="Include at least one digit and one punctuation mark or symbol.",
    ),
    AfterValidator(validate_new_password),
]


class Registration(AccountEmail):
    password: NewPassword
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


class EmailVerification(Login):
    code: Annotated[str, Field(pattern=r"^[0-9]{6}$")]


class PasswordResetRequest(AccountEmail):
    pass


class PasswordReset(BaseModel):
    token: Annotated[SecretStr, Field(min_length=96, max_length=96)]
    password: NewPassword

    @field_validator("token")
    @classmethod
    def validate_token(cls, token: SecretStr) -> SecretStr:
        """Require the lowercase hexadecimal format used by reset links."""
        if not fullmatch(r"[0-9a-f]{96}", token.get_secret_value()):
            raise ValueError("Enter a valid password reset token.")
        return token


class Account(BaseModel):
    id: UUID
    email: EmailStr
    time_zone: str
