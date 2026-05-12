from __future__ import annotations

from typing import Callable, Optional

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.db.models.task import Task, TaskAbility, TaskTool
from app.schemas.task import OversightIn, ScheduleIn, TaskIn, TaskOut


def build_tasks_router(
    session_factory: sessionmaker,
    on_change: Optional[Callable[[], None]] = None,
) -> APIRouter:
    router = APIRouter(prefix="/api/tasks", tags=["tasks"])

    def _to_out(t: Task) -> TaskOut:
        return TaskOut(
            id=t.id, name=t.name, description=t.description,
            expected_output=t.expected_output, agent_id=t.agent_id,
            required_ability_ids=[r.ability_id for r in t.required_abilities],
            tool_override_ids=[r.tool_id for r in t.tools_override],
            context_task_ids=t.context_task_ids or [],
            async_execution=t.async_execution,
            schedule=ScheduleIn(kind=t.schedule_kind, cron_expr=t.cron_expr,
                                interval_sec=t.interval_sec, event_name=t.event_name),
            oversight=OversightIn(mode=t.oversight_mode, checkpoint_label=t.checkpoint_label,
                                  rationale=t.rationale, auto_approve_after_sec=t.auto_approve_after_sec),
        )

    def _apply(t: Task, p: TaskIn) -> None:
        t.name = p.name; t.description = p.description; t.expected_output = p.expected_output
        t.agent_id = p.agent_id; t.context_task_ids = p.context_task_ids
        t.async_execution = p.async_execution
        t.schedule_kind = p.schedule.kind; t.cron_expr = p.schedule.cron_expr
        t.interval_sec = p.schedule.interval_sec; t.event_name = p.schedule.event_name
        t.oversight_mode = p.oversight.mode; t.checkpoint_label = p.oversight.checkpoint_label
        t.rationale = p.oversight.rationale
        t.auto_approve_after_sec = p.oversight.auto_approve_after_sec
        t.required_abilities = [TaskAbility(task_id=t.id, ability_id=x) for x in p.required_ability_ids]
        t.tools_override = [TaskTool(task_id=t.id, tool_id=x) for x in p.tool_override_ids]

    @router.get("", response_model=list[TaskOut])
    def list_tasks():
        with session_factory() as s:
            return [_to_out(t) for t in s.execute(select(Task)).scalars()]

    @router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
    def create_task(payload: TaskIn):
        with session_factory() as s:
            t = Task(name=payload.name, description=payload.description, agent_id=payload.agent_id)
            s.add(t); s.flush(); _apply(t, payload); s.commit(); s.refresh(t)
            result = _to_out(t)
        if on_change is not None:
            on_change()
        return result

    @router.get("/{task_id}", response_model=TaskOut)
    def read_task(task_id: str):
        with session_factory() as s:
            t = s.get(Task, task_id)
            if not t: raise HTTPException(status_code=404)
            return _to_out(t)

    @router.put("/{task_id}", response_model=TaskOut)
    def update_task(task_id: str, payload: TaskIn):
        with session_factory() as s:
            t = s.get(Task, task_id)
            if not t:
                raise HTTPException(status_code=404)
            _apply(t, payload); s.commit(); s.refresh(t)
            result = _to_out(t)
        if on_change is not None:
            on_change()
        return result

    @router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_task(task_id: str):
        with session_factory() as s:
            t = s.get(Task, task_id)
            if not t:
                raise HTTPException(status_code=404)
            s.delete(t); s.commit()
        if on_change is not None:
            on_change()

    return router
