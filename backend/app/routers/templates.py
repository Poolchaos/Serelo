# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Template Router - API endpoints for template CRUD operations
Handles /api/v1/templates endpoints with plan-based access control
"""

from typing import Optional, List, Annotated
from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse

from app.api.v1.users import get_current_user
from app.core.plan_gating import require_feature, Feature, get_template_limit
from app.schemas.template import (
    TemplateCreate,
    TemplateUpdate,
    TemplateResponse,
    TemplateListResponse
)
from app.services.template_service import TemplateService
from app.schemas.billing import PlanType
from app.db.mongodb import get_database
from app.core.feature_utils import get_user_plan as resolve_user_plan
from bson import ObjectId


router = APIRouter(prefix="/templates", tags=["templates"])


def template_to_response(template: dict) -> TemplateResponse:
    """Convert database template document to response schema"""
    return TemplateResponse(
        id=str(template["_id"]),
        name=template["name"],
        description=template["description"],
        category=template["category"],
        tags=template["tags"],
        type=template["type"],
        structure=template["structure"],
        userId=str(template["userId"]) if template.get("userId") else None,
        createdAt=template["createdAt"],
        updatedAt=template["updatedAt"],
        version=template["version"],
        usageCount=template["usageCount"]
    )


@router.get("", response_model=TemplateListResponse)
async def list_templates(
    category: Optional[str] = Query(None, description="Filter by category"),
    tags: Optional[str] = Query(None, description="Comma-separated list of tags"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: Annotated[dict, Depends(get_current_user)] = None
):
    """
    List templates accessible to the current user.

    **Access Rules:**
    - **FREE users**: See 5 system templates only
    - **STARTER+ users**: See all system templates + their personal templates

    **Filters:**
    - `category`: Filter by template category (social_media, blog, email, landing_page)
    - `tags`: Filter by tags (comma-separated)
    - `page`: Page number for pagination
    - `page_size`: Number of items per page (max 100)

    **Response:**
    Returns paginated list of templates with metadata.
    """
    # Parse tags if provided
    tag_list = [t.strip() for t in tags.split(",")] if tags else None

    # Get user's plan from subscription
    user_plan = await resolve_user_plan(current_user)

    # Get templates from service
    templates, total = await TemplateService.list_templates(
        user_id=str(current_user["_id"]),
        user_plan=user_plan,
        category=category,
        tags=tag_list,
        page=page,
        page_size=page_size
    )

    # Convert to response models
    items = [template_to_response(t) for t in templates]

    # Count user's personal templates for quota display
    from app.db.mongodb import get_database
    db = get_database()
    personal_count = await db.templates.count_documents({
        "userId": str(current_user["_id"]),
        "type": "personal",
        "isDeleted": {"$ne": True}
    })
    template_limit = get_template_limit(user_plan)

    return TemplateListResponse(
        items=items,
        total=total,
        page=page,
        pageSize=page_size,
        hasMore=(page * page_size) < total,
        personal_template_count=personal_count,
        template_limit=template_limit
    )


@router.get("/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: str,
    current_user: Annotated[dict, Depends(get_current_user)] = None
):
    """
    Get a single template by ID.

    **Access Rules:**
    - **System templates**: Accessible to all users
    - **Personal templates**: Only accessible to the owner

    **Errors:**
    - `404`: Template not found or deleted
    - `403`: Trying to access another user's personal template
    """
    # Get user's plan from subscription
    user_plan = await resolve_user_plan(current_user)

    template = await TemplateService.get_template(
        template_id=template_id,
        user_id=str(current_user["_id"]),
        user_plan=user_plan
    )

    return template_to_response(template)


@router.post("", response_model=TemplateResponse, status_code=status.HTTP_201_CREATED)
@require_feature(Feature.CUSTOM_TEMPLATES)
async def create_template(
    template_data: TemplateCreate,
    current_user: Annotated[dict, Depends(get_current_user)] = None,
    user_plan: PlanType = None
):
    """
    Create a new custom template.

    **Plan Required**: STARTER or higher

    **Validation:**
    - Template name must be unique per user
    - All variables in `structure.variables` must exist in `structure.promptTemplate`
    - Variable names must be valid identifiers (alphanumeric + underscores)
    - Variables of type 'select' must have options

    **Request Body:**
    ```json
    {
      "name": "Product Launch Email",
      "description": "Template for announcing new products",
      "category": "email",
      "tags": ["product-launch", "marketing"],
      "structure": {
        "promptTemplate": "Write an email announcing {{product_name}} for {{audience}}",
        "variables": [
          {
            "name": "product_name",
            "label": "Product Name",
            "type": "text",
            "required": true
          },
          {
            "name": "audience",
            "label": "Target Audience",
            "type": "text",
            "required": true
          }
        ],
        "tone": "professional",
        "wordCount": 250
      }
    }
    ```

    **Errors:**
    - `403`: User is on FREE plan
    - `409`: Template with this name already exists
    - `400`: Validation errors (invalid variables, etc.)
    """
    # Use user_plan from decorator if provided, otherwise get it
    if user_plan is None:
        user_plan = await resolve_user_plan(current_user)

    template = await TemplateService.create_template(
        user_id=str(current_user["_id"]),
        user_plan=user_plan,
        template_data=template_data
    )

    return template_to_response(template)


@router.patch("/{template_id}", response_model=TemplateResponse)
@require_feature(Feature.CUSTOM_TEMPLATES)
async def update_template(
    template_id: str,
    updates: TemplateUpdate,
    current_user: Annotated[dict, Depends(get_current_user)] = None,
    user_plan: PlanType = None
):
    """
    Update an existing custom template.

    **Plan Required**: STARTER or higher

    **Restrictions:**
    - Only the template owner can update their templates
    - System templates cannot be updated
    - Template name must remain unique per user if changed

    **Request Body:**
    All fields are optional. Only provided fields will be updated.

    ```json
    {
      "name": "Updated Template Name",
      "description": "Updated description",
      "tags": ["new-tag-1", "new-tag-2"]
    }
    ```

    **Versioning:**
    Each update increments the template's `version` number.

    **Errors:**
    - `403`: Not the template owner or trying to edit system template
    - `404`: Template not found
    - `409`: Updated name conflicts with existing template
    - `400`: Validation errors
    """
    # Use user_plan from decorator if provided, otherwise get it
    if user_plan is None:
        user_plan = await resolve_user_plan(current_user)

    template = await TemplateService.update_template(
        template_id=template_id,
        user_id=str(current_user["_id"]),
        user_plan=user_plan,
        updates=updates
    )

    return template_to_response(template)


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
@require_feature(Feature.CUSTOM_TEMPLATES)
async def delete_template(
    template_id: str,
    current_user: Annotated[dict, Depends(get_current_user)] = None,
    user_plan: PlanType = None
):
    """
    Delete a custom template (soft delete).

    **Plan Required**: STARTER or higher

    **Restrictions:**
    - Only the template owner can delete their templates
    - System templates cannot be deleted

    **Behavior:**
    Templates are soft-deleted (marked as deleted, not removed from database).
    This preserves historical data and usage statistics.

    **Errors:**
    - `403`: Not the template owner or trying to delete system template
    - `404`: Template not found
    """
    # Use user_plan from decorator if provided, otherwise get it
    if user_plan is None:
        user_plan = await resolve_user_plan(current_user)

    await TemplateService.delete_template(
        template_id=template_id,
        user_id=str(current_user["_id"]),
        user_plan=user_plan
    )

    return JSONResponse(status_code=status.HTTP_204_NO_CONTENT, content=None)
