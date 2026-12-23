"""Shared workspace plan and completion contracts."""

from datetime import date, time
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StrictBool


class Target(BaseModel):
    id: UUID
    title: str
    scheduled_on: date
    completed: bool


class Occurrence(BaseModel):
    routine_id: UUID
    date: date
    title: str
    start_time: time
    end_time: time
    completed: bool


class DatePlan(BaseModel):
    date: date
    targets: list[Target]
    routine_occurrences: list[Occurrence]


class Completion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    completed: StrictBool
