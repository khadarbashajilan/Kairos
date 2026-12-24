"""Load and validate database, authentication, and SMTP settings for the backend."""

from dataclasses import dataclass, field
from pathlib import Path
from re import fullmatch
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    HttpUrl,
    SecretStr,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict


SERVER_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = SERVER_ROOT / ".env"
SMTP_TIMEOUT_SECONDS = 5


class SMTPSettings(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    host: Annotated[str, Field(min_length=1)]
    port: Annotated[int, Field(ge=1, le=65535)] = 465
    sender: EmailStr
    username: Annotated[str, Field(min_length=1)]
    password: Annotated[SecretStr, Field(min_length=1)]


@dataclass(frozen=True)
class PasswordResetDelivery:
    smtp: SMTPSettings
    reset_page_url: str
    signing_key: bytes = field(repr=False)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
        hide_input_in_errors=True,
    )

    database_url: SecretStr
    database_statement_timeout_ms: Annotated[int, Field(gt=0, le=2_147_483_647)] = 10_000
    auth_allowed_origin: HttpUrl | None = None
    auth_session_ttl_seconds: Annotated[int, Field(gt=0, le=2_147_483_647)] = 604_800
    auth_jwt_signing_key: SecretStr | None = None
    smtp: SMTPSettings

    @model_validator(mode="after")
    def validate_password_reset_config(self) -> "Settings":
        """Reject invalid password reset settings during startup."""
        self.get_password_reset_delivery()
        return self

    def get_password_reset_delivery(self) -> PasswordResetDelivery | None:
        """Build the mailer's settings or return None if either auth setting is missing."""
        origin = self.auth_allowed_origin
        key = self.auth_jwt_signing_key
        if origin is None or key is None:
            return None
        # Browsers treat localhost as trustworthy, so local installs can run without TLS.
        if origin.scheme != "https" and origin.host != "localhost":
            raise ValueError("Use an HTTPS allowed origin, or http://localhost for local use.")
        return PasswordResetDelivery(
            smtp=self.smtp,
            reset_page_url=f"{str(origin).rstrip('/')}/reset-password",
            signing_key=bytes.fromhex(key.get_secret_value()),
        )

    @field_validator("auth_jwt_signing_key")
    @classmethod
    def validate_jwt_signing_key(cls, key: SecretStr | None) -> SecretStr | None:
        """Require a configured signing key to encode 32 bytes as hexadecimal."""
        if key is not None and not fullmatch(r"[0-9a-fA-F]{64}", key.get_secret_value()):
            raise ValueError("Use 32 random bytes encoded as 64 hexadecimal characters.")
        return key

    @field_validator("auth_allowed_origin")
    @classmethod
    def validate_auth_origin(cls, origin: HttpUrl | None) -> HttpUrl | None:
        """Limit a configured browser origin to a scheme, host, and optional port."""
        if origin is not None and (
            origin.path not in (None, "/")
            or any(
                part is not None
                for part in (origin.username, origin.password, origin.query, origin.fragment)
            )
        ):
            raise ValueError("Set the origin to a scheme, host, and optional port.")
        return origin
