from pydantic import BaseModel, ConfigDict, Field


class CrewIn(BaseModel):
    name: str
    process: str = Field(default="sequential", pattern=r"^(sequential|hierarchical)$")
    manager_model_id: str | None = None
    agent_ids: list[str] = Field(default_factory=list)
    task_order: list[str] = Field(default_factory=list)
    memory_config: dict = Field(default_factory=dict)


class CrewOut(CrewIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
