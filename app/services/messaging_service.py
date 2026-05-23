"""
Messaging Service — HTTP client to the Telegram messaging microservice.

The backend NEVER sends Telegram messages directly. All outbound messages
are routed through the messaging microservice at MESSAGING_SERVICE_URL.

This isolates the Telegram integration, allows it to be independently
deployed/scaled, and keeps the backend clean of any channel-specific SDK code.
"""

import logging
import httpx

from app.core.config import settings

log = logging.getLogger(__name__)

_TIMEOUT = httpx.Timeout(15.0)


def send_telegram_message(chat_id: str, text: str) -> bool:
    """
    Send a message to a patient via the messaging microservice.
    Returns True on success, False on failure (non-fatal — message is stored in DB regardless).
    """
    try:
        with httpx.Client(timeout=_TIMEOUT) as client:
            resp = client.post(
                f"{settings.MESSAGING_SERVICE_URL}/send/telegram",
                json={"chat_id": str(chat_id), "text": text},
            )
            resp.raise_for_status()
            data = resp.json()
            if not data.get("ok"):
                log.warning("[Messaging] Messaging service returned not-ok: %s", data)
                return False
            return True
    except httpx.TimeoutException:
        log.warning("[Messaging] Messaging service timed out for chat_id=%s", chat_id)
        return False
    except Exception as e:
        log.error("[Messaging] Failed to send Telegram message: %s", e)
        return False
