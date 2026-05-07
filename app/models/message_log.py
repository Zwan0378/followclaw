import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, Enum as SAEnum, Text, ForeignKey, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum

from app.core.database import Base


class MessageChannel(str, enum.Enum):
    sms      = "sms"
    email    = "email"
    push     = "push"
    telegram = "telegram"   # ← NEW: channel for Telegram bot delivery
    whatsapp = "whatsapp"   # ← NEW: reserved for future Twilio integration


class MessageStatus(str, enum.Enum):
    queued    = "queued"     # created, not yet sent
    sent      = "sent"       # dispatched (or logged in MVP)
    failed    = "failed"     # dispatch failed after retries
    delivered = "delivered"  # confirmed delivery (Twilio webhook, future)


class MessageType(str, enum.Enum):
    followup_reminder  = "followup_reminder"   # scheduled follow-up ping
    escalation_alert   = "escalation_alert"    # doctor notified of HIGH triage
    welcome            = "welcome"             # onboarding message
    manual             = "manual"              # sent manually by staff
    ai_reply           = "ai_reply"            # ← NEW: AI-generated patient reply


class MessageLog(Base):
    __tablename__ = "message_logs"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    # Who received it
    # FK to patients table — nullable for now, added properly next session
    patient_id = Column(UUID(as_uuid=True), nullable=True, index=True)

    # Who triggered it — staff user or None for system-generated
    sent_by_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Message content
    channel      = Column(SAEnum(MessageChannel, name="message_channel", create_type=True), nullable=False)
    message_type = Column(SAEnum(MessageType,    name="message_type",    create_type=True), nullable=False)
    status       = Column(SAEnum(MessageStatus,  name="message_status",  create_type=True), nullable=False, default=MessageStatus.queued)

    # The actual content sent — stored for audit
    subject = Column(String(255), nullable=True)   # email subject
    body    = Column(Text,        nullable=False)

    # Recipient contact used at send time
    # Stored separately from patient record — patient may change contact
    # details later, but we need to know what we actually sent to
    recipient_contact = Column(String(255), nullable=False)

    # External provider reference (Twilio SID, SendGrid ID, Telegram message_id, etc.)
    provider_ref = Column(String(255), nullable=True)

    # Error detail if status=failed
    error_detail = Column(Text, nullable=True)

    # Retry tracking
    retry_count = Column(String(10), nullable=False, default="0")

    # Soft delete
    is_deleted = Column(Boolean, default=False, nullable=False)

    # Timestamps
    created_at  = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    sent_at     = Column(DateTime(timezone=True), nullable=True)   # set when status → sent
    delivered_at = Column(DateTime(timezone=True), nullable=True)  # set by webhook (future)

    # Relationships
    sent_by = relationship("User", foreign_keys=[sent_by_id])

    def __repr__(self) -> str:
        return (
            f"<MessageLog id={self.id} "
            f"channel={self.channel} "
            f"status={self.status}>"
        )
