from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.db.models.oversight_item import OversightItem
from app.runtime.oversight import resolve_pending


class DecideIn(BaseModel):
    decision: str = "approved"
    revised_output: str | None = None


def build_oversight_router(session_factory: sessionmaker) -> APIRouter:
    """Build the router that exposes the oversight inbox REST endpoints.

    Endpoints:
        GET  /api/oversight          — list items, optionally filtered by state
        POST /api/oversight/{id}/approve — approve (unblocks HITL thread)
        POST /api/oversight/{id}/reject  — reject  (unblocks HITL thread with error)

    Args:
        session_factory: SQLAlchemy sessionmaker (or compatible proxy) used for
            all DB reads and writes within this router.

    Returns:
        A configured FastAPI APIRouter.
    """
    router = APIRouter(prefix="/api/oversight", tags=["oversight"])

    @router.get("")
    def list_items(state: str | None = None) -> list[dict]:
        """Return all oversight items, optionally filtered by ``state``."""
        with session_factory() as s:
            q = select(OversightItem)
            if state:
                q = q.where(OversightItem.state == state)
            return [
                {
                    "id": i.id,
                    "run_id": i.run_id,
                    "task_id": i.task_id,
                    "mode": i.mode,
                    "state": i.state,
                    "draft_output": i.draft_output,
                    "decision": i.decision,
                    "decided_at": i.decided_at.isoformat() if i.decided_at else None,
                }
                for i in s.execute(q).scalars()
            ]

    @router.post("/{item_id}/approve")
    def approve(item_id: str, payload: DecideIn) -> dict:
        """Approve a pending oversight item, optionally supplying revised output.

        For HITL items this immediately unblocks the waiting worker thread.
        """
        with session_factory() as s:
            item = s.get(OversightItem, item_id)
            if not item:
                raise HTTPException(status_code=404)
            item.state = "approved"
            item.decision = payload.revised_output or item.draft_output
            item.decided_at = datetime.utcnow()
            s.commit()
            mode = item.mode
        if mode == "HITL":
            resolve_pending(item_id, decision="approved", revised_output=payload.revised_output)
        return {"ok": True}

    @router.post("/{item_id}/reject")
    def reject(item_id: str, payload: DecideIn) -> dict:
        """Reject a pending oversight item.

        For HITL items this unblocks the waiting worker thread with an error,
        causing the run to fail with ``RuntimeError("Operator rejected task output")``.
        """
        with session_factory() as s:
            item = s.get(OversightItem, item_id)
            if not item:
                raise HTTPException(status_code=404)
            item.state = "rejected"
            item.decision = payload.revised_output or ""
            item.decided_at = datetime.utcnow()
            s.commit()
            mode = item.mode
        if mode == "HITL":
            resolve_pending(item_id, decision="rejected", revised_output=None)
        return {"ok": True}

    return router
