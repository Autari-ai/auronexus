from __future__ import annotations

import uuid
from pathlib import Path

import litellm
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from app.db.models.model import Model
from app.runtime.llm_factory import build_llm_kwargs


class _Args(BaseModel):
    text: str = Field(description="Text to speak")
    voice: str = Field(default="alloy", description="Voice id")


class TTSGenerateTool(BaseTool):
    name: str = "tts_generate"
    description: str = "Generate spoken audio from text. Returns path to .mp3 file."
    args_schema: type[BaseModel] = _Args

    def __init__(self, model: Model, api_key: str | None):
        super().__init__()
        self._kwargs = build_llm_kwargs(model, api_key)

    def _run(self, text: str, voice: str = "alloy") -> str:
        out = Path("data/tts") / f"{uuid.uuid4().hex}.mp3"
        out.parent.mkdir(parents=True, exist_ok=True)
        response = litellm.speech(input=text, voice=voice, **self._kwargs)
        response.stream_to_file(str(out))
        return str(out)
