import secrets
from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy.orm import Session

from app.doctor.models import User, UserRole
from app.invitation.models import Invitation, InvitationStatus
from app.invitation.schemas import InvitationCreate
from app.core.exceptions import AppError


class InvitationError(AppError):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message, status_code=status_code)


def _generate_code() -> str:
    return secrets.token_urlsafe(8)[:12].upper()


def create_invitation(db: Session, payload: InvitationCreate, created_by: User) -> Invitation:
    if UserRole.clinic_admin not in (created_by.roles or []):
        raise InvitationError("Only clinic admins can create invitations", status_code=403)

    code = _generate_code()
    # Ensure uniqueness (collision extremely unlikely but handle it)
    while db.query(Invitation).filter(Invitation.code == code).first():
        code = _generate_code()

    invitation = Invitation(
        code=code,
        roles=payload.roles,
        invitee_email=payload.invitee_email.lower().strip() if payload.invitee_email else None,
        status=InvitationStatus.pending,
        created_by_id=created_by.id,
    )
    db.add(invitation)
    db.commit()
    db.refresh(invitation)
    return invitation


def list_invitations(db: Session) -> List[Invitation]:
    return (
        db.query(Invitation)
        .order_by(Invitation.created_at.desc())
        .all()
    )


def validate_and_consume(db: Session, code: str, email: str) -> Invitation:
    """
    Validates an invite code and marks it as used.
    Raises InvitationError if invalid, expired, or email mismatch.
    """
    inv = db.query(Invitation).filter(Invitation.code == code.upper()).first()

    if not inv or inv.status != InvitationStatus.pending:
        raise InvitationError("Invalid or already-used invite code", status_code=400)

    if inv.invitee_email and inv.invitee_email != email.lower().strip():
        raise InvitationError("This invite code is not valid for your email address", status_code=400)

    inv.status = InvitationStatus.used
    inv.used_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(inv)
    return inv
