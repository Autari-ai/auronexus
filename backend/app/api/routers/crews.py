from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from app.db.models.crew import Crew, CrewAgent
from app.schemas.crew import CrewIn, CrewOut


def build_crews_router(session_factory: sessionmaker) -> APIRouter:
    router = APIRouter(prefix="/api/crews", tags=["crews"])

    def _agent_ids(s, crew_id: str) -> list[str]:
        return [r.agent_id for r in s.execute(
            select(CrewAgent).where(CrewAgent.crew_id == crew_id)
        ).scalars()]

    def _to_out(c: Crew, agent_ids: list[str]) -> CrewOut:
        return CrewOut(id=c.id, name=c.name, process=c.process,
                       manager_model_id=c.manager_model_id,
                       agent_ids=agent_ids, task_order=c.task_order,
                       memory_config=c.memory_config)

    def _set_agents(s, crew: Crew, agent_ids: list[str]):
        s.query(CrewAgent).filter(CrewAgent.crew_id == crew.id).delete()
        for aid in agent_ids:
            s.add(CrewAgent(crew_id=crew.id, agent_id=aid))

    @router.get("", response_model=list[CrewOut])
    def list_crews():
        with session_factory() as s:
            return [_to_out(c, _agent_ids(s, c.id)) for c in s.execute(select(Crew)).scalars()]

    @router.post("", response_model=CrewOut, status_code=status.HTTP_201_CREATED)
    def create_crew(payload: CrewIn):
        with session_factory() as s:
            c = Crew(name=payload.name, process=payload.process,
                     manager_model_id=payload.manager_model_id,
                     task_order=payload.task_order, memory_config=payload.memory_config)
            s.add(c); s.flush()
            _set_agents(s, c, payload.agent_ids); s.commit(); s.refresh(c)
            return _to_out(c, payload.agent_ids)

    @router.get("/{crew_id}", response_model=CrewOut)
    def read_crew(crew_id: str):
        with session_factory() as s:
            c = s.get(Crew, crew_id)
            if not c: raise HTTPException(status_code=404)
            return _to_out(c, _agent_ids(s, c.id))

    @router.put("/{crew_id}", response_model=CrewOut)
    def update_crew(crew_id: str, payload: CrewIn):
        with session_factory() as s:
            c = s.get(Crew, crew_id)
            if not c: raise HTTPException(status_code=404)
            c.name = payload.name; c.process = payload.process
            c.manager_model_id = payload.manager_model_id
            c.task_order = payload.task_order; c.memory_config = payload.memory_config
            _set_agents(s, c, payload.agent_ids); s.commit(); s.refresh(c)
            return _to_out(c, payload.agent_ids)

    @router.delete("/{crew_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_crew(crew_id: str):
        with session_factory() as s:
            c = s.get(Crew, crew_id)
            if not c: raise HTTPException(status_code=404)
            s.delete(c); s.commit()

    return router
