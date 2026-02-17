# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Content Templates - Pydantic Schemas
Defines request/response models for template CRUD operations
"""

from typing import Optional, List, Literal
from pydantic import BaseModel, Field, validator
from datetime import datetime
import re


class TemplateVariable(BaseModel):
    """Single variable definition within a template"""
    name: str = Field(..., min_length=1, max_length=50)
    label: str = Field(..., min_length=1, max_length=100)
    type: Literal["text", "textarea", "select", "number"]
    required: bool = True
    placeholder: Optional[str] = Field(None, max_length=200)
    defaultValue: Optional[str] = Field(None, max_length=500)
    options: Optional[List[str]] = None

    @validator("name")
    def validate_variable_name(cls, v):
        """Variable names must be valid identifiers (alphanumeric + underscores)"""
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', v):
            raise ValueError(f"Variable name '{v}' must be a valid identifier (letters, numbers, underscores only)")
        return v

    @validator("options")
    def validate_select_options(cls, v, values):
        """Variables with type='select' must have options"""
        if values.get("type") == "select" and (not v or len(v) == 0):
            raise ValueError("Variables of type 'select' must have at least one option")
        return v


class TemplateStructure(BaseModel):
    """Template content structure with prompt and variables"""
    promptTemplate: str = Field(..., min_length=10, max_length=5000)
    variables: List[TemplateVariable] = Field(default_factory=list)
    tone: Optional[str] = Field(None, max_length=50)
    wordCount: Optional[int] = Field(None, ge=50, le=5000)

    @validator("variables")
    def validate_variables(cls, v, values):
        """Validate variables match prompt template and have unique names"""
        if not v:
            return v

        prompt_template = values.get("promptTemplate", "")

        # Extract all {{variable}} placeholders from prompt
        pattern = r'\{\{(\w+)\}\}'
        placeholders = set(re.findall(pattern, prompt_template))

        # Check each variable is used in prompt
        variable_names = set()
        for variable in v:
            if variable.name in variable_names:
                raise ValueError(f"Duplicate variable name: '{variable.name}'")
            variable_names.add(variable.name)

            if variable.name not in placeholders:
                raise ValueError(
                    f"Variable '{variable.name}' is defined but not found in promptTemplate. "
                    f"Use {{{{{{variable.name}}}}}} in your prompt."
                )

        return v


class TemplateCreate(BaseModel):
    """Request schema for creating a new template"""
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field(..., min_length=1, max_length=500)
    category: Literal["social_media", "blog", "email", "landing_page", "product", "other"]
    tags: List[str] = Field(default_factory=list, max_items=10)
    structure: TemplateStructure

    @validator("tags")
    def validate_tags(cls, v):
        """Validate tags are unique and properly formatted"""
        if not v:
            return v

        # Remove duplicates
        unique_tags = list(set(v))

        # Validate each tag
        for tag in unique_tags:
            if len(tag) < 1 or len(tag) > 30:
                raise ValueError(f"Tag '{tag}' must be between 1 and 30 characters")
            if not re.match(r'^[a-zA-Z0-9-_]+$', tag):
                raise ValueError(f"Tag '{tag}' can only contain letters, numbers, hyphens, and underscores")

        return unique_tags


class TemplateUpdate(BaseModel):
    """Request schema for updating an existing template"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, min_length=1, max_length=500)
    category: Optional[Literal["social_media", "blog", "email", "landing_page", "product", "other"]] = None
    tags: Optional[List[str]] = Field(None, max_items=10)
    structure: Optional[TemplateStructure] = None

    @validator("tags")
    def validate_tags(cls, v):
        """Validate tags if provided"""
        if v is None:
            return v

        unique_tags = list(set(v))

        for tag in unique_tags:
            if len(tag) < 1 or len(tag) > 30:
                raise ValueError(f"Tag '{tag}' must be between 1 and 30 characters")
            if not re.match(r'^[a-zA-Z0-9-_]+$', tag):
                raise ValueError(f"Tag '{tag}' can only contain letters, numbers, hyphens, and underscores")

        return unique_tags


class TemplateResponse(BaseModel):
    """Response schema for template data"""
    id: str
    name: str
    description: str
    category: str
    tags: List[str]
    type: Literal["system", "personal"]
    structure: TemplateStructure
    userId: Optional[str] = None
    createdAt: datetime
    updatedAt: datetime
    version: int
    usageCount: int

    class Config:
        orm_mode = True


class TemplateListResponse(BaseModel):
    """Response schema for paginated template list"""
    items: List[TemplateResponse]
    total: int
    page: int
    pageSize: int
    hasMore: bool
    # Template quota info
    personal_template_count: int = Field(0, description="Number of personal templates the user has")
    template_limit: int = Field(0, description="Max custom templates allowed by plan (-1 for unlimited)")


class ApplyTemplateRequest(BaseModel):
    """Request schema for applying a template with variable values"""
    templateId: str
    variables: dict[str, str]  # Variable name -> value mapping

    # Optional overrides for generation settings
    tone: Optional[str] = None
    wordCount: Optional[int] = Field(None, ge=50, le=5000)
    additionalInstructions: Optional[str] = Field(None, max_length=1000)

    @validator("variables")
    def validate_variables_not_empty(cls, v):
        """Ensure variables dict is not empty if provided"""
        if v is not None and not isinstance(v, dict):
            raise ValueError("Variables must be a dictionary")
        return v or {}


class TemplateVariableValuesRequest(BaseModel):
    """Request schema for validating template variable values"""
    values: dict[str, str]

    @validator("values")
    def validate_values(cls, v):
        """Ensure values is a valid dictionary"""
        if not isinstance(v, dict):
            raise ValueError("Values must be a dictionary mapping variable names to values")
        return v
