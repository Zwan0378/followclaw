import uuid
import enum
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, Enum as SAEnum, ForeignKey, Boolean
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.doctor.models import UserRole


class InvitationStatus(str, enum.Enum):
    pending  = "pending"
    used     = "used"
    expired  = "expired"
    revoked  = "revoked"


class Invitation(Base):
    __tablename__ = "invitations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)

    code = Column(String(16), nullable=False, unique=True, index=True)

    # Roles that will be assigned to whoever redeems this code
    roles = Column(
        ARRAY(SAEnum(UserRole, name="user_role", create_type=False)),
        nullable=False,
    )

    # If set, only this email address may redeem the code
    invitee_email = Column(String(255), nullable=True)

    status = Column(
        SAEnum(InvitationStatus, name="invitation_status", create_type=True),
        nullable=False,
        default=InvitationStatus.pending,
    )

    created_by_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    used_at = Column(DateTime(timezone=True), nullable=True)

    created_by = relationship("User", foreign_keys=[created_by_id])

    def __repr__(self) -> str:
        return f"<Invitation code={self.code} status={self.status}>"
