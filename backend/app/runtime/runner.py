from __future__ import annotations

import asyncio
import logging
import traceback
from datetime import datetime
from typing import Any

from crewai import Crew as CrewAICrew
from crewai import Task as CrewAITask
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.db.models.a2a_endpoint import A2AEndpoint
from app.db.models.ability import Ability
from app.db.models.agent import Agent
from app.db.models.crew import Crew, CrewAgent
from app.db.models.mcp_server import MCPServer
from app.db.models.model import Model
from app.db.models.run import Run
from app.db.models.secret import Secret
from app.db.models.task import Task
from app.runtime.agent_builder import build_crewai_agent
from app.runtime.event_bridge import EventRecorder, attach_crewai_listeners
from app.secrets_box import SecretsBox
from app.ws_bus import EventBus

logger = logging.getLogger(__name__)


def _placeholder_callback(
    task_row: Any,
    run_id: str,
    recorder: EventRecorder,
    sessions: sessionmaker,
) -> Any:
    """Placeholder for Task 32 oversight callback.

    Task 32 will replace this with ``oversight_callback_for`` which handles
    HITL pause-and-resume via the OversightItem table.  For now every task
    output passes through unchanged.

    DECISION: Inline placeholder keeps the runner importable and testable
    before Task 32 lands.  The replacement in Task 32 needs only to swap this
    function — the call site in ``_execute`` is unchanged.
    """

    def _cb(output: Any) -> str:
        return str(output)

    return _cb


async def kickoff_crew(
    *,
    crew_id: str,
    inputs: dict[str, Any],
    trigger: str,
    sessions: sessionmaker,
    bus: EventBus,
    secrets_box: SecretsBox,
) -> str:
    """Build the crew, start a Run row, dispatch execution on the thread pool, return run_id.

    The crew runs on a worker thread (via ``loop.run_in_executor``) so the async
    event loop is not blocked during long-running LLM calls.

    Args:
        crew_id: Primary key of the Crew row to execute.
        inputs: Freeform dict passed to ``Crew.kickoff(inputs=...)``.
        trigger: Short string identifying who initiated the run (e.g. ``"manual"``).
        sessions: SQLAlchemy sessionmaker bound to the vault engine.
        bus: In-process EventBus for live WebSocket streaming.
        secrets_box: SecretsBox for decrypting API key secrets.

    Returns:
        The ``run_id`` (UUID string) of the newly created Run row.

    Raises:
        ValueError: If the crew does not exist.
    """
    loop = asyncio.get_running_loop()

    with sessions() as s:
        crew_row = s.get(Crew, crew_id)
        if not crew_row:
            raise ValueError(f"Crew {crew_id} not found")
        run = Run(
            crew_id=crew_id,
            trigger=trigger,
            status="running",
            inputs=inputs,
            started_at=datetime.utcnow(),
        )
        s.add(run)
        s.commit()
        s.refresh(run)
        run_id: str = run.id

    recorder = EventRecorder(
        run_id=run_id,
        bus=bus,
        session_factory=sessions,
        loop=loop,
    )
    attach_crewai_listeners(recorder)

    def _execute() -> None:
        """Blocking crew execution — runs in the thread pool executor."""
        adapters_to_close: list = []
        try:
            # --- Load all DB rows in a single session before building crew ---
            with sessions() as s:
                crew_row = s.get(Crew, crew_id)
                agent_ids = list(
                    s.execute(
                        select(CrewAgent).where(CrewAgent.crew_id == crew_id)
                    ).scalars()
                )
                # task_order is a JSON list of task IDs in execution order
                task_rows = [s.get(Task, tid) for tid in crew_row.task_order]
                agent_rows = [s.get(Agent, r.agent_id) for r in agent_ids]
                models: dict[str, Model] = {
                    m.id: m for m in s.execute(select(Model)).scalars()
                }
                abilities: dict[str, Ability] = {
                    a.id: a for a in s.execute(select(Ability)).scalars()
                }
                mcps: dict[str, MCPServer] = {
                    m.id: m for m in s.execute(select(MCPServer)).scalars()
                }
                a2as: dict[str, A2AEndpoint] = {
                    e.id: e for e in s.execute(select(A2AEndpoint)).scalars()
                }
                secrets_table: dict[str, Secret] = {
                    sec.id: sec for sec in s.execute(select(Secret)).scalars()
                }

            # --- Build CrewAI agents ---
            crew_agents = []
            agent_by_id: dict[str, object] = {}
            for ag in agent_rows:
                crew_agent, adapters = build_crewai_agent(
                    agent_row=ag,
                    models=models,
                    abilities=abilities,
                    mcps=mcps,
                    a2as=a2as,
                    secrets_table=secrets_table,
                    secrets_box=secrets_box,
                )
                crew_agents.append(crew_agent)
                agent_by_id[ag.id] = crew_agent
                adapters_to_close.extend(adapters)

            # --- Build CrewAI tasks ---
            crew_tasks = []
            for t in task_rows:
                cb = _placeholder_callback(t, run_id, recorder, sessions)
                kw: dict[str, Any] = {
                    "description": t.description,
                    "expected_output": t.expected_output,
                    "agent": agent_by_id[t.agent_id],
                    "callback": cb,
                }
                if t.oversight_mode == "HITL":
                    # human_input=True causes CrewAI to pause and prompt stdin;
                    # Task 33 redirects stdin so the oversight inbox can serve it.
                    kw["human_input"] = True
                crew_tasks.append(CrewAITask(**kw))

            logger.info(
                "runner.crew_starting",
                extra={
                    "run_id": run_id,
                    "crew_id": crew_id,
                    "agents": len(crew_agents),
                    "tasks": len(crew_tasks),
                },
            )

            crew = CrewAICrew(
                agents=crew_agents,
                tasks=crew_tasks,
                process=crew_row.process,
                verbose=True,
            )
            output = crew.kickoff(inputs=inputs)

            with sessions() as s:
                r = s.get(Run, run_id)
                r.status = "done"
                r.outputs = {"output": str(output)}
                r.finished_at = datetime.utcnow()
                s.commit()

            recorder.emit("run.completed", {})
            logger.info("runner.crew_done", extra={"run_id": run_id})

        except Exception as e:
            tb = traceback.format_exc()
            logger.error("runner.crew_failed", extra={"run_id": run_id, "error": str(e)})
            with sessions() as s:
                r = s.get(Run, run_id)
                r.status = "failed"
                r.error = tb
                r.finished_at = datetime.utcnow()
                s.commit()
            recorder.emit("run.failed", {"error": str(e)})

        finally:
            for adapter in adapters_to_close:
                try:
                    adapter.stop()
                except Exception:
                    pass

    loop.run_in_executor(None, _execute)
    return run_id
