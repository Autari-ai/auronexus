from app.db.models.model import Model
from app.runtime.llm_factory import build_llm_kwargs


def test_openai_model_emits_kwargs():
    row = Model(name="GPT-4o", provider="openai", model_id="gpt-4o",
                base_url=None, api_key_ref=None, supports={}, pricing_hint=None)
    kwargs = build_llm_kwargs(row, api_key="sk-test")
    assert kwargs["model"] == "gpt-4o"
    assert kwargs["api_key"] == "sk-test"


def test_ollama_model_includes_base_url():
    row = Model(name="Llama3 local", provider="ollama", model_id="llama3:8b",
                base_url="http://localhost:11434", api_key_ref=None,
                supports={}, pricing_hint=None)
    kwargs = build_llm_kwargs(row, api_key=None)
    assert kwargs["model"] == "ollama/llama3:8b"
    assert kwargs["base_url"] == "http://localhost:11434"
