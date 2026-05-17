"""
Admin routes — /admin/*

Requires clinic_admin role on all endpoints.
"""

from fastapi import APIRouter
from sqlalchemy import func
from typing import List

from app.core.deps import DbSession, AdminUser
from app.admin.schemas import AdminSummary, DoctorRow
from app.doctor.models import User, UserRole
from app.patient.models import Patient
from app.message.models import Conversation, ConversationStatus


router = APIRouter(prefix="/admin", tags=["Admin"])

# Platform fee is a fixed configuration value for the MVP.
_PLATFORM_FEE = 0.0


@router.get("/summary", response_model=AdminSummary)
def admin_summary(db: DbSession, _user: AdminUser):
    """KPI cards for the admin dashboard."""
    active_patients = (
        db.query(func.count(Patient.id))
        .filter(Patient.is_deleted == False)  # noqa: E712
        .scalar() or 0
    )

    # Count users who hold the doctor role (clinic_admins with doctor role included)
    all_users = db.query(User).filter(User.is_active == True, User.is_deleted == False).all()  # noqa: E712
    active_doctors = sum(
        1 for u in all_users if UserRole.doctor in (u.roles or [])
    )

    # Follow-ups = active conversations (proxy metric for MVP)
    followups_period = (
        db.query(func.count(Conversation.id))
        .filter(Conversation.status == ConversationStatus.active)
        .scalar() or 0
    )

    return AdminSummary(
        active_patients=int(active_patients),
        active_doctors=active_doctors,
        followups_period=int(followups_period),
        platform_fee=_PLATFORM_FEE,
        # Change metrics require historical snapshots; returning 0 until implemented
        patients_change=0.0,
        followups_change=0.0,
    )


@router.get("/doctors", response_model=List[DoctorRow])
def list_doctors(db: DbSession, _user: AdminUser):
    """
    All users with the doctor role, ordered by acknowledged conversation count desc.

    Note: follow_ups counts conversations acknowledged system-wide, not per-doctor,
    because conversations are not yet assigned to individual doctors.
    """
    users = (
        db.query(User)
        .filter(User.is_active == True, User.is_deleted == False)  # noqa: E712
        .all()
    )
    doctors = [u for u in users if UserRole.doctor in (u.roles or [])]

    total_acknowledged = (
        db.query(func.count(Conversation.id))
        .filter(Conversation.is_acknowledged == True)  # noqa: E712
        .scalar() or 0
    )
    total_convs = (
        db.query(func.count(Conversation.id))
        .scalar() or 0
    )

    # Distribute evenly across doctors until per-doctor assignment is added
    n = len(doctors) or 1
    per_doctor_followups = int(total_acknowledged // n)
    efficiency = round((total_acknowledged / total_convs * 100), 1) if total_convs else 0.0

    rows = [
        DoctorRow(
            id=u.id,
            full_name=u.full_name,
            email=u.email,
            department=None,
            follow_ups=per_doctor_followups,
            efficiency=efficiency,
        )
        for u in doctors
    ]

    rows.sort(key=lambda r: r.follow_ups, reverse=True)
    return rows
