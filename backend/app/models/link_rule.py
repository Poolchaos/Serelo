# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Link rule configuration data model."""
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any

from pydantic import BaseModel, Field
from bson import ObjectId

from app.models.user import PyObjectId


class AnchorRuleType(str, Enum):
    """Types of anchor text linking rules."""
    LINK_NONE = "link-none"  # Don't link any occurrences
    LINK_ALL = "link-all"  # Link all occurrences
    LINK_FIRST_N = "link-first-n"  # Link first N occurrences
    LINK_RANGE = "link-range"  # Link occurrences in range [start, end]


class LinkRule(BaseModel):
    """
    Link rule configuration model.

    Defines rules for how anchor text should be linked in generated content.
    Can be project-level defaults or post-specific overrides.
    """
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    project_id: PyObjectId = Field(alias="projectId")
    rule_name: str = Field(
        alias="ruleName",
        description="Descriptive name for this rule set"
    )
    rule_type: AnchorRuleType = Field(
        alias="ruleType",
        description="Type of anchor text rule"
    )
    rule_config: Dict[str, Any] = Field(
        default={},
        alias="ruleConfig",
        description="Configuration specific to rule type (e.g., {'n': 3} for link-first-n)"
    )
    internal_links_per_k: Dict[str, int] = Field(
        default={"min": 2, "max": 4},
        alias="internalLinksPerK",
        description="Min/max internal links per 1000 words"
    )
    external_links_per_k: Dict[str, int] = Field(
        default={"min": 1, "max": 2},
        alias="externalLinksPerK",
        description="Min/max external links per 1000 words"
    )
    enable_internal_linking: bool = Field(
        default=True,
        alias="enableInternalLinking"
    )
    enable_external_linking: bool = Field(
        default=True,
        alias="enableExternalLinking"
    )
    allowed_external_domains: Optional[list[str]] = Field(
        default=None,
        alias="allowedExternalDomains",
        description="Whitelist of allowed external domains (None = allow all)"
    )
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "projectId": "507f1f77bcf86cd799439011",
                "ruleName": "Standard Blog Post Linking",
                "ruleType": "link-first-n",
                "ruleConfig": {"n": 3},
                "internalLinksPerK": {"min": 2, "max": 4},
                "externalLinksPerK": {"min": 1, "max": 2},
                "enableInternalLinking": True,
                "enableExternalLinking": True,
                "allowedExternalDomains": [
                    "owasp.org",
                    "developer.mozilla.org",
                    "wikipedia.org"
                ]
            }
        }
