"""
Patient ↔ AI conversation models.

Design notes:
- One Patient row per Telegram chat. We use Telegram's chat_id as the
  external identity — simpler than SMS phone numbers because the bot owns
  it and can't be spoofed.
- One Conversation per patient for MVP. Each new patient message updates
  the existing conversation rather than creating a new one. Closing a
  conversation (e.g. discharge complete) flips status=closed and a future
  message would create a new Conversation.
- Risk lives on the Conversation, not on individual Messages. Risk is the
  AI's *current verdict* given everything seen so far; reassessed on every
  inbound message.
"""

import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, DateTime, Enum as SAEnum, Text, ForeignKey,
    Boolean, BigInteger, Index,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum

from app.core.database import Base


# ─────────────────────────────────────────
# Enums
# ─────────────────────────────────────────

class RiskLevel(str, enum.Enum):
    """
    Ordered low → medium → high. 'unknown' is the initial state before
    the AI has enough information to classify.
    """
    unknown = "unknown"
    low     = "low"
    medium  = "medium"
    high    = "high"


class MessageDirection(str, enum.Enum):
    """
    inbound  — patient → us (Telegram → backend)
    outbound — us → patient (backend → Telegram)
    """
    inbound  = "inbound"
    outbound = "outbound"


class ConversationStatus(str, enum.Enum):
    active = "active"   # ongoing, accepting new messages
    closed = "closed"   # discharge complete or manually closed by doctor


# ─────────────────────────────────────────
# Patient
# ─────────────────────────────────────────

class Patient(Base):
    """
    A patient who chats with the bot. We don't store identifying clinical
    data here — that goes in a Postgres-encrypted patient_records table
    later. This row is just enough to route Telegram messages and link
    them to a conversation.
    """
    __tablename__ = "patients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)

    # Telegram identifiers
    # chat_id is BigInteger because Telegram uses 64-bit signed ints
    # (and they can be negative for groups, though we only use 1:1 chats).
    telegram_chat_id  = Column(BigInteger, nullable=False, unique=True, index=True)
    telegram_username = Column(String(64),  nullable=True)   # @handle, optional

    # Display name — taken from Telegram first_name + last_name on first contact.
    full_name = Column(String(120), nullable=False)

    # Optional contact (collected later if needed)
    phone = Column(String(20),  nullable=True)

    # Soft delete — same pattern as User
    is_deleted = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    conversations = relationship("Conversation", back_populates="patient", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Patient id={self.id} name={self.full_name!r} tg_chat={self.telegram_chat_id}>"


# ─────────────────────────────────────────
# Conversation
# ─────────────────────────────────────────

class Conversation(Base):
    """
    A continuous dialog with a single patient. The doctor dashboard reads
    from this table — each row is a card on the screen. Risk fields are
    updated by the AI service after every inbound patient message.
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
    # ↑ Set to True when a doctor opens/dismisses a high-risk alert.
    #   Future: store WHO acknowledged and WHEN.

    status = Column(
        SAEnum(ConversationStatus, name="conversation_status", create_type=True),
        nullable=False,
        default=ConversationStatus.active,
    )

    # Timestamps for sorting + UI freshness indicators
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

    # Index for the most common dashboard query: high-risk active conversations,
    # most recent first.
    __table_args__ = (
        Index("ix_conversations_risk_status", "current_risk", "status"),
        Index("ix_conversations_last_message_at_desc", "last_message_at"),
    )

    def __repr__(self) -> str:
        return f"<Conversation id={self.id} risk={self.current_risk} status={self.status}>"


# ─────────────────────────────────────────
# Message
# ─────────────────────────────────────────

class Message(Base):
    """
    One line in a conversation. Audit log of every patient ↔ AI exchange.
    Stored verbatim — no edits, no soft delete (clinical record).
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
    # if a delivery dispute or audit ever happens.
    telegram_message_id = Column(String(64), nullable=True)

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    conversation = relationship("Conversation", back_populates="messages")

    def __repr__(self) -> str:
        snippet = (self.content or "")[:30]
        return f"<Message id={self.id} dir={self.direction} {snippet!r}>"
