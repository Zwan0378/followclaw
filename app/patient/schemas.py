"""Patient response schemas."""

from pydantic import BaseModel
from datetime import datetime
from uuid import UUID
from typing import Optional, List


class PatientOut(BaseModel):
    id: UUID
    telegram_chat_id: int
    telegram_username: Optional[str]
    full_name: str
    phone: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class PatientListItem(BaseModel):
    patient_id:      UUID
    full_name:       str
    current_risk:    Optional[str] = None
    program:         Optional[str] = None
    unit:            Optional[str] = None
    last_contact_at: Optional[datetime] = None
    contact_type:    Optional[str] = None


class PatientListResponse(BaseModel):
    items: List[PatientListItem]
    total: int


class PatientSummary(BaseModel):
    total:       int
    high_risk:   int
    medium_risk: int
    avg_interval: Optional[float] = None
