"""Application resources and trusted browser origin checks."""

from datetime import timedelta
from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from sqlalchemy.engine import Engine

from kairos.auth.rate_limit import allow_attempt
from kairos.auth.service import resolve_session_account_id
from kairos.config import PasswordResetDelivery, Settings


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


async def get_verification_delivery(
    settings: Annotated[Settings, Depends(get_settings)],
    origin: Annotated[str | None, Header()] = None,
) -> PasswordResetDelivery:
    """Return email delivery settings for a trusted request or raise HTTP 503 if unconfigured."""
    delivery = settings.get_password_reset_delivery()
    if delivery is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Email verification is unavailable.")
    require_auth_origin(settings, origin)
    return delivery


def _too_many_attempts(window: timedelta) -> HTTPException:
    return HTTPException(
        status.HTTP_429_TOO_MANY_REQUESTS,
        "Too many attempts. Wait a few minutes and try again.",
        headers={"Retry-After": str(int(window.total_seconds()))},
    )


# Requests allowed per client address each minute. Paths sharing a name share a count.
_ADDRESS_LIMITS = {
    "/api/auth/login": ("password-check", 10),
    "/api/auth/verify-email": ("password-check", 10),
    "/api/auth/resend-code": ("password-check", 10),
    "/api/auth/register": ("register", 5),
    "/api/auth/forgot-password": ("forgot-password", 5),
    # A reset needs an unguessable token, so retries with a rejected password get more room.
    "/api/auth/reset-password": ("reset-password", 10),
}


async def limit_address(request: Request) -> None:
    """Raise HTTP 429 when one client address calls a limited path too often."""
    if request.url.path not in _ADDRESS_LIMITS:
        return
    name, per_minute = _ADDRESS_LIMITS[request.url.path]
    window = timedelta(minutes=1)
    address = request.client.host if request.client else "unknown"
    if not allow_attempt(name, address, limit=per_minute, window=window):
        raise _too_many_attempts(window)


def limit_password_email(email: str) -> None:
    """Raise HTTP 429 after 10 password checks for one email in 15 minutes, from any address."""
    window = timedelta(minutes=15)
    if not allow_attempt("password-email", email, limit=10, window=window):
        raise _too_many_attempts(window)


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
