"""Application resources and trusted browser origin checks."""

from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, HTTPException, Request, status
from sqlalchemy.engine import Engine

from kairos.auth.service import resolve_session_account_id
from kairos.config import Settings


SESSION_COOKIE = "__Host-kairos_session"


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


def require_account_id(
    request: Request,
    engine: Annotated[Engine, Depends(get_engine)],
    settings: Annotated[Settings, Depends(get_settings)],
    token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> UUID:
    """Authenticate workspace requests and enforce the browser origin on writes."""
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        require_auth_origin(settings, request.headers.get("origin"))

    key = settings.auth_jwt_signing_key
    if token and key and settings.auth_allowed_origin is not None:
        account_id = resolve_session_account_id(engine, token, bytes.fromhex(key.get_secret_value()))
        if account_id is not None:
            return account_id
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in required.")
