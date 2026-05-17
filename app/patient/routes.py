from fastapi import APIRouter, Query
from typing import Optional

from app.core.deps import DbSession, DoctorUser
from app.patient.schemas import PatientListResponse, PatientSummary
from app.patient.services import list_patients, get_patients_summary


router = APIRouter(prefix="/patients", tags=["Patients"])


@router.get("", response_model=PatientListResponse)
def get_patients(
    db: DbSession,
    _user: DoctorUser,
    page:  int            = Query(default=1, ge=1),
    limit: int            = Query(default=20, ge=1, le=200),
    q:     Optional[str]  = Query(default=None, description="Search by patient name"),
):
    """Paginated patient list with optional name search."""
    return list_patients(db, page=page, limit=limit, q=q)


@router.get("/summary", response_model=PatientSummary)
def get_patients_summary_route(
    db: DbSession,
    _user: DoctorUser,
):
    """Aggregate patient risk counts for the PatientDatabase view."""
    return get_patients_summary(db)
