# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Pydantic schemas for Post API requests/responses."""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.linking import LinkingConfiguration


# Request schemas

class PostGenerateRequest(BaseModel):
    """Request body for POST /posts/generate endpoint."""
    project_id: str = Field(alias="projectId")
    topic: str  # User-specified topic/title (required)
    source_ids: Optional[List[str]] = Field(default=None, alias="sourceIds")  # Optional: enables brief-first workflow
    voice: str  # Professional, Casual, Witty, Technical
    custom_instructions: Optional[str] = Field(default=None, alias="customInstructions")
    target_length: Optional[str] = Field(default=None, alias="targetLength")  # DEPRECATED: Use targetWordCount instead (snippet, feature, deep-dive, pillar)
    target_word_count: Optional[int] = Field(default=None, alias="targetWordCount", description="Target word count for the post. If not provided, defaults based on channel.")
    linking_config: Optional[LinkingConfiguration] = Field(
        default=None,
        alias="linkingConfig",
        description="Configuration for automatic link insertion"
    )
    channel: Optional[str] = Field(default="blog")  # blog, linkedin, facebook, twitter
    include_image_placeholder: Optional[bool] = Field(default=False, alias="includeImagePlaceholder")
    link_attachment: Optional[str] = Field(default=None, alias="linkAttachment")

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


class MagicEditRequest(BaseModel):
    """Request body for POST /posts/{id}/edit-selection endpoint."""
    selection_text: str = Field(alias="selectionText", description="The selected text to edit")
    start_offset: int = Field(alias="startOffset", description="Character offset where selection starts")
    end_offset: int = Field(alias="endOffset", description="Character offset where selection ends")
    action: str = Field(description="Action to perform: rewrite, expand, shorten, simplify, or custom")
    custom_instruction: Optional[str] = Field(default=None, alias="customInstruction", description="Custom instruction when action=custom")
    tone: Optional[str] = Field(default=None, description="Optional tone override: professional, casual, witty, technical")

    class Config:
        populate_by_name = True


class PostRegenerateRequest(BaseModel):
    """Request body for POST /posts/{id}/regenerate endpoint."""
    topic: Optional[str] = None  # If not provided, use original
    source_ids: Optional[List[str]] = Field(default=None, alias="sourceIds")  # If not provided, use original
    voice: Optional[str] = None  # If not provided, use original
    custom_instructions: Optional[str] = Field(default=None, alias="customInstructions")
    target_length: Optional[str] = Field(default=None, alias="targetLength")  # DEPRECATED: Use targetWordCount
    target_word_count: Optional[int] = Field(default=None, alias="targetWordCount")
    linking_config: Optional[LinkingConfiguration] = Field(default=None, alias="linkingConfig")
    channel: Optional[str] = None  # If not provided, use original
    include_image_placeholder: Optional[bool] = Field(default=None, alias="includeImagePlaceholder")
    link_attachment: Optional[str] = Field(default=None, alias="linkAttachment")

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
    focus_keyword: Optional[str] = Field(default=None, alias="focusKeyword")
    canonical_url: Optional[str] = Field(default=None, alias="canonicalUrl")  # Full canonical URL
    og_json: Optional[dict] = Field(default=None, alias="ogJson")  # Open Graph metadata
    twitter_json: Optional[dict] = Field(default=None, alias="twitterJson")  # Twitter Card metadata
    schema_json: Optional[dict] = Field(default=None, alias="schemaJson")  # Schema.org JSON-LD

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


# Bulk Generation Schemas

class BulkPostItem(BaseModel):
    """Individual post item from CSV for bulk generation."""
    topic: str  # Required: main brief/title for the post
    voice: Optional[str] = None  # Optional: overrides project default
    custom_instructions: Optional[str] = Field(default=None, alias="customInstructions")  # Optional: specific guidance
    source_filenames: Optional[str] = Field(default=None, alias="sourceFilenames")  # Optional: comma-separated filenames

    class Config:
        populate_by_name = True


class BulkGenerationRequest(BaseModel):
    """Request body for POST /projects/{id}/generate-bulk endpoint."""
    project_id: str = Field(alias="projectId")
    posts: List[BulkPostItem]  # Parsed CSV rows
    default_voice: str = Field(alias="defaultVoice")  # Project default voice
    default_target_length: str = Field(default="medium", alias="defaultTargetLength")  # Applied to all posts

    class Config:
        populate_by_name = True


class BulkPostStatus(BaseModel):
    """Status of individual post in bulk job."""
    row_index: int = Field(alias="rowIndex")  # 0-based index from CSV
    topic: str  # Topic from CSV
    status: str  # pending, running, completed, failed
    post_id: Optional[str] = Field(default=None, alias="postId")  # Set when completed
    job_id: Optional[str] = Field(default=None, alias="jobId")  # Individual job ID
    error_message: Optional[str] = Field(default=None, alias="errorMessage")  # If failed
    progress_message: Optional[str] = Field(default=None, alias="progressMessage")  # Current step

    # NEW: Retry support fields
    error_type: Optional[str] = Field(default=None, alias="errorType")  # 'retriable' or 'permanent'
    retry_count: int = Field(default=0, alias="retryCount")  # Number of retry attempts
    last_retry_at: Optional[datetime] = Field(default=None, alias="lastRetryAt")  # Last retry timestamp

    class Config:
        populate_by_name = True


class BulkJobResponse(BaseModel):
    """Response for bulk generation job creation."""
    bulk_job_id: str = Field(alias="bulkJobId")  # Master job tracking bulk operation
    total_posts: int = Field(alias="totalPosts")  # Number of posts to generate
    individual_jobs: List[str] = Field(alias="individualJobs")  # List of individual job IDs
    posts_status: List[BulkPostStatus] = Field(alias="postsStatus")  # Initial status of each post

    class Config:
        populate_by_name = True


class BulkJobProgressResponse(BaseModel):
    """Response for bulk job progress tracking."""
    bulk_job_id: str = Field(alias="bulkJobId")
    total_posts: int = Field(alias="totalPosts")
    completed_posts: int = Field(alias="completedPosts")
    failed_posts: int = Field(alias="failedPosts")
    running_posts: int = Field(alias="runningPosts")
    pending_posts: int = Field(alias="pendingPosts")
    posts_status: List[BulkPostStatus] = Field(alias="postsStatus")
    overall_status: str = Field(alias="overallStatus")  # pending, running, completed, failed

    class Config:
        populate_by_name = True
