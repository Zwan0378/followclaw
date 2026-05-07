"""
Pydantic schemas for the doctor dashboard API.
Mirrors the SQLAlchemy models in app/models/conversation.py but with
HTTP-safe types (str, datetime, no relationships).
"""

from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID
from typing import List, Optional

from app.models.conversation import RiskLevel, MessageDirection, ConversationStatus


# ─────────────────────────────────────────
# Patient
# ─────────────────────────────────────────

class PatientOut(BaseModel):
    id: UUID
    telegram_chat_id: int
    telegram_username: Optional[str]
    full_name: str
    phone: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────
# Message
# ─────────────────────────────────────────

class MessageOut(BaseModel):
    id: UUID
    conversation_id: UUID
    direction: MessageDirection
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────
# Conversation
# ─────────────────────────────────────────

class ConversationListItem(BaseModel):
    """
    Compact row for the dashboard list — does NOT include full message history.
    Use ConversationDetail for the drill-down view.
    """
    id: UUID
    patient: PatientOut
    current_risk: RiskLevel
    risk_reason: Optional[str]
    status: ConversationStatus
    is_acknowledged: bool
    last_message_at: Optional[datetime]
    last_assessed_at: Optional[datetime]
    created_at: datetime
    message_count: int = 0

    model_config = {"from_attributes": True}


class ConversationDetail(BaseModel):
    """
    Full conversation view — includes the message history.
    Used when a doctor clicks into a specific patient.
    """
    id: UUID
    patient: PatientOut
    current_risk: RiskLevel
    risk_reason: Optional[str]
    status: ConversationStatus
    is_acknowledged: bool
    last_message_at: Optional[datetime]
    last_assessed_at: Optional[datetime]
    created_at: datetime
    messages: List[MessageOut]

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────
# Dashboard summary (KPI cards)
# ─────────────────────────────────────────

class DashboardSummary(BaseModel):
    total_patients:    int
    active_conversations: int
    high_risk_count:   int
    medium_risk_count: int
    low_risk_count:    int
    unacknowledged_high_risk: int


# ─────────────────────────────────────────
# WebSocket payloads (the shape pushed to /ws/doctor)
# ─────────────────────────────────────────

class WSAlertPayload(BaseModel):
    """
    Sent to all connected doctor clients when a conversation's risk
    transitions to HIGH (or when a new HIGH conversation is created).
    """
    type: str = Field(default="high_risk_alert")
    conversation: ConversationListItem


class WSMessagePayload(BaseModel):
    """
    Sent on every new message (inbound or outbound) so dashboards stay
    in sync without polling. UI can use this for in-place updates.
    """
    type: str = Field(default="new_message")
    conversation_id: UUID
    message: MessageOut
    current_risk: RiskLevel
