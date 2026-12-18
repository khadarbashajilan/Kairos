"""Application resources and trusted browser origin checks."""

from fastapi import HTTPException, Request, status
from sqlalchemy.engine import Engine

from kairos.config import Settings


async def get_engine(request: Request) -> Engine:
    """Return the shared SQLAlchemy engine created at startup."""
    return request.app.state.engine


async def get_settings(request: Request) -> Settings:
    """Return the validated settings stored on the application at startup."""
    return request.app.state.settings


def require_auth_origin(settings: Settings, origin: str | None) -> bytes:
    """Return the signing key for the configured browser origin or raise HTTP 403."""
    allowed_origin = settings.auth_allowed_origin
    signing_key = settings.auth_jwt_signing_key
    if allowed_origin is None or signing_key is None or origin != str(allowed_origin).rstrip("/"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Untrusted request origin.")
    return bytes.fromhex(signing_key.get_secret_value())
