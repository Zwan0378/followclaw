"""
Message-related models.

Three groups of types live here:

  1. Conversation (+ RiskLevel, ConversationStatus enums)
     A continuous dialog with a single patient. The doctor dashboard
     reads from this — each row is a card on the screen. Risk fields
     are updated by the AI service after every inbound patient message.

  2. Message (+ MessageDirection enum)
     One line in a conversation. Audit log of every patient ↔ AI
     exchange. Stored verbatim — no edits, no soft delete (clinical
     record). Has FKs to Patient (via conversations) and Doctor (none
     direct yet — doctors interact through the dashboard, not chat).

  3. MessageLog (+ MessageChannel, MessageStatus, MessageType enums)
     Audit trail of OUTBOUND notifications sent BY the system to staff
     (e.g. "patient X just hit HIGH risk" emails). Distinct from
     Message, which is the in-app conversation thread.

Why are these in one file? Because Conversation and Message are tightly
coupled (parent/child) and always imported together. MessageLog is a
sibling concept — also a "message" but in a different audit trail —
and putting it elsewhere would split the message domain.
"""

import uuid
import enum
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, DateTime, Enum as SAEnum, Text, ForeignKey, Boolean, Index,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


# ═════════════════════════════════════════════════════════════════
# 1. Conversation
# ═════════════════════════════════════════════════════════════════

class RiskLevel(str, enum.Enum):
    """
    Ordered low → medium → high. 'unknown' is the initial state before
    the AI has enough information to classify.
    """
    unknown = "unknown"
    low     = "low"
    medium  = "medium"
    high    = "high"


class ConversationStatus(str, enum.Enum):
    active = "active"   # ongoing, accepting new messages
    closed = "closed"   # discharge complete or manually closed by doctor


class Conversation(Base):
    """
    A continuous dialog with a single patient. For MVP, one active
    conversation per patient. Risk lives here, not on Messages —
    risk is the AI's *current verdict* given everything seen so far,
    reassessed on every inbound message.
    """
    __tablename__ = "conversations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)

    patient_id = Column(
        UUID(as_uuid=True),
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Current AI assessment — updated on each inbound message
    current_risk = Column(
        SAEnum(RiskLevel, name="risk_level", create_type=True),
        nullable=False,
        default=RiskLevel.unknown,
    )
    risk_reason = Column(Text, nullable=True)   # AI's 1-sentence justification

    # Doctor workflow flags
    is_acknowledged = Column(Boolean, default=False, nullable=False)

    status = Column(
        SAEnum(ConversationStatus, name="conversation_status", create_type=True),
        nullable=False,
        default=ConversationStatus.active,
    )

    last_message_at  = Column(DateTime(timezone=True), nullable=True)
    last_assessed_at = Column(DateTime(timezone=True), nullable=True)
    created_at       = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    patient  = relationship("Patient",  back_populates="conversations")
    messages = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
    )

    __table_args__ = (
        Index("ix_conversations_risk_status", "current_risk", "status"),
        Index("ix_conversations_last_message_at_desc", "last_message_at"),
    )

    def __repr__(self) -> str:
        return f"<Conversation id={self.id} risk={self.current_risk} status={self.status}>"


# ═════════════════════════════════════════════════════════════════
# 2. Message (patient ↔ AI dialogue)
# ═════════════════════════════════════════════════════════════════

class MessageDirection(str, enum.Enum):
    """
    inbound  — patient → us (Telegram → backend)
    outbound — us → patient (backend → Telegram)
    """
    inbound  = "inbound"
    outbound = "outbound"


class Message(Base):
    """
    One line in a conversation. Audit log of every patient ↔ AI exchange.
    """
    __tablename__ = "messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)

    conversation_id = Column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    direction = Column(
        SAEnum(MessageDirection, name="message_direction", create_type=True),
        nullable=False,
    )

    content = Column(Text, nullable=False)

    # Telegram's own message id — kept for tracing back to the source
    telegram_message_id = Column(String(64), nullable=True)

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    conversation = relationship("Conversation", back_populates="messages")

    def __repr__(self) -> str:
        snippet = (self.content or "")[:30]
        return f"<Message id={self.id} dir={self.direction} {snippet!r}>"


# ═════════════════════════════════════════════════════════════════
# 3. Outbound notifications log
# ═════════════════════════════════════════════════════════════════

class MessageChannel(str, enum.Enum):
    sms      = "sms"
    email    = "email"
    push     = "push"
    telegram = "telegram"
    whatsapp = "whatsapp"   # Reserved for future Twilio integration


class MessageStatus(str, enum.Enum):
    queued    = "queued"
    sent      = "sent"
    failed    = "failed"
    delivered = "delivered"


class MessageType(str, enum.Enum):
    followup_reminder  = "followup_reminder"
    escalation_alert   = "escalation_alert"
    welcome            = "welcome"
    manual             = "manual"
    ai_reply           = "ai_reply"


class MessageLog(Base):
    """
    Audit trail of outbound communications sent BY the system to staff
    (e.g. notify a doctor that a patient hit HIGH risk).

    Distinct from Message (which is the patient ↔ AI conversation).
    """
    __tablename__ = "message_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)

    patient_id = Column(UUID(as_uuid=True), nullable=True, index=True)

    sent_by_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    channel      = Column(SAEnum(MessageChannel, name="message_channel", create_type=True), nullable=False)
    message_type = Column(SAEnum(MessageType,    name="message_type",    create_type=True), nullable=False)
    status       = Column(SAEnum(MessageStatus,  name="message_status",  create_type=True), nullable=False, default=MessageStatus.queued)

    subject = Column(String(255), nullable=True)
    body    = Column(Text,        nullable=False)

    recipient_contact = Column(String(255), nullable=False)
    provider_ref      = Column(String(255), nullable=True)
    error_detail      = Column(Text, nullable=True)
    retry_count       = Column(String(10), nullable=False, default="0")
    is_deleted        = Column(Boolean, default=False, nullable=False)

    created_at   = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    sent_at      = Column(DateTime(timezone=True), nullable=True)
    delivered_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships — User lives in app.doctor.models
    sent_by = relationship("User", foreign_keys=[sent_by_id])

    def __repr__(self) -> str:
        return (
            f"<MessageLog id={self.id} "
            f"channel={self.channel} "
            f"status={self.status}>"
        )
