from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.ws_bus import EventBus


def build_ws_router(bus: EventBus) -> APIRouter:
    """Build the WebSocket router for live run event streaming.

    Clients connect to ``/ws/events?run_id=<run_id>`` and receive JSON
    messages for every event emitted by the in-process EventBus for that run.
    """
    router = APIRouter()

    @router.websocket("/ws/events")
    async def events(ws: WebSocket, run_id: str) -> None:
        await ws.accept()
        q = bus.subscribe(run_id)
        try:
            while True:
                msg = await q.get()
                await ws.send_json(msg)
        except WebSocketDisconnect:
            pass
        finally:
            bus.unsubscribe(run_id, q)

    return router
