"""
Outbound messaging — send messages TO patients via Telegram.

Called by the backend when a doctor replies or the AI bot sends a follow-up.
"""

import logging
from fastapi import APIRouter
from pydantic import BaseModel
from telegram import Bot

from app.core.config import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/send", tags=["Outbound"])

bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)


class OutboundMessage(BaseModel):
    chat_id: str
    text: str
    parse_mode: str = "HTML"   # HTML or Markdown


@router.post("/telegram")
async def send_telegram_message(payload: OutboundMessage):
    """
    Send a message to a patient's Telegram chat.
    Called by the backend service.
    """
    try:
        await bot.send_message(
            chat_id=payload.chat_id,
            text=payload.text,
            parse_mode=payload.parse_mode,
        )
        return {"ok": True, "chat_id": payload.chat_id}
    except Exception as e:
        logger.error(f"Failed to send Telegram message to {payload.chat_id}: {e}")
        return {"ok": False, "error": str(e)}
