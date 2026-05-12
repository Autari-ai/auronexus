from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.api.deps import AppState
from app.runtime.runner import kickoff_crew


class KickoffIn(BaseModel):
    inputs: dict = {}


def build_runs_router(state: AppState) -> APIRouter:
    """Build the router that exposes the crew kickoff endpoint.

    POST /api/crews/{crew_id}/kickoff starts a crew run asynchronously and
    returns the run_id immediately.  Callers can subscribe to
    ``/ws/events?run_id=<run_id>`` for live progress events.
    """
    router = APIRouter(prefix="/api", tags=["runs"])

    @router.post("/crews/{crew_id}/kickoff")
    async def kickoff(crew_id: str, payload: KickoffIn) -> dict:
        if not state.sessions or not state.secrets:
            raise HTTPException(status_code=423, detail="Vault locked")
        run_id = await kickoff_crew(
            crew_id=crew_id,
            inputs=payload.inputs,
            trigger="manual",
            sessions=state.sessions,
            bus=state.bus,
            secrets_box=state.secrets,
        )
        return {"run_id": run_id}

    return router
