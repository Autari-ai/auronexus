from __future__ import annotations

from pathlib import Path

import litellm
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from app.db.models.model import Model
from app.runtime.llm_factory import build_llm_kwargs


class _Args(BaseModel):
    audio_path: str = Field(description="Local path to the audio file")


class AudioTranscribeTool(BaseTool):
    name: str = "audio_transcribe"
    description: str = "Transcribe an audio file to text."
    args_schema: type[BaseModel] = _Args

    def __init__(self, model: Model, api_key: str | None):
        super().__init__()
        self._kwargs = build_llm_kwargs(model, api_key)

    def _run(self, audio_path: str) -> str:
        with Path(audio_path).open("rb") as fh:
            result = litellm.transcription(file=fh, **self._kwargs)
        return result["text"] if isinstance(result, dict) else result.text
