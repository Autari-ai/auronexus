from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any

from sqlalchemy.orm import sessionmaker

from app.db.models.run import RunEvent
from app.ws_bus import EventBus


class EventRecorder:
    """Persists events to DB and forwards them to the live WS bus."""

    def __init__(
        self,
        run_id: str,
        bus: EventBus,
        session_factory: sessionmaker,
        loop: asyncio.AbstractEventLoop,
    ) -> None:
        self._run_id = run_id
        self._bus = bus
        self._sessions = session_factory
        self._loop = loop

    def emit(self, kind: str, payload: dict[str, Any]) -> None:
        with self._sessions() as s:
            s.add(RunEvent(run_id=self._run_id, kind=kind, payload=payload, ts=datetime.utcnow()))
            s.commit()
        msg = {"run_id": self._run_id, "kind": kind, "payload": payload}
        asyncio.run_coroutine_threadsafe(self._bus.publish(self._run_id, msg), self._loop)


def attach_crewai_listeners(recorder: EventRecorder) -> None:
    """Subscribe to CrewAI's event system and forward to recorder.

    crewai 1.14.4 handler convention: handlers accept ``(source, event)`` where
    source is the object that emitted the event and event is the typed Pydantic
    model.  A 3-arg form ``(source, event, state)`` is also supported by the bus
    but we do not need runtime state here.

    Verified field names from crewai 1.14.4 inspection:
    - AgentExecutionStartedEvent:   agent (Agent), agent_role (str)
    - AgentExecutionCompletedEvent: agent (Agent), output
    - ToolUsageStartedEvent:        tool_name, tool_args
    - ToolUsageFinishedEvent:       tool_name, output
    - TaskStartedEvent:             task (Task)
    - TaskCompletedEvent:           task (Task), output
    """
    from crewai.events.event_bus import crewai_event_bus
    from crewai.events.types.agent_events import (
        AgentExecutionCompletedEvent,
        AgentExecutionStartedEvent,
    )
    from crewai.events.types.task_events import TaskCompletedEvent, TaskStartedEvent
    from crewai.events.types.tool_usage_events import (
        ToolUsageFinishedEvent,
        ToolUsageStartedEvent,
    )

    @crewai_event_bus.on(AgentExecutionStartedEvent)
    def _on_agent_start(_src: Any, event: AgentExecutionStartedEvent) -> None:
        # agent_role is a top-level field on all agent events; .agent may be None
        # when the event fires before the Agent object is fully wired.
        role = getattr(event, "agent_role", None) or (
            event.agent.role if event.agent else None
        )
        recorder.emit("agent.started", {"agent": role})

    @crewai_event_bus.on(AgentExecutionCompletedEvent)
    def _on_agent_done(_src: Any, event: AgentExecutionCompletedEvent) -> None:
        role = getattr(event, "agent_role", None) or (
            event.agent.role if event.agent else None
        )
        recorder.emit("agent.completed", {"agent": role})

    @crewai_event_bus.on(ToolUsageStartedEvent)
    def _on_tool_start(_src: Any, event: ToolUsageStartedEvent) -> None:
        recorder.emit(
            "agent.tool_call",
            {"tool": event.tool_name, "args": getattr(event, "tool_args", {})},
        )

    @crewai_event_bus.on(ToolUsageFinishedEvent)
    def _on_tool_done(_src: Any, event: ToolUsageFinishedEvent) -> None:
        recorder.emit(
            "agent.tool_result",
            {
                "tool": event.tool_name,
                "output_excerpt": str(getattr(event, "output", ""))[:500],
            },
        )

    @crewai_event_bus.on(TaskStartedEvent)
    def _on_task_start(_src: Any, event: TaskStartedEvent) -> None:
        recorder.emit(
            "task.started",
            {"task_id": getattr(event.task, "id", None)},
        )

    @crewai_event_bus.on(TaskCompletedEvent)
    def _on_task_done(_src: Any, event: TaskCompletedEvent) -> None:
        recorder.emit(
            "task.done",
            {
                "task_id": getattr(event.task, "id", None),
                "output": str(getattr(event, "output", ""))[:2000],
            },
        )
