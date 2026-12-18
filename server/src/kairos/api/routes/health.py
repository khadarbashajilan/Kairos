"""HTTP health check."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel


router = APIRouter()


class HealthStatus(BaseModel):
    status: Literal["ok"]


@router.get("/health", tags=["health"])
async def health() -> HealthStatus:
    """Report that the API is serving HTTP requests."""
    return HealthStatus(status="ok")
