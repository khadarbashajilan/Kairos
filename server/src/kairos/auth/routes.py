from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.engine import Engine
from starlette.concurrency import run_in_threadpool

from kairos.auth.schemas import Account, Registration
from kairos.auth.service import create_account


router = APIRouter(prefix="/api/auth", tags=["auth"])


async def get_engine(request: Request) -> Engine:
    return request.app.state.engine


@router.post("/register", response_model=Account, status_code=status.HTTP_201_CREATED)
async def register(
    registration: Registration,
    engine: Annotated[Engine, Depends(get_engine)],
) -> Account:
    account = await run_in_threadpool(create_account, engine, registration)

    if account is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "An account already uses this email.")
    return account
