"""
Patient model — represents an actual patient who chats with the bot.

We don't store identifying clinical data here — that goes in a future
Postgres-encrypted patient_records table. This row is just enough to
route Telegram messages and link them to a conversation.
"""

import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, Boolean, BigInteger
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class Patient(Base):
    __tablename__ = "patients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)

    # Telegram identifiers
    # chat_id is BigInteger because Telegram uses 64-bit signed ints.
    telegram_chat_id  = Column(BigInteger, nullable=False, unique=True, index=True)
    telegram_username = Column(String(64),  nullable=True)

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
    # String reference to "Conversation" (lives in app.message.models) —
    # SQLAlchemy resolves at mapper-config time after both modules import.
    conversations = relationship("Conversation", back_populates="patient", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Patient id={self.id} name={self.full_name!r} tg_chat={self.telegram_chat_id}>"
