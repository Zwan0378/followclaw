"""Patient business logic."""

import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.patient.models import Patient
from app.patient.schemas import (
    PatientCreate, PatientListItem, PatientListResponse,
    PatientSummary, PatientDetail,
)
from app.message.models import Conversation, ConversationStatus, RiskLevel

_ONBOARDING_TOKEN_EXPIRE_HOURS = 72


def create_patient(db: Session, payload: PatientCreate) -> Patient:
    """Register a new patient in the system (called by admin or doctor)."""
    patient = Patient(
        full_name=payload.full_name,
        date_of_birth=payload.date_of_birth,
        phone=payload.phone,
        medical_record_number=payload.medical_record_number,
        assigned_doctor_id=payload.assigned_doctor_id,
        diagnosis=payload.diagnosis,
        clinical_notes=payload.clinical_notes,
        # Generate onboarding token immediately so QR can be shown right away
        onboarding_token=secrets.token_urlsafe(32),
        onboarding_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=_ONBOARDING_TOKEN_EXPIRE_HOURS),
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return patient


def get_patient(db: Session, patient_id) -> Optional[Patient]:
    return (
        db.query(Patient)
        .filter(Patient.id == patient_id, Patient.is_deleted == False)  # noqa: E712
        .first()
    )


def regenerate_onboarding_token(db: Session, patient: Patient) -> Patient:
    """Generate a fresh QR token (e.g. if the old one expired)."""
    patient.onboarding_token = secrets.token_urlsafe(32)
    patient.onboarding_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=_ONBOARDING_TOKEN_EXPIRE_HOURS)
    db.commit()
    db.refresh(patient)
    return patient


def onboard_telegram(db: Session, chat_id: str, token: str) -> Optional[Patient]:
    """
    Link a patient's Telegram chat_id to their record using their QR onboarding token.
    Called by the backend when the messaging microservice forwards a /start <token> message.
    Returns the patient on success, None if the token is invalid/expired.
    """
    patient = (
        db.query(Patient)
        .filter(
            Patient.onboarding_token == token,
            Patient.is_deleted == False,  # noqa: E712
        )
        .first()
    )

    if not patient:
        return None

    # Check expiry
    if patient.onboarding_token_expires_at:
        if datetime.now(timezone.utc) > patient.onboarding_token_expires_at:
            return None  # Expired — admin must regenerate

    # Link Telegram
    patient.telegram_chat_id = int(chat_id)
    patient.onboarding_token = None  # Consume the token — one-use only
    patient.onboarding_token_expires_at = None
    db.commit()
    db.refresh(patient)
    return patient


def list_patients(
    db: Session,
    page: int = 1,
    limit: int = 20,
    q: Optional[str] = None,
) -> PatientListResponse:
    query = db.query(Patient).filter(Patient.is_deleted == False)  # noqa: E712

    if q:
        search = f"%{q.strip()}%"
        query = query.filter(Patient.full_name.ilike(search))

    total = query.count()
    patients = query.order_by(Patient.created_at.desc()).offset((page - 1) * limit).limit(limit).all()

    items = []
    for p in patients:
        latest_conv: Optional[Conversation] = (
            db.query(Conversation)
            .filter(
                Conversation.patient_id == p.id,
                Conversation.status == ConversationStatus.active,
            )
            .order_by(Conversation.last_message_at.desc().nullslast())
            .first()
        )

        items.append(PatientListItem(
            patient_id=p.id,
            full_name=p.full_name,
            current_risk=latest_conv.current_risk.value if latest_conv else None,
            diagnosis=p.diagnosis,
            last_contact_at=latest_conv.last_message_at if latest_conv else None,
            telegram_linked=p.telegram_chat_id is not None,
            contact_type="telegram" if p.telegram_chat_id else None,
        ))

    return PatientListResponse(items=items, total=total)


def get_patients_summary(db: Session) -> PatientSummary:
    total = (
        db.query(func.count(Patient.id))
        .filter(Patient.is_deleted == False)  # noqa: E712
        .scalar() or 0
    )

    by_risk = dict(
        db.query(Conversation.current_risk, func.count(Conversation.id))
        .filter(Conversation.status == ConversationStatus.active)
        .group_by(Conversation.current_risk)
        .all()
    )

    return PatientSummary(
        total=int(total),
        high_risk=int(by_risk.get(RiskLevel.high, 0)),
        medium_risk=int(by_risk.get(RiskLevel.medium, 0)),
        avg_interval=None,
    )
