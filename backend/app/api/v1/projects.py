# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Project management endpoints."""
from datetime import datetime
from typing import Annotated, List

from fastapi import APIRouter, HTTPException, status, Depends, Request
from bson import ObjectId

from app.api.v1.users import get_current_user
from app.core.strings import SUCCESS_STRINGS, ERROR_STRINGS
from app.db.mongodb import get_database
from app.models.project import Project
from app.schemas.project import (
    ProjectCreateRequest,
    ProjectUpdateRequest,
    ProjectResponse,
    ProjectListResponse,
    DeleteResponse,
)
from app.services.organization_service import OrganizationService

router = APIRouter(prefix="/projects", tags=["Projects"])

# Import rate limiter from core module (configured with test mode support)
from app.core.rate_limit import limiter


@router.post(
    "",
    response_model=ProjectResponse,
    response_model_by_alias=True,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project",
    responses={
        401: {"description": "Unauthorized - authentication required"},
    },
)
async def create_project(
    request: ProjectCreateRequest,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> ProjectResponse:
    """Create a new project for the authenticated user.

    Args:
        request: Project creation request with name and optional description
        current_user: Current authenticated user (injected by dependency)

    Returns:
        ProjectResponse with created project data
    """
    db = get_database()
    org_service = OrganizationService(db)

    # Determine organization_id
    organization_id = None
    if request.organization_id:
        # Validate provided organization exists and user has access
        org_obj_id = ObjectId(request.organization_id)
        org = await org_service.get_organization(org_obj_id)

        if not org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "code": "ORGANIZATION_NOT_FOUND",
                    "message": "Organization not found",
                },
            )

        # Check if user is a member
        member = await org_service.get_member(org_obj_id, ObjectId(current_user["_id"]))
        if not member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "NOT_ORGANIZATION_MEMBER",
                    "message": "You are not a member of this organization",
                },
            )

        organization_id = org_obj_id
    else:
        # Get user's organizations (use first one)
        user_orgs = await org_service.list_user_organizations(ObjectId(current_user["_id"]))
        if user_orgs:
            organization_id = user_orgs[0].id
        # If no organizations, organization_id will be None (backward compatible)

    # Create new project document
    now = datetime.utcnow()
    project_doc = {
        "userId": ObjectId(current_user["_id"]),
        "organizationId": organization_id,
        "name": request.name,
        "description": request.description,
        "createdAt": now,
        "updatedAt": now,
    }

    # Insert into database
    result = await db.projects.insert_one(project_doc)

    # Fetch the created project
    created_project = await db.projects.find_one({"_id": result.inserted_id})

    return ProjectResponse(
        id=str(created_project["_id"]),
        user_id=str(created_project["userId"]),
        organization_id=str(created_project["organizationId"]) if created_project.get("organizationId") else None,
        name=created_project["name"],
        description=created_project.get("description"),
        created_at=created_project["createdAt"].isoformat(),
        updated_at=created_project["updatedAt"].isoformat(),
    )


@router.get(
    "",
    response_model=ProjectListResponse,
    response_model_by_alias=True,
    summary="List all projects for current user",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        429: {"description": "Too many requests"},
    },
)
@limiter.limit("100/minute")
async def list_projects(
    request: Request,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> ProjectListResponse:
    """Get all projects belonging to the authenticated user.

    Projects are returned in reverse chronological order (newest first).

    Args:
        current_user: Current authenticated user (injected by dependency)

    Returns:
        ProjectListResponse with list of projects and total count
    """
    db = get_database()

    # Query projects for this user, sorted by creation date (newest first)
    cursor = db.projects.find(
        {"userId": ObjectId(current_user["_id"])}
    ).sort("createdAt", -1)

    projects = []
    async for project_doc in cursor:
        project_id = project_doc["_id"]

        # Count sources for this project
        sources_count = await db.sources.count_documents({"projectId": project_id})

        # Count total posts for this project (only successfully generated posts)
        posts_count = await db.posts.count_documents({
            "projectId": project_id,
            "status": {"$in": ["generated", "review", "scheduled", "published"]}
        })

        # Count published posts
        published_count = await db.posts.count_documents({
            "projectId": project_id,
            "status": "published"
        })

        projects.append(ProjectResponse(
            id=str(project_id),
            user_id=str(project_doc["userId"]),
            organization_id=str(project_doc["organizationId"]) if project_doc.get("organizationId") else None,
            name=project_doc["name"],
            description=project_doc.get("description"),
            sources_count=sources_count,
            posts_count=posts_count,
            published_count=published_count,
            created_at=project_doc["createdAt"].isoformat(),
            updated_at=project_doc["updatedAt"].isoformat(),
        ))

    return ProjectListResponse(
        projects=projects,
        total=len(projects),
    )


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    response_model_by_alias=True,
    summary="Get a single project by ID",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        404: {"description": "Project not found or access denied"},
    },
)
async def get_project(
    project_id: str,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> ProjectResponse:
    """Get a specific project by ID.

    Only returns the project if it belongs to the authenticated user.

    Args:
        project_id: MongoDB ObjectId of the project
        current_user: Current authenticated user (injected by dependency)

    Returns:
        ProjectResponse with project data

    Raises:
        HTTPException: 404 if project not found or doesn't belong to user
    """
    db = get_database()

    # Validate ObjectId format
    if not ObjectId.is_valid(project_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PROJECT_NOT_FOUND",
                "message": ERROR_STRINGS["PROJECT_NOT_FOUND"],
            },
        )

    # Query project with ownership check
    project_doc = await db.projects.find_one({
        "_id": ObjectId(project_id),
        "userId": ObjectId(current_user["_id"]),
    })

    if not project_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PROJECT_NOT_FOUND",
                "message": ERROR_STRINGS["PROJECT_NOT_FOUND"],
            },
        )

    # Count sources for this project
    sources_count = await db.sources.count_documents({"projectId": ObjectId(project_id)})

    # Count total posts for this project (only successfully generated posts)
    posts_count = await db.posts.count_documents({
        "projectId": ObjectId(project_id),
        "status": {"$in": ["generated", "review", "scheduled", "published"]}
    })

    # Count published posts
    published_count = await db.posts.count_documents({
        "projectId": ObjectId(project_id),
        "status": "published"
    })

    return ProjectResponse(
        id=str(project_doc["_id"]),
        user_id=str(project_doc["userId"]),
        organization_id=str(project_doc["organizationId"]) if project_doc.get("organizationId") else None,
        name=project_doc["name"],
        description=project_doc.get("description"),
        sources_count=sources_count,
        posts_count=posts_count,
        published_count=published_count,
        created_at=project_doc["createdAt"].isoformat(),
        updated_at=project_doc["updatedAt"].isoformat(),
    )


@router.put(
    "/{project_id}",
    response_model=ProjectResponse,
    response_model_by_alias=True,
    summary="Update a project",
    responses={
        400: {"description": "Bad request - no fields to update"},
        401: {"description": "Unauthorized - authentication required"},
        404: {"description": "Project not found or access denied"},
    },
)
async def update_project(
    project_id: str,
    request: ProjectUpdateRequest,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> ProjectResponse:
    """Update a project's name and/or description.

    Only allows updates if the project belongs to the authenticated user.
    At least one field (name or description) must be provided.

    Args:
        project_id: MongoDB ObjectId of the project to update
        request: Project update request with optional name and description
        current_user: Current authenticated user (injected by dependency)

    Returns:
        ProjectResponse with updated project data

    Raises:
        HTTPException: 400 if no fields provided, 404 if project not found
    """
    db = get_database()

    # Validate ObjectId format
    if not ObjectId.is_valid(project_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PROJECT_NOT_FOUND",
                "message": ERROR_STRINGS["PROJECT_NOT_FOUND"],
            },
        )

    # Build update document
    update_doc = {}
    if request.name is not None:
        update_doc["name"] = request.name
    if request.description is not None:
        update_doc["description"] = request.description

    # Validate at least one field is provided
    if not update_doc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "NO_FIELDS_TO_UPDATE",
                "message": "At least one field (name or description) must be provided",
            },
        )

    # Always update the updatedAt timestamp
    update_doc["updatedAt"] = datetime.utcnow()

    # Update project with ownership check
    result = await db.projects.find_one_and_update(
        {
            "_id": ObjectId(project_id),
            "userId": ObjectId(current_user["_id"]),
        },
        {"$set": update_doc},
        return_document=True,
    )

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PROJECT_NOT_FOUND",
                "message": ERROR_STRINGS["PROJECT_NOT_FOUND"],
            },
        )

    # Count sources for this project
    sources_count = await db.sources.count_documents({"projectId": ObjectId(project_id)})

    # Count total posts for this project (only successfully generated posts)
    posts_count = await db.posts.count_documents({
        "projectId": ObjectId(project_id),
        "status": {"$in": ["generated", "review", "scheduled", "published"]}
    })

    # Count published posts
    published_count = await db.posts.count_documents({
        "projectId": ObjectId(project_id),
        "status": "published"
    })

    return ProjectResponse(
        id=str(result["_id"]),
        user_id=str(result["userId"]),
        organization_id=str(result["organizationId"]) if result.get("organizationId") else None,
        name=result["name"],
        description=result.get("description"),
        sources_count=sources_count,
        posts_count=posts_count,
        published_count=published_count,
        created_at=result["createdAt"].isoformat(),
        updated_at=result["updatedAt"].isoformat(),
    )


@router.delete(
    "/{project_id}",
    response_model=DeleteResponse,
    response_model_by_alias=True,
    summary="Delete a project",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        404: {"description": "Project not found or access denied"},
    },
)
async def delete_project(
    project_id: str,
    current_user: Annotated[dict, Depends(get_current_user)]
) -> DeleteResponse:
    """Delete a project by ID.

    Only allows deletion if the project belongs to the authenticated user.

    Args:
        project_id: MongoDB ObjectId of the project to delete
        current_user: Current authenticated user (injected by dependency)

    Returns:
        DeleteResponse with success message and deleted project ID

    Raises:
        HTTPException: 404 if project not found or doesn't belong to user
    """
    db = get_database()

    # Validate ObjectId format
    if not ObjectId.is_valid(project_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PROJECT_NOT_FOUND",
                "message": ERROR_STRINGS["PROJECT_NOT_FOUND"],
            },
        )

    # Delete project with ownership check
    result = await db.projects.delete_one({
        "_id": ObjectId(project_id),
        "userId": ObjectId(current_user["_id"]),
    })

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PROJECT_NOT_FOUND",
                "message": ERROR_STRINGS["PROJECT_NOT_FOUND"],
            },
        )

    return DeleteResponse(
        message=SUCCESS_STRINGS["PROJECT_DELETED"],
        deleted_id=project_id,
    )
