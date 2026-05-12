from __future__ import annotations

import logging
from typing import Any

from crewai import Agent as CrewAgent
from crewai.a2a import A2AClientConfig
from crewai_tools import MCPServerAdapter

from app.db.models.a2a_endpoint import A2AEndpoint
from app.db.models.ability import Ability
from app.db.models.agent import Agent
from app.db.models.mcp_server import MCPServer
from app.db.models.model import Model
from app.runtime.ability_tools import ability_tool_for
from app.runtime.llm_factory import build_llm
from app.runtime.mcp_loader import build_server_params
from app.secrets_box import SecretsBox

logger = logging.getLogger(__name__)


def _resolve_secret(
    secrets_box: SecretsBox,
    secrets_table: dict[str, Any],
    ref: str | None,
) -> str | None:
    """Decrypt a secret by its ID reference. Returns None if ref is absent or row missing."""
    if not ref:
        return None
    row = secrets_table.get(ref)
    if row is None:
        return None
    return secrets_box.decrypt(row.encrypted_value)


def build_crewai_agent(
    *,
    agent_row: Agent,
    models: dict[str, Model],
    abilities: dict[str, Ability],
    mcps: dict[str, MCPServer],
    a2as: dict[str, A2AEndpoint],
    secrets_table: dict[str, Any],
    secrets_box: SecretsBox,
) -> tuple[CrewAgent, list]:
    """Build a CrewAI Agent and the list of MCP adapters that must be open during the run.

    The caller is responsible for stopping each adapter in the returned list after
    the crew run completes, i.e. ``for adapter in adapters: adapter.stop()``.

    Returns:
        A 2-tuple of (``crewai.Agent``, list of open ``MCPServerAdapter`` instances).

    Raises:
        ValueError: If the agent has no 'thinking' or 'writing' ability to drive the LLM.
        KeyError: If any referenced model, ability, MCP server, or A2A endpoint is absent
            from the supplied lookup dicts.
    """
    # 1. Pick the orchestrating model — prefer "thinking", fall back to "writing".
    #    These ability kinds determine which model drives the agent's reasoning loop.
    orchestrator_ref = next(
        (
            ref
            for ref in agent_row.abilities
            if abilities[ref.ability_id].kind in ("thinking", "writing")
        ),
        None,
    )
    if orchestrator_ref is None:
        raise ValueError(
            f"Agent '{agent_row.name}' must have at least one 'thinking' or 'writing' ability."
        )

    main_model_id = (
        orchestrator_ref.model_override_id
        or abilities[orchestrator_ref.ability_id].default_model_id
        or agent_row.primary_model_id
    )
    main_model = models[main_model_id]
    main_api_key = _resolve_secret(secrets_box, secrets_table, main_model.api_key_ref)
    main_llm = build_llm(main_model, main_api_key)

    logger.info(
        "agent_builder.llm_selected",
        extra={"agent": agent_row.name, "model": main_model.model_id},
    )

    # 2. Build ability tools for non-orchestrating abilities (vision, listening,
    #    speaking, access, custom).  Thinking / writing / memorising are handled
    #    by the LLM directly and do not produce crewai BaseTool instances.
    ability_tools: list = []
    for ref in agent_row.abilities:
        ability = abilities[ref.ability_id]
        if ability.kind in ("thinking", "writing", "memorising"):
            continue

        tool_model_id = (
            ref.model_override_id
            or ability.default_model_id
            or agent_row.primary_model_id
        )
        tool_model = models[tool_model_id]
        tool_api_key = _resolve_secret(secrets_box, secrets_table, tool_model.api_key_ref)
        tool = ability_tool_for(ability, tool_model, tool_api_key)
        if tool is not None:
            ability_tools.append(tool)

    # 3. MCP adapters — one MCPServerAdapter per server.
    #
    # DEVIATION from spec: MCPServerAdapter accepts a single StdioServerParameters|dict,
    # NOT a list. Passing a list causes a type error. We therefore create one adapter per
    # configured MCP server and gather all their tools into a flat list.
    #
    # ALSO: MCPServerAdapter.__init__ already calls start() internally, so we must NOT
    # call start() again — doing so would double-connect and may raise an error.
    mcp_adapters: list = []
    mcp_tools: list = []
    for mcp_ref in agent_row.mcps:
        server = mcps[mcp_ref.mcp_server_id]
        params = build_server_params(server)
        adapter = MCPServerAdapter(params, connect_timeout=30)
        # start() is already called by __init__; tools are immediately accessible.
        mcp_adapters.append(adapter)
        mcp_tools.extend(list(adapter.tools))
        logger.info(
            "agent_builder.mcp_connected",
            extra={"agent": agent_row.name, "server": server.name},
        )

    # 4. A2A client configs — only "client" direction endpoints become outbound delegates.
    a2a_configs: list = []
    for a2a_ref in agent_row.a2as:
        ep = a2as[a2a_ref.a2a_endpoint_id]
        if ep.direction == "client":
            a2a_configs.append(
                A2AClientConfig(
                    endpoint=ep.agent_card_url,
                    timeout=ep.timeout_sec,
                    max_turns=ep.max_turns,
                )
            )

    crew_agent = CrewAgent(
        role=agent_row.role,
        goal=agent_row.goal,
        backstory=agent_row.backstory,
        llm=main_llm,
        tools=[*ability_tools, *mcp_tools],
        a2a=a2a_configs if a2a_configs else None,
        memory=agent_row.memory_enabled,
        allow_delegation=agent_row.allow_delegation,
        verbose=True,
    )

    logger.info(
        "agent_builder.agent_built",
        extra={
            "agent": agent_row.name,
            "tool_count": len(ability_tools) + len(mcp_tools),
            "mcp_count": len(mcp_adapters),
            "a2a_count": len(a2a_configs),
        },
    )

    return crew_agent, mcp_adapters
