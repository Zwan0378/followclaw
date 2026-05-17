"""Patient business logic."""

from typing import Optional, Tuple, List
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.patient.models import Patient
from app.patient.schemas import PatientListItem, PatientListResponse, PatientSummary
from app.message.models import Conversation, ConversationStatus, RiskLevel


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

    items: List[PatientListItem] = []
    for p in patients:
        # Latest active conversation drives risk and last contact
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
            program=None,
            unit=None,
            last_contact_at=latest_conv.last_message_at if latest_conv else None,
            contact_type="telegram",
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

    high   = int(by_risk.get(RiskLevel.high, 0))
    medium = int(by_risk.get(RiskLevel.medium, 0))

    return PatientSummary(
        total=int(total),
        high_risk=high,
        medium_risk=medium,
        avg_interval=None,
    )
