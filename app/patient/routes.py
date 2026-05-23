from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from uuid import UUID

from app.core.deps import DbSession, DoctorUser, AdminUser
from app.patient.schemas import (
    PatientCreate, PatientDetail, PatientListResponse, PatientSummary,
    TelegramOnboardRequest, TelegramOnboardResponse,
)
from app.patient.services import (
    create_patient, get_patient, list_patients, get_patients_summary,
    onboard_telegram, regenerate_onboarding_token,
)

router = APIRouter(prefix="/patients", tags=["Patients"])


@router.post("", response_model=PatientDetail, status_code=201)
def create_patient_route(body: PatientCreate, db: DbSession, _user: DoctorUser):
    """Register a new patient. Doctors and admins can create patients."""
    patient = create_patient(db, body)
    return _to_detail(patient)


@router.get("", response_model=PatientListResponse)
def get_patients(
    db: DbSession,
    _user: DoctorUser,
    page:  int           = Query(default=1, ge=1),
    limit: int           = Query(default=20, ge=1, le=200),
    q:     Optional[str] = Query(default=None, description="Search by name or MRN"),
):
    return list_patients(db, page=page, limit=limit, q=q)


@router.get("/summary", response_model=PatientSummary)
def get_patients_summary_route(db: DbSession, _user: DoctorUser):
    return get_patients_summary(db)


@router.get("/{patient_id}", response_model=PatientDetail)
def get_patient_route(patient_id: UUID, db: DbSession, _user: DoctorUser):
    patient = get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return _to_detail(patient)


@router.post("/{patient_id}/regenerate-token", response_model=PatientDetail)
def regenerate_token_route(patient_id: UUID, db: DbSession, _user: DoctorUser):
    """Generate a fresh QR onboarding token for a patient."""
    patient = get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    patient = regenerate_onboarding_token(db, patient)
    return _to_detail(patient)


@router.post("/onboard/telegram", response_model=TelegramOnboardResponse)
def onboard_telegram_route(body: TelegramOnboardRequest, db: DbSession):
    """
    Called by the messaging microservice when a patient sends /start <token>.
    No auth required — the token itself is the credential.
    This endpoint must be added to the PUBLIC_PATHS in middleware.
    """
    patient = onboard_telegram(db, chat_id=body.chat_id, token=body.token)
    if not patient:
        return TelegramOnboardResponse(
            ok=False,
            message="Token is invalid or expired. Please ask your doctor for a new QR code.",
        )
    return TelegramOnboardResponse(
        ok=True,
        patient_name=patient.full_name,
        message=f"Welcome {patient.full_name}! Your follow-up bot is now connected.",
    )


# ─────────────────────────────────────────
# Internal helper
# ─────────────────────────────────────────

def _to_detail(p) -> PatientDetail:
    return PatientDetail(
        id=p.id,
        full_name=p.full_name,
        date_of_birth=p.date_of_birth,
        phone=p.phone,
        medical_record_number=p.medical_record_number,
        diagnosis=p.diagnosis,
        clinical_notes=p.clinical_notes,
        assigned_doctor_id=p.assigned_doctor_id,
        telegram_chat_id=p.telegram_chat_id,
        telegram_username=p.telegram_username,
        telegram_linked=p.telegram_chat_id is not None,
        onboarding_token=p.onboarding_token,
        is_active=p.is_active,
        created_at=p.created_at,
        updated_at=p.updated_at,
    )
