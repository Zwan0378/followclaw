"""
Schemas for the doctor dashboard API and WebSocket events.

NOTE: Teammate's structure.md doesn't list message/schemas.py, but our
implementation needs distinct request/response shapes for the dashboard.
Without this file the routes can't return typed data.
"""

from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID
from typing import List, Optional

from app.message.models import RiskLevel, ConversationStatus, MessageDirection
from app.patient.schemas import PatientOut


# ─────────────────────────────────────────
# Single message
# ─────────────────────────────────────────

class MessageOut(BaseModel):
    id: UUID
    conversation_id: UUID
    direction: MessageDirection
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────
# Conversation list / detail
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
    """Pushed when a conversation transitions to HIGH risk."""
    type: str = Field(default="high_risk_alert")
    conversation: ConversationListItem


class WSMessagePayload(BaseModel):
    """Pushed on every new message so dashboards stay in sync."""
    type: str = Field(default="new_message")
    conversation_id: UUID
    message: MessageOut
    current_risk: RiskLevel


# ─────────────────────────────────────────
# Demo helper
# ─────────────────────────────────────────

class SimulateRequest(BaseModel):
    """Body for POST /conversations/simulate (demo helper)."""
    chat_id:   int
    full_name: str = "Demo Patient"
    username:  Optional[str] = None
    text:      str
