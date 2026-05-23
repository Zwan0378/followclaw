"""
Message-domain routes.

/conversations/*           — REST API for the doctor dashboard
/messages/inbound/telegram — called by the messaging microservice (not Telegram directly)
/ws/doctor                 — WebSocket for real-time alerts to doctor dashboards
"""

from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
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
    MessageOut,
)
from app.message.services import handle_inbound_message


log = logging.getLogger(__name__)


# ═════════════════════════════════════════════════════════════════
# Inbound message webhook — called by messaging microservice
# ═════════════════════════════════════════════════════════════════

inbound_router = APIRouter(prefix="/messages", tags=["Messages"])


class InboundTelegramMessage(BaseModel):
    chat_id: int
    text:    str


@inbound_router.post("/inbound/telegram", include_in_schema=True)
async def inbound_telegram(body: InboundTelegramMessage, db: DbSession):
    """
    Receive an inbound patient message forwarded by the messaging microservice.
    The messaging service handles Telegram — this endpoint handles the triage pipeline.
    No auth: this is an internal service-to-service endpoint on the Docker network.
    """
    await handle_inbound_message(
        db,
        telegram_chat_id=body.chat_id,
        text=body.text,
    )
    return {"ok": True}


# ═════════════════════════════════════════════════════════════════
# REST router — /conversations/*
# ═════════════════════════════════════════════════════════════════

router = APIRouter(prefix="/conversations", tags=["Conversations"])


@router.get("", response_model=List[ConversationListItem])
def list_conversations(
    db: DbSession,
    _user: DoctorUser,
    risk:          Optional[RiskLevel]           = Query(default=None),
    status_filter: Optional[ConversationStatus]  = Query(default=None, alias="status"),
    only_unack:    bool                          = Query(default=False),
    limit:         int                           = Query(default=50, ge=1, le=200),
):
    q = db.query(Conversation)
    if risk is not None:
        q = q.filter(Conversation.current_risk == risk)
    if status_filter is not None:
        q = q.filter(Conversation.status == status_filter)
    if only_unack:
        q = q.filter(Conversation.is_acknowledged == False)  # noqa: E712

    rows = q.order_by(
        Conversation.last_message_at.desc().nullslast(),
        Conversation.created_at.desc(),
    ).limit(limit).all()

    return [_conv_list_item(c) for c in rows]


@router.get("/summary", response_model=DashboardSummary)
def dashboard_summary(db: DbSession, _user: DoctorUser):
    total_patients = db.query(func.count(Patient.id)).filter(
        Patient.is_deleted == False  # noqa: E712
    ).scalar() or 0

    active_count = db.query(Conversation).filter(
        Conversation.status == ConversationStatus.active
    ).count()

    by_risk = dict(
        db.query(Conversation.current_risk, func.count(Conversation.id))
        .filter(Conversation.status == ConversationStatus.active)
        .group_by(Conversation.current_risk)
        .all()
    )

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
        total_patients=int(total_patients),
        active_conversations=active_count,
        high_risk_count=int(by_risk.get(RiskLevel.high, 0)),
        medium_risk_count=int(by_risk.get(RiskLevel.medium, 0)),
        low_risk_count=int(by_risk.get(RiskLevel.low, 0)),
        unacknowledged_high_risk=int(unack_high),
    )


@router.get("/{conversation_id}", response_model=ConversationDetail)
def conversation_detail(conversation_id: UUID, db: DbSession, _user: DoctorUser):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return _conv_detail(conv)


@router.post("/{conversation_id}/ack", response_model=ConversationListItem)
def acknowledge(conversation_id: UUID, db: DbSession, _user: DoctorUser):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    conv.is_acknowledged = True
    db.commit()
    db.refresh(conv)
    return _conv_list_item(conv)


# ─────────────────────────────────────────
# Demo simulate — inject message without Telegram
# ─────────────────────────────────────────

class SimulateRequest(BaseModel):
    chat_id:  int
    text:     str


@router.post("/simulate", response_model=ConversationDetail)
async def simulate_inbound(body: SimulateRequest, db: DbSession, _user: DoctorUser):
    """
    Simulate an inbound patient message without going through Telegram.
    Useful for demos and testing. Requires an existing patient with this chat_id.
    """
    await handle_inbound_message(
        db,
        telegram_chat_id=body.chat_id,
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
    return _conv_detail(conv)


# ═════════════════════════════════════════════════════════════════
# WebSocket — /ws/doctor
# ═════════════════════════════════════════════════════════════════

ws_router = APIRouter(tags=["WebSocket"])


@ws_router.websocket("/ws/doctor")
async def doctor_socket(ws: WebSocket) -> None:
    await manager.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(ws)
    except Exception as e:
        log.warning("WS error: %s", e)
        manager.disconnect(ws)


# ─────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────

def _conv_list_item(c: Conversation) -> ConversationListItem:
    return ConversationListItem(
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


def _conv_detail(c: Conversation) -> ConversationDetail:
    return ConversationDetail(
        id=c.id,
        patient=PatientOut.model_validate(c.patient),
        current_risk=c.current_risk,
        risk_reason=c.risk_reason,
        status=c.status,
        is_acknowledged=c.is_acknowledged,
        last_message_at=c.last_message_at,
        last_assessed_at=c.last_assessed_at,
        created_at=c.created_at,
        messages=[MessageOut.model_validate(m) for m in c.messages],
    )
