from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from uuid import UUID
from typing import List, Optional

from app.doctor.models import UserRole
from app.invitation.models import InvitationStatus


class InvitationCreate(BaseModel):
    roles: List[UserRole] = Field(..., min_length=1)
    invitee_email: Optional[EmailStr] = None


class InvitationOut(BaseModel):
    id: UUID
    code: str
    roles: List[UserRole]
    invitee_email: Optional[str]
    created_at: datetime
    status: InvitationStatus

    model_config = {"from_attributes": True}
