from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.db.models.tool import TOOL_KINDS


class ToolIn(BaseModel):
    name: str
    kind: str = Field(pattern=r"^(" + "|".join(TOOL_KINDS) + r")$")
    mcp_server_id: str | None = None
    mcp_tool_name: str | None = None
    config: dict = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check(self):
        if self.kind == "mcp_tool_ref" and not (self.mcp_server_id and self.mcp_tool_name):
            raise ValueError("mcp_tool_ref requires mcp_server_id and mcp_tool_name")
        return self


class ToolOut(ToolIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
