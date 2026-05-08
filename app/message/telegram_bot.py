"""
Telegram bot — runs as a long-poll process.

NOTE: Teammate's structure.md doesn't list message/telegram_bot.py,
but the bot is a long-running independent process (not a FastAPI route),
so it needs its own entry point. The message domain is the right home
for it because every Telegram message becomes a Message + Conversation.

Run it as a separate process from FastAPI:

    python -m app.message.telegram_bot

Why separate? python-telegram-bot's polling loop owns the asyncio
event loop. Co-running it inside FastAPI's lifespan works but couples
two unrelated concerns. For MVP we keep them independent — start
FastAPI in one terminal, the bot in another.

Both processes share the same Postgres DB, so all messages, risk
assessments, and WS broadcasts flow through correctly. The bot
publishes WS events through the same in-process manager singleton.
"""

import asyncio
import logging
import sys

from telegram import Update
from telegram.ext import (
    Application, MessageHandler, CommandHandler,
    filters, ContextTypes,
)

from app.core.config import settings
from app.core.database import SessionLocal
from app.message.services import handle_inbound_message


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
log = logging.getLogger("telegram_bot")


# ─────────────────────────────────────────
# Handlers
# ─────────────────────────────────────────

WELCOME = (
    "Hi 👋 I'm Followclaw, your post-discharge AI follow-up assistant.\n\n"
    "Tell me how you're feeling, any symptoms, or any questions about "
    "your recovery. A doctor will be notified if anything looks urgent.\n\n"
    "I'm not a substitute for emergency care — if this is an emergency, "
    "please call your local emergency number now."
)


async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """Triggered when a user types /start in their chat with the bot."""
    await update.message.reply_text(WELCOME)


async def on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Every plain-text message lands here. We:
      - extract the patient's identity from Telegram
      - hand off to the triage pipeline
      - reply with whatever the AI returned
    """
    msg = update.message
    if not msg or not msg.text:
        return

    user = msg.from_user
    full_name = " ".join(filter(None, [user.first_name, user.last_name])) or "Patient"

    log.info("Inbound from %s (chat=%s): %r", full_name, msg.chat_id, msg.text[:80])

    # Open a fresh DB session per message — short-lived, like a request.
    db = SessionLocal()
    try:
        reply_text = await handle_inbound_message(
            db,
            telegram_chat_id=msg.chat_id,
            telegram_username=user.username,
            full_name=full_name,
            text=msg.text,
            telegram_message_id=str(msg.message_id),
        )
    except Exception as e:
        log.exception("Triage failed: %s", e)
        db.rollback()
        reply_text = (
            "Sorry, I hit a snag processing that. Please try again in a moment."
        )
    finally:
        db.close()

    await msg.reply_text(reply_text)


async def on_other(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """Fallback for non-text messages (images, voice, stickers, etc.)."""
    if update.message:
        await update.message.reply_text(
            "Right now I can only read text messages. Could you describe "
            "your concern in writing?"
        )


# ─────────────────────────────────────────
# Boot
# ─────────────────────────────────────────

def build_app() -> Application:
    if not settings.TELEGRAM_BOT_TOKEN:
        log.error("TELEGRAM_BOT_TOKEN is not set in .env. Aborting.")
        sys.exit(1)

    app = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.add_handler(MessageHandler(~filters.TEXT, on_other))

    return app


def main() -> None:
    log.info("Starting Followclaw Telegram bot…")
    app = build_app()
    # run_polling blocks until Ctrl+C. It manages its own event loop.
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
