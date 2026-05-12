from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.db.models.agent import Agent, AgentA2A, AgentAbility, AgentMCP, AgentTool
from app.schemas.agent import AgentIn, AgentOut


def build_agents_router(session_factory: sessionmaker) -> APIRouter:
    router = APIRouter(prefix="/api/agents", tags=["agents"])

    def _to_out(a: Agent) -> AgentOut:
        return AgentOut(
            id=a.id, name=a.name, role=a.role, goal=a.goal,
            backstory=a.backstory, primary_model_id=a.primary_model_id,
            allow_delegation=a.allow_delegation, memory_enabled=a.memory_enabled,
            abilities=[{"ability_id": ab.ability_id,
                        "model_override_id": ab.model_override_id} for ab in a.abilities],
            tool_ids=[t.tool_id for t in a.tools],
            mcp_server_ids=[m.mcp_server_id for m in a.mcps],
            a2a_endpoint_ids=[e.a2a_endpoint_id for e in a.a2as],
        )

    def _apply(a: Agent, p: AgentIn) -> None:
        a.name = p.name; a.role = p.role; a.goal = p.goal; a.backstory = p.backstory
        a.primary_model_id = p.primary_model_id
        a.allow_delegation = p.allow_delegation
        a.memory_enabled = p.memory_enabled
        a.abilities = [AgentAbility(agent_id=a.id, ability_id=x.ability_id,
                                    model_override_id=x.model_override_id) for x in p.abilities]
        a.tools = [AgentTool(agent_id=a.id, tool_id=t) for t in p.tool_ids]
        a.mcps = [AgentMCP(agent_id=a.id, mcp_server_id=m) for m in p.mcp_server_ids]
        a.a2as = [AgentA2A(agent_id=a.id, a2a_endpoint_id=e) for e in p.a2a_endpoint_ids]

    @router.get("", response_model=list[AgentOut])
    def list_agents():
        with session_factory() as s:
            return [_to_out(a) for a in s.execute(select(Agent)).scalars()]

    @router.post("", response_model=AgentOut, status_code=status.HTTP_201_CREATED)
    def create_agent(payload: AgentIn):
        with session_factory() as s:
            a = Agent(name=payload.name, role=payload.role, goal=payload.goal,
                      backstory=payload.backstory,
                      primary_model_id=payload.primary_model_id,
                      allow_delegation=payload.allow_delegation,
                      memory_enabled=payload.memory_enabled)
            s.add(a); s.flush(); _apply(a, payload); s.commit(); s.refresh(a)
            return _to_out(a)

    @router.get("/{agent_id}", response_model=AgentOut)
    def read_agent(agent_id: str):
        with session_factory() as s:
            a = s.get(Agent, agent_id)
            if not a: raise HTTPException(status_code=404)
            return _to_out(a)

    @router.put("/{agent_id}", response_model=AgentOut)
    def update_agent(agent_id: str, payload: AgentIn):
        with session_factory() as s:
            a = s.get(Agent, agent_id)
            if not a: raise HTTPException(status_code=404)
            _apply(a, payload); s.commit(); s.refresh(a)
            return _to_out(a)

    @router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_agent(agent_id: str):
        with session_factory() as s:
            a = s.get(Agent, agent_id)
            if not a: raise HTTPException(status_code=404)
            s.delete(a); s.commit()

    return router
