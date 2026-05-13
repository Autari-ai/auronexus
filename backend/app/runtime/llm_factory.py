from __future__ import annotations

from app.db.models.model import Model


# Map our provider names to the kwargs we pass crewai.LLM. There are two paths
# crewai supports:
#
# 1. Native SDK path — kicked in when `provider=...` is passed explicitly.
#    CrewAI then constructs the corresponding native client (OpenAI SDK,
#    Anthropic SDK, etc.) and respects base_url. Bypasses litellm entirely.
#
# 2. LiteLLM fallback path — kicked in when only `model="prefix/name"` is
#    given. CrewAI parses the prefix, looks for known native models, and
#    falls through to litellm for anything else. Requires litellm to be
#    installed AND for the specific litellm version to be compatible with
#    the rest of crewai's deps (which is fragile in 1.14.4).
#
# We pick path 1 wherever possible so we never depend on litellm. The map
# below sets {provider:..., model:...} per our internal provider name. For
# "custom" and "local" — OpenAI-compatible third-party endpoints — we
# explicitly choose provider="openai" so CrewAI's OpenAI SDK is used
# verbatim with our base_url. The model_id is sent as-is; the OpenAI SDK
# doesn't validate model names client-side.
_PROVIDER_KWARGS = {
    "openai":    {"provider": "openai"},
    "anthropic": {"provider": "anthropic"},
    "google":    {"provider": "gemini"},
    "ollama":    {"provider": "ollama"},
    "groq":      {"provider": "openai"},   # Groq is OpenAI-compatible
    "local":     {"provider": "openai"},   # local OpenAI-compatible servers (vLLM, LM Studio, etc.)
    "custom":    {"provider": "openai"},   # third-party OpenAI-compatible endpoints (opencode.ai, etc.)
}


def build_llm_kwargs(row: Model, api_key: str | None) -> dict:
    """Build kwargs for crewai's LLM, preferring the native-SDK path."""
    provider_kwargs = _PROVIDER_KWARGS.get(row.provider, {"provider": row.provider})
    kwargs: dict = {"model": row.model_id, **provider_kwargs}
    if api_key:
        kwargs["api_key"] = api_key
    if row.base_url:
        kwargs["base_url"] = row.base_url
    return kwargs


def build_llm(row: Model, api_key: str | None):
    """Return an actual crewai.LLM instance."""
    from crewai import LLM
    return LLM(**build_llm_kwargs(row, api_key))
