import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
import enum

from app.core.database import Base


# --- Role enum ---
# Stored as a native Postgres ENUM type for data integrity.
# clinic_admin  — manages clinic, can see all patients, create users
# doctor        — can view/discharge patients, see follow-up results
# patient       — future: portal login to submit responses
class UserRole(str, enum.Enum):
    clinic_admin = "clinic_admin"
    doctor       = "doctor"
    patient      = "patient"


class User(Base):
    __tablename__ = "users"

    # UUID primary key — avoids sequential ID enumeration attacks
    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    # Identity
    full_name  = Column(String(120), nullable=False)
    email      = Column(String(255), nullable=False, unique=True, index=True)
    phone      = Column(String(20),  nullable=True)

    # Auth
    hashed_password = Column(String(255), nullable=False)

    # Role — single role per user for MVP
    # Multi-role via a junction table comes later if needed
    role = Column(
        SAEnum(UserRole, name="user_role", create_type=True),
        nullable=False,
        default=UserRole.doctor,
    )

    # State
    is_active  = Column(Boolean, default=True,  nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)

    # Soft delete — we never hard-delete users in a clinical system
    is_deleted = Column(Boolean, default=False, nullable=False)

    # Clinic association — FK added in next session when Clinic model exists
    # clinic_id = Column(UUID(as_uuid=True), ForeignKey("clinics.id"), nullable=True)

    # Timestamps — always UTC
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

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email} role={self.role}>"