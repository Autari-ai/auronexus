from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.db.models.a2a_endpoint import A2A_DIRECTIONS


class A2AEndpointIn(BaseModel):
    name: str
    direction: str = Field(pattern=r"^(" + "|".join(A2A_DIRECTIONS) + r")$")
    agent_card_url: str | None = None
    public_url: str | None = None
    timeout_sec: int = 120
    max_turns: int = 10
    auth_ref: str | None = None

    @model_validator(mode="after")
    def _check(self):
        if self.direction == "client" and not self.agent_card_url:
            raise ValueError("client requires agent_card_url")
        if self.direction == "server" and not self.public_url:
            raise ValueError("server requires public_url")
        return self


class A2AEndpointOut(A2AEndpointIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
