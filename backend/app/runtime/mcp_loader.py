from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from crewai_tools import MCPServerAdapter
from mcp import StdioServerParameters

from app.db.models.mcp_server import MCPServer


def build_server_params(server: MCPServer, plain_auth: str | None = None):
    if server.transport == "stdio":
        return StdioServerParameters(
            command=server.command or "",
            args=server.args or [],
            env=server.env or {},
        )
    headers = dict(server.headers or {})
    if plain_auth:
        headers["Authorization"] = plain_auth
    return {"url": server.url, "transport": server.transport.replace("_", "-"), "headers": headers}


@contextmanager
def probe(server: MCPServer) -> Iterator[list[str]]:
    """Connect, list tools, disconnect. Returns tool name list."""
    params = build_server_params(server)
    with MCPServerAdapter(params, connect_timeout=15) as tools:
        yield [t.name for t in tools]
