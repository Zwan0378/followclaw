from fastapi import APIRouter, HTTPException
from typing import List

from app.core.deps import DbSession, AdminUser
from app.invitation.schemas import InvitationCreate, InvitationOut
from app.invitation.services import create_invitation, list_invitations, InvitationError


router = APIRouter(prefix="/invitations", tags=["Invitations"])


def _handle(e: InvitationError) -> None:
    raise HTTPException(status_code=e.status_code, detail=e.message)


@router.post("", response_model=InvitationOut, status_code=201)
def create_invitation_route(
    body: InvitationCreate,
    db: DbSession,
    current_user: AdminUser,
):
    """Generate a single-use invite code. Requires clinic_admin role."""
    try:
        return create_invitation(db, body, current_user)
    except InvitationError as e:
        _handle(e)


@router.get("", response_model=List[InvitationOut])
def list_invitations_route(
    db: DbSession,
    _user: AdminUser,
):
    """Return all invitations for the clinic."""
    return list_invitations(db)
