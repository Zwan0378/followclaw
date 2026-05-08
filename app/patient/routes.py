"""
Patient routes.

Currently empty — patients are created automatically when they first
message the Telegram bot (see app.message.services.handle_inbound_message).

Future endpoints will be added here:
  GET  /patients/{id}         — view patient demographics
  GET  /patients/{id}/history — view all past conversations
  POST /patients/{id}/notes   — clinician adds a private note
"""

from fastapi import APIRouter

router = APIRouter(prefix="/patients", tags=["patients"])
