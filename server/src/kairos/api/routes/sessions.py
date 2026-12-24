"""Login, logout, and the current session."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Response, status
from sqlalchemy.engine import Engine
from starlette.concurrency import run_in_threadpool

from kairos.api.dependencies import (
    SESSION_COOKIE,
    get_engine,
    get_settings,
    limit_password_email,
    require_account_id,
    require_auth_origin,
)
from kairos.auth.schemas import Account, Login
from kairos.auth.service import (
    EmailNotVerified,
    create_login_session,
    read_account,
    revoke_session,
)
from kairos.config import Settings


router = APIRouter()


@router.post(
    "/login",
    response_model=Account,
    responses={
        401: {"description": "Invalid email or password."},
        429: {"description": "Too many attempts."},
        403: {"description": "Untrusted request origin, or the email is not verified."},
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
    limit_password_email(credentials.email)
    try:
        session = await run_in_threadpool(
            create_login_session,
            engine,
            credentials,
            ttl_seconds=settings.auth_session_ttl_seconds,
            signing_key=signing_key,
            previous_token=previous_token,
        )
    except EmailNotVerified:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Verify your email to sign in.") from None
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


@router.get(
    "/me",
    response_model=Account,
    responses={
        401: {"description": "Sign in required."},
        503: {"description": "Database temporarily unavailable."},
    },
)
def current_account(
    account_id: Annotated[UUID, Depends(require_account_id)],
    engine: Annotated[Engine, Depends(get_engine)],
    response: Response,
) -> Account:
    """Return the signed-in account, so the browser can tell whether its session is still active."""
    response.headers["Cache-Control"] = "no-store"
    account = read_account(engine, account_id)
    if account is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in required.")
    return account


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
