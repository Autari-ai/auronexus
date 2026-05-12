from __future__ import annotations

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import select

from app.api.deps import AppState
from app.db.models.crew import Crew, CrewAgent
from app.db.models.task import Task
from app.runtime.runner import kickoff_crew


class AuronexusScheduler:
    def __init__(self, state: AppState):
        self.state = state
        self.scheduler = AsyncIOScheduler()

    def start(self) -> None:
        self.scheduler.start()
        self.refresh()

    def stop(self) -> None:
        self.scheduler.shutdown(wait=False)

    def refresh(self) -> None:
        """Re-register jobs from current Task rows. Idempotent."""
        if self.state.sessions is None:
            return
        for job in list(self.scheduler.get_jobs()):
            self.scheduler.remove_job(job.id)
        with self.state.sessions() as s:
            tasks = list(s.execute(select(Task)).scalars())
        for t in tasks:
            trigger = _trigger_for(t)
            if trigger is None:
                continue
            self.scheduler.add_job(
                self._fire_task, trigger=trigger, id=t.id, name=t.name,
                kwargs={"task_id": t.id}, replace_existing=True,
            )

    async def _fire_task(self, task_id: str) -> None:
        if self.state.sessions is None or self.state.secrets is None:
            return
        with self.state.sessions() as s:
            t = s.get(Task, task_id)
            if not t:
                return
            # Find a crew that contains this task
            crew = next(
                (c for c in s.execute(select(Crew)).scalars() if task_id in c.task_order),
                None,
            )
            if crew is None:
                # Build an adhoc single-task crew in memory + DB
                adhoc_name = f"adhoc:{t.name}:{task_id[:8]}"
                crew = Crew(name=adhoc_name, process="sequential",
                            task_order=[task_id], memory_config={})
                s.add(crew)
                s.flush()
                s.add(CrewAgent(crew_id=crew.id, agent_id=t.agent_id))
                s.commit()
                crew_id = crew.id
            else:
                crew_id = crew.id
        await kickoff_crew(
            crew_id=crew_id, inputs={}, trigger="scheduled",
            sessions=self.state.sessions, bus=self.state.bus, secrets_box=self.state.secrets,
        )


def _trigger_for(task: Task):
    if task.schedule_kind == "cron" and task.cron_expr:
        return CronTrigger.from_crontab(task.cron_expr)
    if task.schedule_kind == "interval" and task.interval_sec:
        return IntervalTrigger(seconds=task.interval_sec)
    return None
