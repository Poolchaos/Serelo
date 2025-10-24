# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Content brief data model for SEO-driven content generation."""
from datetime import datetime
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, Field
from bson import ObjectId

from app.models.user import PyObjectId


class HeadingStructure(BaseModel):
    """Suggested heading structure for content."""
    level: str = Field(description="Heading level (h1, h2, h3, etc.)")
    text: str = Field(description="Heading text")

    class Config:
        json_schema_extra = {
            "example": {
                "level": "h2",
                "text": "What is API Security?"
            }
        }


class ContentBrief(BaseModel):
    """
    Content brief model for SEO-driven generation.

    Contains competitive intelligence and requirements to guide content generation.
    Can be manually created or auto-generated from SERP analysis (future feature).
    """
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    project_id: PyObjectId = Field(alias="projectId")
    target_keyword: str = Field(
        alias="targetKeyword",
        description="Primary keyword to optimize for"
    )
    word_count_range: Optional[Dict[str, int]] = Field(
        default=None,
        alias="wordCountRange",
        description="Suggested word count range based on competitors"
    )
    heading_structure: Optional[List[HeadingStructure]] = Field(
        default=None,
        alias="headingStructure",
        description="Suggested heading outline"
    )
    required_topics: Optional[List[str]] = Field(
        default=None,
        alias="requiredTopics",
        description="Topics that must be covered"
    )
    nlp_keywords: Optional[List[str]] = Field(
        default=None,
        alias="nlpKeywords",
        description="Related keywords to naturally include"
    )
    serp_analysis: Optional[Dict[str, Any]] = Field(
        default=None,
        alias="serpAnalysis",
        description="SERP analysis data (future feature)"
    )
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "projectId": "507f1f77bcf86cd799439011",
                "targetKeyword": "API security best practices",
                "wordCountRange": {"min": 2000, "max": 3000},
                "headingStructure": [
                    {"level": "h2", "text": "What is API Security?"},
                    {"level": "h2", "text": "Top 10 API Security Threats"},
                    {"level": "h3", "text": "1. Broken Authentication"},
                    {"level": "h3", "text": "2. Broken Authorization"}
                ],
                "requiredTopics": [
                    "OAuth 2.0",
                    "JWT tokens",
                    "Rate limiting",
                    "API encryption"
                ],
                "nlpKeywords": [
                    "API authentication",
                    "API authorization",
                    "secure API design",
                    "API access control"
                ]
            }
        }


class ContentBriefCreate(BaseModel):
    """Schema for creating content brief."""
    project_id: PyObjectId = Field(alias="projectId")
    target_keyword: str = Field(alias="targetKeyword")
    word_count_range: Optional[Dict[str, int]] = Field(default=None, alias="wordCountRange")
    heading_structure: Optional[List[HeadingStructure]] = Field(default=None, alias="headingStructure")
    required_topics: Optional[List[str]] = Field(default=None, alias="requiredTopics")
    nlp_keywords: Optional[List[str]] = Field(default=None, alias="nlpKeywords")

    class Config:
        populate_by_name = True


class ContentBriefOut(BaseModel):
    """Schema for content brief response."""
    id: PyObjectId = Field(alias="_id")
    project_id: PyObjectId = Field(alias="projectId")
    target_keyword: str = Field(alias="targetKeyword")
    word_count_range: Optional[Dict[str, int]] = Field(alias="wordCountRange")
    heading_structure: Optional[List[HeadingStructure]] = Field(alias="headingStructure")
    required_topics: Optional[List[str]] = Field(alias="requiredTopics")
    nlp_keywords: Optional[List[str]] = Field(alias="nlpKeywords")
    serp_analysis: Optional[Dict[str, Any]] = Field(alias="serpAnalysis")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    class Config:
        populate_by_name = True
