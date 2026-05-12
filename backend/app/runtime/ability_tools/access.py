from __future__ import annotations

import httpx
from crewai.tools import BaseTool
from pydantic import BaseModel, Field


class _Args(BaseModel):
    url: str = Field(description="URL to fetch")


class AccessFetchTool(BaseTool):
    name: str = "access_fetch"
    description: str = "GET an HTTP URL and return its body text (first 50 KB)."
    args_schema: type[BaseModel] = _Args

    def _run(self, url: str) -> str:
        with httpx.Client(timeout=30, follow_redirects=True) as client:
            r = client.get(url)
            r.raise_for_status()
            return r.text[:50_000]
