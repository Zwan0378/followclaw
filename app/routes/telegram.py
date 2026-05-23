"""
Telegram webhook receiver.

Flow:
  1. Telegram POSTs updates to /webhook/telegram
  2. We parse the update — message or callback_query
  3. If it's a /start <token> command → patient onboarding (links chat_id to patient)
  4. Otherwise → forward message text to backend for AI processing
"""

import logging
import httpx
from fastapi import APIRouter, Request, HTTPException
from telegram import Update, Bot
from telegram.constants import ParseMode

from app.core.config import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhook", tags=["Telegram Webhook"])

bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)


@router.post("/telegram")
async def telegram_webhook(request: Request):
    """Receive updates from Telegram."""
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    update = Update.de_json(body, bot)

    if update.message:
        await _handle_message(update)
    elif update.callback_query:
        await update.callback_query.answer()

    return {"ok": True}


async def _handle_message(update: Update):
    message = update.message
    chat_id = str(message.chat.id)
    text = message.text or ""

    # ── /start <onboarding_token> ──
    # When a patient scans the QR code, Telegram sends /start <token>
    if text.startswith("/start"):
        parts = text.split(maxsplit=1)
        token = parts[1].strip() if len(parts) > 1 else None
        await _handle_onboarding(chat_id, token, update)
        return

    # ── Regular patient message → forward to backend ──
    await _forward_to_backend(chat_id, text)


async def _handle_onboarding(chat_id: str, token: str | None, update: Update):
    """Link a patient's Telegram chat_id using their QR onboarding token."""
    if not token:
        await update.message.reply_text(
            "Welcome to FollowClaw! Please scan the QR code provided by your doctor to get started."
        )
        return

    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(
                f"{settings.BACKEND_URL}/patients/onboard/telegram",
                json={"chat_id": chat_id, "token": token},
                timeout=10.0,
            )
            if resp.status_code == 200:
                await update.message.reply_text(
                    "✅ You're all set! Your doctor's follow-up bot is now connected. "
                    "You can reply to messages here directly."
                )
            else:
                await update.message.reply_text(
                    "❌ This link has expired or is invalid. Please ask your doctor for a new QR code."
                )
        except Exception as e:
            logger.error(f"Onboarding backend call failed: {e}")
            await update.message.reply_text("Something went wrong. Please try again later.")


async def _forward_to_backend(chat_id: str, text: str):
    """Forward an inbound patient message to the backend."""
    async with httpx.AsyncClient() as client:
        try:
            await client.post(
                f"{settings.BACKEND_URL}/messages/inbound/telegram",
                json={"chat_id": chat_id, "text": text},
                timeout=10.0,
            )
        except Exception as e:
            logger.error(f"Failed to forward message to backend: {e}")
