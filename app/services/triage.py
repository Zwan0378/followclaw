"""
The triage pipeline — what happens when a patient sends a message.

Called from two places:
  - app/services/telegram_bot.py        (real Telegram messages)
  - app/api/conversations.py /simulate  (debug/demo endpoint)

Steps for every inbound message:
  1. Find or create the Patient (by Telegram chat_id).
  2. Find or create the active Conversation for that patient.
  3. Persist the inbound Message row.
  4. Call AI for the patient-facing reply.
  5. Persist the outbound Message row.
  6. Re-assess risk over the whole conversation.
  7. Update Conversation.current_risk + risk_reason.
  8. If risk just transitioned to HIGH, broadcast a WebSocket alert.
  9. Always broadcast a 'new_message' WS event so dashboards refresh.

The function returns the AI reply text so callers can ship it to
Telegram (or echo it back via REST).
"""

import logging
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models.conversation import (
    Patient, Conversation, Message,
    MessageDirection, RiskLevel, ConversationStatus,
)
from app.services import ai_service
from app.services.ws_manager import manager
from app.schemas.conversation import (
    ConversationListItem, MessageOut, PatientOut,
    WSAlertPayload, WSMessagePayload,
)


log = logging.getLogger(__name__)


# ─────────────────────────────────────────
# Public entry point
# ─────────────────────────────────────────

async def handle_inbound_message(
    db: Session,
    *,
    telegram_chat_id: int,
    telegram_username: str | None,
    full_name: str,
    text: str,
    telegram_message_id: str | None = None,
) -> str:
    """
    Run the full triage pipeline for one inbound message.
    Returns the AI's reply text (for the caller to send back to Telegram).
    """
    # 1 + 2: patient and conversation
    patient = _get_or_create_patient(
        db,
        telegram_chat_id=telegram_chat_id,
        telegram_username=telegram_username,
        full_name=full_name,
    )
    conversation = _get_or_create_active_conversation(db, patient_id=patient.id)

    # 3: store inbound
    inbound = Message(
        conversation_id=conversation.id,
        direction=MessageDirection.inbound,
        content=text,
        telegram_message_id=telegram_message_id,
    )
    db.add(inbound)
    conversation.last_message_at = datetime.now(timezone.utc)
    db.flush()

    # Refresh history (now includes the inbound message we just added)
    history = list(conversation.messages) + [inbound]

    # 4: generate AI reply
    reply_text = ai_service.generate_patient_reply(history)

    # 5: store outbound
    outbound = Message(
        conversation_id=conversation.id,
        direction=MessageDirection.outbound,
        content=reply_text,
    )
    db.add(outbound)
    conversation.last_message_at = datetime.now(timezone.utc)
    db.flush()

    # 6 + 7: risk assessment
    history.append(outbound)
    old_risk = conversation.current_risk
    risk_result = ai_service.assess_risk(history)
    new_risk: RiskLevel = risk_result["level"]
    conversation.current_risk = new_risk
    conversation.risk_reason  = risk_result["reason"]
    conversation.last_assessed_at = datetime.now(timezone.utc)

    # If risk dropped from high, leave is_acknowledged untouched.
    # If risk just became high (and wasn't before), reset acknowledgement
    # so the doctor sees a fresh alert.
    if new_risk == RiskLevel.high and old_risk != RiskLevel.high:
        conversation.is_acknowledged = False

    db.commit()
    db.refresh(conversation)

    log.info(
        "Triage done — patient=%s conv=%s risk=%s→%s",
        patient.full_name, conversation.id, old_risk.value, new_risk.value,
    )

    # 8 + 9: broadcast WS events
    await _broadcast_events(
        conversation=conversation,
        new_message=outbound,
        old_risk=old_risk,
    )

    return reply_text


# ─────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────

def _get_or_create_patient(
    db: Session,
    *,
    telegram_chat_id: int,
    telegram_username: str | None,
    full_name: str,
) -> Patient:
    patient = (
        db.query(Patient)
        .filter(Patient.telegram_chat_id == telegram_chat_id)
        .first()
    )
    if patient:
        # Keep username/name fresh if Telegram updated them
        changed = False
        if telegram_username and patient.telegram_username != telegram_username:
            patient.telegram_username = telegram_username
            changed = True
        if full_name and patient.full_name != full_name:
            patient.full_name = full_name
            changed = True
        if changed:
            db.flush()
        return patient

    patient = Patient(
        telegram_chat_id=telegram_chat_id,
        telegram_username=telegram_username,
        full_name=full_name or "Unknown patient",
    )
    db.add(patient)
    db.flush()
    log.info("Created new patient %s (tg_chat=%s)", patient.full_name, telegram_chat_id)
    return patient


def _get_or_create_active_conversation(
    db: Session, *, patient_id
) -> Conversation:
    conv = (
        db.query(Conversation)
        .filter(
            Conversation.patient_id == patient_id,
            Conversation.status == ConversationStatus.active,
        )
        .order_by(Conversation.created_at.desc())
        .first()
    )
    if conv:
        return conv

    conv = Conversation(
        patient_id=patient_id,
        current_risk=RiskLevel.unknown,
        status=ConversationStatus.active,
    )
    db.add(conv)
    db.flush()
    return conv


async def _broadcast_events(
    *,
    conversation: Conversation,
    new_message: Message,
    old_risk: RiskLevel,
) -> None:
    """Push WS events to all connected doctor dashboards."""
    # Build the list-item view once — used by both events
    list_item = ConversationListItem(
        id=conversation.id,
        patient=PatientOut.model_validate(conversation.patient),
        current_risk=conversation.current_risk,
        risk_reason=conversation.risk_reason,
        status=conversation.status,
        is_acknowledged=conversation.is_acknowledged,
        last_message_at=conversation.last_message_at,
        last_assessed_at=conversation.last_assessed_at,
        created_at=conversation.created_at,
        message_count=len(conversation.messages),
    )

    # Always broadcast the message event (for live in-place updates)
    await manager.broadcast(
        WSMessagePayload(
            conversation_id=conversation.id,
            message=MessageOut.model_validate(new_message),
            current_risk=conversation.current_risk,
        ).model_dump(mode="json")
    )

    # High-risk alert: fired ONLY on transition into HIGH (no spam on
    # repeated high-risk messages within the same conversation).
    if conversation.current_risk == RiskLevel.high and old_risk != RiskLevel.high:
        await manager.broadcast(
            WSAlertPayload(conversation=list_item).model_dump(mode="json")
        )
