from __future__ import annotations

from app.db.models.model import Model


_PROVIDER_PREFIX = {
    "openai": "",
    "anthropic": "anthropic/",
    "google": "gemini/",
    "ollama": "ollama/",
    "groq": "groq/",
    "local": "",
    "custom": "",
}


def build_llm_kwargs(row: Model, api_key: str | None) -> dict:
    """Build kwargs for crewai's LLM (which delegates to litellm)."""
    prefix = _PROVIDER_PREFIX.get(row.provider, "")
    model_str = f"{prefix}{row.model_id}"
    kwargs: dict = {"model": model_str}
    if api_key:
        kwargs["api_key"] = api_key
    if row.base_url:
        kwargs["base_url"] = row.base_url
    return kwargs


def build_llm(row: Model, api_key: str | None):
    """Return an actual crewai.LLM instance."""
    from crewai import LLM
    return LLM(**build_llm_kwargs(row, api_key))
