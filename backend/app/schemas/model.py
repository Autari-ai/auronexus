from pydantic import BaseModel, ConfigDict, Field


class ModelSupports(BaseModel):
    text: bool = True
    vision: bool = False
    audio_in: bool = False
    audio_out: bool = False
    tools: bool = True


class PricingHint(BaseModel):
    in_per_million: float
    out_per_million: float


class ModelIn(BaseModel):
    name: str
    provider: str = Field(pattern=r"^(openai|anthropic|google|ollama|groq|local|custom)$")
    model_id: str
    base_url: str | None = None
    api_key_ref: str | None = None
    supports: ModelSupports = Field(default_factory=ModelSupports)
    pricing_hint: PricingHint | None = None


class ModelOut(ModelIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
