"""Tests for app.runtime.agent_builder.build_crewai_agent.

Patch strategy notes:
- ``build_llm``: patched at ``app.runtime.agent_builder.build_llm``; returns a
  ``create_autospec(LLM, instance=True)`` mock that satisfies crewai Agent's
  pydantic ``BaseLLM`` field validator.
- ``MCPServerAdapter``: promoted to a top-level import in agent_builder, so
  patchable at ``app.runtime.agent_builder.MCPServerAdapter``.
- ``A2AClientConfig``: promoted to a top-level import; instantiation triggers a
  lazy ``a2a`` package import (not installed in this env), so the test patches
  ``app.runtime.agent_builder.A2AClientConfig`` and returns a plain MagicMock.
- Ability tools: ``create_autospec(BaseTool, instance=True)`` satisfies crewai
  Agent's pydantic ``BaseTool`` field validator.
"""
from __future__ import annotations

import pytest
from unittest.mock import create_autospec, patch, MagicMock

from crewai import LLM
from crewai.tools import BaseTool

from app.db.models.a2a_endpoint import A2AEndpoint
from app.db.models.ability import Ability
from app.db.models.agent import Agent, AgentAbility, AgentA2A, AgentMCP
from app.db.models.mcp_server import MCPServer
from app.db.models.model import Model
from app.runtime.agent_builder import build_crewai_agent
from app.secrets_box import SecretsBox


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _fake_llm() -> object:
    """Return a MagicMock that satisfies crewai Agent's BaseLLM validator."""
    return create_autospec(LLM, instance=True)


def _base_model(model_id: str = "m1") -> Model:
    return Model(
        id=model_id,
        name="Claude",
        provider="anthropic",
        model_id="claude-sonnet-4-6",
        base_url=None,
        api_key_ref=None,
        supports={},
        pricing_hint=None,
    )


def _thinking_ability(ability_id: str = "a1", model_id: str = "m1") -> Ability:
    return Ability(
        id=ability_id,
        name="Thinking",
        kind="thinking",
        description="",
        default_model_id=model_id,
        required_supports={},
    )


def _minimal_agent(
    role: str = "r",
    goal: str = "g",
    backstory: str = "b",
    primary_model_id: str = "m1",
) -> Agent:
    agent = Agent(
        id="ag1",
        name="TestAgent",
        role=role,
        goal=goal,
        backstory=backstory,
        primary_model_id=primary_model_id,
        allow_delegation=False,
        memory_enabled=False,
    )
    agent.abilities = []
    agent.tools = []
    agent.mcps = []
    agent.a2as = []
    return agent


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestBuildCrewaiAgent:
    """Suite for build_crewai_agent."""

    def test_builds_agent_with_thinking_ability(self):
        """Happy-path: one thinking ability → valid CrewAgent with correct role."""
        # Arrange
        model = _base_model()
        ability = _thinking_ability()
        agent_row = _minimal_agent()
        agent_row.abilities = [
            AgentAbility(agent_id="ag1", ability_id="a1", model_override_id=None)
        ]
        box = SecretsBox(b"\x00" * 32)

        # Act
        with patch("app.runtime.agent_builder.build_llm", return_value=_fake_llm()):
            crew_agent, adapters = build_crewai_agent(
                agent_row=agent_row,
                models={"m1": model},
                abilities={"a1": ability},
                mcps={},
                a2as={},
                secrets_table={},
                secrets_box=box,
            )

        # Assert
        assert crew_agent.role == "r"
        assert crew_agent.goal == "g"
        assert crew_agent.backstory == "b"
        assert adapters == []

    def test_builds_agent_with_writing_ability_fallback(self):
        """Agent with only a 'writing' ability must still build successfully."""
        # Arrange
        model = _base_model()
        ability = Ability(
            id="a1",
            name="Writing",
            kind="writing",
            description="",
            default_model_id="m1",
            required_supports={},
        )
        agent_row = _minimal_agent()
        agent_row.abilities = [
            AgentAbility(agent_id="ag1", ability_id="a1", model_override_id=None)
        ]
        box = SecretsBox(b"\x00" * 32)

        # Act
        with patch("app.runtime.agent_builder.build_llm", return_value=_fake_llm()):
            crew_agent, adapters = build_crewai_agent(
                agent_row=agent_row,
                models={"m1": model},
                abilities={"a1": ability},
                mcps={},
                a2as={},
                secrets_table={},
                secrets_box=box,
            )

        # Assert
        assert crew_agent.role == "r"
        assert adapters == []

    def test_raises_when_no_thinking_or_writing_ability(self):
        """Agent with only a 'vision' ability must raise ValueError."""
        # Arrange
        model = _base_model()
        ability = Ability(
            id="a1",
            name="Vision",
            kind="vision",
            description="",
            default_model_id="m1",
            required_supports={},
        )
        agent_row = _minimal_agent()
        agent_row.abilities = [
            AgentAbility(agent_id="ag1", ability_id="a1", model_override_id=None)
        ]
        box = SecretsBox(b"\x00" * 32)

        # Act / Assert
        with pytest.raises(ValueError, match="thinking.*writing|writing.*thinking"):
            build_crewai_agent(
                agent_row=agent_row,
                models={"m1": model},
                abilities={"a1": ability},
                mcps={},
                a2as={},
                secrets_table={},
                secrets_box=box,
            )

    def test_thinking_writing_memorising_abilities_do_not_become_tools(self):
        """ability_tool_for must NOT be called for thinking/writing/memorising abilities."""
        # Arrange
        model = _base_model()
        thinking = _thinking_ability(ability_id="a1")
        memorising = Ability(
            id="a2",
            name="Memory",
            kind="memorising",
            description="",
            default_model_id="m1",
            required_supports={},
        )
        agent_row = _minimal_agent()
        agent_row.abilities = [
            AgentAbility(agent_id="ag1", ability_id="a1", model_override_id=None),
            AgentAbility(agent_id="ag1", ability_id="a2", model_override_id=None),
        ]
        box = SecretsBox(b"\x00" * 32)

        # Act
        with patch("app.runtime.agent_builder.build_llm", return_value=_fake_llm()), \
             patch("app.runtime.agent_builder.ability_tool_for") as mock_tool_for:
            build_crewai_agent(
                agent_row=agent_row,
                models={"m1": model},
                abilities={"a1": thinking, "a2": memorising},
                mcps={},
                a2as={},
                secrets_table={},
                secrets_box=box,
            )

        # Assert — ability_tool_for should never have been called
        mock_tool_for.assert_not_called()

    def test_non_orchestrating_ability_becomes_tool(self):
        """A 'vision' ability should cause ability_tool_for to be called and the
        resulting tool appended to the agent's tool list."""
        # Arrange
        model = _base_model()
        thinking = _thinking_ability(ability_id="a1")
        vision = Ability(
            id="a2",
            name="Vision",
            kind="vision",
            description="",
            default_model_id="m1",
            required_supports={},
        )
        # create_autospec(BaseTool, instance=True) satisfies crewai Agent's
        # pydantic BaseTool field validator, unlike a plain MagicMock.
        fake_vision_tool = create_autospec(BaseTool, instance=True)
        agent_row = _minimal_agent()
        agent_row.abilities = [
            AgentAbility(agent_id="ag1", ability_id="a1", model_override_id=None),
            AgentAbility(agent_id="ag1", ability_id="a2", model_override_id=None),
        ]
        box = SecretsBox(b"\x00" * 32)

        # Act
        with patch("app.runtime.agent_builder.build_llm", return_value=_fake_llm()), \
             patch("app.runtime.agent_builder.ability_tool_for", return_value=fake_vision_tool):
            crew_agent, _ = build_crewai_agent(
                agent_row=agent_row,
                models={"m1": model},
                abilities={"a1": thinking, "a2": vision},
                mcps={},
                a2as={},
                secrets_table={},
                secrets_box=box,
            )

        # Assert
        assert fake_vision_tool in crew_agent.tools

    def test_model_override_on_ability_ref_is_respected(self):
        """If ability ref has a model_override_id, build_llm must receive that model."""
        # Arrange
        primary_model = _base_model("m1")
        override_model = Model(
            id="m2",
            name="GPT-4o",
            provider="openai",
            model_id="gpt-4o",
            base_url=None,
            api_key_ref=None,
            supports={},
            pricing_hint=None,
        )
        thinking = _thinking_ability(ability_id="a1", model_id="m1")
        agent_row = _minimal_agent()
        # Override points to m2
        agent_row.abilities = [
            AgentAbility(agent_id="ag1", ability_id="a1", model_override_id="m2")
        ]
        box = SecretsBox(b"\x00" * 32)

        captured: list = []

        def _capture_build_llm(model, api_key):  # noqa: ANN001
            captured.append(model)
            return _fake_llm()

        # Act
        with patch("app.runtime.agent_builder.build_llm", side_effect=_capture_build_llm):
            build_crewai_agent(
                agent_row=agent_row,
                models={"m1": primary_model, "m2": override_model},
                abilities={"a1": thinking},
                mcps={},
                a2as={},
                secrets_table={},
                secrets_box=box,
            )

        # Assert — the overriding model (m2) must have been passed to build_llm
        assert len(captured) == 1
        assert captured[0].id == "m2"

    def test_a2a_client_endpoint_becomes_config(self):
        """A 'client'-direction A2AEndpoint must produce an A2AClientConfig on the agent.

        ``A2AClientConfig`` instantiation requires the optional ``a2a`` package (not
        installed in this environment — it triggers ``from a2a.client import Client``).
        We patch ``A2AClientConfig`` at the agent_builder module boundary and verify the
        builder constructs it with the correct keyword arguments sourced from the DB row.
        The returned mock is a plain ``MagicMock`` which pydantic will also reject for
        the ``a2a`` field, so we also patch ``crewai.Agent.__init__`` to a no-op so we
        can complete the round-trip and confirm the call was made.
        """
        # Arrange
        model = _base_model()
        thinking = _thinking_ability()
        a2a_ep = A2AEndpoint(
            id="ep1",
            name="Remote",
            direction="client",
            agent_card_url="http://remote-agent/a2a",
            public_url=None,
            timeout_sec=60,
            max_turns=5,
            auth_ref=None,
        )
        agent_row = _minimal_agent()
        agent_row.abilities = [
            AgentAbility(agent_id="ag1", ability_id="a1", model_override_id=None)
        ]
        agent_row.a2as = [AgentA2A(agent_id="ag1", a2a_endpoint_id="ep1")]
        box = SecretsBox(b"\x00" * 32)

        mock_config_instance = MagicMock()

        # Act — patch A2AClientConfig and the Agent constructor so pydantic validation
        # of the mock a2a value does not prevent us from asserting on the call.
        with patch("app.runtime.agent_builder.build_llm", return_value=_fake_llm()), \
             patch("app.runtime.agent_builder.A2AClientConfig", return_value=mock_config_instance) as mock_cfg_cls, \
             patch("crewai.Agent.__init__", return_value=None):
            try:
                build_crewai_agent(
                    agent_row=agent_row,
                    models={"m1": model},
                    abilities={"a1": thinking},
                    mcps={},
                    a2as={"ep1": a2a_ep},
                    secrets_table={},
                    secrets_box=box,
                )
            except Exception:
                pass  # attribute access on the no-op Agent may raise; call was already made

        # Assert — builder MUST have called A2AClientConfig with the correct kwargs
        assert mock_cfg_cls.call_count == 1
        mock_cfg_cls.assert_called_once_with(
            endpoint="http://remote-agent/a2a",
            timeout=60,
            max_turns=5,
        )

    def test_a2a_server_endpoint_is_skipped(self):
        """A 'server'-direction A2AEndpoint must NOT produce an A2AClientConfig."""
        # Arrange
        model = _base_model()
        thinking = _thinking_ability()
        a2a_ep = A2AEndpoint(
            id="ep1",
            name="Self",
            direction="server",
            agent_card_url="http://self/a2a",
            public_url=None,
            timeout_sec=120,
            max_turns=10,
            auth_ref=None,
        )
        agent_row = _minimal_agent()
        agent_row.abilities = [
            AgentAbility(agent_id="ag1", ability_id="a1", model_override_id=None)
        ]
        agent_row.a2as = [AgentA2A(agent_id="ag1", a2a_endpoint_id="ep1")]
        box = SecretsBox(b"\x00" * 32)

        # Act
        with patch("app.runtime.agent_builder.build_llm", return_value=_fake_llm()):
            crew_agent, _ = build_crewai_agent(
                agent_row=agent_row,
                models={"m1": model},
                abilities={"a1": thinking},
                mcps={},
                a2as={"ep1": a2a_ep},
                secrets_table={},
                secrets_box=box,
            )

        # Assert
        assert crew_agent.a2a is None

    def test_mcp_server_produces_adapter_and_tools(self):
        """Each MCP server ref must create one MCPServerAdapter and expose its tools.

        MCPServerAdapter is patched at ``app.runtime.agent_builder.MCPServerAdapter``
        because it is now a top-level import in agent_builder (required for patching).
        The fake tool must be a BaseTool spec-mock to satisfy crewai Agent's pydantic
        field validator.
        """
        # Arrange
        model = _base_model()
        thinking = _thinking_ability()
        mcp_server = MCPServer(
            id="s1",
            name="TestMCP",
            transport="sse",
            url="http://mcp-server/sse",
            command=None,
            args=None,
            env=None,
            headers=None,
            auth_ref=None,
        )
        agent_row = _minimal_agent()
        agent_row.abilities = [
            AgentAbility(agent_id="ag1", ability_id="a1", model_override_id=None)
        ]
        agent_row.mcps = [AgentMCP(agent_id="ag1", mcp_server_id="s1")]
        box = SecretsBox(b"\x00" * 32)

        # MCP adapter's tools must be BaseTool instances to pass Agent's pydantic validation
        fake_tool = create_autospec(BaseTool, instance=True)
        fake_adapter = MagicMock()
        fake_adapter.tools = [fake_tool]

        # Act
        with patch("app.runtime.agent_builder.build_llm", return_value=_fake_llm()), \
             patch("app.runtime.agent_builder.MCPServerAdapter", return_value=fake_adapter) as mock_adapter_cls:
            crew_agent, adapters = build_crewai_agent(
                agent_row=agent_row,
                models={"m1": model},
                abilities={"a1": thinking},
                mcps={"s1": mcp_server},
                a2as={},
                secrets_table={},
                secrets_box=box,
            )

        # Assert
        assert len(adapters) == 1
        assert adapters[0] is fake_adapter
        assert fake_tool in crew_agent.tools
        mock_adapter_cls.assert_called_once()

    def test_memory_enabled_propagated(self):
        """memory_enabled=True on the agent row must activate memory on CrewAgent.

        crewai 1.14.4 converts ``memory=True`` into a full ``Memory()`` instance
        during Agent construction, so we assert the field is truthy rather than
        using identity (``is True``).
        """
        # Arrange
        model = _base_model()
        thinking = _thinking_ability()
        agent_row = _minimal_agent()
        agent_row.memory_enabled = True
        agent_row.abilities = [
            AgentAbility(agent_id="ag1", ability_id="a1", model_override_id=None)
        ]
        box = SecretsBox(b"\x00" * 32)

        # Act
        with patch("app.runtime.agent_builder.build_llm", return_value=_fake_llm()):
            crew_agent, _ = build_crewai_agent(
                agent_row=agent_row,
                models={"m1": model},
                abilities={"a1": thinking},
                mcps={},
                a2as={},
                secrets_table={},
                secrets_box=box,
            )

        # Assert — crewai materialises memory=True into a Memory() instance
        assert crew_agent.memory  # truthy: Memory() object or True

    def test_memory_disabled_propagated(self):
        """memory_enabled=False must result in a falsy/None memory on CrewAgent."""
        # Arrange
        model = _base_model()
        thinking = _thinking_ability()
        agent_row = _minimal_agent()
        agent_row.memory_enabled = False
        agent_row.abilities = [
            AgentAbility(agent_id="ag1", ability_id="a1", model_override_id=None)
        ]
        box = SecretsBox(b"\x00" * 32)

        # Act
        with patch("app.runtime.agent_builder.build_llm", return_value=_fake_llm()):
            crew_agent, _ = build_crewai_agent(
                agent_row=agent_row,
                models={"m1": model},
                abilities={"a1": thinking},
                mcps={},
                a2as={},
                secrets_table={},
                secrets_box=box,
            )

        # Assert
        assert not crew_agent.memory
