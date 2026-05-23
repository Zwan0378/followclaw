"""
AI Service — HTTP client to MedGemma chatbot microservice.
"""

import logging
import httpx
from typing import Iterable

from app.core.config import settings
from app.message.models import Message, MessageDirection, RiskLevel

log = logging.getLogger(__name__)

_TIMEOUT = httpx.Timeout(120.0)


def _to_chat_messages(history: Iterable[Message]) -> list[dict]:
    return [
        {
            "role": "user" if m.direction == MessageDirection.inbound else "assistant",
            "content": m.content,
        }
        for m in history
    ]


def generate_patient_reply(
    history: list[Message],
    patient_context: str = "",
    history_summary: str = "",
) -> tuple[str, bool]:
    """Returns (reply_text, urgent_flagged). urgent_flagged=True means HIGH risk."""
    messages = _to_chat_messages(history)
    if not messages:
        return "Hi! I'm your follow-up assistant. How are you feeling today?", False

    try:
        with httpx.Client(timeout=_TIMEOUT) as client:
            resp = client.post(
                f"{settings.CHATBOT_SERVICE_URL}/chat",
                json={
                    "patient_context": patient_context,
                    "history_summary": history_summary,
                    "messages": messages,
                },
            )
            resp.raise_for_status()
            data    = resp.json()
            reply   = data.get("reply", "Thank you. Your care team has been notified.")
            flagged = data.get("flagged", False)
            log.info("[AI] Reply generated — flagged=%s reply=%r", flagged, reply[:60])
            return reply, flagged
    except httpx.TimeoutException:
        log.warning("[AI] Chatbot reply timed out")
        return "Thank you for your update. Your care team has been notified.", False
    except Exception as e:
        log.error("[AI] Chatbot service error: %s", e)
        return "Thank you for your message. A member of your care team will follow up shortly.", False


def assess_risk(
    history: list[Message],
    patient_context: str = "",
    history_summary: str = "",
    force_high: bool = False,
) -> dict:
    """
    Classify risk. If force_high=True, skip the model and return HIGH immediately.
    """
    if force_high:
        return {
            "level": RiskLevel.high,
            "reason": "Urgent symptom detected — care team has been alerted."
        }

    messages = _to_chat_messages(history)
    if not messages:
        return {"level": RiskLevel.unknown, "reason": "No patient input yet."}

    try:
        with httpx.Client(timeout=_TIMEOUT) as client:
            resp = client.post(
                f"{settings.CHATBOT_SERVICE_URL}/chat/classify",
                json={
                    "patient_context": patient_context,
                    "history_summary": history_summary,
                    "messages": messages,
                },
            )
            resp.raise_for_status()
            data      = resp.json()
            level_str = data.get("level", "UNKNOWN").upper()
            reason    = data.get("reason", "No reason provided")

            log.info("[AI] Risk classified — level=%s reason=%r", level_str, reason[:80])

            level_map = {
                "HIGH":    RiskLevel.high,
                "MEDIUM":  RiskLevel.medium,
                "LOW":     RiskLevel.low,
                "UNKNOWN": RiskLevel.unknown,
            }
            return {"level": level_map.get(level_str, RiskLevel.low), "reason": reason}

    except httpx.TimeoutException:
        log.warning("[AI] Risk classification timed out")
        return {"level": RiskLevel.low, "reason": "Risk assessment timed out — defaulted to low."}
    except Exception as e:
        log.error("[AI] Risk assessment error: %s", e)
        return {"level": RiskLevel.unknown, "reason": "Risk assessment temporarily unavailable."}
