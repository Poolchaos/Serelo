# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Linking configuration and metadata schemas."""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
from enum import Enum


class AnchorRuleType(str, Enum):
    """Types of anchor text linking rules."""
    LINK_NONE = "link-none"
    LINK_ALL = "link-all"
    LINK_FIRST_N = "link-first-n"
    LINK_RANGE = "link-range"


class LinkingConfiguration(BaseModel):
    """
    Configuration for internal and external linking behavior.

    Used when generating posts to control how links are inserted.
    """
    enable_internal_linking: bool = Field(
        default=True,
        alias="enableInternalLinking",
        description="Whether to insert internal links"
    )
    enable_external_linking: bool = Field(
        default=True,
        alias="enableExternalLinking",
        description="Whether to insert external links"
    )
    anchor_text_rule: str = Field(
        default="link-first-n:3",
        alias="anchorTextRule",
        description="Anchor text rule (e.g., 'link-all', 'link-first-n:3', 'link-range:1:3')"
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
    allowed_external_domains: Optional[List[str]] = Field(
        default=None,
        alias="allowedExternalDomains",
        description="Whitelist of allowed external domains"
    )

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "enableInternalLinking": True,
                "enableExternalLinking": True,
                "anchorTextRule": "link-first-n:3",
                "internalLinksPerK": {"min": 2, "max": 4},
                "externalLinksPerK": {"min": 1, "max": 2},
                "allowedExternalDomains": ["owasp.org", "developer.mozilla.org"]
            }
        }

    @field_validator("anchor_text_rule")
    @classmethod
    def validate_anchor_rule(cls, v: str) -> str:
        """Validate anchor text rule format."""
        valid_prefixes = ["link-none", "link-all", "link-first-n:", "link-range:"]
        if not any(v.startswith(prefix) for prefix in valid_prefixes):
            raise ValueError(
                f"Invalid anchor rule: {v}. Must be one of: "
                "link-none, link-all, link-first-n:N, link-range:START:END"
            )

        # Validate link-first-n format
        if v.startswith("link-first-n:"):
            try:
                n = int(v.split(":")[1])
                if n < 1:
                    raise ValueError("N must be >= 1")
            except (IndexError, ValueError) as e:
                raise ValueError(f"Invalid link-first-n format. Expected 'link-first-n:N' where N >= 1: {e}")

        # Validate link-range format
        if v.startswith("link-range:"):
            try:
                parts = v.split(":")
                start, end = int(parts[1]), int(parts[2])
                if start < 0 or end < start:
                    raise ValueError("Range must be: 0 <= start <= end")
            except (IndexError, ValueError) as e:
                raise ValueError(f"Invalid link-range format. Expected 'link-range:START:END': {e}")

        return v


class LinkOpportunity(BaseModel):
    """
    Link opportunity identified by LLM or post-processor.

    Represents a potential location in the content where a link could be inserted.
    """
    topic: str = Field(description="Topic or anchor text for the link")
    context: str = Field(description="Surrounding sentence or paragraph")
    position: Optional[int] = Field(default=None, description="Character position in content")
    link_type: str = Field(
        default="internal",
        alias="linkType",
        description="Type of link: 'internal' or 'external'"
    )

    class Config:
        populate_by_name = True


class InsertedLink(BaseModel):
    """Information about a link that was inserted into content."""
    anchor_text: str = Field(alias="anchorText")
    target_url: str = Field(alias="targetUrl")
    link_type: str = Field(alias="linkType")  # "internal" or "external"
    position: int = Field(description="Character position where link was inserted")
    priority: Optional[str] = Field(default=None, description="Priority of matched link opportunity")

    class Config:
        populate_by_name = True


class LinkMetadata(BaseModel):
    """
    Metadata about links inserted into generated content.

    Stored in the Post document for analytics and debugging.
    """
    internal_links_inserted: int = Field(
        default=0,
        alias="internalLinksInserted",
        description="Number of internal links inserted"
    )
    external_links_inserted: int = Field(
        default=0,
        alias="externalLinksInserted",
        description="Number of external links inserted"
    )
    density_per_k: float = Field(
        default=0.0,
        alias="densityPerK",
        description="Total links per 1000 words"
    )
    internal_density_per_k: float = Field(
        default=0.0,
        alias="internalDensityPerK",
        description="Internal links per 1000 words"
    )
    external_density_per_k: float = Field(
        default=0.0,
        alias="externalDensityPerK",
        description="External links per 1000 words"
    )
    opportunities_found: int = Field(
        default=0,
        alias="opportunitiesFound",
        description="Number of link opportunities identified"
    )
    opportunities_matched: int = Field(
        default=0,
        alias="opportunitiesMatched",
        description="Number of opportunities matched to link library"
    )
    inserted_links: List[InsertedLink] = Field(
        default=[],
        alias="insertedLinks",
        description="Details of all inserted links"
    )
    warnings: List[str] = Field(
        default=[],
        description="Warnings (e.g., density exceeded, opportunities not matched)"
    )

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "internalLinksInserted": 5,
                "externalLinksInserted": 2,
                "densityPerK": 3.5,
                "internalDensityPerK": 2.5,
                "externalDensityPerK": 1.0,
                "opportunitiesFound": 8,
                "opportunitiesMatched": 7,
                "insertedLinks": [
                    {
                        "anchorText": "OAuth 2.0",
                        "targetUrl": "/guides/oauth",
                        "linkType": "internal",
                        "position": 1234,
                        "priority": "high"
                    }
                ],
                "warnings": [
                    "1 link opportunity not matched in link library"
                ]
            }
        }


class SEOConfiguration(BaseModel):
    """
    SEO configuration for content generation.

    Specifies primary keyword, meta description, and URL slug.
    """
    primary_keyword: str = Field(
        alias="primaryKeyword",
        description="Primary keyword to optimize for"
    )
    meta_description: Optional[str] = Field(
        default=None,
        alias="metaDescription",
        description="Custom meta description (max 160 chars)"
    )
    url_slug: Optional[str] = Field(
        default=None,
        alias="urlSlug",
        description="URL slug (auto-generated from title if not provided)"
    )

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "primaryKeyword": "API security best practices",
                "metaDescription": "Learn the top 10 API security best practices to protect your applications from common threats.",
                "urlSlug": "api-security-best-practices"
            }
        }

    @field_validator("meta_description")
    @classmethod
    def validate_meta_description(cls, v: Optional[str]) -> Optional[str]:
        """Validate meta description length."""
        if v and len(v) > 160:
            raise ValueError("Meta description must be 160 characters or less")
        return v
