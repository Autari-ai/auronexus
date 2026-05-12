from __future__ import annotations

from crewai.tools import BaseTool

from app.db.models.ability import Ability
from app.db.models.model import Model
from app.runtime.ability_tools.access import AccessFetchTool
from app.runtime.ability_tools.audio import AudioTranscribeTool
from app.runtime.ability_tools.tts import TTSGenerateTool
from app.runtime.ability_tools.vision import VisionAnalyzeTool


def ability_tool_for(ability: Ability, model: Model, api_key: str | None) -> BaseTool | None:
    kind = ability.kind
    if kind == "vision":     return VisionAnalyzeTool(model=model, api_key=api_key)
    if kind == "listening":  return AudioTranscribeTool(model=model, api_key=api_key)
    if kind == "speaking":   return TTSGenerateTool(model=model, api_key=api_key)
    if kind == "access":     return AccessFetchTool()
    # thinking/writing become the agent's primary llm; memorising uses CrewAI memory.
    return None
