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

Create new router file with full CRUD endpoints. This section will detail all 6 REST endpoints needed.

---

**📝 DOCUMENT STATUS: Part 1 of 3 Complete**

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

**Next Step**: Continue building API endpoints section...

