from __future__ import annotations

from datetime import datetime, timedelta

from croniter import croniter
from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.db.models.task import Task


def build_calendar_router(session_factory: sessionmaker) -> APIRouter:
    router = APIRouter(prefix="/api/calendar", tags=["calendar"])

    @router.get("/upcoming")
    def upcoming(days: int = 7) -> list[dict]:
        with session_factory() as s:
            now = datetime.utcnow()
            horizon = now + timedelta(days=days)
            events: list[dict] = []
            for t in s.execute(select(Task)).scalars():
                if t.schedule_kind == "cron" and t.cron_expr:
                    it = croniter(t.cron_expr, now)
                    fire = it.get_next(datetime)
                    while fire <= horizon:
                        events.append(
                            {
                                "task_id": t.id,
                                "task_name": t.name,
                                "fires_at": fire.isoformat(),
                            }
                        )
                        fire = it.get_next(datetime)
                elif t.schedule_kind == "interval" and t.interval_sec:
                    fire = now
                    while fire <= horizon:
                        fire += timedelta(seconds=t.interval_sec)
                        if fire > horizon:
                            break
                        events.append(
                            {
                                "task_id": t.id,
                                "task_name": t.name,
                                "fires_at": fire.isoformat(),
                            }
                        )
            return sorted(events, key=lambda e: e["fires_at"])

    return router
