# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Content template models for MongoDB."""
from datetime import datetime
from typing import Optional, List
from enum import Enum

from pydantic import BaseModel, Field
from bson import ObjectId

from app.models.billing import PyObjectId


class TemplateCategory(str, Enum):
    """Template categories."""
    BLOG = "blog"
    SOCIAL = "social"
    EMAIL = "email"
    LANDING_PAGE = "landing_page"
    AD_COPY = "ad_copy"


class VariableType(str, Enum):
    """Variable input types."""
    TEXT = "text"
    NUMBER = "number"
    SELECT = "select"


class TemplateVariable(BaseModel):
    """Template variable definition."""
    name: str = Field(..., description="Variable name (e.g., productName)")
    label: str = Field(..., description="Display label (e.g., Product Name)")
    type: VariableType = Field(default=VariableType.TEXT, description="Input type")
    required: bool = Field(default=True, description="Whether variable is required")
    default_value: Optional[str] = Field(None, description="Default value")
    options: Optional[List[str]] = Field(None, description="Options for select type")
    placeholder: Optional[str] = Field(None, description="Placeholder text")

    class Config:
        use_enum_values = True


class Template(BaseModel):
    """Content template model."""
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    user_id: Optional[PyObjectId] = Field(None, description="Owner user ID (null for system templates)")
    name: str = Field(..., min_length=1, max_length=100, description="Template name")
    description: str = Field(..., min_length=1, max_length=500, description="Template description")
    prompt: str = Field(..., min_length=1, description="Template content with variable placeholders")
    variables: List[TemplateVariable] = Field(default_factory=list, description="Template variables")
    category: TemplateCategory = Field(..., description="Template category")
    is_system: bool = Field(default=False, description="Whether this is a system template")
    is_active: bool = Field(default=True, description="Whether template is active")
    usage_count: int = Field(default=0, description="Number of times template has been used")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        arbitrary_types_allowed = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat()
        }
        use_enum_values = True
