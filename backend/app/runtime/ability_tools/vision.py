from __future__ import annotations

import base64
from pathlib import Path

import litellm
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from app.db.models.model import Model
from app.runtime.llm_factory import build_llm_kwargs


class _Args(BaseModel):
    image_path: str = Field(description="Local path or URL to the image")
    prompt: str = Field(description="What to analyze in the image")


class VisionAnalyzeTool(BaseTool):
    name: str = "vision_analyze"
    description: str = "Analyze an image with a vision-capable model. Args: image_path, prompt."
    args_schema: type[BaseModel] = _Args

    def __init__(self, model: Model, api_key: str | None):
        super().__init__()
        self._kwargs = build_llm_kwargs(model, api_key)

    def _run(self, image_path: str, prompt: str) -> str:
        if image_path.startswith(("http://", "https://")):
            image_url = image_path
        else:
            data = Path(image_path).read_bytes()
            image_url = f"data:image/png;base64,{base64.b64encode(data).decode()}"
        response = litellm.completion(
            **self._kwargs,
            messages=[{"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": image_url}},
            ]}],
        )
        return response.choices[0].message.content or ""
