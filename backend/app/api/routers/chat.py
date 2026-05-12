from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from app.api.deps import AppState
from app.db.models.agent import Agent
from app.db.models.chat import ChatMessage, ChatThread
from app.db.models.crew import Crew, CrewAgent
from app.db.models.task import Task
from app.runtime.runner import kickoff_crew


class ThreadIn(BaseModel):
    target_kind: str  # "crew" | "agent"
    target_id: str
    title: str = ""


class MessageIn(BaseModel):
    content: str


def build_chat_router(state: AppState) -> APIRouter:
    router = APIRouter(prefix="/api/chat", tags=["chat"])

    @router.get("/threads")
    def list_threads() -> list[dict]:
        if not state.sessions:
            raise HTTPException(status_code=423)
        with state.sessions() as s:
            return [
                {
                    "id": t.id,
                    "target_kind": t.target_kind,
                    "target_id": t.target_id,
                    "title": t.title,
                    "created_at": t.created_at.isoformat(),
                }
                for t in s.execute(
                    select(ChatThread).order_by(ChatThread.created_at.desc())
                ).scalars()
            ]

    @router.post("/threads")
    def create_thread(payload: ThreadIn) -> dict:
        if not state.sessions:
            raise HTTPException(status_code=423)
        with state.sessions() as s:
            t = ChatThread(
                target_kind=payload.target_kind,
                target_id=payload.target_id,
                title=payload.title,
            )
            s.add(t)
            s.commit()
            s.refresh(t)
            return {"id": t.id}

    @router.get("/threads/{thread_id}/messages")
    def list_messages(thread_id: str) -> list[dict]:
        if not state.sessions:
            raise HTTPException(status_code=423)
        with state.sessions() as s:
            return [
                {
                    "id": m.id,
                    "role": m.role,
                    "agent_id": m.agent_id,
                    "content": m.content,
                    "ts": m.ts.isoformat(),
                    "run_id": m.run_id,
                }
                for m in s.execute(
                    select(ChatMessage)
                    .where(ChatMessage.thread_id == thread_id)
                    .order_by(ChatMessage.ts)
                ).scalars()
            ]

    @router.post("/threads/{thread_id}/send")
    async def send(thread_id: str, payload: MessageIn) -> dict:
        if not state.sessions or not state.secrets:
            raise HTTPException(status_code=423)
        with state.sessions() as s:
            thread = s.get(ChatThread, thread_id)
            if not thread:
                raise HTTPException(status_code=404)
            s.add(
                ChatMessage(
                    thread_id=thread_id,
                    role="user",
                    content=payload.content,
                    ts=datetime.utcnow(),
                )
            )
            s.commit()
            history = [
                {"role": m.role, "content": m.content}
                for m in s.execute(
                    select(ChatMessage)
                    .where(ChatMessage.thread_id == thread_id)
                    .order_by(ChatMessage.ts)
                ).scalars()
            ][-20:]

            if thread.target_kind == "crew":
                crew_id = thread.target_id
            else:
                agent_id = thread.target_id
                agent = s.get(Agent, agent_id)
                if not agent:
                    raise HTTPException(status_code=404, detail="agent not found")
                turn_task = Task(
                    name=f"chat:{thread_id[:6]}",
                    description=payload.content,
                    expected_output="",
                    agent_id=agent_id,
                )
                s.add(turn_task)
                s.flush()
                crew = Crew(
                    name=f"chat:{thread_id}:{turn_task.id[:6]}",
                    process="sequential",
                    task_order=[turn_task.id],
                    memory_config={},
                )
                s.add(crew)
                s.flush()
                s.add(CrewAgent(crew_id=crew.id, agent_id=agent_id))
                s.commit()
                crew_id = crew.id

        run_id = await kickoff_crew(
            crew_id=crew_id,
            inputs={"history": history, "message": payload.content, "thread_id": thread_id},
            trigger="chat",
            sessions=state.sessions,
            bus=state.bus,
            secrets_box=state.secrets,
        )
        return {"run_id": run_id}

    return router
