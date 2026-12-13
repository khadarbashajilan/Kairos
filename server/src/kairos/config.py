"""Backend settings loaded from environment variables and the server dotenv file."""

from pathlib import Path
from re import fullmatch
from typing import Annotated

from pydantic import Field, HttpUrl, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


SERVER_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = SERVER_ROOT / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    database_url: SecretStr
    database_statement_timeout_ms: Annotated[int, Field(gt=0, le=2_147_483_647)] = 10_000
    auth_allowed_origin: HttpUrl | None = None
    auth_session_ttl_seconds: Annotated[int, Field(gt=0, le=2_147_483_647)] = 604_800
    auth_jwt_signing_key: SecretStr | None = None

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
