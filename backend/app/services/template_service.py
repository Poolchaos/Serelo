# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Template Service - Business logic for template operations
Handles CRUD operations, access control, and variable replacement
"""

from typing import Optional, List
from datetime import datetime
from bson import ObjectId
from fastapi import HTTPException, status
import re

from app.db.mongodb import get_database
from app.schemas.template import (
    TemplateCreate,
    TemplateUpdate,
    TemplateResponse,
    TemplateStructure,
    TemplateVariable
)
from app.schemas.billing import PlanType
from app.core.plan_gating import get_template_limit


class TemplateService:
    """Service for managing content templates"""

    @staticmethod
    async def list_templates(
        user_id: str,
        user_plan: PlanType,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        page: int = 1,
        page_size: int = 20
    ) -> tuple[List[dict], int]:
        """
        List templates accessible to user based on their plan

        FREE users: 5 system templates only
        STARTER+: All system templates + their personal templates
        """
        db = get_database()
        query = {"isDeleted": {"$ne": True}}

        # Build query based on plan
        if user_plan == PlanType.FREE:
            # FREE users see only system templates, limited to 5
            query["type"] = "system"
            page_size = min(page_size, 5)
        else:
            # STARTER+ users see all system templates + their personal templates
            query["$or"] = [
                {"type": "system"},
                {"type": "personal", "userId": user_id}
            ]

        # Apply filters
        if category:
            query["category"] = category

        if tags:
            query["tags"] = {"$in": tags}

        # Count total matching documents
        total = await db.templates.count_documents(query)

        # Fetch paginated results
        skip = (page - 1) * page_size
        cursor = db.templates.find(query).skip(skip).limit(page_size).sort("createdAt", -1)
        templates = await cursor.to_list(length=page_size)

        return templates, total

    @staticmethod
    async def get_template(template_id: str, user_id: str, user_plan: PlanType) -> dict:
        """
        Get a single template by ID

        Access rules:
        - System templates: accessible to all
        - Personal templates: only accessible to owner
        """
        db = get_database()

        if not ObjectId.is_valid(template_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found"
            )

        template = await db.templates.find_one({
            "_id": ObjectId(template_id),
            "isDeleted": {"$ne": True}
        })

        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found"
            )

        # Check access permissions
        if template["type"] == "personal" and str(template.get("userId")) != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to access this template"
            )

        return template

    @staticmethod
    async def create_template(
        user_id: str,
        user_plan: PlanType,
        template_data: TemplateCreate
    ) -> dict:
        """
        Create a new personal template

        Requires STARTER plan or higher
        """
        db = get_database()

        # Check plan access
        if user_plan == PlanType.FREE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Upgrade to Starter plan to create custom templates"
            )

        # Check template limit for plan
        template_limit = get_template_limit(user_plan)
        if template_limit != -1:  # -1 means unlimited
            current_count = await db.templates.count_documents({
                "userId": user_id,
                "type": "personal",
                "isDeleted": {"$ne": True}
            })
            if current_count >= template_limit:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"You've reached your plan's limit of {template_limit} custom templates. "
                           f"Upgrade your plan to create more."
                )

        # Check for duplicate name (per user)
        existing = await db.templates.find_one({
            "userId": user_id,
            "name": template_data.name,
            "isDeleted": {"$ne": True}
        })

        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"You already have a template named '{template_data.name}'. Please choose a different name."
            )

        # Create template document
        now = datetime.utcnow()
        template_doc = {
            "name": template_data.name,
            "description": template_data.description,
            "category": template_data.category,
            "tags": template_data.tags,
            "type": "personal",
            "structure": template_data.structure.dict(),
            "userId": user_id,
            "isDeleted": False,
            "createdAt": now,
            "updatedAt": now,
            "version": 1,
            "usageCount": 0
        }

        result = await db.templates.insert_one(template_doc)
        template_doc["_id"] = result.inserted_id

        return template_doc

    @staticmethod
    async def update_template(
        template_id: str,
        user_id: str,
        user_plan: PlanType,
        updates: TemplateUpdate
    ) -> dict:
        """
        Update an existing personal template

        Only the owner can update their templates
        System templates cannot be updated
        """
        db = get_database()

        if not ObjectId.is_valid(template_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found"
            )

        # Get existing template
        template = await db.templates.find_one({
            "_id": ObjectId(template_id),
            "isDeleted": {"$ne": True}
        })

        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found"
            )

        # Check if system template
        if template["type"] == "system":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot modify system templates"
            )

        # Check ownership
        if str(template.get("userId")) != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't own this template"
            )

        # Check for duplicate name if name is being changed
        if updates.name and updates.name != template["name"]:
            existing = await db.templates.find_one({
                "userId": user_id,
                "name": updates.name,
                "isDeleted": {"$ne": True},
                "_id": {"$ne": ObjectId(template_id)}
            })

            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"You already have a template named '{updates.name}'. Please choose a different name."
                )

        # Build update document
        update_doc = {
            "updatedAt": datetime.utcnow(),
            "version": template["version"] + 1
        }

        # Add fields that were provided
        update_fields = updates.dict(exclude_unset=True)
        if "structure" in update_fields:
            update_fields["structure"] = update_fields["structure"]

        update_doc.update(update_fields)

        # Update in database
        await db.templates.update_one(
            {"_id": ObjectId(template_id)},
            {"$set": update_doc}
        )

        # Return updated template
        updated_template = await db.templates.find_one({"_id": ObjectId(template_id)})
        return updated_template

    @staticmethod
    async def delete_template(
        template_id: str,
        user_id: str,
        user_plan: PlanType
    ) -> None:
        """
        Soft delete a personal template

        Only the owner can delete their templates
        System templates cannot be deleted
        """
        db = get_database()

        if not ObjectId.is_valid(template_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found"
            )

        # Get existing template
        template = await db.templates.find_one({
            "_id": ObjectId(template_id),
            "isDeleted": {"$ne": True}
        })

        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found"
            )

        # Check if system template
        if template["type"] == "system":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot delete system templates"
            )

        # Check ownership
        if str(template.get("userId")) != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't own this template"
            )

        # Soft delete
        await db.templates.update_one(
            {"_id": ObjectId(template_id)},
            {"$set": {"isDeleted": True, "updatedAt": datetime.utcnow()}}
        )

    @staticmethod
    def apply_variables(prompt_template: str, variables: dict[str, str], required_variables: List[TemplateVariable]) -> str:
        """
        Replace {{variable}} placeholders with actual values

        Validates that all required variables are provided
        """
        # Check required variables
        for var in required_variables:
            if var.required and var.name not in variables:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Required variable '{var.name}' not provided"
                )

        # Replace all {{variable}} placeholders
        result = prompt_template
        for name, value in variables.items():
            placeholder = f"{{{{{name}}}}}"
            result = result.replace(placeholder, value)

        # Check if any required placeholders remain
        remaining = re.findall(r'\{\{(\w+)\}\}', result)
        if remaining:
            missing_required = [var.name for var in required_variables if var.required and var.name in remaining]
            if missing_required:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Missing values for required variables: {', '.join(missing_required)}"
                )

        return result

    @staticmethod
    async def increment_usage_count(template_id: str) -> None:
        """Increment the usage count for a template"""
        db = get_database()

        if not ObjectId.is_valid(template_id):
            return

        await db.templates.update_one(
            {"_id": ObjectId(template_id)},
            {"$inc": {"usageCount": 1}}
        )
