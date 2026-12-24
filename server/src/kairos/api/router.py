"""Assemble the public API routes."""

from fastapi import APIRouter, Depends

from kairos.api.dependencies import limit_address

from kairos.api.routes import accounts, health, notes, password_reset, planning, sessions

auth_router = APIRouter(prefix="/api/auth", tags=["auth"], dependencies=[Depends(limit_address)])
auth_router.include_router(accounts.router)
auth_router.include_router(sessions.router)
auth_router.include_router(password_reset.router)

router = APIRouter()
router.include_router(auth_router)
router.include_router(health.router)
router.include_router(notes.router, prefix="/api/notes", tags=["notes"])
router.include_router(planning.router, prefix="/api", tags=["planning"])
