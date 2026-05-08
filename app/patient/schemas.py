"""Patient response schemas."""

from pydantic import BaseModel
from datetime import datetime
from uuid import UUID
from typing import Optional


class PatientOut(BaseModel):
    id: UUID
    telegram_chat_id: int
    telegram_username: Optional[str]
    full_name: str
    phone: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
