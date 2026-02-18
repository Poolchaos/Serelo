# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Prompt template schemas for API requests and responses (Release 3.0)."""
from datetime import datetime
from typing import Optional, List, Dict, Any

from pydantic import BaseModel, Field

from app.models.prompt_template import (
    PromptTemplateScope,
    PromptVariableType,
    LLMProvider
)


class PromptVariableSchema(BaseModel):
    """Variable definition schema for API."""
    name: str = Field(..., min_length=1, max_length=50, description="Variable name")
    label: str = Field(..., min_length=1, max_length=100, description="Display label")
    type: PromptVariableType = Field(default=PromptVariableType.TEXT, description="Input type")
    required: bool = Field(default=True, description="Whether variable is required")
    default_value: Optional[str] = Field(None, max_length=500, description="Default value")
    placeholder: Optional[str] = Field(None, max_length=200, description="Placeholder text")
    options: Optional[List[str]] = Field(None, description="Options for select type")
    min_value: Optional[int] = Field(None, description="Minimum value (number type)")
    max_value: Optional[int] = Field(None, description="Maximum value (number type)")


class PromptTemplateCreate(BaseModel):
    """Schema for creating a prompt template."""
    name: str = Field(..., min_length=1, max_length=100, description="Template name")
    description: str = Field(..., min_length=1, max_length=1000, description="Template description")
    template_text: str = Field(..., min_length=1, description="Template with {{variable}} placeholders")
    variables: List[PromptVariableSchema] = Field(default_factory=list, description="Variable definitions")
    scope: PromptTemplateScope = Field(default=PromptTemplateScope.USER, description="Template scope")
    organization_id: Optional[str] = Field(None, description="Organization ID (for org scope)")
    llm_provider: Optional[LLMProvider] = Field(None, description="Recommended LLM provider")
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0, description="Recommended temperature")
    max_tokens: Optional[int] = Field(None, gt=0, description="Recommended max tokens")
    tags: Optional[List[str]] = Field(default_factory=list, max_length=10, description="Tags")

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Blog Outline Generator",
                "description": "Generate structured blog post outline",
                "template_text": "Create an outline for: {{topic}}\n\nAudience: {{audience}}\nTone: {{tone}}",
                "variables": [
                    {"name": "topic", "label": "Topic", "type": "text", "required": True},
                    {"name": "audience", "label": "Target Audience", "type": "text", "required": True},
                    {"name": "tone", "label": "Tone", "type": "select", "required": True, "options": ["Professional", "Casual"]}
                ],
                "scope": "user",
                "llm_provider": "openai",
                "temperature": 0.7,
                "max_tokens": 2000,
                "tags": ["blog", "outline"]
            }
        }


class PromptTemplateUpdate(BaseModel):
    """Schema for updating a prompt template."""
    name: Optional[str] = Field(None, min_length=1, max_length=100, description="Template name")
    description: Optional[str] = Field(None, min_length=1, max_length=1000, description="Template description")
    template_text: Optional[str] = Field(None, min_length=1, description="Template text")
    variables: Optional[List[PromptVariableSchema]] = Field(None, description="Variable definitions")
    llm_provider: Optional[LLMProvider] = Field(None, description="Recommended LLM provider")
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0, description="Recommended temperature")
    max_tokens: Optional[int] = Field(None, gt=0, description="Recommended max tokens")
    tags: Optional[List[str]] = Field(None, max_length=10, description="Tags")
    is_active: Optional[bool] = Field(None, description="Active status")


class PromptTemplateResponse(BaseModel):
    """Schema for prompt template response."""
    id: str = Field(..., alias="_id", description="Template ID")
    name: str = Field(..., description="Template name")
    description: str = Field(..., description="Template description")
    template_text: str = Field(..., description="Template content")
    variables: List[PromptVariableSchema] = Field(..., description="Variable definitions")
    scope: PromptTemplateScope = Field(..., description="Template scope")
    user_id: Optional[str] = Field(None, description="Owner user ID")
    organization_id: Optional[str] = Field(None, description="Organization ID")
    llm_provider: Optional[LLMProvider] = Field(None, description="Recommended LLM provider")
    temperature: Optional[float] = Field(None, description="Recommended temperature")
    max_tokens: Optional[int] = Field(None, description="Recommended max tokens")
    is_active: bool = Field(..., description="Active status")
    usage_count: int = Field(..., description="Usage count")
    tags: List[str] = Field(..., description="Tags")
    created_at: datetime = Field(..., alias="createdAt", description="Creation timestamp")
    updated_at: datetime = Field(..., alias="updatedAt", description="Update timestamp")

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "_id": "507f1f77bcf86cd799439011",
                "name": "Blog Outline Generator",
                "description": "Generate structured blog post outline",
                "template_text": "Create an outline for: {{topic}}",
                "variables": [{"name": "topic", "label": "Topic", "type": "text", "required": True}],
                "scope": "user",
                "user_id": "507f1f77bcf86cd799439012",
                "organization_id": None,
                "llm_provider": "openai",
                "temperature": 0.7,
                "max_tokens": 2000,
                "is_active": True,
                "usage_count": 5,
                "tags": ["blog", "outline"],
                "createdAt": "2025-11-13T12:00:00",
                "updatedAt": "2025-11-13T12:00:00"
            }
        }


class PromptTemplateListResponse(BaseModel):
    """Schema for paginated template list response."""
    templates: List[PromptTemplateResponse] = Field(..., description="List of templates")
    total: int = Field(..., description="Total count")
    skip: int = Field(..., description="Number of records skipped")
    limit: int = Field(..., description="Maximum records returned")
    prompt_template_count: int = Field(0, description="User's current prompt template count")
    prompt_template_limit: int = Field(0, description="User's plan limit for prompt templates (-1 = unlimited)")


class RenderTemplateRequest(BaseModel):
    """Schema for rendering a template with variable values."""
    variable_values: Dict[str, Any] = Field(..., description="Variable name -> value mapping")

    class Config:
        json_schema_extra = {
            "example": {
                "variable_values": {
                    "topic": "AI Content Generation Best Practices",
                    "audience": "Content marketers and SEO professionals",
                    "tone": "Professional"
                }
            }
        }


class RenderTemplateResponse(BaseModel):
    """Schema for rendered template response."""
    rendered_text: str = Field(..., description="Template with variables substituted")
    template_id: str = Field(..., description="Source template ID")

    class Config:
        json_schema_extra = {
            "example": {
                "rendered_text": "Create an outline for: AI Content Generation Best Practices\n\nAudience: Content marketers and SEO professionals\nTone: Professional",
                "template_id": "507f1f77bcf86cd799439011"
            }
        }
