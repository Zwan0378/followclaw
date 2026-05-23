"""Patient schemas."""

from pydantic import BaseModel, Field
from datetime import datetime, date
from uuid import UUID
from typing import Optional, List


class PatientCreate(BaseModel):
    """Used by admin/doctor to register a new patient in the system."""
    full_name:             str            = Field(..., min_length=2, max_length=120)
    date_of_birth:         Optional[date] = None
    phone:                 Optional[str]  = None
    medical_record_number: Optional[str]  = None
    assigned_doctor_id:    Optional[UUID] = None
    diagnosis:             Optional[str]  = None
    clinical_notes:        Optional[str]  = None


class PatientOut(BaseModel):
    id:                    UUID
    full_name:             str
    date_of_birth:         Optional[date]     = None
    phone:                 Optional[str]      = None
    medical_record_number: Optional[str]      = None
    telegram_chat_id:      Optional[int]      = None
    telegram_username:     Optional[str]      = None
    is_active:             bool
    created_at:            datetime

    model_config = {"from_attributes": True}


class PatientDetail(BaseModel):
    """Full patient detail including clinical fields and onboarding status."""
    id:                    UUID
    full_name:             str
    date_of_birth:         Optional[date]     = None
    phone:                 Optional[str]      = None
    medical_record_number: Optional[str]      = None
    diagnosis:             Optional[str]      = None
    clinical_notes:        Optional[str]      = None
    assigned_doctor_id:    Optional[UUID]     = None
    telegram_chat_id:      Optional[int]      = None
    telegram_username:     Optional[str]      = None
    telegram_linked:       bool               = False
    onboarding_token:      Optional[str]      = None   # shown to admin for QR generation
    is_active:             bool
    created_at:            datetime
    updated_at:            datetime

    model_config = {"from_attributes": True}


class PatientListItem(BaseModel):
    patient_id:      UUID
    full_name:       str
    current_risk:    Optional[str]      = None
    diagnosis:       Optional[str]      = None
    last_contact_at: Optional[datetime] = None
    telegram_linked: bool               = False
    contact_type:    Optional[str]      = None


class PatientListResponse(BaseModel):
    items: List[PatientListItem]
    total: int


class PatientSummary(BaseModel):
    total:        int
    high_risk:    int
    medium_risk:  int
    avg_interval: Optional[float] = None


class TelegramOnboardRequest(BaseModel):
    """Sent by the messaging microservice when a patient scans their QR code."""
    chat_id: str
    token:   str


class TelegramOnboardResponse(BaseModel):
    ok:           bool
    patient_name: Optional[str] = None
    message:      str
