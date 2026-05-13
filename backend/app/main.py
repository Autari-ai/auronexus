from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response
from starlette.types import Scope


class SPAStaticFiles(StaticFiles):
    """StaticFiles that falls back to index.html for unknown paths.

    Lets the React Router handle client-side routes when the user lands on
    them directly (refresh, deep link, etc.) instead of FastAPI returning 404.

    Starlette's StaticFiles RAISES HTTPException(404) rather than returning a
    response, so we catch that and serve index.html as the fallback.
    """

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code == 404:
                return await super().get_response("index.html", scope)
            raise

from app.api.crud import build_crud_router
from app.api.deps import AppState
from app.api.routers.agents import build_agents_router
from app.api.routers.auth import build_auth_router
from app.api.routers.calendar import build_calendar_router
from app.api.routers.chat import build_chat_router
from app.api.routers.crews import build_crews_router
from app.api.routers.mcp_probe import build_mcp_probe_router
from app.api.routers.oversight import build_oversight_router
from app.api.routers.tasks import build_tasks_router
from app.api.routers.runs import build_runs_router
from app.api.routers.secrets import build_secrets_router
from app.api.routers.ws import build_ws_router
from app.config import get_settings
from app.db.models.a2a_endpoint import A2AEndpoint
from app.db.models.ability import Ability
from app.db.models.mcp_server import MCPServer
from app.db.models.model import Model
from app.db.models.tool import Tool
from app.scheduler import AuronexusScheduler
from app.schemas.a2a_endpoint import A2AEndpointIn, A2AEndpointOut
from app.schemas.ability import AbilityIn, AbilityOut
from app.schemas.mcp_server import MCPServerIn, MCPServerOut
from app.schemas.model import ModelIn, ModelOut
from app.schemas.tool import ToolIn, ToolOut
from app.vault import Vault


def create_app() -> FastAPI:
    settings = get_settings()
    state = AppState(vault=Vault(db_path=settings.db_path))

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        scheduler = AuronexusScheduler(state)
        scheduler.start()
        app.state.scheduler = scheduler
        try:
            yield
        finally:
            scheduler.stop()

    app = FastAPI(title="Auronexus", version="0.1.0", lifespan=lifespan)
    app.state.app_state = state

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(build_auth_router(state))

    # Request-time session resolver: returns a Session, raising 423 if locked.
    # DECISION: Using a proxy callable so each router receives a stable callable
    # reference at build time, while actual session creation is deferred to
    # request time. This avoids passing None (state.sessions is None until
    # vault is unlocked) and ensures a clean 423 response when vault is locked.
    # TRADE-OFF: Slightly indirect call path, but required for lazy vault wiring.
    def lazy_sessions():
        if state.sessions is None:
            raise HTTPException(status_code=status.HTTP_423_LOCKED, detail="Vault locked")
        return state.sessions()

    # Build a session_factory-shaped callable that each router can use as a
    # context manager. FastAPI route handlers call `with session_factory() as s:`
    # — so session_factory must return an object usable as a context manager
    # (a Session is, in SQLAlchemy 2.x with future=True).
    class _SessionFactoryProxy:
        def __call__(self):
            return lazy_sessions()

    sf = _SessionFactoryProxy()

    for prefix, tag, mdl, sin, sout in (
        ("/api/models", "models", Model, ModelIn, ModelOut),
        ("/api/abilities", "abilities", Ability, AbilityIn, AbilityOut),
        ("/api/mcp_servers", "mcp_servers", MCPServer, MCPServerIn, MCPServerOut),
        ("/api/a2a_endpoints", "a2a_endpoints", A2AEndpoint, A2AEndpointIn, A2AEndpointOut),
        ("/api/tools", "tools", Tool, ToolIn, ToolOut),
    ):
        app.include_router(build_crud_router(
            prefix=prefix, tag=tag, model=mdl, schema_in=sin, schema_out=sout,
            session_factory=sf,
        ))

    app.include_router(build_agents_router(sf))
    app.include_router(build_tasks_router(
        sf,
        on_change=lambda: (
            getattr(app.state, "scheduler", None) and app.state.scheduler.refresh()
        ),
    ))
    app.include_router(build_crews_router(sf))
    app.include_router(build_mcp_probe_router(sf))
    app.include_router(build_oversight_router(sf))
    app.include_router(build_ws_router(state.bus))
    app.include_router(build_runs_router(state))
    app.include_router(build_chat_router(state))
    app.include_router(build_calendar_router(sf))
    app.include_router(build_secrets_router(state))

    static_dir = Path(__file__).parent / "static"
    if static_dir.exists():
        app.mount("/", SPAStaticFiles(directory=static_dir, html=True), name="static")

    return app


app = create_app()
