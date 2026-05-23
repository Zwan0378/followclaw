"""
Message pipeline — triage a patient message through MedGemma.
"""

import logging
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.patient.models  import Patient
from app.patient.schemas import PatientOut
from app.message.models  import (
    Conversation, Message,
    MessageDirection, RiskLevel, ConversationStatus,
)
from app.message.schemas import (
    ConversationListItem, MessageOut,
    WSAlertPayload, WSMessagePayload,
)
from app.services import ai_service, messaging_service
from app.core.websocket import manager

log = logging.getLogger(__name__)


async def handle_inbound_message(
    db: Session,
    *,
    telegram_chat_id: int,
    text: str,
) -> str:
    patient = (
        db.query(Patient)
        .filter(Patient.telegram_chat_id == telegram_chat_id, Patient.is_deleted == False)  # noqa: E712
        .first()
    )

    if not patient:
        log.warning("[Pipeline] Unknown chat_id=%s", telegram_chat_id)
        return "This number is not linked to any patient in our system."

    conversation = _get_or_create_active_conversation(db, patient_id=patient.id)

    # Store inbound message
    inbound = Message(
        conversation_id=conversation.id,
        direction=MessageDirection.inbound,
        content=text,
    )
    db.add(inbound)
    conversation.last_message_at = datetime.now(timezone.utc)
    db.flush()

    # Build context
    patient_context = _build_patient_context(patient)
    history_summary = _build_history_summary(db, patient, conversation)
    current_msgs    = _get_current_session_messages(conversation, inbound)

    # Generate reply — also tells us if it was urgent (flagged)
    reply_text, flagged = ai_service.generate_patient_reply(
        current_msgs,
        patient_context=patient_context,
        history_summary=history_summary,
    )

    # Store outbound message
    outbound = Message(
        conversation_id=conversation.id,
        direction=MessageDirection.outbound,
        content=reply_text,
    )
    db.add(outbound)
    conversation.last_message_at = datetime.now(timezone.utc)
    db.flush()

    # Risk assessment
    # If the reply was flagged as urgent, skip the classify call and force HIGH
    old_risk    = conversation.current_risk
    risk_result = ai_service.assess_risk(
        current_msgs,
        patient_context=patient_context,
        history_summary=history_summary,
        force_high=flagged,
    )
    new_risk: RiskLevel = risk_result["level"]
    conversation.current_risk     = new_risk
    conversation.risk_reason      = risk_result["reason"]
    conversation.last_assessed_at = datetime.now(timezone.utc)

    if new_risk == RiskLevel.high and old_risk != RiskLevel.high:
        conversation.is_acknowledged = False

    db.commit()
    db.refresh(conversation)

    log.info(
        "[Pipeline] patient=%s risk=%s→%s flagged=%s reply=%r",
        patient.full_name, old_risk.value, new_risk.value, flagged, reply_text[:60],
    )

    messaging_service.send_telegram_message(
        chat_id=str(telegram_chat_id),
        text=reply_text,
    )

    await _broadcast_events(
        conversation=conversation,
        new_message=outbound,
        old_risk=old_risk,
    )

    return reply_text


def _build_patient_context(patient: Patient) -> str:
    parts = [f"Patient: {patient.full_name}"]
    if patient.date_of_birth:
        from datetime import date
        age = (date.today() - patient.date_of_birth).days // 365
        parts.append(f"Age: {age}")
    if patient.diagnosis:
        parts.append(f"Diagnosis: {patient.diagnosis}")
    if patient.clinical_notes:
        parts.append(f"Doctor's notes: {patient.clinical_notes}")
    return ". ".join(parts)


def _build_history_summary(
    db: Session,
    patient: Patient,
    current_conversation: Conversation,
) -> str:
    past_convs = (
        db.query(Conversation)
        .filter(
            Conversation.patient_id == patient.id,
            Conversation.id != current_conversation.id,
            Conversation.status == ConversationStatus.active,
        )
        .order_by(Conversation.created_at.desc())
        .limit(3)
        .all()
    )

    if not past_convs:
        return ""

    lines = ["Previous follow-up history (most recent first):"]
    for conv in past_convs:
        date_str = conv.created_at.strftime("%Y-%m-%d") if conv.created_at else "unknown date"
        risk_str = conv.current_risk.value.upper() if conv.current_risk else "UNKNOWN"

        patient_msgs = [
            m.content for m in conv.messages
            if m.direction == MessageDirection.inbound
        ]
        symptom_snippet = "; ".join(patient_msgs[-2:]) if patient_msgs else "no messages recorded"
        lines.append(f"- {date_str} | Risk: {risk_str} | Symptoms: {symptom_snippet[:150]}")
        if conv.risk_reason:
            lines.append(f"  Assessment: {conv.risk_reason[:100]}")

    return "\n".join(lines)


def _get_current_session_messages(
    conversation: Conversation,
    latest_inbound: Message,
) -> list[Message]:
    existing = [m for m in conversation.messages if m.id != latest_inbound.id]
    all_msgs = existing + [latest_inbound]
    return all_msgs[-6:]


def _get_or_create_active_conversation(db: Session, *, patient_id) -> Conversation:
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

    await manager.broadcast(
        WSMessagePayload(
            conversation_id=conversation.id,
            message=MessageOut.model_validate(new_message),
            current_risk=conversation.current_risk,
        ).model_dump(mode="json")
    )

    # Alert on any risk transition, not just HIGH
    if conversation.current_risk != old_risk:
        if conversation.current_risk == RiskLevel.high and old_risk != RiskLevel.high:
            await manager.broadcast(
                WSAlertPayload(conversation=list_item).model_dump(mode="json")
            )
