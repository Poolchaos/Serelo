# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""White-label and client management API endpoints."""
from typing import Annotated, Optional, List

from fastapi import APIRouter, Depends, HTTPException, status, Body
from pydantic import BaseModel, Field, HttpUrl

from app.api.v1.users import get_current_user
from app.api.v1.organizations import get_user_organization_role, OrganizationMemberRole
from app.db.mongodb import get_database
from app.models.organization import OrganizationBranding, Client
from bson import ObjectId
import logging
import re

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/white-label", tags=["White Label"])


# Request/Response Models

class BrandingUpdateRequest(BaseModel):
    """Request to update organization branding."""
    logo_url: Optional[HttpUrl] = Field(None, description="Custom logo URL")
    primary_color: Optional[str] = Field(None, description="Primary color (hex)", pattern=r"^#[0-9A-Fa-f]{6}$")
    secondary_color: Optional[str] = Field(None, description="Secondary color (hex)", pattern=r"^#[0-9A-Fa-f]{6}$")
    custom_css: Optional[str] = Field(None, description="Custom CSS", max_length=10000)
    favicon_url: Optional[HttpUrl] = Field(None, description="Custom favicon URL")


class CustomDomainRequest(BaseModel):
    """Request to set custom domain."""
    domain: str = Field(..., description="Custom domain (e.g., content.agency.com)", pattern=r"^[a-z0-9][a-z0-9-]*\.[a-z0-9][a-z0-9-]*(\.[a-z]{2,})+$")


class ClientCreateRequest(BaseModel):
    """Request to create a client sub-account."""
    name: str = Field(..., min_length=1, max_length=100, description="Client name")
    slug: Optional[str] = Field(None, min_length=3, max_length=50, description="URL-friendly slug (auto-generated if not provided)")
    isolated_workspace: bool = Field(default=True, description="Isolate client's content from other clients")
    posts_quota: Optional[int] = Field(None, description="Allocated posts quota (None = share org quota)", ge=0)


class ClientUpdateRequest(BaseModel):
    """Request to update a client."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    posts_quota: Optional[int] = Field(None, ge=0)
    archived: Optional[bool] = None


class ClientResponse(BaseModel):
    """Client response model."""
    id: str
    organization_id: str
    name: str
    slug: str
    isolated_workspace: bool
    posts_quota: Optional[int]
    posts_used: int
    wordpress_sites: List[str]
    created_at: str
    updated_at: str
    archived: bool


class BrandingResponse(BaseModel):
    """Branding configuration response."""
    logo_url: Optional[str]
    primary_color: Optional[str]
    secondary_color: Optional[str]
    custom_css: Optional[str]
    favicon_url: Optional[str]
    custom_domain: Optional[str]
    white_label_enabled: bool


# Helper Functions

def generate_slug(name: str) -> str:
    """Generate URL-friendly slug from name."""
    slug = name.lower()
    slug = re.sub(r'[^a-z0-9]+', '-', slug)
    slug = slug.strip('-')
    return slug[:50]


async def require_owner(current_user: dict, organization_id: str) -> dict:
    """Require user to be organization owner."""
    role, org = await get_user_organization_role(str(current_user["_id"]), organization_id)
    
    if role != OrganizationMemberRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only organization owners can manage white-label settings"
        )
    
    return org


async def require_white_label_enabled(organization_id: str) -> dict:
    """Check if white-label is enabled for organization."""
    db = get_database()
    org = await db.organizations.find_one({"_id": ObjectId(organization_id)})
    
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )
    
    if not org.get("white_label_enabled", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "WHITE_LABEL_NOT_ENABLED",
                "message": "White-label features are not enabled for this organization. Please upgrade to Agency tier."
            }
        )
    
    return org


# Branding Endpoints

@router.get(
    "/organizations/{organization_id}/branding",
    response_model=BrandingResponse,
    summary="Get organization branding configuration"
)
async def get_branding(
    organization_id: str,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> BrandingResponse:
    """
    Get white-label branding configuration for an organization.
    
    Available to all organization members.
    """
    role, org = await get_user_organization_role(str(current_user["_id"]), organization_id)
    
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found or you don't have access"
        )
    
    branding = org.get("branding", {})
    
    return BrandingResponse(
        logo_url=branding.get("logo_url"),
        primary_color=branding.get("primary_color"),
        secondary_color=branding.get("secondary_color"),
        custom_css=branding.get("custom_css"),
        favicon_url=branding.get("favicon_url"),
        custom_domain=org.get("custom_domain"),
        white_label_enabled=org.get("white_label_enabled", False)
    )


@router.put(
    "/organizations/{organization_id}/branding",
    response_model=BrandingResponse,
    summary="Update organization branding"
)
async def update_branding(
    organization_id: str,
    branding: BrandingUpdateRequest,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> BrandingResponse:
    """
    Update white-label branding configuration.
    
    Requires:
    - Organization OWNER role
    - White-label enabled (Agency tier)
    """
    await require_owner(current_user, organization_id)
    org = await require_white_label_enabled(organization_id)
    
    db = get_database()
    
    # Build branding update
    branding_data = {}
    if branding.logo_url is not None:
        branding_data["logo_url"] = str(branding.logo_url)
    if branding.primary_color is not None:
        branding_data["primary_color"] = branding.primary_color
    if branding.secondary_color is not None:
        branding_data["secondary_color"] = branding.secondary_color
    if branding.custom_css is not None:
        branding_data["custom_css"] = branding.custom_css
    if branding.favicon_url is not None:
        branding_data["favicon_url"] = str(branding.favicon_url)
    
    # Update organization
    result = await db.organizations.update_one(
        {"_id": ObjectId(organization_id)},
        {
            "$set": {
                "branding": branding_data,
                "updated_at": datetime.utcnow()
            }
        }
    )
    
    if result.matched_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )
    
    logger.info(f"Updated branding for organization {organization_id}")
    
    return BrandingResponse(
        logo_url=branding_data.get("logo_url"),
        primary_color=branding_data.get("primary_color"),
        secondary_color=branding_data.get("secondary_color"),
        custom_css=branding_data.get("custom_css"),
        favicon_url=branding_data.get("favicon_url"),
        custom_domain=org.get("custom_domain"),
        white_label_enabled=True
    )


@router.put(
    "/organizations/{organization_id}/custom-domain",
    response_model=BrandingResponse,
    summary="Set custom domain"
)
async def set_custom_domain(
    organization_id: str,
    request: CustomDomainRequest,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> BrandingResponse:
    """
    Set custom domain for white-label organization.
    
    Requires:
    - Organization OWNER role
    - White-label enabled (Agency tier)
    
    Note: DNS configuration must be completed separately:
    1. Add CNAME record: {domain} → app.serelo.com
    2. DNS propagation may take 24-48 hours
    """
    await require_owner(current_user, organization_id)
    org = await require_white_label_enabled(organization_id)
    
    db = get_database()
    
    # Check if domain is already used
    existing = await db.organizations.find_one({
        "custom_domain": request.domain,
        "_id": {"$ne": ObjectId(organization_id)}
    })
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This domain is already in use by another organization"
        )
    
    # Update organization
    await db.organizations.update_one(
        {"_id": ObjectId(organization_id)},
        {
            "$set": {
                "custom_domain": request.domain,
                "updated_at": datetime.utcnow()
            }
        }
    )
    
    logger.info(f"Set custom domain {request.domain} for organization {organization_id}")
    
    branding = org.get("branding", {})
    
    return BrandingResponse(
        logo_url=branding.get("logo_url"),
        primary_color=branding.get("primary_color"),
        secondary_color=branding.get("secondary_color"),
        custom_css=branding.get("custom_css"),
        favicon_url=branding.get("favicon_url"),
        custom_domain=request.domain,
        white_label_enabled=True
    )


# Client Sub-Account Endpoints

@router.get(
    "/organizations/{organization_id}/clients",
    response_model=List[ClientResponse],
    summary="List all clients for organization"
)
async def list_clients(
    organization_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    include_archived: bool = False
) -> List[ClientResponse]:
    """
    List all client sub-accounts for an organization.
    
    Requires organization membership.
    """
    role, org = await get_user_organization_role(str(current_user["_id"]), organization_id)
    
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found or you don't have access"
        )
    
    db = get_database()
    
    query = {"organization_id": ObjectId(organization_id)}
    if not include_archived:
        query["archived"] = {"$ne": True}
    
    clients = await db.clients.find(query).sort("name", 1).to_list(None)
    
    return [
        ClientResponse(
            id=str(client["_id"]),
            organization_id=str(client["organization_id"]),
            name=client["name"],
            slug=client["slug"],
            isolated_workspace=client.get("isolated_workspace", True),
            posts_quota=client.get("posts_quota"),
            posts_used=client.get("posts_used", 0),
            wordpress_sites=client.get("wordpress_sites", []),
            created_at=client["created_at"].isoformat(),
            updated_at=client["updated_at"].isoformat(),
            archived=client.get("archived", False)
        )
        for client in clients
    ]


@router.post(
    "/organizations/{organization_id}/clients",
    response_model=ClientResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create new client sub-account"
)
async def create_client(
    organization_id: str,
    request: ClientCreateRequest,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> ClientResponse:
    """
    Create a new client sub-account under the organization.
    
    Requires:
    - Organization OWNER or EDITOR role
    - White-label enabled (Agency tier)
    """
    role, org = await get_user_organization_role(str(current_user["_id"]), organization_id)
    
    if role not in [OrganizationMemberRole.OWNER, OrganizationMemberRole.EDITOR]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only owners and editors can create clients"
        )
    
    await require_white_label_enabled(organization_id)
    
    db = get_database()
    
    # Generate slug if not provided
    slug = request.slug or generate_slug(request.name)
    
    # Check slug uniqueness within organization
    existing = await db.clients.find_one({
        "organization_id": ObjectId(organization_id),
        "slug": slug
    })
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Client with slug '{slug}' already exists in this organization"
        )
    
    # Create client
    from datetime import datetime
    client_doc = {
        "organization_id": ObjectId(organization_id),
        "name": request.name,
        "slug": slug,
        "isolated_workspace": request.isolated_workspace,
        "posts_quota": request.posts_quota,
        "posts_used": 0,
        "wordpress_sites": [],
        "created_by": ObjectId(current_user["_id"]),
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "archived": False
    }
    
    result = await db.clients.insert_one(client_doc)
    
    logger.info(f"Created client {slug} for organization {organization_id}")
    
    return ClientResponse(
        id=str(result.inserted_id),
        organization_id=organization_id,
        name=request.name,
        slug=slug,
        isolated_workspace=request.isolated_workspace,
        posts_quota=request.posts_quota,
        posts_used=0,
        wordpress_sites=[],
        created_at=client_doc["created_at"].isoformat(),
        updated_at=client_doc["updated_at"].isoformat(),
        archived=False
    )


@router.get(
    "/organizations/{organization_id}/clients/{client_id}",
    response_model=ClientResponse,
    summary="Get client details"
)
async def get_client(
    organization_id: str,
    client_id: str,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> ClientResponse:
    """Get details for a specific client."""
    role, org = await get_user_organization_role(str(current_user["_id"]), organization_id)
    
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found or you don't have access"
        )
    
    db = get_database()
    client = await db.clients.find_one({
        "_id": ObjectId(client_id),
        "organization_id": ObjectId(organization_id)
    })
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found"
        )
    
    return ClientResponse(
        id=str(client["_id"]),
        organization_id=str(client["organization_id"]),
        name=client["name"],
        slug=client["slug"],
        isolated_workspace=client.get("isolated_workspace", True),
        posts_quota=client.get("posts_quota"),
        posts_used=client.get("posts_used", 0),
        wordpress_sites=client.get("wordpress_sites", []),
        created_at=client["created_at"].isoformat(),
        updated_at=client["updated_at"].isoformat(),
        archived=client.get("archived", False)
    )


@router.patch(
    "/organizations/{organization_id}/clients/{client_id}",
    response_model=ClientResponse,
    summary="Update client"
)
async def update_client(
    organization_id: str,
    client_id: str,
    request: ClientUpdateRequest,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> ClientResponse:
    """
    Update client details.
    
    Requires OWNER or EDITOR role.
    """
    role, org = await get_user_organization_role(str(current_user["_id"]), organization_id)
    
    if role not in [OrganizationMemberRole.OWNER, OrganizationMemberRole.EDITOR]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only owners and editors can update clients"
        )
    
    db = get_database()
    
    # Build update
    from datetime import datetime
    update_data = {"updated_at": datetime.utcnow()}
    
    if request.name is not None:
        update_data["name"] = request.name
    if request.posts_quota is not None:
        update_data["posts_quota"] = request.posts_quota
    if request.archived is not None:
        update_data["archived"] = request.archived
    
    result = await db.clients.update_one(
        {
            "_id": ObjectId(client_id),
            "organization_id": ObjectId(organization_id)
        },
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found"
        )
    
    # Fetch updated client
    client = await db.clients.find_one({"_id": ObjectId(client_id)})
    
    logger.info(f"Updated client {client_id}")
    
    return ClientResponse(
        id=str(client["_id"]),
        organization_id=str(client["organization_id"]),
        name=client["name"],
        slug=client["slug"],
        isolated_workspace=client.get("isolated_workspace", True),
        posts_quota=client.get("posts_quota"),
        posts_used=client.get("posts_used", 0),
        wordpress_sites=client.get("wordpress_sites", []),
        created_at=client["created_at"].isoformat(),
        updated_at=client["updated_at"].isoformat(),
        archived=client.get("archived", False)
    )


@router.delete(
    "/organizations/{organization_id}/clients/{client_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete client"
)
async def delete_client(
    organization_id: str,
    client_id: str,
    current_user: Annotated[dict, Depends(get_current_user)]
):
    """
    Delete a client sub-account.
    
    Requires OWNER role.
    Note: This will also delete all associated projects, posts, and sources.
    """
    await require_owner(current_user, organization_id)
    
    db = get_database()
    
    # Delete client
    result = await db.clients.delete_one({
        "_id": ObjectId(client_id),
        "organization_id": ObjectId(organization_id)
    })
    
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found"
        )
    
    # TODO: Cascade delete projects, posts, sources for this client
    # This should be handled by a background task or service
    
    logger.info(f"Deleted client {client_id}")
