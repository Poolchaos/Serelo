# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Prompt template models for multi-LLM content generation (Release 3.0)."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum

from pydantic import BaseModel, Field, field_validator, model_validator
from bson import ObjectId

from app.models.user import PyObjectId


class PromptTemplateScope(str, Enum):
    """Template access scope."""
    SYSTEM = "system"  # Built-in templates (all users)
    ORGANIZATION = "organization"  # Organization-level templates (all members)
    USER = "user"  # User-level private templates


class PromptVariableType(str, Enum):
    """Variable input types for prompt templates."""
    TEXT = "text"
    TEXTAREA = "textarea"
    NUMBER = "number"
    SELECT = "select"


class LLMProvider(str, Enum):
    """Supported LLM providers."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"


class PromptVariable(BaseModel):
    """Variable definition for prompt template."""
    name: str = Field(..., min_length=1, max_length=50, description="Variable name (alphanumeric + underscores)")
    label: str = Field(..., min_length=1, max_length=100, description="Display label for UI")
    type: PromptVariableType = Field(default=PromptVariableType.TEXT, description="Input type")
    required: bool = Field(default=True, description="Whether variable is required")
    default_value: Optional[str] = Field(None, max_length=500, description="Default value")
    placeholder: Optional[str] = Field(None, max_length=200, description="Placeholder text")
    options: Optional[List[str]] = Field(None, description="Options for select type")
    min_value: Optional[int] = Field(None, description="Minimum value (for number type)")
    max_value: Optional[int] = Field(None, description="Maximum value (for number type)")

    @field_validator("name")
    @classmethod
    def validate_variable_name(cls, v: str) -> str:
        """Variable names must be valid identifiers (alphanumeric + underscores)."""
        if not v.replace("_", "").isalnum():
            raise ValueError("Variable name must contain only alphanumeric characters and underscores")
        if v[0].isdigit():
            raise ValueError("Variable name cannot start with a digit")
        return v

    @field_validator("options")
    @classmethod
    def validate_select_options(cls, v: Optional[List[str]], info) -> Optional[List[str]]:
        """Variables with type='select' must have options."""
        if info.data.get("type") == PromptVariableType.SELECT and not v:
            raise ValueError("Select type variables must have options")
        return v

    class Config:
        use_enum_values = True


class PromptTemplate(BaseModel):
    """Prompt template for multi-LLM content generation.

    Prompt templates define reusable prompt structures with variable placeholders
    for content generation across different LLM providers (OpenAI, Anthropic, Google).

    Template text uses {{variable_name}} syntax for variable substitution.
    """
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    name: str = Field(..., min_length=1, max_length=100, description="Template name")
    description: str = Field(..., min_length=1, max_length=1000, description="Template description")
    template_text: str = Field(..., min_length=1, description="Template content with {{variable}} placeholders")
    variables: List[PromptVariable] = Field(default_factory=list, description="Variable definitions")

    # Scope and ownership (user_id and organization_id must come BEFORE scope for validator)
    user_id: Optional[PyObjectId] = Field(None, alias="userId", description="Owner user ID (null for system templates)")
    organization_id: Optional[PyObjectId] = Field(None, alias="organizationId", description="Organization ID (null for user/system)")
    scope: PromptTemplateScope = Field(default=PromptTemplateScope.USER, description="Template access scope")

    # LLM configuration
    llm_provider: Optional[LLMProvider] = Field(None, description="Recommended LLM provider for this template")
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0, description="Recommended temperature setting")
    max_tokens: Optional[int] = Field(None, gt=0, description="Recommended max tokens")

    # Metadata
    is_active: bool = Field(default=True, description="Whether template is active")
    usage_count: int = Field(default=0, description="Number of times template has been used")
    tags: List[str] = Field(default_factory=list, max_length=10, description="Tags for categorization")
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")

    @model_validator(mode='after')
    def validate_scope_ownership(self) -> 'PromptTemplate':
        """Validate that scope matches ownership fields."""
        if self.scope == PromptTemplateScope.SYSTEM:
            if self.user_id is not None or self.organization_id is not None:
                raise ValueError("System templates cannot have user_id or organization_id")
        elif self.scope == PromptTemplateScope.ORGANIZATION:
            if self.organization_id is None:
                raise ValueError("Organization templates must have organization_id")
        elif self.scope == PromptTemplateScope.USER:
            if self.user_id is None:
                raise ValueError("User templates must have user_id")

        return self

    @model_validator(mode='after')
    def validate_template_variables(self) -> 'PromptTemplate':
        """Validate that all {{variables}} in template are defined."""
        import re

        # Extract variable names from template text
        variable_pattern = r'\{\{(\w+)\}\}'
        template_vars = set(re.findall(variable_pattern, self.template_text))

        # Get defined variable names
        defined_vars = {var.name for var in self.variables}

        # Check for undefined variables
        undefined_vars = template_vars - defined_vars
        if undefined_vars:
            raise ValueError(f"Template uses undefined variables: {', '.join(sorted(undefined_vars))}")

        return self

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat()
        }
        use_enum_values = True
        json_schema_extra = {
            "example": {
                "name": "Blog Post Outline Generator",
                "description": "Generate structured blog post outline with H2s and H3s",
                "template_text": "Create a comprehensive blog post outline for the topic: {{topic}}\n\nTarget audience: {{audience}}\nDesired word count: {{word_count}}\nTone: {{tone}}\n\nGenerate a structured outline with H1, H2s, and H3s.",
                "variables": [
                    {"name": "topic", "label": "Blog Post Topic", "type": "text", "required": True},
                    {"name": "audience", "label": "Target Audience", "type": "text", "required": True},
                    {"name": "word_count", "label": "Word Count", "type": "number", "required": True, "min_value": 500, "max_value": 5000},
                    {"name": "tone", "label": "Content Tone", "type": "select", "required": True, "options": ["Professional", "Casual", "Witty", "Technical"]}
                ],
                "scope": "system",
                "llm_provider": "openai",
                "temperature": 0.7,
                "max_tokens": 2000,
                "tags": ["blog", "outline", "seo"]
            }
        }
