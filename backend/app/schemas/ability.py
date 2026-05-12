from pydantic import BaseModel, ConfigDict, Field
from app.db.models.ability import ABILITY_KINDS


class AbilityIn(BaseModel):
    name: str
    kind: str = Field(pattern=r"^(" + "|".join(ABILITY_KINDS) + r")$")
    description: str = ""
    default_model_id: str | None = None
    required_supports: dict[str, bool] = Field(default_factory=dict)


class AbilityOut(AbilityIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
