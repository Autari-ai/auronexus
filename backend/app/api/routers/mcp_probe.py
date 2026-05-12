from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException, status
from sqlalchemy.orm import sessionmaker

from app.db.models.mcp_server import MCPServer
from app.runtime.mcp_loader import probe


def build_mcp_probe_router(session_factory: sessionmaker) -> APIRouter:
    router = APIRouter(prefix="/api/mcp_servers", tags=["mcp_servers"])

    @router.post("/{server_id}/probe")
    def probe_server(server_id: str) -> dict:
        with session_factory() as s:
            server = s.get(MCPServer, server_id)
            if not server: raise HTTPException(status_code=404)
            try:
                with probe(server) as tools:
                    server.available_tools = tools
                    server.last_health_check = datetime.utcnow()
                    s.commit()
                    return {"tools": tools}
            except Exception as e:
                raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))

    return router
