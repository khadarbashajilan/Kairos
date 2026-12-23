"""Read workspace plans and update completion from Today or Calendar."""

from datetime import UTC, date, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.engine import Engine

from kairos.api.dependencies import get_engine, require_account_id
from kairos.planning import service
from kairos.planning.schemas import Completion, DatePlan, Occurrence, Target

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


@router.put("/targets/{id}/completion")
def complete_target(id: UUID, body: Completion, account: Account, engine: Database, instant: Instant) -> Target:
    try:
        return service.complete_target(engine, account, id, body.completed, instant)
    except service.PlanItemMissing:
        raise HTTPException(404, "Target not found.") from None
    except service.DateReadOnly:
        raise HTTPException(409, "Past targets are read-only.") from None


@router.put("/routines/{id}/occurrences/{date}/completion")
def complete_occurrence(id: UUID, date: date, body: Completion, account: Account,
                        engine: Database, instant: Instant) -> Occurrence:
    try:
        return service.complete_occurrence(engine, account, id, date, body.completed, instant)
    except service.PlanItemMissing:
        raise HTTPException(404, "Routine occurrence not found.") from None
    except service.DateReadOnly:
        raise HTTPException(409, "Only today's occurrence can be changed.") from None
