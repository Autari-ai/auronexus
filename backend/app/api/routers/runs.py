from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from app.api.deps import AppState
from app.db.models.run import Run
from app.runtime.runner import kickoff_crew


class KickoffIn(BaseModel):
    inputs: dict = {}


def build_runs_router(state: AppState) -> APIRouter:
    """Build the router that exposes the crew kickoff endpoint and run listing.

    POST /api/crews/{crew_id}/kickoff starts a crew run asynchronously and
    returns the run_id immediately.  Callers can subscribe to
    ``/ws/events?run_id=<run_id>`` for live progress events.

    GET /api/runs returns the 100 most-recent runs ordered by start time.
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

    @router.get("/runs")
    def list_runs() -> list[dict]:
        if not state.sessions:
            raise HTTPException(status_code=423, detail="Vault locked")
        with state.sessions() as s:
            return [
                {
                    "id": r.id,
                    "crew_id": r.crew_id,
                    "task_id": r.task_id,
                    "status": r.status,
                    "started_at": r.started_at.isoformat(),
                    "finished_at": r.finished_at.isoformat() if r.finished_at else None,
                }
                for r in s.execute(
                    select(Run).order_by(Run.started_at.desc()).limit(100)
                ).scalars()
            ]

    @router.get("/runs/{run_id}")
    def get_run(run_id: str) -> dict:
        if not state.sessions:
            raise HTTPException(status_code=423, detail="Vault locked")
        with state.sessions() as s:
            r = s.get(Run, run_id)
            if not r:
                raise HTTPException(status_code=404)
            return {
                "id": r.id,
                "crew_id": r.crew_id,
                "task_id": r.task_id,
                "status": r.status,
                "started_at": r.started_at.isoformat(),
                "finished_at": r.finished_at.isoformat() if r.finished_at else None,
                "trigger": r.trigger,
                "inputs": r.inputs,
                "outputs": r.outputs,
                "error": r.error,
            }

    return router
