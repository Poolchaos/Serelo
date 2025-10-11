"""Pydantic schemas for Post API requests/responses."""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


# Request schemas

class PostGenerateRequest(BaseModel):
    """Request body for POST /posts/generate endpoint."""
    project_id: str = Field(alias="projectId")
    topic: str  # User-specified topic/title (required)
    source_ids: Optional[List[str]] = Field(default=None, alias="sourceIds")  # Optional: enables brief-first workflow
    voice: str  # Professional, Casual, Witty, Technical
    custom_instructions: Optional[str] = Field(default=None, alias="customInstructions")
    target_length: Optional[str] = Field(default="medium", alias="targetLength")  # short, medium, long

    class Config:
        populate_by_name = True


class PostUpdateRequest(BaseModel):
    """Request body for PUT /posts/{id} endpoint."""
    title: Optional[str] = None
    body_md: Optional[str] = Field(default=None, alias="bodyMd")
    seo_metadata: Optional[dict] = Field(default=None, alias="seoMetadata")  # Flexible dict for SEO updates

    class Config:
        populate_by_name = True


class PostStatusUpdateRequest(BaseModel):
    """Request body for PATCH /posts/{id}/status endpoint."""
    status: str  # New status to transition to

    class Config:
        populate_by_name = True


# Response schemas

class ContentBlockResponse(BaseModel):
    """Individual content section within a post."""
    heading: str
    level: int  # 1=H1, 2=H2, 3=H3
    content: str
    word_count: int = Field(alias="wordCount")

    class Config:
        populate_by_name = True


class AIProviderDetailsResponse(BaseModel):
    """AI generation provider details."""
    provider: str
    model: str
    prompt_version: str = Field(alias="promptVersion")
    total_tokens: int = Field(alias="totalTokens")
    prompt_tokens: int = Field(alias="promptTokens")
    completion_tokens: int = Field(alias="completionTokens")
    generation_time_seconds: Optional[float] = Field(default=None, alias="generationTimeSeconds")
    estimated_cost_usd: Optional[float] = Field(default=None, alias="estimatedCostUsd")

    class Config:
        populate_by_name = True


class GenerationConfigResponse(BaseModel):
    """Configuration used for generation."""
    topic: str
    source_ids: List[str] = Field(alias="sourceIds")
    voice: str
    custom_instructions: Optional[str] = Field(default=None, alias="customInstructions")

    class Config:
        populate_by_name = True


class SEOMetadataResponse(BaseModel):
    """SEO metadata."""
    seo_title: Optional[str] = Field(default=None, alias="seoTitle")
    meta_description: Optional[str] = Field(default=None, alias="metaDescription")
    url_slug: Optional[str] = Field(default=None, alias="urlSlug")

    class Config:
        populate_by_name = True


class PostResponse(BaseModel):
    """Response for single post retrieval."""
    id: str
    project_id: str = Field(alias="projectId")
    user_id: str = Field(alias="userId")
    status: str
    title: Optional[str] = None
    slug: Optional[str] = None
    body_md: Optional[str] = Field(default=None, alias="bodyMd")
    word_count: int = Field(alias="wordCount")

    # AI generation fields (Release 0.5)
    generation_config: Optional[GenerationConfigResponse] = Field(default=None, alias="generationConfig")
    ai_provider_details: Optional[AIProviderDetailsResponse] = Field(default=None, alias="aiProviderDetails")
    content_blocks: List[ContentBlockResponse] = Field(default_factory=list, alias="contentBlocks")
    seo_metadata: Optional[SEOMetadataResponse] = Field(default=None, alias="seoMetadata")

    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    class Config:
        populate_by_name = True


class PostGenerateResponse(BaseModel):
    """Response for POST /posts/generate endpoint."""
    message: str
    job_id: str = Field(alias="jobId")
    post_id: str = Field(alias="postId")

    class Config:
        populate_by_name = True


class PostVersionResponse(BaseModel):
    """Response for version history entry."""
    version_num: int = Field(alias="versionNum")
    title: Optional[str] = None
    body_md: Optional[str] = Field(default=None, alias="bodyMd")
    seo_metadata: Optional[dict] = Field(default=None, alias="seoMetadata")
    changed_fields: List[str] = Field(alias="changedFields")
    created_at: datetime = Field(alias="createdAt")
    created_by: Optional[str] = Field(default=None, alias="createdBy")

    class Config:
        populate_by_name = True


class PostListResponse(BaseModel):
    """Response for listing posts."""
    posts: List[PostResponse]
    total: int
    page: int
    page_size: int = Field(alias="pageSize")

    class Config:
        populate_by_name = True


class PostListResponse(BaseModel):
    """Response for GET /posts/projects/{projectId}/posts endpoint."""
    posts: List[PostResponse]
    total: int
    page: int
    page_size: int = Field(alias="pageSize")

    class Config:
        populate_by_name = True
