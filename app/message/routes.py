"""
Message-domain routes.

Exposes:
  /conversations/*       — REST API for the doctor dashboard
  /ws/doctor             — WebSocket for real-time alerts

Even though teammate's structure.md only lists routes.py for the
message module, both the conversation HTTP API and the WebSocket
endpoint live here because they all return message-domain data.

URLs are unchanged from before the refactor — frontend doesn't change.
"""

from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlalchemy import func
from typing import Optional, List
from uuid import UUID
import logging

from app.core.deps import DbSession, DoctorUser
from app.core.websocket import manager

from app.patient.models import Patient
from app.patient.schemas import PatientOut
from app.message.models import Conversation, RiskLevel, ConversationStatus
from app.message.schemas import (
    ConversationListItem, ConversationDetail, DashboardSummary,
    MessageOut, SimulateRequest,
)
from app.message.services import handle_inbound_message


log = logging.getLogger(__name__)


# ═════════════════════════════════════════════════════════════════
# REST router — /conversations/*
# ═════════════════════════════════════════════════════════════════

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("", response_model=List[ConversationListItem])
def list_conversations(
    db: DbSession,
    _user: DoctorUser,
    risk:           Optional[RiskLevel] = Query(default=None, description="Filter by risk level"),
    status_filter:  Optional[ConversationStatus] = Query(default=None, alias="status"),
    only_unack:     bool = Query(default=False, description="Only unacknowledged"),
    limit:          int  = Query(default=50, ge=1, le=200),
):
    """List conversations newest first. Designed for the dashboard."""
    q = db.query(Conversation)

    if risk is not None:
        q = q.filter(Conversation.current_risk == risk)
    if status_filter is not None:
        q = q.filter(Conversation.status == status_filter)
    if only_unack:
        q = q.filter(Conversation.is_acknowledged == False)  # noqa: E712

    q = q.order_by(
        Conversation.last_message_at.desc().nullslast(),
        Conversation.created_at.desc(),
    ).limit(limit)

    rows = q.all()

    return [
        ConversationListItem(
            id=c.id,
            patient=PatientOut.model_validate(c.patient),
            current_risk=c.current_risk,
            risk_reason=c.risk_reason,
            status=c.status,
            is_acknowledged=c.is_acknowledged,
            last_message_at=c.last_message_at,
            last_assessed_at=c.last_assessed_at,
            created_at=c.created_at,
            message_count=len(c.messages),
        )
        for c in rows
    ]


@router.get("/summary", response_model=DashboardSummary)
def dashboard_summary(
    db: DbSession,
    _user: DoctorUser,
):
    """KPI numbers for the dashboard cards."""
    total_patients = db.query(func.count(Patient.id)).filter(
        Patient.is_deleted == False  # noqa: E712
    ).scalar() or 0

    active_conv_q = db.query(Conversation).filter(
        Conversation.status == ConversationStatus.active
    )
    active_count = active_conv_q.count()

    by_risk = dict(
        db.query(Conversation.current_risk, func.count(Conversation.id))
        .filter(Conversation.status == ConversationStatus.active)
        .group_by(Conversation.current_risk)
        .all()
    )
    high   = int(by_risk.get(RiskLevel.high, 0))
    medium = int(by_risk.get(RiskLevel.medium, 0))
    low    = int(by_risk.get(RiskLevel.low, 0))

    unack_high = (
        db.query(func.count(Conversation.id))
        .filter(
            Conversation.current_risk == RiskLevel.high,
            Conversation.is_acknowledged == False,  # noqa: E712
            Conversation.status == ConversationStatus.active,
        )
        .scalar() or 0
    )

    return DashboardSummary(
        total_patients=total_patients,
        active_conversations=active_count,
        high_risk_count=high,
        medium_risk_count=medium,
        low_risk_count=low,
        unacknowledged_high_risk=int(unack_high),
    )


@router.get("/{conversation_id}", response_model=ConversationDetail)
def conversation_detail(
    conversation_id: UUID,
    db: DbSession,
    _user: DoctorUser,
):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return ConversationDetail(
        id=conv.id,
        patient=PatientOut.model_validate(conv.patient),
        current_risk=conv.current_risk,
        risk_reason=conv.risk_reason,
        status=conv.status,
        is_acknowledged=conv.is_acknowledged,
        last_message_at=conv.last_message_at,
        last_assessed_at=conv.last_assessed_at,
        created_at=conv.created_at,
        messages=[MessageOut.model_validate(m) for m in conv.messages],
    )


@router.post("/{conversation_id}/ack", response_model=ConversationListItem)
def acknowledge(
    conversation_id: UUID,
    db: DbSession,
    _user: DoctorUser,
):
    """Mark a (typically high-risk) conversation as seen by a doctor."""
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    conv.is_acknowledged = True
    db.commit()
    db.refresh(conv)

    return ConversationListItem(
        id=conv.id,
        patient=PatientOut.model_validate(conv.patient),
        current_risk=conv.current_risk,
        risk_reason=conv.risk_reason,
        status=conv.status,
        is_acknowledged=conv.is_acknowledged,
        last_message_at=conv.last_message_at,
        last_assessed_at=conv.last_assessed_at,
        created_at=conv.created_at,
        message_count=len(conv.messages),
    )


# ─────────────────────────────────────────
# Demo helper — inject a message without Telegram
# ─────────────────────────────────────────

@router.post("/simulate", response_model=ConversationDetail)
async def simulate_inbound(
    body: SimulateRequest,
    db: DbSession,
    _user: DoctorUser,
):
    """
    Inject a message as if it came from Telegram. Useful when:
      - You're on a plane / no Telegram access
      - You want to script a deterministic demo
      - You're debugging the AI without burning Telegram updates
    """
    await handle_inbound_message(
        db,
        telegram_chat_id=body.chat_id,
        telegram_username=body.username,
        full_name=body.full_name,
        text=body.text,
    )

    conv = (
        db.query(Conversation)
        .join(Patient, Patient.id == Conversation.patient_id)
        .filter(Patient.telegram_chat_id == body.chat_id)
        .order_by(Conversation.created_at.desc())
        .first()
    )
    if not conv:
        raise HTTPException(status_code=500, detail="Conversation not created")

    return ConversationDetail(
        id=conv.id,
        patient=PatientOut.model_validate(conv.patient),
        current_risk=conv.current_risk,
        risk_reason=conv.risk_reason,
        status=conv.status,
        is_acknowledged=conv.is_acknowledged,
        last_message_at=conv.last_message_at,
        last_assessed_at=conv.last_assessed_at,
        created_at=conv.created_at,
        messages=[MessageOut.model_validate(m) for m in conv.messages],
    )


# ═════════════════════════════════════════════════════════════════
# WebSocket router — /ws/doctor
# ═════════════════════════════════════════════════════════════════

ws_router = APIRouter(tags=["websocket"])


@ws_router.websocket("/ws/doctor")
async def doctor_socket(ws: WebSocket) -> None:
    """
    Real-time event stream for doctor dashboards.

    Server pushes:
      - {"type": "high_risk_alert", "conversation": {...}}
      - {"type": "new_message",     "conversation_id": "...", ...}

    For MVP this endpoint is OPEN — no token required. Trade-off:
    anyone on localhost can subscribe. For production, validate a JWT
    from the query string before accepting.
    """
    await manager.connect(ws)
    try:
        while True:
            msg = await ws.receive_text()
            log.debug("WS recv (ignored): %s", msg[:80])
    except WebSocketDisconnect:
        manager.disconnect(ws)
    except Exception as e:
        log.warning("WS error: %s", e)
        manager.disconnect(ws)
