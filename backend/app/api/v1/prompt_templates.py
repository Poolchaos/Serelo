# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Prompt template management endpoints (Release 3.0)."""
from typing import Annotated, Optional, List

from fastapi import APIRouter, HTTPException, status, Depends, Query
from bson import ObjectId
from pydantic import ValidationError as PydanticValidationError

from app.core.dependencies import get_current_user, require_admin
from app.core.plan_gating import require_feature, Feature, get_prompt_template_limit
from app.models.user import User
from app.schemas.prompt_template import (
    PromptTemplateCreate,
    PromptTemplateUpdate,
    PromptTemplateResponse,
    PromptTemplateListResponse,
    RenderTemplateRequest,
    RenderTemplateResponse
)
from app.services.prompt_template_service import PromptTemplateService
from app.services.organization_service import OrganizationService
from app.db.mongodb import get_database
from app.models.prompt_template import PromptTemplateScope, LLMProvider

router = APIRouter(prefix="/prompt-templates", tags=["Prompt Templates"])


def _to_response(template) -> PromptTemplateResponse:
    """Convert PromptTemplate model to response schema."""
    return PromptTemplateResponse(
        _id=str(template.id),
        name=template.name,
        description=template.description,
        template_text=template.template_text,
        variables=[v.model_dump() for v in template.variables],
        scope=template.scope,
        user_id=str(template.user_id) if template.user_id else None,
        organization_id=str(template.organization_id) if template.organization_id else None,
        llm_provider=template.llm_provider,
        temperature=template.temperature,
        max_tokens=template.max_tokens,
        is_active=template.is_active,
        usage_count=template.usage_count,
        tags=template.tags,
        createdAt=template.created_at,
        updatedAt=template.updated_at
    )


async def _get_user_organization_id(current_user: User) -> Optional[str]:
    """Get user's organization ID if they belong to one."""
    db = get_database()
    org_service = OrganizationService()

    # Get user's active organization membership
    member = await db.organization_members.find_one({
        "userId": current_user.id,
        "status": "active"
    })

    if member:
        return str(member["organizationId"])
    return None


@router.post(
    "",
    response_model=PromptTemplateResponse,
    response_model_by_alias=True,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new prompt template",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        403: {"description": "Forbidden - plan limit reached or feature not available"},
        409: {"description": "Conflict - template name already exists in scope"}
    }
)
@require_feature(Feature.CUSTOM_PROMPT_TEMPLATES)
async def create_template(
    request: PromptTemplateCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db=Depends(get_database),
    user_plan=None  # Injected by @require_feature
) -> PromptTemplateResponse:
    """Create a new prompt template.

    Supports three scopes:
    - USER: Private to the creating user
    - ORGANIZATION: Shared within organization (requires organization membership)
    - SYSTEM: Global templates (admin only - not yet implemented)

    Args:
        request: Template creation request
        current_user: Current authenticated user

    Returns:
        Created template
    """
    user_id = str(current_user.id)
    organization_id = None

    # Check prompt template count limit for user's plan
    if request.scope == PromptTemplateScope.USER:
        pt_limit = get_prompt_template_limit(user_plan)
        if pt_limit != -1:  # -1 means unlimited
            db_conn = get_database()
            current_count = await db_conn.prompt_templates.count_documents({
                "userId": ObjectId(user_id),
                "scope": "user",
                "is_active": True
            })
            if current_count >= pt_limit:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"You've reached your plan's limit of {pt_limit} prompt templates. "
                           f"Upgrade your plan to create more."
                )

    # Validate scope and get organization_id
    if request.scope == PromptTemplateScope.ORGANIZATION:
        if request.organization_id:
            # User provided organization_id, validate they're a member
            db = get_database()
            org_service = OrganizationService()

            org_obj_id = ObjectId(request.organization_id)
            org = await org_service.get_organization(org_obj_id)

            if not org:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Organization not found"
                )

            member = await org_service.get_member(org_obj_id, current_user.id)
            if not member:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You are not a member of this organization"
                )

            organization_id = request.organization_id
        else:
            # Get user's default organization
            organization_id = await _get_user_organization_id(current_user)
            if not organization_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Organization scope requires organization_id or user must belong to an organization"
                )

    elif request.scope == PromptTemplateScope.SYSTEM:
        # Verify user has admin privileges for system templates
        from app.models.user import UserRole
        if current_user.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Creating system templates requires admin privileges"
            )
        # Admin verified, system template will be created

    # Create template
    try:
        template = await PromptTemplateService.create_template(
            name=request.name,
            description=request.description,
            template_text=request.template_text,
            variables=[v.model_dump() for v in request.variables],
            scope=request.scope,
            user_id=user_id if request.scope == PromptTemplateScope.USER else None,
            organization_id=organization_id if request.scope == PromptTemplateScope.ORGANIZATION else None,
            llm_provider=request.llm_provider,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            tags=request.tags
        )
    except PydanticValidationError as e:
        # Extract detailed error message from Pydantic validation error
        errors = e.errors()
        if errors and len(errors) > 0:
            # Get the first error's message which contains our custom error
            error_detail = errors[0].get('msg', str(e))
        else:
            error_detail = str(e)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=error_detail
        )
    except HTTPException:
        # Re-raise HTTP exceptions (e.g., from duplicate checks)
        raise

    return _to_response(template)


@router.get(
    "",
    response_model=PromptTemplateListResponse,
    summary="List prompt templates",
    responses={
        401: {"description": "Unauthorized - authentication required"}
    }
)
async def list_templates(
    current_user: Annotated[User, Depends(get_current_user)],
    db=Depends(get_database),
    scope: Optional[PromptTemplateScope] = Query(None, description="Filter by scope"),
    llm_provider: Optional[LLMProvider] = Query(None, description="Filter by LLM provider"),
    tags: Optional[str] = Query(None, description="Filter by tags (comma-separated)"),
    include_system: bool = Query(True, description="Include system templates"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=100, description="Maximum records to return")
) -> PromptTemplateListResponse:
    """List prompt templates accessible to the user.

    Returns:
    - System templates (if include_system=true)
    - User's personal templates
    - Organization templates (if user belongs to an organization)

    Args:
        current_user: Current authenticated user
        scope: Filter by scope
        llm_provider: Filter by LLM provider
        tags: Comma-separated tags to filter by
        include_system: Include system templates
        skip: Pagination offset
        limit: Maximum results

    Returns:
        List of templates with total count
    """
    user_id = str(current_user.id)
    organization_id = await _get_user_organization_id(current_user)

    # Parse tags
    tag_list = [t.strip() for t in tags.split(",")] if tags else None

    templates, total = await PromptTemplateService.list_templates(
        user_id=user_id,
        organization_id=organization_id,
        scope=scope,
        llm_provider=llm_provider,
        tags=tag_list,
        include_system=include_system,
        skip=skip,
        limit=limit
    )

    # Get user's prompt template count and plan limit
    from app.core.feature_utils import get_user_plan
    user_plan = await get_user_plan(current_user, db)
    pt_limit = get_prompt_template_limit(user_plan)

    db_conn = get_database()
    pt_count = await db_conn.prompt_templates.count_documents({
        "userId": ObjectId(user_id),
        "scope": "user",
        "is_active": True
    })

    return PromptTemplateListResponse(
        templates=[_to_response(t) for t in templates],
        total=total,
        skip=skip,
        limit=limit,
        prompt_template_count=pt_count,
        prompt_template_limit=pt_limit
    )


@router.get(
    "/{template_id}",
    response_model=PromptTemplateResponse,
    response_model_by_alias=True,
    summary="Get prompt template by ID",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        404: {"description": "Template not found or access denied"}
    }
)
async def get_template(
    template_id: str,
    current_user: Annotated[User, Depends(get_current_user)]
) -> PromptTemplateResponse:
    """Get a specific prompt template by ID.

    Args:
        template_id: Template ID
        current_user: Current authenticated user

    Returns:
        Template details
    """
    user_id = str(current_user.id)
    organization_id = await _get_user_organization_id(current_user)

    template = await PromptTemplateService.get_template(
        template_id=template_id,
        user_id=user_id,
        organization_id=organization_id
    )

    return _to_response(template)


@router.put(
    "/{template_id}",
    response_model=PromptTemplateResponse,
    response_model_by_alias=True,
    summary="Update prompt template",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        403: {"description": "Forbidden - cannot modify this template"},
        404: {"description": "Template not found"},
        409: {"description": "Conflict - template name already exists"}
    }
)
async def update_template(
    template_id: str,
    request: PromptTemplateUpdate,
    current_user: Annotated[User, Depends(get_current_user)]
) -> PromptTemplateResponse:
    """Update an existing prompt template.

    Only the template owner can update it. System templates cannot be modified.

    Args:
        template_id: Template ID
        request: Update request with fields to change
        current_user: Current authenticated user

    Returns:
        Updated template
    """
    user_id = str(current_user.id)
    organization_id = await _get_user_organization_id(current_user)

    template = await PromptTemplateService.update_template(
        template_id=template_id,
        user_id=user_id,
        organization_id=organization_id,
        name=request.name,
        description=request.description,
        template_text=request.template_text,
        variables=[v.model_dump() for v in request.variables] if request.variables else None,
        llm_provider=request.llm_provider,
        temperature=request.temperature,
        max_tokens=request.max_tokens,
        tags=request.tags,
        is_active=request.is_active
    )

    return _to_response(template)


@router.delete(
    "/{template_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete prompt template",
    responses={
        401: {"description": "Unauthorized - authentication required"},
        403: {"description": "Forbidden - cannot delete this template"},
        404: {"description": "Template not found"}
    }
)
async def delete_template(
    template_id: str,
    current_user: Annotated[User, Depends(get_current_user)]
) -> None:
    """Delete a prompt template (soft delete).

    Only the template owner can delete it. System templates cannot be deleted.

    Args:
        template_id: Template ID
        current_user: Current authenticated user
    """
    user_id = str(current_user.id)
    organization_id = await _get_user_organization_id(current_user)

    await PromptTemplateService.delete_template(
        template_id=template_id,
        user_id=user_id,
        organization_id=organization_id
    )


@router.post(
    "/{template_id}/render",
    response_model=RenderTemplateResponse,
    summary="Render template with variable values",
    responses={
        400: {"description": "Bad request - missing required variables"},
        401: {"description": "Unauthorized - authentication required"},
        404: {"description": "Template not found"}
    }
)
async def render_template(
    template_id: str,
    request: RenderTemplateRequest,
    current_user: Annotated[User, Depends(get_current_user)]
) -> RenderTemplateResponse:
    """Render a template by substituting variable values.

    This endpoint:
    - Validates all required variables are provided
    - Substitutes {{variable}} placeholders with provided values
    - Increments template usage counter

    Args:
        template_id: Template ID
        request: Variable values to substitute
        current_user: Current authenticated user

    Returns:
        Rendered template text
    """
    user_id = str(current_user.id)
    organization_id = await _get_user_organization_id(current_user)

    rendered_text = await PromptTemplateService.render_template(
        template_id=template_id,
        variable_values=request.variable_values,
        user_id=user_id,
        organization_id=organization_id
    )

    return RenderTemplateResponse(
        rendered_text=rendered_text,
        template_id=template_id
    )
