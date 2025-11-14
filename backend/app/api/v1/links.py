# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Link library management endpoints."""
from datetime import datetime
from typing import Annotated, List, Optional
import csv
import io
import logging

from fastapi import APIRouter, HTTPException, status, Depends, Request, UploadFile, File, Query
from bson import ObjectId

from app.api.v1.users import get_current_user
from app.core.strings import SUCCESS_STRINGS, ERROR_STRINGS
from app.db.mongodb import get_database
from app.models.internal_link import InternalLink, LinkPriority
from app.models.project import Project
from app.core.plan_gating import require_feature, Feature
from app.schemas.billing import PlanType
from app.services.link_validation_service import get_link_validation_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/projects/{project_id}/links", tags=["Link Library"])

from app.core.rate_limit import limiter


# ============================================================================
# Pydantic Schemas
# ============================================================================

from pydantic import BaseModel, Field, validator, HttpUrl
from app.models.user import PyObjectId


class LinkCreateRequest(BaseModel):
    """Request schema for creating a link opportunity."""
    source_page: str = Field(alias="sourcePage", min_length=1, max_length=200)
    target_url: str = Field(alias="targetUrl", min_length=1, max_length=500)
    anchor_texts: List[str] = Field(alias="anchorTexts", min_items=1, max_items=20)
    priority: LinkPriority = Field(default=LinkPriority.MEDIUM)

    @validator("anchor_texts")
    def validate_anchor_texts(cls, v):
        """Ensure all anchor texts are non-empty."""
        if not all(text.strip() for text in v):
            raise ValueError("All anchor texts must be non-empty strings")
        return [text.strip() for text in v]

    @validator("target_url")
    def validate_target_url(cls, v):
        """Validate URL format (relative or absolute)."""
        v = v.strip()
        if not v:
            raise ValueError("Target URL cannot be empty")
        # Allow relative URLs (/path) or absolute (https://...)
        if not (v.startswith("/") or v.startswith("http://") or v.startswith("https://")):
            raise ValueError("Target URL must be relative (/path) or absolute (https://...)")
        return v

    class Config:
        populate_by_name = True


class LinkUpdateRequest(BaseModel):
    """Request schema for updating a link opportunity."""
    source_page: Optional[str] = Field(None, alias="sourcePage", min_length=1, max_length=200)
    target_url: Optional[str] = Field(None, alias="targetUrl", min_length=1, max_length=500)
    anchor_texts: Optional[List[str]] = Field(None, alias="anchorTexts", min_items=1, max_items=20)
    priority: Optional[LinkPriority] = None

    @validator("anchor_texts")
    def validate_anchor_texts(cls, v):
        """Ensure all anchor texts are non-empty."""
        if v is not None:
            if not all(text.strip() for text in v):
                raise ValueError("All anchor texts must be non-empty strings")
            return [text.strip() for text in v]
        return v

    @validator("target_url")
    def validate_target_url(cls, v):
        """Validate URL format."""
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError("Target URL cannot be empty")
            if not (v.startswith("/") or v.startswith("http://") or v.startswith("https://")):
                raise ValueError("Target URL must be relative (/path) or absolute (https://...)")
            return v
        return v

    class Config:
        populate_by_name = True


class LinkResponse(BaseModel):
    """Response schema for a single link opportunity."""
    id: str = Field(alias="_id")
    project_id: str = Field(alias="projectId")
    source_page: str = Field(alias="sourcePage")
    target_url: str = Field(alias="targetUrl")
    anchor_texts: List[str] = Field(alias="anchorTexts")
    priority: LinkPriority
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    class Config:
        populate_by_name = True


class LinkListResponse(BaseModel):
    """Response schema for list of links with pagination."""
    links: List[LinkResponse]
    total: int
    page: int
    page_size: int = Field(alias="pageSize")
    has_more: bool = Field(alias="hasMore")

    class Config:
        populate_by_name = True


class CSVImportResponse(BaseModel):
    """Response schema for CSV import."""
    imported: int
    skipped: int
    errors: List[dict]

    class Config:
        populate_by_name = True


# ============================================================================
# Helper Functions
# ============================================================================

async def verify_project_access(project_id: str, user_id: str) -> Project:
    """Verify user has access to project."""
    db = get_database()

    if not ObjectId.is_valid(project_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid project ID format"
        )

    project = await db.projects.find_one({
        "_id": ObjectId(project_id),
        "userId": ObjectId(user_id)
    })

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or access denied"
        )

    return project


# ============================================================================
# CRUD Endpoints
# ============================================================================

@router.post(
    "",
    response_model=LinkResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a link opportunity",
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Insufficient plan - Upgrade required"},
        404: {"description": "Project not found"},
        409: {"description": "Duplicate link"},
    },
)
@require_feature(Feature.INTERNAL_LINK_MANAGEMENT)
async def create_link(
    project_id: str,
    request: LinkCreateRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db = Depends(get_database),
    user_plan: PlanType = None
) -> LinkResponse:
    """Create a new internal link opportunity.

    Args:
        project_id: Project ID
        request: Link creation data
        current_user: Current authenticated user

    Returns:
        Created link data
    """
    user_id = str(current_user["_id"])

    # Verify project access
    await verify_project_access(project_id, user_id)

    # Check for duplicates (same target_url in project)
    existing = await db.internal_links.find_one({
        "projectId": ObjectId(project_id),
        "targetUrl": request.target_url
    })

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Link with target URL '{request.target_url}' already exists in this project"
        )

    # Create link
    now = datetime.utcnow()
    link_data = {
        "projectId": ObjectId(project_id),
        "sourcePage": request.source_page,
        "targetUrl": request.target_url,
        "anchorTexts": request.anchor_texts,
        "priority": request.priority,
        "createdAt": now,
        "updatedAt": now,
    }

    result = await db.internal_links.insert_one(link_data)
    link_data["_id"] = result.inserted_id

    # Trigger background validation for external URLs
    if request.target_url.startswith(("http://", "https://")):
        try:
            validation_service = get_link_validation_service(db)
            # Fire and forget - don't wait for validation
            import asyncio
            asyncio.create_task(
                validation_service.validate_url(request.target_url)
            )
        except Exception as e:
            # Log but don't fail link creation
            logger.warning(f"Background validation failed for {request.target_url}: {e}")

    return LinkResponse(
        _id=str(link_data["_id"]),
        projectId=str(link_data["projectId"]),
        sourcePage=link_data["sourcePage"],
        targetUrl=link_data["targetUrl"],
        anchorTexts=link_data["anchorTexts"],
        priority=link_data["priority"],
        createdAt=link_data["createdAt"],
        updatedAt=link_data["updatedAt"],
    )


@router.get(
    "",
    response_model=LinkListResponse,
    summary="List link opportunities",
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Insufficient plan - Upgrade required"},
        404: {"description": "Project not found"},
    },
)
@require_feature(Feature.INTERNAL_LINK_MANAGEMENT)
async def list_links(
    project_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db = Depends(get_database),
    user_plan: PlanType = None,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(50, ge=1, le=100, description="Items per page"),
    priority: Optional[LinkPriority] = Query(None, description="Filter by priority"),
    search: Optional[str] = Query(None, description="Search in source page or target URL"),
) -> LinkListResponse:
    """List all link opportunities for a project.

    Args:
        project_id: Project ID
        current_user: Current authenticated user
        page: Page number (1-indexed)
        page_size: Number of items per page
        priority: Optional priority filter
        search: Optional search term

    Returns:
        Paginated list of links
    """
    user_id = str(current_user["_id"])

    # Verify project access
    await verify_project_access(project_id, user_id)

    # Build query
    query = {"projectId": ObjectId(project_id)}

    if priority:
        query["priority"] = priority

    if search:
        query["$or"] = [
            {"sourcePage": {"$regex": search, "$options": "i"}},
            {"targetUrl": {"$regex": search, "$options": "i"}},
        ]

    # Get total count
    total = await db.internal_links.count_documents(query)

    # Get paginated results
    skip = (page - 1) * page_size
    cursor = db.internal_links.find(query).sort("createdAt", -1).skip(skip).limit(page_size)
    links_data = await cursor.to_list(length=page_size)

    # Convert to response models
    links = [
        LinkResponse(
            _id=str(link["_id"]),
            projectId=str(link["projectId"]),
            sourcePage=link["sourcePage"],
            targetUrl=link["targetUrl"],
            anchorTexts=link["anchorTexts"],
            priority=link["priority"],
            createdAt=link["createdAt"],
            updatedAt=link["updatedAt"],
        )
        for link in links_data
    ]

    has_more = (skip + len(links)) < total

    return LinkListResponse(
        links=links,
        total=total,
        page=page,
        pageSize=page_size,
        hasMore=has_more,
    )


@router.get(
    "/{link_id}",
    response_model=LinkResponse,
    summary="Get a link opportunity",
    responses={
        401: {"description": "Unauthorized"},
        404: {"description": "Link not found"},
    },
)
async def get_link(
    project_id: str,
    link_id: str,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> LinkResponse:
    """Get a single link opportunity.

    Args:
        project_id: Project ID
        link_id: Link ID
        current_user: Current authenticated user

    Returns:
        Link data
    """
    db = get_database()
    user_id = str(current_user["_id"])

    # Verify project access
    await verify_project_access(project_id, user_id)

    # Validate link_id format
    if not ObjectId.is_valid(link_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid link ID format"
        )

    # Get link
    link = await db.internal_links.find_one({
        "_id": ObjectId(link_id),
        "projectId": ObjectId(project_id)
    })

    if not link:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Link not found"
        )

    return LinkResponse(
        _id=str(link["_id"]),
        projectId=str(link["projectId"]),
        sourcePage=link["sourcePage"],
        targetUrl=link["targetUrl"],
        anchorTexts=link["anchorTexts"],
        priority=link["priority"],
        createdAt=link["createdAt"],
        updatedAt=link["updatedAt"],
    )


@router.put(
    "/{link_id}",
    response_model=LinkResponse,
    summary="Update a link opportunity",
    responses={
        401: {"description": "Unauthorized"},
        404: {"description": "Link not found"},
        409: {"description": "Duplicate link"},
    },
)
async def update_link(
    project_id: str,
    link_id: str,
    request: LinkUpdateRequest,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> LinkResponse:
    """Update a link opportunity.

    Args:
        project_id: Project ID
        link_id: Link ID
        request: Update data
        current_user: Current authenticated user

    Returns:
        Updated link data
    """
    db = get_database()
    user_id = str(current_user["_id"])

    # Verify project access
    await verify_project_access(project_id, user_id)

    # Validate link_id format
    if not ObjectId.is_valid(link_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid link ID format"
        )

    # Check link exists
    link = await db.internal_links.find_one({
        "_id": ObjectId(link_id),
        "projectId": ObjectId(project_id)
    })

    if not link:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Link not found"
        )

    # Build update data
    update_data = {"updatedAt": datetime.utcnow()}

    if request.source_page is not None:
        update_data["sourcePage"] = request.source_page

    if request.target_url is not None:
        # Check for duplicates (excluding current link)
        existing = await db.internal_links.find_one({
            "_id": {"$ne": ObjectId(link_id)},
            "projectId": ObjectId(project_id),
            "targetUrl": request.target_url
        })
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Link with target URL '{request.target_url}' already exists in this project"
            )
        update_data["targetUrl"] = request.target_url

    if request.anchor_texts is not None:
        update_data["anchorTexts"] = request.anchor_texts

    if request.priority is not None:
        update_data["priority"] = request.priority

    # Update link
    await db.internal_links.update_one(
        {"_id": ObjectId(link_id)},
        {"$set": update_data}
    )

    # Trigger background validation if target URL changed to an external URL
    if request.target_url is not None and request.target_url.startswith(("http://", "https://")):
        try:
            validation_service = get_link_validation_service(db)
            # Fire and forget - don't wait for validation
            import asyncio
            asyncio.create_task(
                validation_service.validate_url(request.target_url)
            )
        except Exception as e:
            # Log but don't fail link update
            logger.warning(f"Background validation failed for {request.target_url}: {e}")

    # Get updated link
    updated_link = await db.internal_links.find_one({"_id": ObjectId(link_id)})

    return LinkResponse(
        _id=str(updated_link["_id"]),
        projectId=str(updated_link["projectId"]),
        sourcePage=updated_link["sourcePage"],
        targetUrl=updated_link["targetUrl"],
        anchorTexts=updated_link["anchorTexts"],
        priority=updated_link["priority"],
        createdAt=updated_link["createdAt"],
        updatedAt=updated_link["updatedAt"],
    )


@router.delete(
    "/{link_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a link opportunity",
    responses={
        401: {"description": "Unauthorized"},
        404: {"description": "Link not found"},
    },
)
async def delete_link(
    project_id: str,
    link_id: str,
    current_user: Annotated[dict, Depends(get_current_user)]
):
    """Delete a link opportunity.

    Args:
        project_id: Project ID
        link_id: Link ID
        current_user: Current authenticated user
    """
    db = get_database()
    user_id = str(current_user["_id"])

    # Verify project access
    await verify_project_access(project_id, user_id)

    # Validate link_id format
    if not ObjectId.is_valid(link_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid link ID format"
        )

    # Delete link
    result = await db.internal_links.delete_one({
        "_id": ObjectId(link_id),
        "projectId": ObjectId(project_id)
    })

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Link not found"
        )


# ============================================================================
# CSV Import Endpoint
# ============================================================================

@router.post(
    "/import-csv",
    response_model=CSVImportResponse,
    summary="Import links from CSV",
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Insufficient plan - Upgrade required"},
        404: {"description": "Project not found"},
        400: {"description": "Invalid CSV format"},
    },
)
@require_feature(Feature.INTERNAL_LINK_MANAGEMENT)
async def import_links_csv(
    project_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db = Depends(get_database),
    user_plan: PlanType = None,
    file: UploadFile = File(...),
    skip_duplicates: bool = Query(True, description="Skip duplicate target URLs"),
) -> CSVImportResponse:
    """Import link opportunities from CSV file.

    Expected CSV format:
    ```
    sourcePage,targetUrl,anchorTexts,priority
    OAuth Guide,/guides/oauth,OAuth|OAuth 2.0|OAuth authentication,high
    API Security,/api-security,API security|secure API,medium
    ```

    Args:
        project_id: Project ID
        current_user: Current authenticated user
        file: CSV file upload
        skip_duplicates: Skip rows with duplicate target URLs

    Returns:
        Import statistics
    """
    user_id = str(current_user["_id"])

    # Verify project access
    await verify_project_access(project_id, user_id)

    # Validate file type
    if not file.filename.endswith('.csv'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a CSV file"
        )

    # Read CSV content
    try:
        content = await file.read()

        # Validate file size (5MB max for CSV)
        MAX_CSV_SIZE = 5 * 1024 * 1024  # 5MB
        if len(content) > MAX_CSV_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"CSV file too large. Maximum size is {MAX_CSV_SIZE // 1024 // 1024} MB."
            )

        csv_text = content.decode('utf-8')
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be UTF-8 encoded"
        )

    # Parse CSV
    csv_reader = csv.DictReader(io.StringIO(csv_text))

    # Validate headers
    required_headers = {"sourcePage", "targetUrl", "anchorTexts"}
    if not required_headers.issubset(set(csv_reader.fieldnames or [])):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"CSV must have headers: {', '.join(required_headers)}"
        )

    imported = 0
    skipped = 0
    errors = []

    # Get existing target URLs for duplicate detection
    # Always load existing URLs to detect duplicates
    existing_docs = await db.internal_links.find(
        {"projectId": ObjectId(project_id)},
        {"targetUrl": 1}
    ).to_list(None)
    existing_urls = {doc["targetUrl"] for doc in existing_docs}

    now = datetime.utcnow()

    for row_num, row in enumerate(csv_reader, start=2):  # Start at 2 (after header)
        try:
            # Extract fields
            source_page = row.get("sourcePage", "").strip()
            target_url = row.get("targetUrl", "").strip()
            anchor_texts_str = row.get("anchorTexts", "").strip()
            priority_str = row.get("priority", "medium").strip().lower()

            # Validate required fields
            if not source_page:
                errors.append({"row": row_num, "error": "sourcePage is required"})
                skipped += 1
                continue

            if not target_url:
                errors.append({"row": row_num, "error": "targetUrl is required"})
                skipped += 1
                continue

            if not anchor_texts_str:
                errors.append({"row": row_num, "error": "anchorTexts is required"})
                skipped += 1
                continue

            # Parse anchor texts (pipe-separated)
            anchor_texts = [text.strip() for text in anchor_texts_str.split("|") if text.strip()]

            if not anchor_texts:
                errors.append({"row": row_num, "error": "At least one anchor text required"})
                skipped += 1
                continue

            # Validate URL format
            if not (target_url.startswith("/") or target_url.startswith("http://") or target_url.startswith("https://")):
                errors.append({"row": row_num, "error": "Invalid URL format"})
                skipped += 1
                continue

            # Validate priority
            try:
                priority = LinkPriority(priority_str)
            except ValueError:
                priority = LinkPriority.MEDIUM

            # Check for duplicates
            if target_url in existing_urls:
                if skip_duplicates:
                    # Silently skip duplicates
                    skipped += 1
                    continue
                else:
                    # Report duplicate as error
                    errors.append({
                        "row": row_num,
                        "error": f"Duplicate target URL: '{target_url}' already exists in this project"
                    })
                    skipped += 1
                    continue

            # Insert link
            link_data = {
                "projectId": ObjectId(project_id),
                "sourcePage": source_page,
                "targetUrl": target_url,
                "anchorTexts": anchor_texts,
                "priority": priority,
                "createdAt": now,
                "updatedAt": now,
            }

            await db.internal_links.insert_one(link_data)
            existing_urls.add(target_url)  # Track for subsequent rows
            imported += 1

        except Exception as e:
            errors.append({"row": row_num, "error": str(e)})
            skipped += 1

    # Trigger background validation for all imported external URLs
    external_urls = [url for url in existing_urls if url.startswith(("http://", "https://"))]
    if external_urls:
        try:
            validation_service = get_link_validation_service(db)
            # Fire and forget - validate all imported URLs
            import asyncio
            asyncio.create_task(
                validation_service.validate_multiple_urls(list(external_urls))
            )
            logger.info(f"Triggered validation for {len(external_urls)} external URLs from CSV import")
        except Exception as e:
            # Log but don't fail import
            logger.warning(f"Background validation failed for CSV import: {e}")

    return CSVImportResponse(
        imported=imported,
        skipped=skipped,
        errors=errors,
    )


# ============================================================================
# Link Validation Endpoints
# ============================================================================


class LinkValidationRequest(BaseModel):
    """Request schema for validating a URL."""
    url: str = Field(min_length=1, max_length=2000)
    force_recheck: bool = Field(default=False, alias="forceRecheck")

    class Config:
        populate_by_name = True


class LinkValidationResponse(BaseModel):
    """Response schema for URL validation."""
    url: str
    valid: bool
    status_code: int = Field(alias="statusCode")
    effective_url: Optional[str] = Field(None, alias="effectiveUrl")
    canonical_url: Optional[str] = Field(None, alias="canonicalUrl")
    is_robots_allowed: bool = Field(alias="isRobotsAllowed")
    error_message: Optional[str] = Field(None, alias="errorMessage")
    cached: bool
    last_checked: Optional[datetime] = Field(None, alias="lastChecked")

    class Config:
        populate_by_name = True


@router.post(
    "/validate",
    response_model=LinkValidationResponse,
    status_code=status.HTTP_200_OK,
    summary="Validate a URL",
    description="Check if a URL is valid, following redirects and checking robots.txt compliance.",
)
@limiter.limit("20/minute")
async def validate_url(
    request: Request,
    project_id: str,
    body: LinkValidationRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    db=Depends(get_database),
):
    """
    Validate a URL by checking:
    - HTTP status code
    - Robots.txt compliance
    - SSL certificate validity
    - Redirect chains
    - Canonical URL extraction

    Results are cached for 7 days unless force_recheck is True.
    """
    # Verify project ownership
    project = await db.projects.find_one({
        "_id": ObjectId(project_id),
        "userId": ObjectId(current_user["_id"])
    })

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_STRINGS["project"]["not_found"]
        )

    # Get validation service
    validation_service = get_link_validation_service(db)

    # Validate the URL
    result = await validation_service.validate_url(
        body.url,
        force_recheck=body.force_recheck
    )

    return LinkValidationResponse(**result)
