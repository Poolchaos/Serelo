# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Organization management endpoints."""
import logging
from typing import Annotated, List

from fastapi import APIRouter, HTTPException, status, Depends
from bson import ObjectId
from pydantic import BaseModel, Field

from app.api.deps import get_current_user
from app.api.dependencies.rbac import (
    require_member,
    require_editor,
    require_owner,
    get_organization_member,
)
from app.db.mongodb import get_database
from app.services.organization_service import OrganizationService
from app.models.organization import (
    OrganizationMemberRole,
    OrganizationResponse,
    OrganizationMemberResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/organizations", tags=["Organizations"])


# ========== Helper Functions ==========


async def get_user_organization_role(user_id: str, organization_id: str) -> tuple[OrganizationMemberRole, dict]:
    """Get user's role in organization and org document.

    Args:
        user_id: User ID
        organization_id: Organization ID

    Returns:
        Tuple of (role, organization_document)

    Raises:
        HTTPException: If not a member
    """
    db = get_database()
    org_service = OrganizationService(db)

    org = await org_service.get_organization(organization_id)
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )

    member = await org_service.get_member(organization_id, user_id)
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not a member of this organization"
        )

    return member.role, org


# ========== Request/Response Schemas ==========


class CreateOrganizationRequest(BaseModel):
    """Request to create new organization."""
    name: str = Field(..., min_length=2, max_length=100, description="Organization name")
    slug: str = Field(..., min_length=2, max_length=50, pattern="^[a-z0-9-]+$", description="URL-friendly slug")
    plan: str = Field(default="free", description="Subscription plan")


class UpdateOrganizationRequest(BaseModel):
    """Request to update organization."""
    name: str | None = Field(None, min_length=2, max_length=100)
    default_role: OrganizationMemberRole | None = None


class UpdateMemberRoleRequest(BaseModel):
    """Request to update member role."""
    role: OrganizationMemberRole = Field(..., description="New role for member")


class AssignProjectsRequest(BaseModel):
    """Request to assign projects to writer."""
    project_ids: List[str] = Field(..., description="List of project IDs")


class DeleteResponse(BaseModel):
    """Response for delete operations."""
    message: str


# ========== Organization CRUD Endpoints ==========


@router.post(
    "",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create organization",
    responses={
        400: {"description": "Slug already exists"},
        401: {"description": "Unauthorized - authentication required"},
    },
)
async def create_organization(
    request: CreateOrganizationRequest,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> OrganizationResponse:
    """Create a new organization.

    The authenticated user becomes the organization owner.

    Args:
        request: Organization creation data
        current_user: Current authenticated user

    Returns:
        Created organization

    Raises:
        HTTPException: If slug already exists (400) or user is on free plan (403)
    """
    # EPSILON-14: Prevent free plan users from creating organizations
    user_plan = current_user.get("plan", "free")
    if user_plan == "free":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Organization creation requires a paid plan. Please upgrade to Starter or Pro."
        )

    org_service = OrganizationService()

    try:
        org = await org_service.create_organization(
            name=request.name,
            slug=request.slug,
            created_by=ObjectId(current_user["_id"]),
            plan=request.plan,
        )
        return OrganizationResponse.from_organization(org, member_count=1)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get(
    "",
    response_model=List[OrganizationResponse],
    summary="List user organizations",
    responses={
        401: {"description": "Unauthorized - authentication required"},
    },
)
async def list_organizations(
    current_user: Annotated[dict, Depends(get_current_user)]
) -> List[OrganizationResponse]:
    """List all organizations the user is a member of.

    Args:
        current_user: Current authenticated user

    Returns:
        List of organizations
    """
    try:
        logger.info(f"[ORGANIZATIONS] Fetching organizations for user: {current_user.get('_id')}")
        org_service = OrganizationService()

        orgs = await org_service.list_user_organizations(ObjectId(current_user["_id"]))
        logger.info(f"[ORGANIZATIONS] Found {len(orgs)} organizations")

        validated_orgs = []
        for i, org in enumerate(orgs):
            try:
                validated_org = OrganizationResponse.from_organization(org)
                validated_orgs.append(validated_org)
            except Exception as validation_error:
                logger.error(f"[ORGANIZATIONS] Failed to validate organization {i}: {org}. Error: {validation_error}")
                raise

        logger.info(f"[ORGANIZATIONS] Successfully returning {len(validated_orgs)} organizations")
        return validated_orgs
    except Exception as e:
        logger.error(f"[ORGANIZATIONS] Error in list_organizations: {type(e).__name__}: {str(e)}", exc_info=True)
        raise


@router.get(
    "/{org_id}",
    response_model=OrganizationResponse,
    summary="Get organization details",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        403: {"description": "Forbidden - not a member"},
        404: {"description": "Organization not found"},
    },
)
async def get_organization(
    org_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    member: Annotated[dict, Depends(require_member)]
) -> OrganizationResponse:
    """Get organization details.

    Requires membership in the organization.

    Args:
        org_id: Organization ID
        current_user: Current authenticated user
        member: Organization member (validated by dependency)

    Returns:
        Organization details

    Raises:
        HTTPException: If organization not found (404)
    """
    org_service = OrganizationService()

    org = await org_service.get_organization(ObjectId(org_id))
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )

    return OrganizationResponse.from_organization(org)


@router.patch(
    "/{org_id}",
    response_model=OrganizationResponse,
    summary="Update organization",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        403: {"description": "Forbidden - owner role required"},
        404: {"description": "Organization not found"},
    },
)
async def update_organization(
    org_id: str,
    request: UpdateOrganizationRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    member: Annotated[dict, Depends(require_owner)]
) -> OrganizationResponse:
    """Update organization settings.

    Requires owner role.

    Args:
        org_id: Organization ID
        request: Update data
        current_user: Current authenticated user
        member: Organization owner (validated by dependency)

    Returns:
        Updated organization

    Raises:
        HTTPException: If organization not found (404)
    """
    org_service = OrganizationService()

    # Build updates dict
    updates = {}
    if request.name is not None:
        updates["name"] = request.name
    if request.default_role is not None:
        updates["default_role"] = request.default_role

    org = await org_service.update_organization(
        ObjectId(org_id),
        ObjectId(current_user["_id"]),
        **updates
    )

    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )

    return OrganizationResponse.from_organization(org)


@router.delete(
    "/{org_id}",
    response_model=DeleteResponse,
    summary="Delete organization",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        403: {"description": "Forbidden - owner role required"},
        404: {"description": "Organization not found"},
    },
)
async def delete_organization(
    org_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    member: Annotated[dict, Depends(require_owner)]
) -> DeleteResponse:
    """Delete organization and all related data.

    Requires owner role. This action is irreversible.

    Args:
        org_id: Organization ID
        current_user: Current authenticated user
        member: Organization owner (validated by dependency)

    Returns:
        Success message

    Raises:
        HTTPException: If organization not found (404)
    """
    org_service = OrganizationService()

    deleted = await org_service.delete_organization(
        ObjectId(org_id),
        ObjectId(current_user["_id"])
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )

    return DeleteResponse(message="Organization deleted successfully")


# ========== Member Management Endpoints ==========


@router.get(
    "/{org_id}/members",
    response_model=List[OrganizationMemberResponse],
    summary="List organization members",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        403: {"description": "Forbidden - not a member"},
    },
)
async def list_members(
    org_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    member: Annotated[dict, Depends(require_member)]
) -> List[OrganizationMemberResponse]:
    """List all organization members.

    Requires membership in the organization.

    Args:
        org_id: Organization ID
        current_user: Current authenticated user
        member: Organization member (validated by dependency)

    Returns:
        List of members
    """
    org_service = OrganizationService()

    members = await org_service.list_members(ObjectId(org_id))

    # Enrich each member with user details
    enriched_members = []
    for m in members:
        enriched_member = await org_service.enrich_member_with_user_details(m)
        enriched_members.append(OrganizationMemberResponse.model_validate(enriched_member))

    return enriched_members


@router.get(
    "/{org_id}/members/me",
    response_model=OrganizationMemberResponse,
    summary="Get current user's membership",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        403: {"description": "Forbidden - not a member"},
        404: {"description": "Membership not found"},
    },
)
async def get_my_membership(
    org_id: str,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> OrganizationMemberResponse:
    """Get current user's membership details for this organization.

    Args:
        org_id: Organization ID
        current_user: Current authenticated user

    Returns:
        Current user's membership details

    Raises:
        HTTPException: If membership not found (404)
    """
    org_service = OrganizationService()

    member_data = await org_service.get_member(ObjectId(org_id), ObjectId(current_user["_id"]))
    if not member_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Membership not found"
        )

    # Enrich with user details
    enriched_member = await org_service.enrich_member_with_user_details(member_data)
    return OrganizationMemberResponse.model_validate(enriched_member)


@router.get(
    "/{org_id}/members/{user_id}",
    response_model=OrganizationMemberResponse,
    summary="Get member details",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        403: {"description": "Forbidden - not a member"},
        404: {"description": "Member not found"},
    },
)
async def get_member(
    org_id: str,
    user_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    member: Annotated[dict, Depends(require_member)]
) -> OrganizationMemberResponse:
    """Get member details.

    Requires membership in the organization.

    Args:
        org_id: Organization ID
        user_id: User ID to get details for
        current_user: Current authenticated user
        member: Organization member (validated by dependency)

    Returns:
        Member details

    Raises:
        HTTPException: If member not found (404)
    """
    org_service = OrganizationService()

    member_data = await org_service.get_member(ObjectId(org_id), ObjectId(user_id))
    if not member_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found"
        )

    # Enrich with user details
    enriched_member = await org_service.enrich_member_with_user_details(member_data)
    return OrganizationMemberResponse.model_validate(enriched_member)


@router.patch(
    "/{org_id}/members/{user_id}/role",
    response_model=OrganizationMemberResponse,
    summary="Update member role",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        403: {"description": "Forbidden - owner role required"},
        404: {"description": "Member not found"},
    },
)
async def update_member_role(
    org_id: str,
    user_id: str,
    request: UpdateMemberRoleRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    member: Annotated[dict, Depends(require_owner)]
) -> OrganizationMemberResponse:
    """Update member's role.

    Requires owner role. Cannot change your own role.

    Args:
        org_id: Organization ID
        user_id: User ID to update
        request: New role
        current_user: Current authenticated user
        member: Organization owner (validated by dependency)

    Returns:
        Updated member

    Raises:
        HTTPException: If member not found (404) or trying to change own role (400)
    """
    org_service = OrganizationService()

    # Prevent changing own role
    if user_id == str(current_user["_id"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot change your own role"
        )

    updated_member = await org_service.update_member_role(
        ObjectId(org_id),
        ObjectId(user_id),
        request.role,
        ObjectId(current_user["_id"])
    )

    if not updated_member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found"
        )

    # Enrich with user details
    enriched_member = await org_service.enrich_member_with_user_details(updated_member)
    return OrganizationMemberResponse.model_validate(enriched_member)


@router.delete(
    "/{org_id}/members/{user_id}",
    response_model=DeleteResponse,
    summary="Remove member",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        403: {"description": "Forbidden - owner role required"},
        404: {"description": "Member not found"},
    },
)
async def remove_member(
    org_id: str,
    user_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    member: Annotated[dict, Depends(require_owner)]
) -> DeleteResponse:
    """Remove member from organization.

    Requires owner role. Cannot remove yourself.

    Args:
        org_id: Organization ID
        user_id: User ID to remove
        current_user: Current authenticated user
        member: Organization owner (validated by dependency)

    Returns:
        Success message

    Raises:
        HTTPException: If member not found (404) or trying to remove self (400)
    """
    org_service = OrganizationService()

    # Prevent removing yourself
    if user_id == str(current_user["_id"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove yourself from organization"
        )

    # EPSILON-07: Prevent removing the organization owner/creator
    # Note: Organization model stores this as "createdBy" (alias) via model_dump(by_alias=True)
    db = get_database()
    org_doc = await db.organizations.find_one({"_id": ObjectId(org_id)})
    if org_doc and str(org_doc.get("createdBy")) == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove the organization owner. Transfer ownership first."
        )

    # EPSILON-08: Prevent removing the last owner-role member
    owner_count = await db.organization_members.count_documents({
        "organizationId": ObjectId(org_id),
        "role": OrganizationMemberRole.OWNER.value
    })
    target_member = await db.organization_members.find_one({
        "organizationId": ObjectId(org_id),
        "userId": ObjectId(user_id)
    })
    if target_member and target_member.get("role") == OrganizationMemberRole.OWNER.value and owner_count <= 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove the last owner. Promote another member to owner first."
        )

    removed = await org_service.remove_member(
        ObjectId(org_id),
        ObjectId(user_id)
    )

    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found"
        )

    return DeleteResponse(message="Member removed successfully")


@router.post(
    "/{org_id}/members/{user_id}/projects",
    response_model=OrganizationMemberResponse,
    summary="Assign projects to writer",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        403: {"description": "Forbidden - editor role required"},
        404: {"description": "Member not found"},
    },
)
async def assign_projects_to_member(
    org_id: str,
    user_id: str,
    request: AssignProjectsRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    member: Annotated[dict, Depends(require_editor)]
) -> OrganizationMemberResponse:
    """Assign projects to a writer.

    Requires editor role. Only applicable to writers.

    Args:
        org_id: Organization ID
        user_id: Writer user ID
        request: List of project IDs to assign
        current_user: Current authenticated user
        member: Organization editor/owner (validated by dependency)

    Returns:
        Updated member with assigned projects

    Raises:
        HTTPException: If member not found (404)
    """
    org_service = OrganizationService()

    # Convert string IDs to ObjectIds
    project_ids = [ObjectId(pid) for pid in request.project_ids]

    updated_member = await org_service.assign_projects_to_member(
        ObjectId(org_id),
        ObjectId(user_id),
        project_ids
    )

    if not updated_member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found"
        )

    # Enrich with user details
    enriched_member = await org_service.enrich_member_with_user_details(updated_member)
    return OrganizationMemberResponse.model_validate(enriched_member)


# ========== Audit Log Endpoint ==========


@router.get(
    "/{org_id}/audit-log",
    response_model=List[dict],
    summary="Get organization audit log",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        403: {"description": "Forbidden - not a member"},
    },
)
async def get_audit_log(
    org_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    _: Annotated[dict, Depends(require_member)],
    action: str | None = None,
    user_id: str | None = None,
    limit: int = 100,
    offset: int = 0
) -> List[dict]:
    """Get audit log for an organization.

    Requires membership. Returns activity history with optional filtering.

    Args:
        org_id: Organization ID
        current_user: Current authenticated user
        _: Organization member validation
        action: Optional action filter (e.g., org_created, member_added)
        user_id: Optional user filter
        limit: Maximum results to return (default: 100, max: 1000)
        offset: Number of results to skip (default: 0)

    Returns:
        List of audit log entries (newest first)

    Raises:
        HTTPException: If invalid filters provided (400)
    """
    from app.models.organization import OrgAuditAction

    org_service = OrganizationService()

    # Validate limit
    if limit > 1000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Limit cannot exceed 1000"
        )

    # Parse action filter
    action_filter = None
    if action:
        try:
            action_filter = OrgAuditAction(action.lower())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid action: {action}"
            )

    # Parse user_id filter
    user_id_filter = None
    if user_id:
        try:
            user_id_filter = ObjectId(user_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user ID format"
            )

    # Get audit logs
    logs = await org_service.get_audit_logs(
        org_id=ObjectId(org_id),
        limit=limit,
        offset=offset,
        action=action_filter,
        user_id=user_id_filter
    )

    # Convert to dict for response
    return [
        {
            "id": str(log.id),
            "organization_id": str(log.organization_id),
            "user_id": str(log.user_id),
            "user_email": log.user_email,
            "action": log.action.value,
            "resource_type": log.resource_type,
            "resource_id": log.resource_id,
            "resource_name": log.resource_name,
            "metadata": log.metadata,
            "ip_address": log.ip_address,
            "user_agent": log.user_agent,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]
