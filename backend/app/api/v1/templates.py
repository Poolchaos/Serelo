# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Content templates API endpoints."""
import logging
from datetime import datetime
from typing import List, Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.v1.users import get_current_user
from app.core.plan_gating import require_feature, Feature
from app.core.feature_utils import get_user_plan
from app.db.mongodb import get_database
from app.schemas.template import (
    TemplateCreate,
    TemplateUpdate,
    TemplateResponse,
    TemplateListResponse,
    ApplyTemplateRequest
)
from app.services.template_versioning import save_template_version

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/templates", tags=["templates"])


def _can_user_edit_template(template: dict, user_id: str) -> bool:
    """Check if user can edit a template."""
    # System templates cannot be edited
    if template.get("type") == "system":
        return False
    # User can only edit their own templates
    return str(template.get("userId")) == str(user_id)


def _can_user_delete_template(template: dict, user_id: str) -> bool:
    """Check if user can delete a template."""
    # System templates cannot be deleted
    if template.get("type") == "system":
        return False
    # User can only delete their own templates
    return str(template.get("userId")) == str(user_id)


def _format_template_response(template: dict, user_id: str) -> dict:
    """Format template for API response."""
    template["id"] = str(template["_id"])
    template["userId"] = str(template.get("userId")) if template.get("userId") else None
    template["can_edit"] = _can_user_edit_template(template, user_id)
    template["can_delete"] = _can_user_delete_template(template, user_id)

    # Remove MongoDB _id field
    if "_id" in template:
        del template["_id"]

    return template


@router.get("", response_model=TemplateListResponse)
async def list_templates(
    category: Optional[str] = Query(None, description="Filter by category"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    List available templates.

    **FREE users**: Can see up to 5 system templates (read-only)
    **STARTER+ users**: Can see all system templates + their custom templates
    """
    user_id = current_user["_id"]
    user_plan = await get_user_plan(current_user, db)

    # Build query
    query = {}

    if category:
        query["category"] = category

    # FREE users: Only system templates, limit to 5
    if user_plan == "free":
        query["type"] = "system"
        query["is_active"] = True

        templates_cursor = db.templates.find(query).limit(5).sort("usageCount", -1)
        templates = await templates_cursor.to_list(length=5)

        total = min(await db.templates.count_documents(query), 5)

        formatted_templates = [
            _format_template_response(t, str(user_id)) for t in templates
        ]

        return TemplateListResponse(
            items=formatted_templates,
            total=total,
            page=1,
            pageSize=5,
            hasMore=False
        )

    # STARTER+ users: System templates + user's personal templates
    system_query = {**query, "type": "system", "is_active": True}
    user_query = {**query, "userId": str(user_id), "is_active": {"$ne": False}, "isDeleted": {"$ne": True}}

    # Calculate pagination
    skip = (page - 1) * page_size

    # Get system templates
    system_templates = await db.templates.find(system_query).to_list(length=None)

    # Get user templates
    user_templates = await db.templates.find(user_query).to_list(length=None)

    # Combine and paginate
    all_templates = system_templates + user_templates
    total = len(all_templates)
    paginated_templates = all_templates[skip:skip + page_size]

    formatted_templates = [
        _format_template_response(t, str(user_id)) for t in paginated_templates
    ]

    return TemplateListResponse(
        items=formatted_templates,
        total=total,
        page=page,
        pageSize=page_size,
        hasMore=skip + page_size < total
    )


@router.get("/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get a specific template by ID."""
    user_id = current_user["_id"]

    try:
        template = await db.templates.find_one({"_id": ObjectId(template_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid template ID")

    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    # Check access: system templates are public, personal templates require ownership
    if template.get("type") == "personal" and str(template.get("userId")) != str(user_id):
        raise HTTPException(status_code=403, detail="Access denied")

    return _format_template_response(template, str(user_id))


@router.post("", response_model=TemplateResponse, status_code=status.HTTP_201_CREATED)
@require_feature(Feature.CUSTOM_TEMPLATES)  # STARTER+ only
async def create_template(
    template: TemplateCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Create a new custom template.

    **Requires**: STARTER plan or higher
    """
    user_id = current_user["_id"]

    # Check for duplicate name (per user)
    existing = await db.templates.find_one({
        "userId": str(user_id),
        "name": template.name,
        "isDeleted": {"$ne": True}
    })

    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"You already have a template named '{template.name}'"
        )

    # Create template document
    now = datetime.utcnow()
    template_doc = {
        "userId": str(user_id),
        "name": template.name,
        "description": template.description,
        "category": template.category,
        "tags": template.tags,
        "type": "personal",
        "structure": template.structure.dict(),
        "is_active": True,
        "usageCount": 0,
        "version": 1,
        "createdAt": now,
        "updatedAt": now
    }

    result = await db.templates.insert_one(template_doc)
    template_doc["_id"] = result.inserted_id

    logger.info(f"User {user_id} created template '{template.name}' (ID: {result.inserted_id})")

    return _format_template_response(template_doc, str(user_id))


@router.put("/{template_id}", response_model=TemplateResponse)
@require_feature(Feature.CUSTOM_TEMPLATES)  # STARTER+ only
async def update_template(
    template_id: str,
    template_update: TemplateUpdate,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Update an existing custom template.

    **Requires**: STARTER plan or higher
    **Note**: System templates cannot be modified
    """
    user_id = current_user["_id"]

    # Get existing template
    try:
        existing_template = await db.templates.find_one({"_id": ObjectId(template_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid template ID")

    if not existing_template:
        raise HTTPException(status_code=404, detail="Template not found")

    # Check ownership
    if not _can_user_edit_template(existing_template, str(user_id)):
        raise HTTPException(
            status_code=403,
            detail="You can only edit your own templates. System templates cannot be modified."
        )

    # Save current version to history before updating
    current_version = existing_template.get("version", 1)
    await save_template_version(
        db=db,
        template_id=template_id,
        template_data=existing_template,
        version=current_version
    )

    # Build update dict
    update_dict = {"updatedAt": datetime.utcnow(), "version": current_version + 1}

    if template_update.name is not None:
        # Check for duplicate name
        duplicate = await db.templates.find_one({
            "_id": {"$ne": ObjectId(template_id)},
            "userId": str(user_id),
            "name": template_update.name,
            "isDeleted": {"$ne": True}
        })
        if duplicate:
            raise HTTPException(
                status_code=400,
                detail=f"You already have a template named '{template_update.name}'"
            )
        update_dict["name"] = template_update.name

    if template_update.description is not None:
        update_dict["description"] = template_update.description

    if template_update.category is not None:
        update_dict["category"] = template_update.category

    if template_update.tags is not None:
        update_dict["tags"] = template_update.tags

    if template_update.structure is not None:
        update_dict["structure"] = template_update.structure.dict()

    # Update template
    await db.templates.update_one(
        {"_id": ObjectId(template_id)},
        {"$set": update_dict}
    )

    # Fetch updated template
    updated_template = await db.templates.find_one({"_id": ObjectId(template_id)})

    logger.info(f"User {user_id} updated template '{updated_template['name']}' (ID: {template_id})")

    return _format_template_response(updated_template, str(user_id))


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
@require_feature(Feature.CUSTOM_TEMPLATES)  # STARTER+ only
async def delete_template(
    template_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Delete a custom template.

    **Requires**: STARTER plan or higher
    **Note**: System templates cannot be deleted
    """
    user_id = current_user["_id"]

    # Get existing template
    try:
        existing_template = await db.templates.find_one({"_id": ObjectId(template_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid template ID")

    if not existing_template:
        raise HTTPException(status_code=404, detail="Template not found")

    # Check ownership
    if not _can_user_delete_template(existing_template, str(user_id)):
        raise HTTPException(
            status_code=403,
            detail="You can only delete your own templates. System templates cannot be deleted."
        )

    # Soft delete (mark as inactive)
    await db.templates.update_one(
        {"_id": ObjectId(template_id)},
        {"$set": {"is_active": False, "updatedAt": datetime.utcnow()}}
    )

    logger.info(f"User {user_id} deleted template '{existing_template['name']}' (ID: {template_id})")

    return None


@router.post("/{template_id}/apply")
async def apply_template(
    template_id: str,
    request: ApplyTemplateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Apply a template with variable values to generate a prompt.

    This endpoint substitutes template variables and returns the rendered prompt
    ready for content generation.
    """
    user_id = current_user["_id"]

    # Get template
    try:
        template = await db.templates.find_one({"_id": ObjectId(template_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid template ID")

    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    # Check access
    if template.get("type") == "personal" and str(template.get("userId")) != str(user_id):
        raise HTTPException(status_code=403, detail="Access denied")

    # Increment usage count
    await db.templates.update_one(
        {"_id": ObjectId(template_id)},
        {"$inc": {"usageCount": 1}}
    )

    # Get template structure
    structure = template.get("structure", {})
    prompt_template = structure.get("promptTemplate", "")
    template_variables = structure.get("variables", [])

    # Validate required variables are provided
    for var in template_variables:
        if var.get("required", True) and var["name"] not in request.variables:
            raise HTTPException(
                status_code=400,
                detail=f"Required variable '{var['name']}' not provided"
            )

    # Substitute variables in prompt
    rendered_prompt = prompt_template
    for var_name, var_value in request.variables.items():
        placeholder = f"{{{{{var_name}}}}}"
        rendered_prompt = rendered_prompt.replace(placeholder, var_value)

    # Add additional instructions if provided
    if request.additionalInstructions:
        rendered_prompt += f"\n\nAdditional instructions: {request.additionalInstructions}"

    return {
        "rendered_prompt": rendered_prompt,
        "template_name": template["name"],
        "template_category": template["category"],
        "tone": request.tone or structure.get("tone"),
        "word_count": request.wordCount or structure.get("wordCount")
    }
