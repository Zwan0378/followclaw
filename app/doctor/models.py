
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, Enum as SAEnum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.sql import text
from sqlalchemy.orm import relationship
import enum

from app.core.database import Base


class UserRole(str, enum.Enum):
    clinic_admin = "clinic_admin"
    doctor       = "doctor"
    patient      = "patient"


class User(Base):
    __tablename__ = "users"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    full_name  = Column(String(120), nullable=False)
    email      = Column(String(255), nullable=False, unique=True, index=True)
    phone      = Column(String(20),  nullable=True)

    hashed_password = Column(String(255), nullable=False)

    # Multi-role: a user can be admin AND doctor simultaneously.
    # Default of [] forces explicit role assignment.
    roles = Column(
        ARRAY(SAEnum(UserRole, name="user_role", create_type=True)),
        nullable=False,
        server_default=text("ARRAY[]::user_role[]"),
    )

    is_active   = Column(Boolean, default=True,  nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    is_deleted  = Column(Boolean, default=False, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Helper — Python-side membership check
    def has_role(self, role: UserRole) -> bool:
        return role in (self.roles or [])

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email} roles={self.roles}>"


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token = Column(String(64), nullable=False, unique=True, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    is_used = Column(Boolean, default=False, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    user = relationship("User", foreign_keys=[user_id])