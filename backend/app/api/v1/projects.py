"""Project management endpoints."""
from datetime import datetime
from typing import Annotated, List

from fastapi import APIRouter, HTTPException, status, Depends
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

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post(
    "",
    response_model=ProjectResponse,
    response_model_by_alias=False,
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

    # Create new project document
    now = datetime.utcnow()
    project_doc = {
        "userId": ObjectId(current_user["_id"]),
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
        name=created_project["name"],
        description=created_project.get("description"),
        created_at=created_project["createdAt"].isoformat(),
        updated_at=created_project["updatedAt"].isoformat(),
    )


@router.get(
    "",
    response_model=ProjectListResponse,
    response_model_by_alias=False,
    summary="List all projects for current user",
    responses={
        401: {"description": "Unauthorized - authentication required"},
    },
)
async def list_projects(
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
        projects.append(ProjectResponse(
            id=str(project_doc["_id"]),
            user_id=str(project_doc["userId"]),
            name=project_doc["name"],
            description=project_doc.get("description"),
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
    response_model_by_alias=False,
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

    return ProjectResponse(
        id=str(project_doc["_id"]),
        user_id=str(project_doc["userId"]),
        name=project_doc["name"],
        description=project_doc.get("description"),
        created_at=project_doc["createdAt"].isoformat(),
        updated_at=project_doc["updatedAt"].isoformat(),
    )


@router.delete(
    "/{project_id}",
    response_model=DeleteResponse,
    response_model_by_alias=False,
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
