# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Prompt template service for multi-LLM content generation (Release 3.0)."""
from typing import Optional, List, Dict, Any
from datetime import datetime
import re

from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db.mongodb import get_database
from app.models.prompt_template import (
    PromptTemplate,
    PromptTemplateScope,
    PromptVariable,
    LLMProvider
)


class PromptTemplateService:
    """Service for managing prompt templates across multi-LLM providers."""

    @staticmethod
    async def create_template(
        name: str,
        description: str,
        template_text: str,
        variables: List[Dict[str, Any]],
        scope: PromptTemplateScope,
        user_id: Optional[str] = None,
        organization_id: Optional[str] = None,
        llm_provider: Optional[LLMProvider] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        tags: Optional[List[str]] = None
    ) -> PromptTemplate:
        """Create a new prompt template.

        Args:
            name: Template name
            description: Template description
            template_text: Template content with {{variable}} placeholders
            variables: List of variable definitions
            scope: Template access scope (system/organization/user)
            user_id: Owner user ID (required for user scope)
            organization_id: Organization ID (required for organization scope)
            llm_provider: Recommended LLM provider
            temperature: Recommended temperature setting
            max_tokens: Recommended max tokens
            tags: Tags for categorization

        Returns:
            Created PromptTemplate

        Raises:
            HTTPException: If validation fails
        """
        db = get_database()

        # Convert variable dicts to PromptVariable objects
        variable_objects = [PromptVariable(**var) for var in variables]

        # Create template model (validation happens here)
        template = PromptTemplate(
            name=name,
            description=description,
            template_text=template_text,
            variables=variable_objects,
            scope=scope,
            user_id=ObjectId(user_id) if user_id else None,
            organization_id=ObjectId(organization_id) if organization_id else None,
            llm_provider=llm_provider,
            temperature=temperature,
            max_tokens=max_tokens,
            tags=tags or []
        )

        # Check for duplicate template name within scope
        existing = await PromptTemplateService._find_duplicate_template(
            db, name, scope, user_id, organization_id
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Template with name '{name}' already exists in this scope"
            )

        # Insert template
        template_dict = template.model_dump(by_alias=True, exclude={"id"})
        result = await db.prompt_templates.insert_one(template_dict)
        template.id = result.inserted_id

        return template

    @staticmethod
    async def get_template(
        template_id: str,
        user_id: Optional[str] = None,
        organization_id: Optional[str] = None
    ) -> PromptTemplate:
        """Get template by ID with access control.

        Args:
            template_id: Template ID
            user_id: Requesting user ID
            organization_id: User's organization ID

        Returns:
            PromptTemplate

        Raises:
            HTTPException: If template not found or access denied
        """
        db = get_database()

        template_dict = await db.prompt_templates.find_one({
            "_id": ObjectId(template_id),
            "is_active": True  # Only return active templates
        })
        if not template_dict:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found"
            )

        template = PromptTemplate(**template_dict)

        # Check access permissions
        if not PromptTemplateService._can_access_template(template, user_id, organization_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,  # Security: don't reveal existence
                detail="Template not found"
            )

        return template

    @staticmethod
    async def list_templates(
        user_id: Optional[str] = None,
        organization_id: Optional[str] = None,
        scope: Optional[PromptTemplateScope] = None,
        llm_provider: Optional[LLMProvider] = None,
        tags: Optional[List[str]] = None,
        include_system: bool = True,
        skip: int = 0,
        limit: int = 50
    ) -> tuple[List[PromptTemplate], int]:
        """List templates accessible to user with filtering.

        Args:
            user_id: Requesting user ID
            organization_id: User's organization ID
            scope: Filter by scope
            llm_provider: Filter by LLM provider
            tags: Filter by tags (any match)
            include_system: Include system templates
            skip: Number of records to skip (pagination)
            limit: Maximum number of records to return

        Returns:
            Tuple of (templates list, total count)
        """
        db = get_database()

        # Build query
        query: Dict[str, Any] = {"is_active": True}

        # Access control: user can see system + their own + their organization's
        or_conditions = []
        if include_system:
            or_conditions.append({"scope": PromptTemplateScope.SYSTEM})
        if user_id:
            or_conditions.append({"scope": PromptTemplateScope.USER, "userId": ObjectId(user_id)})  # MongoDB field name
        if organization_id:
            or_conditions.append({"scope": PromptTemplateScope.ORGANIZATION, "organizationId": ObjectId(organization_id)})  # MongoDB field name

        if or_conditions:
            query["$or"] = or_conditions
        else:
            # No access conditions = only system templates
            query["scope"] = PromptTemplateScope.SYSTEM

        # Apply filters
        if scope:
            query["scope"] = scope
        if llm_provider:
            query["llm_provider"] = llm_provider
        if tags:
            query["tags"] = {"$in": tags}

        # Get total count
        total = await db.prompt_templates.count_documents(query)

        # Fetch paginated results
        cursor = db.prompt_templates.find(query).sort("createdAt", -1).skip(skip).limit(limit)
        template_dicts = await cursor.to_list(length=limit)

        templates = [PromptTemplate(**t) for t in template_dicts]

        return templates, total

    @staticmethod
    async def update_template(
        template_id: str,
        user_id: str,
        organization_id: Optional[str] = None,
        name: Optional[str] = None,
        description: Optional[str] = None,
        template_text: Optional[str] = None,
        variables: Optional[List[Dict[str, Any]]] = None,
        llm_provider: Optional[LLMProvider] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        tags: Optional[List[str]] = None,
        is_active: Optional[bool] = None
    ) -> PromptTemplate:
        """Update template with access control.

        Args:
            template_id: Template ID
            user_id: Requesting user ID
            organization_id: User's organization ID
            name: Updated name
            description: Updated description
            template_text: Updated template text
            variables: Updated variables
            llm_provider: Updated LLM provider
            temperature: Updated temperature
            max_tokens: Updated max tokens
            tags: Updated tags
            is_active: Updated active status

        Returns:
            Updated PromptTemplate

        Raises:
            HTTPException: If template not found, access denied, or validation fails
        """
        db = get_database()

        # Fetch existing template
        template = await PromptTemplateService.get_template(template_id, user_id, organization_id)

        # System templates cannot be modified by users
        if template.scope == PromptTemplateScope.SYSTEM:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot modify system templates"
            )

        # Check ownership for user templates
        if template.scope == PromptTemplateScope.USER and str(template.user_id) != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot modify templates owned by other users"
            )

        # Check organization membership for organization templates
        if template.scope == PromptTemplateScope.ORGANIZATION:
            if not organization_id or str(template.organization_id) != organization_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Cannot modify templates from other organizations"
                )

        # Build update dict
        update_dict: Dict[str, Any] = {"updated_at": datetime.utcnow()}

        if name is not None:
            # Check for duplicate name
            existing = await PromptTemplateService._find_duplicate_template(
                db, name, template.scope,
                str(template.user_id) if template.user_id else None,
                str(template.organization_id) if template.organization_id else None,
                exclude_id=template_id
            )
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Template with name '{name}' already exists in this scope"
                )
            update_dict["name"] = name

        if description is not None:
            update_dict["description"] = description
        if template_text is not None:
            update_dict["template_text"] = template_text
        if variables is not None:
            # Convert to PromptVariable objects for validation
            variable_objects = [PromptVariable(**var) for var in variables]
            update_dict["variables"] = [v.model_dump() for v in variable_objects]
        if llm_provider is not None:
            update_dict["llm_provider"] = llm_provider
        if temperature is not None:
            update_dict["temperature"] = temperature
        if max_tokens is not None:
            update_dict["max_tokens"] = max_tokens
        if tags is not None:
            update_dict["tags"] = tags
        if is_active is not None:
            update_dict["is_active"] = is_active

        # Validate template variables if template_text or variables changed
        if template_text or variables:
            final_text = template_text if template_text else template.template_text
            final_vars = variables if variables else [v.model_dump() for v in template.variables]
            final_var_objects = [PromptVariable(**v) for v in final_vars]
            PromptTemplateService._validate_template_variables(final_text, final_var_objects)

        # Update in database
        await db.prompt_templates.update_one(
            {"_id": ObjectId(template_id)},
            {"$set": update_dict}
        )

        # Fetch and return updated template
        return await PromptTemplateService.get_template(template_id, user_id, organization_id)

    @staticmethod
    async def delete_template(
        template_id: str,
        user_id: str,
        organization_id: Optional[str] = None
    ) -> None:
        """Delete template with access control (soft delete).

        Args:
            template_id: Template ID
            user_id: Requesting user ID
            organization_id: User's organization ID

        Raises:
            HTTPException: If template not found, access denied, or is system template
        """
        db = get_database()

        # Fetch template and check permissions (same as update)
        template = await PromptTemplateService.get_template(template_id, user_id, organization_id)

        if template.scope == PromptTemplateScope.SYSTEM:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot delete system templates"
            )

        if template.scope == PromptTemplateScope.USER and str(template.user_id) != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot delete templates owned by other users"
            )

        if template.scope == PromptTemplateScope.ORGANIZATION:
            if not organization_id or str(template.organization_id) != organization_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Cannot delete templates from other organizations"
                )

        # Soft delete
        await db.prompt_templates.update_one(
            {"_id": ObjectId(template_id)},
            {"$set": {"is_active": False, "updated_at": datetime.utcnow()}}
        )

    @staticmethod
    async def render_template(
        template_id: str,
        variable_values: Dict[str, Any],
        user_id: Optional[str] = None,
        organization_id: Optional[str] = None
    ) -> str:
        """Render template by substituting variables.

        Args:
            template_id: Template ID
            variable_values: Dict of variable_name -> value
            user_id: Requesting user ID
            organization_id: User's organization ID

        Returns:
            Rendered template text

        Raises:
            HTTPException: If template not found, access denied, or missing required variables
        """
        # Fetch template
        template = await PromptTemplateService.get_template(template_id, user_id, organization_id)

        # Increment usage count
        db = get_database()
        await db.prompt_templates.update_one(
            {"_id": ObjectId(template_id)},
            {"$inc": {"usage_count": 1}}
        )

        # Validate required variables are provided
        missing_vars = []
        for var in template.variables:
            if var.required and var.name not in variable_values:
                missing_vars.append(var.name)

        if missing_vars:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Missing required variables: {', '.join(missing_vars)}"
            )

        # Substitute variables in template text
        rendered_text = template.template_text
        for var in template.variables:
            value = variable_values.get(var.name, var.default_value)
            if value is not None:
                # Replace {{variable_name}} with value
                rendered_text = rendered_text.replace(f"{{{{{var.name}}}}}", str(value))

        return rendered_text

    # Helper methods

    @staticmethod
    async def _find_duplicate_template(
        db: AsyncIOMotorDatabase,
        name: str,
        scope: PromptTemplateScope,
        user_id: Optional[str],
        organization_id: Optional[str],
        exclude_id: Optional[str] = None
    ) -> Optional[dict]:
        """Check for duplicate template name within scope."""
        query: Dict[str, Any] = {
            "name": name,
            "scope": scope,
            "is_active": True
        }

        if scope == PromptTemplateScope.USER and user_id:
            query["userId"] = ObjectId(user_id)  # MongoDB field name (alias)
        elif scope == PromptTemplateScope.ORGANIZATION and organization_id:
            query["organizationId"] = ObjectId(organization_id)  # MongoDB field name (alias)

        if exclude_id:
            query["_id"] = {"$ne": ObjectId(exclude_id)}

        return await db.prompt_templates.find_one(query)

    @staticmethod
    def _can_access_template(
        template: PromptTemplate,
        user_id: Optional[str],
        organization_id: Optional[str]
    ) -> bool:
        """Check if user can access template."""
        # System templates are accessible to all
        if template.scope == PromptTemplateScope.SYSTEM:
            return True

        # User templates are accessible to owner only
        if template.scope == PromptTemplateScope.USER:
            return user_id and str(template.user_id) == user_id

        # Organization templates are accessible to organization members
        if template.scope == PromptTemplateScope.ORGANIZATION:
            return organization_id and str(template.organization_id) == organization_id

        return False

    @staticmethod
    def _validate_template_variables(template_text: str, variables: List[PromptVariable]) -> None:
        """Validate that all {{variables}} in template are defined.

        Raises:
            HTTPException: If undefined variables found
        """
        # Extract variable names from template text
        variable_pattern = r'\{\{(\w+)\}\}'
        template_vars = set(re.findall(variable_pattern, template_text))

        # Get defined variable names
        defined_vars = {var.name for var in variables}

        # Check for undefined variables
        undefined_vars = template_vars - defined_vars
        if undefined_vars:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Template uses undefined variables: {', '.join(sorted(undefined_vars))}"
            )
