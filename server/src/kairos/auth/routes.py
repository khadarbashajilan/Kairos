"""HTTP endpoints and request dependencies for account authentication and recovery."""

from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Request, Response, status
from sqlalchemy.engine import Engine
from starlette.concurrency import run_in_threadpool

from kairos.auth.password_reset import queue_password_reset, reset_password
from kairos.auth.schemas import Account, Login, PasswordReset, PasswordResetRequest, Registration
from kairos.auth.service import create_account, create_login_session, revoke_session
from kairos.config import Settings


router = APIRouter(prefix="/api/auth", tags=["auth"])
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


@router.post("/register", response_model=Account, status_code=status.HTTP_201_CREATED)
async def register(
    registration: Registration,
    engine: Annotated[Engine, Depends(get_engine)],
) -> Account:
    """Create an account and return its public details."""
    account = await run_in_threadpool(create_account, engine, registration)

    if account is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "An account already uses this email.")
    return account


@router.post(
    "/login",
    response_model=Account,
    responses={
        401: {"description": "Invalid email or password."},
        403: {"description": "Untrusted request origin."},
        503: {"description": "Database temporarily unavailable."},
    },
)
async def login(
    credentials: Login,
    response: Response,
    engine: Annotated[Engine, Depends(get_engine)],
    settings: Annotated[Settings, Depends(get_settings)],
    origin: Annotated[str | None, Header()] = None,
    previous_token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> Account:
    """Verify credentials, set the session cookie, and return the account."""
    signing_key = require_auth_origin(settings, origin)
    session = await run_in_threadpool(
        create_login_session,
        engine,
        credentials,
        ttl_seconds=settings.auth_session_ttl_seconds,
        signing_key=signing_key,
        previous_token=previous_token,
    )
    if session is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password.")

    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(
        SESSION_COOKIE,
        session.token,
        max_age=settings.auth_session_ttl_seconds,
        path="/",
        secure=True,
        httponly=True,
        samesite="lax",
    )
    return session.account


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={
        403: {"description": "Untrusted request origin."},
        503: {"description": "Database temporarily unavailable."},
    },
)
async def logout(
    engine: Annotated[Engine, Depends(get_engine)],
    settings: Annotated[Settings, Depends(get_settings)],
    origin: Annotated[str | None, Header()] = None,
    token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> Response:
    """Revoke the current session and expire its browser cookie."""
    require_auth_origin(settings, origin)
    if token:
        await run_in_threadpool(revoke_session, engine, token)

    response = Response(status_code=status.HTTP_204_NO_CONTENT, headers={"Cache-Control": "no-store"})
    response.delete_cookie(SESSION_COOKIE, path="/", secure=True, httponly=True, samesite="lax")
    return response


async def get_password_reset_key(
    settings: Annotated[Settings, Depends(get_settings)],
    origin: Annotated[str | None, Header()] = None,
) -> bytes:
    """Return the key for a trusted reset request or raise HTTP 503 if reset is disabled."""
    if settings.auth_allowed_origin is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Password reset is unavailable.")
    return require_auth_origin(settings, origin)


@router.post(
    "/forgot-password",
    status_code=status.HTTP_202_ACCEPTED,
    response_class=Response,
    dependencies=[Depends(get_password_reset_key)],
    responses={
        403: {"description": "Untrusted request origin."},
        503: {"description": "Password reset temporarily unavailable."},
    },
)
async def forgot_password(
    reset_request: PasswordResetRequest,
    engine: Annotated[Engine, Depends(get_engine)],
) -> Response:
    """Accept a password reset request without disclosing whether the account exists."""
    await run_in_threadpool(queue_password_reset, engine, reset_request.email)
    return Response(status_code=status.HTTP_202_ACCEPTED, headers={"Cache-Control": "no-store"})


@router.post(
    "/reset-password",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={
        400: {"description": "Invalid or expired reset token."},
        403: {"description": "Untrusted request origin."},
        503: {"description": "Password reset temporarily unavailable."},
    },
)
async def confirm_password_reset(
    reset: PasswordReset,
    engine: Annotated[Engine, Depends(get_engine)],
    signing_key: Annotated[bytes, Depends(get_password_reset_key)],
) -> Response:
    """Redeem a reset token, update the password, and revoke the account's sessions."""
    if not await run_in_threadpool(reset_password, engine, reset, signing_key):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired reset token.")
    return Response(status_code=status.HTTP_204_NO_CONTENT, headers={"Cache-Control": "no-store"})
