from pydantic import BaseModel, ConfigDict, Field


class AgentAbilityRef(BaseModel):
    ability_id: str
    model_override_id: str | None = None


class AgentIn(BaseModel):
    name: str
    role: str
    goal: str
    backstory: str = ""
    primary_model_id: str
    allow_delegation: bool = False
    memory_enabled: bool = True
    abilities: list[AgentAbilityRef] = Field(default_factory=list)
    tool_ids: list[str] = Field(default_factory=list)
    mcp_server_ids: list[str] = Field(default_factory=list)
    a2a_endpoint_ids: list[str] = Field(default_factory=list)


class AgentOut(AgentIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
