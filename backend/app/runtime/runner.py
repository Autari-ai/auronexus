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
from app.db.models.chat import ChatMessage
from app.db.models.crew import Crew, CrewAgent
from app.db.models.mcp_server import MCPServer
from app.db.models.model import Model
from app.db.models.run import Run
from app.db.models.secret import Secret
from app.db.models.task import Task
from app.db.models.oversight_item import OversightItem
from app.runtime.agent_builder import build_crewai_agent
from app.runtime.event_bridge import EventRecorder, attach_crewai_listeners
from app.runtime.hitl_stdin import redirect_human_input
from app.runtime.oversight import _Pending, _lock as _oversight_lock, _pending, oversight_callback_for
from app.secrets_box import SecretsBox
from app.ws_bus import EventBus

logger = logging.getLogger(__name__)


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

                # Force-load relationships so they survive session close.
                # Without this, build_crewai_agent triggers DetachedInstanceError
                # the moment it touches agent.abilities/tools/mcps/a2as.
                for ag in agent_rows:
                    list(ag.abilities)
                    list(ag.tools)
                    list(ag.mcps)
                    list(ag.a2as)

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
                cb = oversight_callback_for(t, run_id, recorder, sessions)
                kw: dict[str, Any] = {
                    "description": t.description,
                    "expected_output": t.expected_output,
                    "agent": agent_by_id[t.agent_id],
                    "callback": cb,
                }
                if t.oversight_mode == "HITL":
                    # human_input=True causes CrewAI to pause and call input();
                    # redirect_human_input routes that call to the oversight queue.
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

            # DECISION: Capture the first task's ID as the fallback task_id for
            # OversightItems created by CrewAI's internal input() calls.
            # OversightItem.task_id is non-nullable, and stdin-triggered prompts
            # don't map to a specific task, so we use task_rows[0].id.
            # TRADE-OFF: Imprecise correlation for multi-task crews; a v2 design
            # would correlate the active task at the moment input() fires.
            first_task_id: str = task_rows[0].id if task_rows else ""

            def _hitl_prompt(prompt: str) -> str:
                """Route a CrewAI ``input()`` call to the oversight queue.

                Persists an OversightItem in ``pending`` state, emits the
                ``oversight.pending`` event, then blocks the worker thread
                until an operator approves or rejects via the REST API.

                Args:
                    prompt: The prompt string emitted by CrewAI.

                Returns:
                    The operator's response text, or an empty string if none
                    was supplied.
                """
                with sessions() as s:
                    item = OversightItem(
                        run_id=run_id,
                        task_id=first_task_id,
                        mode="HITL",
                        state="pending",
                        draft_output=prompt,
                    )
                    s.add(item)
                    s.commit()
                    s.refresh(item)
                    item_id = item.id
                recorder.emit(
                    "oversight.pending",
                    {
                        "oversight_item_id": item_id,
                        "mode": "HITL",
                        "prompt": prompt,
                    },
                )
                pending = _Pending()
                with _oversight_lock:
                    _pending[item_id] = pending
                pending.event.wait()
                with _oversight_lock:
                    _pending.pop(item_id, None)
                return pending.revised_output or ""

            with redirect_human_input(_hitl_prompt):
                output = crew.kickoff(inputs=inputs)

            with sessions() as s:
                r = s.get(Run, run_id)
                r.status = "done"
                r.outputs = {"output": str(output)}
                r.finished_at = datetime.utcnow()
                s.commit()

            # Persist chat reply if this run was triggered by a chat thread
            thread_id = inputs.get("thread_id")
            if thread_id:
                with sessions() as s:
                    s.add(
                        ChatMessage(
                            thread_id=thread_id,
                            role="agent",
                            agent_id=agent_rows[0].id if agent_rows else None,
                            content=str(output),
                            ts=datetime.utcnow(),
                            run_id=run_id,
                        )
                    )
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
