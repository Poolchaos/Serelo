# Content Templates - Comprehensive Implementation Plan
**Feature**: 20+ Content Templates (STARTER Plan Feature)
**Priority**: HIGH (Quick Win)
**Estimated Timeline**: 1-2 weeks
**Status**: Planning Phase

---

## Table of Contents
1. [Executive Summary](#executive-summary)
2. [Database Schema](#database-schema)
3. [Backend Implementation](#backend-implementation)
4. [Frontend Implementation](#frontend-implementation)
5. [System Templates](#system-templates)
6. [Integration Points](#integration-points)
7. [Testing Strategy](#testing-strategy)
8. [Deployment Plan](#deployment-plan)
9. [Success Metrics](#success-metrics)

---

## Executive Summary

### Vision
Templates are the primary **workflow automation tool** for users. They eliminate repetitive setup and codify successful content strategies. Users can turn any successful post into a reusable "playbook" with one click.

### MVP Scope
- ✅ Read-only access to 20+ pre-built system templates (all users)
- ✅ Full CRUD for personal custom templates (STARTER+ plans)
- ✅ Template variables with placeholder replacement (`{{product}}`, `{{target_audience}}`)
- ✅ Template selection in single post generation UI
- ✅ Template support in bulk CSV generation (optional `template_id` column)
- ✅ Plan gating enforcement (FREE: 5 templates readonly, STARTER+: all + custom)

### Out of Scope (Post-MVP)
- ❌ Team-shared templates (PRO/BUSINESS feature - deferred)
- ❌ Conditional sections in templates
- ❌ Smart suggestions based on project context
- ❌ Template marketplace
- ❌ Advanced versioning with rollback

### Success Criteria
- 20+ system templates available at launch
- STARTER users can create custom templates within 2 minutes
- Template usage increases post generation by 30%+
- Zero security vulnerabilities in plan gating

---

## Database Schema

### Collection: `templates`

```javascript
{
  _id: ObjectId,

  // Template Metadata
  name: String,                    // "LinkedIn Thought Leadership Post"
  description: String,              // "A professional thought leadership post..."
  category: String,                 // "social_media" | "blog" | "email" | "landing_page"
  tags: [String],                   // ["linkedin", "b2b", "professional"]

  // Template Type & Ownership
  type: String,                     // "system" | "personal"
  userId: ObjectId | null,          // null for system templates, userId for personal

  // Template Content Structure
  structure: {
    channel: String,                // "linkedin" | "blog" | "twitter" | "facebook"
    targetWordCount: Number,        // 300 for LinkedIn, 1500 for blog, etc.
    tone: String,                   // "professional" | "casual" | "witty" | "technical"

    // Prompt template with variables
    promptTemplate: String,         // "Write a {{tone}} LinkedIn post about {{topic}} for {{target_audience}}"

    // Required and optional variables
    variables: [{
      name: String,                 // "topic"
      label: String,                // "Topic or theme"
      type: String,                 // "text" | "textarea" | "select"
      required: Boolean,
      placeholder: String,          // "e.g., AI in healthcare"
      defaultValue: String | null,
      options: [String] | null      // For select type
    }],

    // Pre-filled custom instructions
    customInstructions: String | null,

    // SEO configuration (for blog templates)
    seoConfig: {
      includeMetaDescription: Boolean,
      targetKeyword: String | null,
      includeSchema: Boolean
    } | null
  },

  // Versioning
  version: Number,                  // Simple integer versioning (1, 2, 3...)

  // Analytics
  usageCount: Number,               // How many times this template was used

  // Timestamps
  createdAt: Date,
  updatedAt: Date,

  // Soft delete
  isDeleted: Boolean,
  deletedAt: Date | null
}
```

### Indexes

```javascript
// Query performance
db.templates.createIndex({ userId: 1, isDeleted: 1 })
db.templates.createIndex({ type: 1, category: 1, isDeleted: 1 })
db.templates.createIndex({ tags: 1 })

// Unique constraints
db.templates.createIndex(
  { userId: 1, name: 1 },
  { unique: true, partialFilterExpression: { userId: { $ne: null }, isDeleted: false } }
)
```

### Sample System Template Document

```javascript
{
  _id: ObjectId("67890..."),
  name: "LinkedIn Thought Leadership Post",
  description: "Share your professional insights and build authority in your industry",
  category: "social_media",
  tags: ["linkedin", "b2b", "professional", "thought-leadership"],
  type: "system",
  userId: null,
  structure: {
    channel: "linkedin",
    targetWordCount: 300,
    tone: "professional",
    promptTemplate: "Write a professional LinkedIn post about {{topic}} that provides valuable insights for {{target_audience}}. The post should establish thought leadership and include a compelling hook, 2-3 key insights, and a call-to-action for engagement.",
    variables: [
      {
        name: "topic",
        label: "Topic or Theme",
        type: "text",
        required: true,
        placeholder: "e.g., The future of remote work",
        defaultValue: null,
        options: null
      },
      {
        name: "target_audience",
        label: "Target Audience",
        type: "text",
        required: true,
        placeholder: "e.g., HR professionals and team leaders",
        defaultValue: null,
        options: null
      }
    ],
    customInstructions: "Include relevant emojis for visual breaks. Use short paragraphs for readability. End with a question to drive comments.",
    seoConfig: null
  },
  version: 1,
  usageCount: 0,
  createdAt: ISODate("2025-10-23T10:00:00Z"),
  updatedAt: ISODate("2025-10-23T10:00:00Z"),
  isDeleted: false,
  deletedAt: null
}
```

### Sample Personal Template Document

```javascript
{
  _id: ObjectId("12345..."),
  name: "My Product Launch Announcement",
  description: "My proven format for announcing new features to customers",
  category: "social_media",
  tags: ["product-launch", "announcement", "linkedin"],
  type: "personal",
  userId: ObjectId("user123..."),
  structure: {
    channel: "linkedin",
    targetWordCount: 250,
    tone: "casual",
    promptTemplate: "Write an exciting announcement about our new {{feature_name}} that solves {{problem}} for {{customer_type}}. Highlight the key benefit and include a clear call-to-action to {{cta}}.",
    variables: [
      {
        name: "feature_name",
        label: "Feature Name",
        type: "text",
        required: true,
        placeholder: "e.g., AI-powered content calendar",
        defaultValue: null,
        options: null
      },
      {
        name: "problem",
        label: "Problem It Solves",
        type: "textarea",
        required: true,
        placeholder: "e.g., Spending hours planning social media content",
        defaultValue: null,
        options: null
      },
      {
        name: "customer_type",
        label: "Target Customer",
        type: "text",
        required: true,
        placeholder: "e.g., busy marketing managers",
        defaultValue: null,
        options: null
      },
      {
        name: "cta",
        label: "Call to Action",
        type: "select",
        required: true,
        placeholder: null,
        defaultValue: "try it free",
        options: ["try it free", "book a demo", "learn more", "join the waitlist"]
      }
    ],
    customInstructions: "Use enthusiastic but not hyperbolic language. Keep it under 200 words. Always include a visual or demo link.",
    seoConfig: null
  },
  version: 1,
  usageCount: 47,
  createdAt: ISODate("2025-09-15T14:30:00Z"),
  updatedAt: ISODate("2025-10-20T09:15:00Z"),
  isDeleted: false,
  deletedAt: null
}
```

---

## Backend Implementation

### Phase 1: Core Template System (Days 1-3)

#### 1.1 Feature Gating Update

**File**: `backend/app/core/plan_gating.py`

Add template features to the Feature enum (already exists, verify mapping):

```python
class Feature(str, Enum):
    # ... existing features ...
    CUSTOM_TEMPLATES = "custom_templates"  # Already defined
```

Verify FEATURE_PLANS mapping:

```python
FEATURE_PLANS: dict[Feature, List[PlanType]] = {
    # ... existing mappings ...
    Feature.CUSTOM_TEMPLATES: [PlanType.STARTER, PlanType.PRO],
}
```

#### 1.2 Template Schema Models

**File**: `backend/app/schemas/templates.py` (NEW)

```python
"""
Template schemas for content generation.
"""
from datetime import datetime
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field, validator
from bson import ObjectId


class TemplateType(str, Enum):
    """Template ownership type"""
    SYSTEM = "system"
    PERSONAL = "personal"


class TemplateCategory(str, Enum):
    """Template category for organization"""
    SOCIAL_MEDIA = "social_media"
    BLOG = "blog"
    EMAIL = "email"
    LANDING_PAGE = "landing_page"


class VariableType(str, Enum):
    """Variable input type"""
    TEXT = "text"
    TEXTAREA = "textarea"
    SELECT = "select"


class TemplateVariable(BaseModel):
    """Template variable configuration"""
    name: str = Field(..., description="Variable name (no spaces, lowercase)")
    label: str = Field(..., description="Human-readable label")
    type: VariableType = Field(default=VariableType.TEXT)
    required: bool = Field(default=True)
    placeholder: Optional[str] = Field(None, description="Placeholder text")
    defaultValue: Optional[str] = Field(None, description="Default value")
    options: Optional[List[str]] = Field(None, description="Options for select type")

    @validator('name')
    def validate_variable_name(cls, v):
        """Ensure variable name is lowercase with underscores only"""
        if not v.replace('_', '').isalnum() or not v.islower():
            raise ValueError('Variable name must be lowercase alphanumeric with underscores')
        return v


class SEOConfig(BaseModel):
    """SEO configuration for templates"""
    includeMetaDescription: bool = Field(default=True)
    targetKeyword: Optional[str] = None
    includeSchema: bool = Field(default=False)


class TemplateStructure(BaseModel):
    """Template content structure"""
    channel: str = Field(..., description="Target channel (linkedin, blog, etc.)")
    targetWordCount: int = Field(..., gt=0, description="Target word count")
    tone: str = Field(..., description="Content tone")
    promptTemplate: str = Field(..., description="Prompt with {{variables}}")
    variables: List[TemplateVariable] = Field(default_factory=list)
    customInstructions: Optional[str] = None
    seoConfig: Optional[SEOConfig] = None

    @validator('promptTemplate')
    def validate_prompt_template(cls, v, values):
        """Ensure all variables in prompt are defined"""
        import re
        variables_in_prompt = set(re.findall(r'\{\{(\w+)\}\}', v))
        if 'variables' in values:
            defined_variables = {var.name for var in values['variables']}
            undefined = variables_in_prompt - defined_variables
            if undefined:
                raise ValueError(f'Undefined variables in prompt: {undefined}')
        return v


class TemplateBase(BaseModel):
    """Base template schema"""
    name: str = Field(..., min_length=3, max_length=100)
    description: str = Field(..., min_length=10, max_length=500)
    category: TemplateCategory
    tags: List[str] = Field(default_factory=list, max_items=10)
    structure: TemplateStructure


class TemplateCreate(TemplateBase):
    """Schema for creating a personal template"""
    pass


class TemplateUpdate(BaseModel):
    """Schema for updating a template"""
    name: Optional[str] = Field(None, min_length=3, max_length=100)
    description: Optional[str] = Field(None, min_length=10, max_length=500)
    category: Optional[TemplateCategory] = None
    tags: Optional[List[str]] = Field(None, max_items=10)
    structure: Optional[TemplateStructure] = None


class TemplateResponse(TemplateBase):
    """Schema for template responses"""
    id: str = Field(..., alias="_id")
    type: TemplateType
    userId: Optional[str] = None
    version: int
    usageCount: int
    createdAt: datetime
    updatedAt: datetime

    class Config:
        populate_by_name = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat()
        }


class TemplateListResponse(BaseModel):
    """Paginated template list response"""
    templates: List[TemplateResponse]
    total: int
    page: int
    pageSize: int
    hasMore: bool


class ApplyTemplateRequest(BaseModel):
    """Request to apply a template with variable values"""
    templateId: str = Field(..., description="Template ID to apply")
    variableValues: dict = Field(..., description="Variable name -> value mapping")

    @validator('variableValues')
    def validate_variable_values(cls, v):
        """Ensure all keys are valid variable names"""
        for key in v.keys():
            if not key.replace('_', '').isalnum() or not key.islower():
                raise ValueError(f'Invalid variable name: {key}')
        return v
```

---

#### 1.3 API Endpoints

**File**: `backend/app/api/v1/templates.py` (NEW)

```python
"""
Template management endpoints.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from bson import ObjectId

from app.core.auth import get_current_user
from app.core.database import get_database
from app.core.plan_gating import require_feature, Feature, has_feature_access
from app.core.feature_utils import get_user_plan
from app.schemas.templates import (
    TemplateCreate, TemplateUpdate, TemplateResponse,
    TemplateListResponse, TemplateCategory
)
from app.services.template_service import TemplateService


router = APIRouter(prefix="/templates", tags=["templates"])


@router.get("", response_model=TemplateListResponse)
async def list_templates(
    category: Optional[TemplateCategory] = Query(None, description="Filter by category"),
    tags: Optional[str] = Query(None, description="Comma-separated tags to filter by"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=100, description="Items per page"),
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Get all templates available to the current user.

    **Access Control:**
    - FREE users: 5 system templates (read-only)
    - STARTER+ users: All system templates + personal templates

    **Query Parameters:**
    - `category`: Filter by template category (social_media, blog, email, landing_page)
    - `tags`: Comma-separated list of tags (e.g., "linkedin,b2b")
    - `page`: Page number (default: 1)
    - `page_size`: Items per page (default: 50, max: 100)

    **Success Response:** `200 OK`
    ```json
    {
      "templates": [...],
      "total": 25,
      "page": 1,
      "pageSize": 50,
      "hasMore": false
    }
    ```

    **Error Responses:**
    - `401 Unauthorized`: No valid authentication token
    """
    service = TemplateService(db)
    user_plan = await get_user_plan(current_user, db)

    # Parse tags if provided
    tag_list = [t.strip() for t in tags.split(",")] if tags else None

    templates, total = await service.get_available_templates(
        user_id=str(current_user["_id"]),
        user_plan=user_plan,
        category=category,
        tags=tag_list,
        page=page,
        page_size=page_size
    )

    # Convert to response models
    template_responses = [TemplateResponse(**t) for t in templates]

    has_more = (page * page_size) < total

    return TemplateListResponse(
        templates=template_responses,
        total=total,
        page=page,
        pageSize=page_size,
        hasMore=has_more
    )


@router.get("/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: str,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Get a specific template by ID.

    **Access Control:**
    - System templates: Available to all users
    - Personal templates: Only available to owner with STARTER+ plan

    **Path Parameters:**
    - `template_id`: Template ObjectId

    **Success Response:** `200 OK`
    ```json
    {
      "id": "507f1f77bcf86cd799439011",
      "name": "LinkedIn Thought Leadership Post",
      "type": "system",
      ...
    }
    ```

    **Error Responses:**
    - `401 Unauthorized`: No valid authentication token
    - `404 Not Found`: Template doesn't exist or user doesn't have access
    """
    service = TemplateService(db)
    user_plan = await get_user_plan(current_user, db)

    template = await service.get_template_by_id(
        template_id=template_id,
        user_id=str(current_user["_id"]),
        user_plan=user_plan
    )

    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found or access denied"
        )

    return TemplateResponse(**template)


@router.post("", response_model=TemplateResponse, status_code=status.HTTP_201_CREATED)
@require_feature(Feature.CUSTOM_TEMPLATES)
async def create_template(
    template_data: TemplateCreate,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Create a new personal template.

    **Access Control:**
    - Requires STARTER+ plan (gated by @require_feature decorator)

    **Request Body:**
    ```json
    {
      "name": "My Product Launch Template",
      "description": "Template for announcing new features",
      "category": "social_media",
      "tags": ["product", "launch", "linkedin"],
      "structure": {
        "channel": "linkedin",
        "targetWordCount": 250,
        "tone": "professional",
        "promptTemplate": "Write about {{feature}} for {{audience}}",
        "variables": [
          {
            "name": "feature",
            "label": "Feature Name",
            "type": "text",
            "required": true,
            "placeholder": "e.g., AI Calendar"
          },
          {
            "name": "audience",
            "label": "Target Audience",
            "type": "text",
            "required": true
          }
        ],
        "customInstructions": "Keep it under 200 words"
      }
    }
    ```

    **Success Response:** `201 Created`
    Returns the created template with generated `id`, `createdAt`, etc.

    **Error Responses:**
    - `401 Unauthorized`: No valid authentication token
    - `403 Forbidden`: FREE user attempting to create custom template
    - `400 Bad Request`: Validation error (e.g., undefined variable in prompt)
    - `409 Conflict`: Template with same name already exists for user
    """
    service = TemplateService(db)

    # Check for duplicate name
    existing = await db.templates.find_one({
        "userId": ObjectId(current_user["_id"]),
        "name": template_data.name,
        "isDeleted": False
    })

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"You already have a template named '{template_data.name}'. Please choose a different name."
        )

    template = await service.create_personal_template(
        user_id=str(current_user["_id"]),
        template_data=template_data
    )

    return TemplateResponse(**template)


@router.patch("/{template_id}", response_model=TemplateResponse)
@require_feature(Feature.CUSTOM_TEMPLATES)
async def update_template(
    template_id: str,
    template_data: TemplateUpdate,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Update an existing personal template.

    **Access Control:**
    - Requires STARTER+ plan
    - Can only update templates owned by current user
    - Cannot update system templates

    **Path Parameters:**
    - `template_id`: Template ObjectId to update

    **Request Body:** (all fields optional)
    ```json
    {
      "name": "Updated Template Name",
      "description": "Updated description",
      "structure": {
        "promptTemplate": "Updated prompt with {{variable}}"
      }
    }
    ```

    **Success Response:** `200 OK`
    Returns the updated template with incremented `version`

    **Error Responses:**
    - `401 Unauthorized`: No valid authentication token
    - `403 Forbidden`: FREE user or not template owner
    - `404 Not Found`: Template doesn't exist or is a system template
    - `400 Bad Request`: Validation error
    - `409 Conflict`: New name conflicts with another template
    """
    service = TemplateService(db)

    # If name is being changed, check for conflicts
    if template_data.name:
        existing = await db.templates.find_one({
            "_id": {"$ne": ObjectId(template_id)},
            "userId": ObjectId(current_user["_id"]),
            "name": template_data.name,
            "isDeleted": False
        })

        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"You already have a template named '{template_data.name}'. Please choose a different name."
            )

    template = await service.update_template(
        template_id=template_id,
        user_id=str(current_user["_id"]),
        template_data=template_data
    )

    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found, already deleted, or you don't have permission to update it"
        )

    return TemplateResponse(**template)


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
@require_feature(Feature.CUSTOM_TEMPLATES)
async def delete_template(
    template_id: str,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Delete (soft delete) a personal template.

    **Access Control:**
    - Requires STARTER+ plan
    - Can only delete templates owned by current user
    - Cannot delete system templates

    **Path Parameters:**
    - `template_id`: Template ObjectId to delete

    **Success Response:** `204 No Content`

    **Error Responses:**
    - `401 Unauthorized`: No valid authentication token
    - `403 Forbidden`: FREE user or not template owner
    - `404 Not Found`: Template doesn't exist or already deleted
    """
    service = TemplateService(db)

    success = await service.delete_template(
        template_id=template_id,
        user_id=str(current_user["_id"])
    )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found, already deleted, or you don't have permission to delete it"
        )

    return None  # 204 No Content
```

**Register Router in Main App:**

Add to `backend/app/main.py`:
```python
from app.api.v1 import templates

app.include_router(templates.router, prefix="/api/v1")
```

---

**📝 DOCUMENT STATUS: Part 2 of 3 - API Endpoints Complete**

---

### Phase 2: Integration with Post Generation (Days 4-5)

#### 2.1 New Generation Endpoint

**File**: `backend/app/api/v1/posts.py` (ADD TO EXISTING)

Add new endpoint for template-based generation:

```python
from app.schemas.templates import ApplyTemplateRequest
from app.services.template_service import TemplateService

@router.post("/generate-from-template")
async def generate_post_from_template(
    request: ApplyTemplateRequest,
    project_id: Optional[str] = Query(None, description="Project ID to associate post with"),
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Generate a post using a template with variable substitution.

    **Flow:**
    1. Fetch the template by ID
    2. Validate user has access to template
    3. Replace template variables with provided values
    4. Use resulting text as the `brief` for standard post generation
    5. Apply template's tone, word count, and custom instructions

    **Request Body:**
    ```json
    {
      "templateId": "507f1f77bcf86cd799439011",
      "variableValues": {
        "topic": "The future of remote work",
        "target_audience": "HR professionals and team leaders",
        "product": "Our new collaboration tool"
      }
    }
    ```

    **Success Response:** `201 Created`
    Returns the generated post object (same as standard generation)

    **Error Responses:**
    - `400 Bad Request`: Missing required variables
    - `403 Forbidden`: User doesn't have access to template
    - `404 Not Found`: Template not found
    """
    template_service = TemplateService(db)
    user_plan = await get_user_plan(current_user, db)

    # 1. Fetch template
    template = await template_service.get_template_by_id(
        template_id=request.templateId,
        user_id=str(current_user["_id"]),
        user_plan=user_plan
    )

    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found or access denied"
        )

    # 2. Validate required variables are provided
    try:
        # 3. Replace variables in prompt template
        populated_brief = template_service.apply_template_variables(
            template=template,
            variable_values=request.variableValues
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    # 4. Increment template usage counter
    await template_service.increment_usage_count(request.templateId)

    # 5. Build generation request using template structure
    from app.schemas.posts import GeneratePostRequest

    generation_request = GeneratePostRequest(
        brief=populated_brief,
        channel=template["structure"]["channel"],
        targetWordCount=template["structure"]["targetWordCount"],
        tone=template["structure"]["tone"],
        customInstructions=template["structure"].get("customInstructions"),
        # If template has SEO config, apply it
        includeMetaDescription=template["structure"].get("seoConfig", {}).get("includeMetaDescription", True),
        targetKeyword=template["structure"].get("seoConfig", {}).get("targetKeyword")
    )

    # 6. Use existing post generation logic
    # (Call the existing generate_post logic - exact implementation depends on current structure)
    # This reuses all existing generation, quota checking, and storage logic

    # For now, return a placeholder showing the flow
    # In actual implementation, this would call your existing generation service
    post = await generate_post_internal(
        generation_request=generation_request,
        project_id=project_id,
        current_user=current_user,
        db=db,
        template_id=request.templateId  # Store template ID for analytics
    )

    return post
```

#### 2.2 Bulk CSV Integration

**File**: `backend/app/core/csv_parser.py` (MODIFY EXISTING)

Update CSV parser to support optional `template_id` column:

```python
def parse_bulk_csv(csv_content: str) -> List[dict]:
    """
    Parse bulk generation CSV with optional template support.

    **New Column (Optional):**
    - `template_id`: ObjectId of template to use for this row

    **Behavior:**
    - If `template_id` is provided, other columns are treated as variable values
    - If `template_id` is empty, use standard brief-based generation
    - Variable names in CSV headers must match template's variable names
    """
    # ... existing CSV parsing logic ...

    # Check if template_id column exists
    has_templates = 'template_id' in headers

    for row in csv_reader:
        if has_templates and row.get('template_id'):
            # Template-based generation
            # Extract all non-empty columns as variable values
            variable_values = {
                key: value for key, value in row.items()
                if key != 'template_id' and value
            }

            parsed_rows.append({
                'type': 'template',
                'template_id': row['template_id'],
                'variable_values': variable_values
            })
        else:
            # Standard brief-based generation
            parsed_rows.append({
                'type': 'standard',
                'brief': row.get('brief', ''),
                # ... other existing fields ...
            })

    return parsed_rows
```

**Update Bulk Generation Endpoint:**

```python
@router.post("/projects/{project_id}/generate-bulk")
async def generate_bulk_posts(
    project_id: str,
    csv_file: UploadFile,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Generate multiple posts from CSV with optional template support.

    **CSV Format Options:**

    1. Standard (no templates):
    ```csv
    brief,channel,tone
    "Write about AI",linkedin,professional
    ```

    2. Template-based:
    ```csv
    template_id,topic,target_audience,product
    507f1f77bcf86cd799439011,"Remote work","HR professionals","Collaboration tool"
    ```

    3. Mixed (some rows use templates, others don't):
    ```csv
    template_id,brief,topic,target_audience
    507f1f77bcf86cd799439011,,"Remote work","HR pros"
    ,"Write about AI",,
    ```
    """
    # ... existing validation and quota checks ...

    parsed_rows = parse_bulk_csv(csv_content)

    template_service = TemplateService(db)
    user_plan = await get_user_plan(current_user, db)

    generation_tasks = []

    for row in parsed_rows:
        if row['type'] == 'template':
            # Fetch and apply template
            template = await template_service.get_template_by_id(
                template_id=row['template_id'],
                user_id=str(current_user["_id"]),
                user_plan=user_plan
            )

            if not template:
                # Log error but continue with other rows
                continue

            try:
                brief = template_service.apply_template_variables(
                    template=template,
                    variable_values=row['variable_values']
                )

                # Create generation task with template settings
                task = {
                    'brief': brief,
                    'channel': template['structure']['channel'],
                    'tone': template['structure']['tone'],
                    'targetWordCount': template['structure']['targetWordCount'],
                    'template_id': row['template_id']
                }
                generation_tasks.append(task)

            except ValueError:
                # Missing required variable - skip row
                continue

        else:
            # Standard generation
            task = {
                'brief': row['brief'],
                # ... existing logic ...
            }
            generation_tasks.append(task)

    # ... rest of existing bulk generation logic ...
```

---



**What's Included So Far:**
- ✅ Executive Summary & MVP Scope
- ✅ Complete Database Schema with indexes
- ✅ Pydantic schemas for all template operations
- ✅ Template service layer architecture

**Coming in Part 2:**
- API Endpoints (6 REST endpoints)
- Template variable replacement logic
- Plan gating middleware
- Integration with post generation

**Coming in Part 3:**
- Frontend implementation (React components)
- System templates (20+ templates)
- Testing strategy (unit, integration, E2E)
- Deployment plan & success metrics

**Document Structure**:
- **Part 1 (this document, lines 1-420)**: Database Schema & Pydantic Models ✅ APPROVED
- **Part 2 (this document, lines 421-1037)**: API Endpoints & Integration ✅ COMPLETE
- **Part 3 (separate file)**: Frontend, Testing & Deployment ✅ COMPLETE

**Next Step**: See [Part 3: Frontend, Testing & Deployment](./CONTENT_TEMPLATES_PART3_FRONTEND_TESTING.md)

---

## Frontend Implementation

⚠️ **Note**: Due to document size, Part 3 (Frontend Components, Testing Strategy, and Deployment Plan) has been moved to a separate file.

**See**: [CONTENT_TEMPLATES_PART3_FRONTEND_TESTING.md](./CONTENT_TEMPLATES_PART3_FRONTEND_TESTING.md)

**Part 3 Contains**:
- 7 Frontend React components (TemplateListPage, TemplateCard, DynamicVariableForm, TemplateSelector, TemplateEditorPage)
- 5 Example system templates (LinkedIn, Blog, Email, Twitter, Product Description)
- Complete testing strategy (backend unit tests, frontend component tests, E2E critical path test)
- Deployment plan (seed script, migration steps, rollback plan, post-deployment verification)
- Integration checklist and implementation phases

---

## Component Hierarchy (Overview)

```
pages/
├── TemplateListPage.tsx          // Main template library page
└── TemplateEditorPage.tsx        // Create/edit custom templates

components/
├── templates/
│   ├── TemplateCard.tsx          // Display single template
````

---

## 📄 Related Documents

This implementation plan is split across multiple documents:

1. **[CONTENT_TEMPLATES_IMPLEMENTATION_PLAN.md](./CONTENT_TEMPLATES_IMPLEMENTATION_PLAN.md)** (THIS FILE)
   - Part 1: Database Schema & Pydantic Models
   - Part 2: API Endpoints & Integration
   - Part 3: Frontend overview (see separate file below for full details)

2. **[CONTENT_TEMPLATES_PART3_FRONTEND_TESTING.md](./CONTENT_TEMPLATES_PART3_FRONTEND_TESTING.md)**
   - 7 Frontend React components (full code)
   - 5 Example system templates (complete JSON structures)
   - Testing strategy (backend, frontend, E2E)
   - Deployment plan (seed script, migration, rollback)

3. **[CONTENT_TEMPLATES_IMPLEMENTATION_SUMMARY.md](./CONTENT_TEMPLATES_IMPLEMENTATION_SUMMARY.md)**
   - Executive summary linking all parts
   - Implementation checklist (Phases 1-3)
   - Files to create/modify
   - Success metrics
   - Timeline (5-8 days total)

---

## ✅ Status

- ✅ **Part 1**: Database Schema & Pydantic Models (APPROVED BY USER)
- ✅ **Part 2**: API Endpoints & Integration (COMPLETE)
- ✅ **Part 3**: Frontend, Testing & Deployment (COMPLETE)

**Ready For**: Implementation → QA Testing → Staging → Production

---

**End of Parts 1 & 2**

*Continue to [Part 3: Frontend, Testing & Deployment](./CONTENT_TEMPLATES_PART3_FRONTEND_TESTING.md)*

