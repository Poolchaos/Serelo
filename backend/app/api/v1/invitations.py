# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Organization invitation endpoints."""
from typing import Annotated, List

from fastapi import APIRouter, HTTPException, status, Depends
from bson import ObjectId
from pydantic import BaseModel, Field, EmailStr

from app.api.v1.users import get_current_user
from app.api.dependencies.rbac import require_owner, require_member
from app.core.feature_utils import get_user_plan
from app.db.mongodb import get_database
from app.models.billing import get_max_users_for_plan
from app.models.organization import (
    InvitationStatus,
    OrganizationMemberRole,
    OrganizationInvitationResponse,
)
from app.services.organization_service import OrganizationService
from app.services.email_service import EmailService

router = APIRouter(prefix="/organizations", tags=["Invitations"])


# ========== Request/Response Schemas ==========


class CreateInvitationRequest(BaseModel):
    """Request to create invitation."""
    email: EmailStr = Field(..., description="Email address to invite")
    role: OrganizationMemberRole = Field(..., description="Role to assign")


class AcceptInvitationRequest(BaseModel):
    """Request to accept invitation."""
    token: str = Field(..., min_length=32, description="Invitation token")


class DeleteResponse(BaseModel):
    """Response for delete operations."""
    message: str


# ========== Invitation Endpoints ==========


@router.post(
    "/{org_id}/invite",
    response_model=OrganizationInvitationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Send organization invitation",
    responses={
        400: {"description": "User already a member or pending invitation exists"},
        401: {"description": "Unauthorized - authentication required"},
        403: {"description": "Forbidden - owner role required"},
        404: {"description": "Organization not found"},
    },
)
async def create_invitation(
    org_id: str,
    request: CreateInvitationRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    _: Annotated[dict, Depends(require_owner)]
) -> OrganizationInvitationResponse:
    """Create and send an organization invitation.

    Requires owner role. Sends an email with invitation link.

    Args:
        org_id: Organization ID
        request: Invitation details (email, role)
        current_user: Current authenticated user
        _: Organization owner validation

    Returns:
        Created invitation

    Raises:
        HTTPException: If user already member or pending invitation exists (400)
    """
    db = get_database()
    org_service = OrganizationService(db)

    try:
        # Get organization for email context
        org = await org_service.get_organization(ObjectId(org_id))
        if not org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found"
            )

        # Enforce per-plan team member limit
        user_plan = await get_user_plan(current_user, db)
        max_users = get_max_users_for_plan(user_plan)
        if max_users != -1:  # -1 means unlimited
            members = await org_service.list_members(ObjectId(org_id))
            pending_invitations = await org_service.list_invitations(
                ObjectId(org_id), status=InvitationStatus.PENDING
            )
            total_seats = len(members) + len(pending_invitations)
            if total_seats >= max_users:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Your {user_plan.value} plan allows {max_users} team member(s). "
                           f"Upgrade your plan to invite more members."
                )

        # Create invitation
        invitation = await org_service.create_invitation(
            org_id=ObjectId(org_id),
            email=request.email,
            role=request.role,
            invited_by=ObjectId(current_user["_id"])
        )

        # Send invitation email
        email_service = EmailService()
        await email_service.send_organization_invitation(
            to_email=request.email,
            organization_name=org.name,
            inviter_name=f"{current_user.get('first_name', '')} {current_user.get('last_name', '')}".strip() or current_user.get("email"),
            role=request.role.value,
            invitation_token=invitation.token,
        )

        return OrganizationInvitationResponse.model_validate(invitation)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get(
    "/{org_id}/invitations",
    response_model=List[OrganizationInvitationResponse],
    summary="List organization invitations",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        403: {"description": "Forbidden - not a member"},
    },
)
async def list_invitations(
    org_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    _: Annotated[dict, Depends(require_member)],
    status: str | None = None
) -> List[OrganizationInvitationResponse]:
    """List all invitations for an organization.

    Requires membership. Can filter by status (pending, accepted, revoked, expired).

    Args:
        org_id: Organization ID
        status: Optional status filter (pending, accepted, revoked, expired)
        current_user: Current authenticated user
        _: Organization member validation

    Returns:
        List of invitations
    """
    from app.models.organization import InvitationStatus

    db = get_database()
    org_service = OrganizationService(db)

    # Parse status filter
    status_filter = None
    if status:
        try:
            status_filter = InvitationStatus(status.lower())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status: {status}. Must be one of: pending, accepted, revoked, expired"
            )

    invitations = await org_service.list_invitations(
        ObjectId(org_id),
        status=status_filter
    )

    return [OrganizationInvitationResponse.model_validate(inv) for inv in invitations]


@router.post(
    "/invitations/accept",
    response_model=dict,
    summary="Accept organization invitation",
    responses={
        400: {"description": "Invalid or expired invitation"},
        401: {"description": "Unauthorized - authentication required"},
    },
)
async def accept_invitation(
    request: AcceptInvitationRequest,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> dict:
    """Accept an organization invitation.

    User must be authenticated. Validates token and creates membership.

    Args:
        request: Invitation token
        current_user: Current authenticated user

    Returns:
        Success message with organization info

    Raises:
        HTTPException: If invitation invalid or expired (400)
    """
    db = get_database()
    org_service = OrganizationService(db)

    # Accept invitation
    member = await org_service.accept_invitation(
        token=request.token,
        user_id=ObjectId(current_user["_id"])
    )

    if not member:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired invitation"
        )

    # Get organization details
    org = await org_service.get_organization(member.organization_id)

    return {
        "message": "Invitation accepted successfully",
        "organization": {
            "id": str(org.id),
            "name": org.name,
            "slug": org.slug,
        },
        "role": member.role.value,
    }


@router.delete(
    "/invitations/{invitation_id}",
    response_model=DeleteResponse,
    summary="Revoke invitation",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        403: {"description": "Forbidden - owner role required"},
        404: {"description": "Invitation not found or already processed"},
    },
)
async def revoke_invitation(
    invitation_id: str,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> DeleteResponse:
    """Revoke a pending invitation.

    Requires owner role in the organization. Only pending invitations can be revoked.

    Args:
        invitation_id: Invitation ID
        current_user: Current authenticated user

    Returns:
        Success message

    Raises:
        HTTPException: If invitation not found or already processed (404)
    """
    db = get_database()
    org_service = OrganizationService(db)

    try:
        invitation_obj_id = ObjectId(invitation_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid invitation ID format"
        )

    # Get invitation to check organization ownership
    invitation = await db.organization_invitations.find_one({"_id": invitation_obj_id})
    if not invitation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found"
        )

    # Check if user is owner of the organization
    org_id = invitation["organizationId"]
    member = await org_service.get_member(org_id, ObjectId(current_user["_id"]))
    if not member or member.role != OrganizationMemberRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You must be an organization owner to revoke invitations"
        )

    # Revoke invitation
    revoked = await org_service.revoke_invitation(
        invitation_id=invitation_obj_id,
        revoked_by=ObjectId(current_user["_id"])
    )

    if not revoked:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found or already processed"
        )

    return DeleteResponse(message="Invitation revoked successfully")
