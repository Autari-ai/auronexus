from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.api.deps import AppState
from app.vault import VaultError


class UnlockIn(BaseModel):
    password: str


class StatusOut(BaseModel):
    initialized: bool
    unlocked: bool


def build_auth_router(state: AppState) -> APIRouter:
    router = APIRouter(prefix="/api/auth", tags=["auth"])

    @router.get("/status", response_model=StatusOut)
    def auth_status() -> StatusOut:
        return StatusOut(
            initialized=state.vault.db_path.exists(),
            unlocked=state.vault.is_unlocked(),
        )

    @router.post("/initialize")
    def initialize(payload: UnlockIn) -> dict:
        try:
            state.unlock(payload.password, creating=True)
        except VaultError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
        return {"status": "ok"}

    @router.post("/unlock")
    def unlock(payload: UnlockIn) -> dict:
        try:
            state.unlock(payload.password, creating=False)
        except VaultError as e:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))
        return {"status": "ok"}

    return router
