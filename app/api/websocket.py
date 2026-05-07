"""
WebSocket endpoint for the doctor dashboard.

Doctor's browser opens:    ws://localhost:8000/ws/doctor
Backend keeps the socket alive and pushes JSON events:
  - {"type": "high_risk_alert", "conversation": {...}}
  - {"type": "new_message",     "conversation_id": "...", "message": {...}, "current_risk": "..."}

For MVP simplicity this endpoint is OPEN — no token required. The
trade-off: anyone on localhost can subscribe. Acceptable for demo.
For production, validate a JWT from the query string before accepting.
"""

import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.ws_manager import manager


log = logging.getLogger(__name__)

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/doctor")
async def doctor_socket(ws: WebSocket) -> None:
    await manager.connect(ws)
    try:
        # We don't expect inbound traffic from the dashboard, but we
        # keep receiving so the client can detect disconnects via the
        # 'pong' loop python-websockets handles for us.
        while True:
            msg = await ws.receive_text()
            log.debug("WS recv (ignored): %s", msg[:80])
    except WebSocketDisconnect:
        manager.disconnect(ws)
    except Exception as e:
        log.warning("WS error: %s", e)
        manager.disconnect(ws)
