"""Read workspace plans and update completion from Today or Calendar."""

from datetime import UTC, date, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from sqlalchemy.engine import Engine

from kairos.api.dependencies import get_engine, require_account_id
from kairos.planning import service
from kairos.planning.schemas import DatePlan

router = APIRouter()
Account = Annotated[UUID, Depends(require_account_id)]
Database = Annotated[Engine, Depends(get_engine)]


def current_instant() -> datetime:
    return datetime.now(UTC)


Instant = Annotated[datetime, Depends(current_instant)]


@router.get("/today")
def today(account: Account, engine: Database, instant: Instant, response: Response) -> DatePlan:
    response.headers["Cache-Control"] = "no-store"
    return service.read_plan(engine, account, instant)


@router.get("/calendar/{date}")
def calendar(date: date, account: Account, engine: Database, instant: Instant, response: Response) -> DatePlan:
    response.headers["Cache-Control"] = "no-store"
    return service.read_plan(engine, account, instant, date)
