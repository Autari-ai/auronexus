from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any


class EventBus:
    """Tiny in-process pub/sub. Subscribers receive everything published to a run_id channel."""

    def __init__(self) -> None:
        self._subs: dict[str, set[asyncio.Queue]] = defaultdict(set)

    def subscribe(self, run_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=1000)
        self._subs[run_id].add(q)
        return q

    def unsubscribe(self, run_id: str, q: asyncio.Queue) -> None:
        self._subs[run_id].discard(q)
        if not self._subs[run_id]:
            self._subs.pop(run_id, None)

    async def publish(self, run_id: str, payload: dict[str, Any]) -> None:
        for q in list(self._subs.get(run_id, ())):
            try:
                q.put_nowait(payload)
            except asyncio.QueueFull:
                pass  # drop on slow consumer
