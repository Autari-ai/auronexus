from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.db.models.mcp_server import MCP_TRANSPORTS


class MCPServerIn(BaseModel):
    name: str
    transport: str = Field(pattern=r"^(" + "|".join(MCP_TRANSPORTS) + r")$")
    command: str | None = None
    args: list[str] | None = None
    env: dict[str, str] | None = None
    url: str | None = None
    headers: dict[str, str] | None = None
    auth_ref: str | None = None
    enabled: bool = True

    @model_validator(mode="after")
    def _check(self):
        if self.transport == "stdio" and not self.command:
            raise ValueError("stdio requires command")
        if self.transport != "stdio" and not self.url:
            raise ValueError(f"{self.transport} requires url")
        return self


class MCPServerOut(MCPServerIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
    last_health_check: datetime | None = None
    available_tools: list[str] = Field(default_factory=list)
