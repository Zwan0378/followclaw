"""
WebSocket connection manager for real-time doctor dashboard updates.

A single in-memory registry of connected dashboards. When the bot
processes a patient message and a high-risk classification fires, it
calls broadcast_alert() and every connected doctor screen gets the
event instantly — no polling required.

This is module-global on purpose. Single-process deployment for MVP.
For multi-worker production we'd swap this for Redis pub/sub.
"""

import json
import logging
from typing import Any
from fastapi import WebSocket


log = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self) -> None:
        self._active: list[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._active.append(ws)
        log.info("WS connect — %d total", len(self._active))

    def disconnect(self, ws: WebSocket) -> None:
        try:
            self._active.remove(ws)
        except ValueError:
            pass
        log.info("WS disconnect — %d total", len(self._active))

    async def broadcast(self, payload: dict[str, Any]) -> None:
        """
        Fan-out a JSON-serialisable dict to every connected client.
        Failed sends are removed silently — a stale connection will get
        cleaned up on the next attempt.
        """
        if not self._active:
            return
        msg = json.dumps(payload, default=str)   # default=str handles UUID, datetime
        dead: list[WebSocket] = []
        for ws in self._active:
            try:
                await ws.send_text(msg)
            except Exception as e:
                log.warning("WS send failed, dropping client: %s", e)
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    @property
    def count(self) -> int:
        return len(self._active)


# Module-level singleton — import this anywhere in the app.
manager = ConnectionManager()
