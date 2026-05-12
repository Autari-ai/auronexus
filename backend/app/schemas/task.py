from pydantic import BaseModel, ConfigDict, Field


class ScheduleIn(BaseModel):
    kind: str = Field(default="manual", pattern=r"^(cron|interval|on_event|manual)$")
    cron_expr: str | None = None
    interval_sec: int | None = None
    event_name: str | None = None


class OversightIn(BaseModel):
    mode: str = Field(default="HOOTL", pattern=r"^(HITL|HOTL|HOOTL)$")
    checkpoint_label: str = ""
    rationale: str = ""
    auto_approve_after_sec: int | None = None


class TaskIn(BaseModel):
    name: str
    description: str
    expected_output: str = ""
    agent_id: str
    required_ability_ids: list[str] = Field(default_factory=list)
    tool_override_ids: list[str] = Field(default_factory=list)
    context_task_ids: list[str] = Field(default_factory=list)
    async_execution: bool = False
    schedule: ScheduleIn = Field(default_factory=ScheduleIn)
    oversight: OversightIn = Field(default_factory=OversightIn)


class TaskOut(TaskIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
