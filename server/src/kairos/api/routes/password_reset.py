"""Password recovery."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status
from sqlalchemy.engine import Engine
from starlette.concurrency import run_in_threadpool

from kairos.api.dependencies import get_engine, get_settings, require_auth_origin
from kairos.auth.password_reset import request_password_reset, reset_password
from kairos.auth.schemas import PasswordReset, PasswordResetRequest
from kairos.config import PasswordResetDelivery, Settings


router = APIRouter()


async def get_reset_delivery(
    settings: Annotated[Settings, Depends(get_settings)],
    origin: Annotated[str | None, Header()] = None,
) -> PasswordResetDelivery:
    """Return delivery settings for a trusted reset request or raise HTTP 503 if reset is disabled."""
    delivery = settings.get_password_reset_delivery()
    if delivery is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Password reset is unavailable.")
    require_auth_origin(settings, origin)
    return delivery


@router.post(
    "/forgot-password",
    status_code=status.HTTP_202_ACCEPTED,
    response_class=Response,
    responses={
        403: {"description": "Untrusted request origin."},
        429: {"description": "Too many attempts."},
        503: {"description": "Password reset temporarily unavailable."},
    },
)
async def forgot_password(
    reset_request: PasswordResetRequest,
    delivery: Annotated[PasswordResetDelivery, Depends(get_reset_delivery)],
    engine: Annotated[Engine, Depends(get_engine)],
) -> Response:
    """Accept a password reset request without disclosing whether the account exists."""
    await run_in_threadpool(request_password_reset, engine, reset_request.email, delivery)
    return Response(status_code=status.HTTP_202_ACCEPTED, headers={"Cache-Control": "no-store"})


@router.post(
    "/reset-password",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={
        400: {"description": "Invalid or expired reset token."},
        403: {"description": "Untrusted request origin."},
        429: {"description": "Too many attempts."},
        503: {"description": "Password reset temporarily unavailable."},
    },
)
async def confirm_password_reset(
    reset: PasswordReset,
    engine: Annotated[Engine, Depends(get_engine)],
    delivery: Annotated[PasswordResetDelivery, Depends(get_reset_delivery)],
) -> Response:
    """Redeem a reset token, update the password, and revoke the account's sessions."""
    if not await run_in_threadpool(reset_password, engine, reset, delivery.signing_key):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired reset token.")
    return Response(status_code=status.HTTP_204_NO_CONTENT, headers={"Cache-Control": "no-store"})
