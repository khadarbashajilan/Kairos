"""Account registration and email verification."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.engine import Engine
from starlette.concurrency import run_in_threadpool

from kairos.api.dependencies import (
    get_engine,
    get_verification_delivery,
    limit_password_email,
)
from kairos.auth.schemas import Account, EmailVerification, Login, Registration
from kairos.auth.verification import create_account, resend_code, verify_email
from kairos.config import PasswordResetDelivery


router = APIRouter()


@router.post(
    "/register",
    response_model=Account,
    status_code=status.HTTP_201_CREATED,
    responses={429: {"description": "Too many attempts."}},
)
async def register(
    registration: Registration,
    engine: Annotated[Engine, Depends(get_engine)],
    delivery: Annotated[PasswordResetDelivery, Depends(get_verification_delivery)],
) -> Account:
    """Create an unverified account, email its code, and return its public details."""
    account = await run_in_threadpool(create_account, engine, registration, delivery)

    if account is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "An account already uses this email.")
    return account


@router.post(
    "/verify-email",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={
        400: {"description": "Invalid or expired code."},
        401: {"description": "Invalid email or password."},
        429: {"description": "Too many attempts."},
    },
)
def confirm_email(
    verification: EmailVerification,
    engine: Annotated[Engine, Depends(get_engine)],
    delivery: Annotated[PasswordResetDelivery, Depends(get_verification_delivery)],
) -> Response:
    """Verify the account's email with its code. Each code allows five attempts."""
    limit_password_email(verification.email)
    verified = verify_email(engine, verification, verification.code, delivery.signing_key)
    if verified is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password.")
    if not verified:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired code.")
    return Response(status_code=status.HTTP_204_NO_CONTENT, headers={"Cache-Control": "no-store"})


@router.post(
    "/resend-code",
    status_code=status.HTTP_202_ACCEPTED,
    response_class=Response,
    responses={
        401: {"description": "Invalid email or password."},
        429: {"description": "Too many attempts, or a send limit applies."},
    },
)
def send_new_code(
    credentials: Login,
    engine: Annotated[Engine, Depends(get_engine)],
    delivery: Annotated[PasswordResetDelivery, Depends(get_verification_delivery)],
) -> Response:
    """Email a new code, at most once a minute and five times a day."""
    limit_password_email(credentials.email)
    sent = resend_code(engine, credentials, delivery)
    if sent is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password.")
    if not sent:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Wait before asking for another code. The limit is 5 a day."
        )
    return Response(status_code=status.HTTP_202_ACCEPTED, headers={"Cache-Control": "no-store"})
