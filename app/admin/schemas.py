from pydantic import BaseModel, EmailStr
from uuid import UUID
from typing import Optional


class AdminSummary(BaseModel):
    active_patients:   int
    active_doctors:    int
    followups_period:  int
    platform_fee:      float
    patients_change:   float
    followups_change:  float


class DoctorRow(BaseModel):
    id:          UUID
    full_name:   str
    email:       EmailStr
    department:  Optional[str] = None
    follow_ups:  int
    efficiency:  float

    model_config = {"from_attributes": True}
