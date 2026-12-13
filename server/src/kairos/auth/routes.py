"""HTTP endpoints and request dependencies for account registration and login."""

from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Request, Response, status
from sqlalchemy.engine import Engine
from starlette.concurrency import run_in_threadpool

from kairos.auth.schemas import Account, Login, Registration
from kairos.auth.service import create_account, create_login_session
from kairos.config import Settings


router = APIRouter(prefix="/api/auth", tags=["auth"])
SESSION_COOKIE = "__Host-kairos_session"


async def get_engine(request: Request) -> Engine:
    """Return the shared SQLAlchemy engine created at startup."""
    return request.app.state.engine


async def get_settings(request: Request) -> Settings:
    """Return the validated settings stored on the application at startup."""
    return request.app.state.settings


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
    allowed_origin = settings.auth_allowed_origin
    signing_key = settings.auth_jwt_signing_key
    if allowed_origin is None or signing_key is None or origin != str(allowed_origin).rstrip("/"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Untrusted request origin.")

    session = await run_in_threadpool(
        create_login_session,
        engine,
        credentials,
        ttl_seconds=settings.auth_session_ttl_seconds,
        signing_key=bytes.fromhex(signing_key.get_secret_value()),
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
