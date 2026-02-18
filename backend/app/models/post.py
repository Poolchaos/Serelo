# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Post data model with embedded SEO and links."""
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict

from pydantic import BaseModel, Field
from bson import ObjectId

from app.models.user import PyObjectId
from app.schemas.linking import LinkMetadata


class PostStatus(str, Enum):
    """Status of post generation."""
    DRAFT = "draft"  # Manually created or placeholder
    GENERATING = "generating"  # AI generation in progress
    RETRYING = "retrying"  # Waiting to retry after rate limit or transient error
    GENERATED = "generated"  # AI generation completed successfully
    REVIEW = "review"  # Awaiting user review
    SCHEDULED = "scheduled"  # Scheduled for publishing
    PUBLISHED = "published"  # Published to live site
    FAILED = "failed"  # Generation or publishing failed


class LinkType(str, Enum):
    """Type of link in post."""
    INTERNAL = "internal"
    EXTERNAL = "external"


class Link(BaseModel):
    """Embedded link information."""
    target_url: str = Field(alias="targetUrl")
    link_type: LinkType = Field(alias="linkType")
    anchor_text: str = Field(alias="anchorText")
    status_code: Optional[int] = Field(default=None, alias="statusCode")

    class Config:
        populate_by_name = True
        use_enum_values = True


class SEOData(BaseModel):
    """Embedded SEO metadata."""
    meta_description: Optional[str] = Field(default=None, alias="metaDescription")
    og_json: Optional[dict] = Field(default=None, alias="ogJson")
    twitter_json: Optional[dict] = Field(default=None, alias="twitterJson")
    schema_json: Optional[dict] = Field(default=None, alias="schemaJson")

    class Config:
        populate_by_name = True


class NeedsInputMarker(BaseModel):
    """Marker for content sections that need user input due to insufficient source data."""
    section: Optional[str] = None  # Section heading where marker was found
    reason: str  # Explanation of why content couldn't be generated
    location: int  # Character position in markdown
    marker_text: str = Field(alias="markerText")  # Full [NEEDS_INPUT: ...] text
    detected_at: datetime = Field(default_factory=datetime.utcnow, alias="detectedAt")
    resolved: bool = False  # Whether user has addressed this marker
    resolved_at: Optional[datetime] = Field(default=None, alias="resolvedAt")
    resolved_by: Optional[PyObjectId] = Field(default=None, alias="resolvedBy")

    class Config:
        populate_by_name = True


class PostVersion(BaseModel):
    """Embedded version history for edit tracking."""
    version_num: int = Field(alias="versionNum")  # Sequential version number (1, 2, 3...)
    title: Optional[str] = None  # Snapshot of title at this version
    body_md: Optional[str] = Field(default=None, alias="bodyMd")  # Snapshot of body
    seo_metadata: Optional[dict] = Field(default=None, alias="seoMetadata")  # Snapshot of SEO
    changed_fields: List[str] = Field(default_factory=list, alias="changedFields")  # Which fields changed
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    created_by: Optional[str] = Field(default=None, alias="createdBy")  # User who made the edit

    class Config:
        populate_by_name = True


class ContentBlock(BaseModel):
    """Individual content section within a post."""
    heading: str  # Section heading text
    level: int  # Heading level (1=H1, 2=H2, 3=H3)
    content: str  # Markdown content for this section
    word_count: int = Field(default=0, alias="wordCount")

    class Config:
        populate_by_name = True


class AIProviderDetails(BaseModel):
    """Details about AI generation provider and usage."""
    provider: str  # "openai", "anthropic", etc.
    model: str  # "gpt-4o", "claude-sonnet-4-6", etc.
    prompt_version: str = Field(alias="promptVersion")  # "v1_0", etc.
    total_tokens: int = Field(default=0, alias="totalTokens")
    prompt_tokens: int = Field(default=0, alias="promptTokens")
    completion_tokens: int = Field(default=0, alias="completionTokens")
    generation_time_seconds: Optional[float] = Field(default=None, alias="generationTimeSeconds")
    estimated_cost_usd: Optional[float] = Field(default=None, alias="estimatedCostUsd")

    class Config:
        populate_by_name = True


class GenerationConfig(BaseModel):
    """Configuration used for post generation."""
    topic: str  # User-specified topic/title
    source_ids: List[str] = Field(alias="sourceIds")  # Source document IDs used
    voice: str  # Voice preset: Professional, Casual, Witty, Technical
    target_length: str = Field(default="feature", alias="targetLength")  # snippet, feature, deep-dive, pillar
    core_angle: Optional[str] = Field(default=None, alias="coreAngle")  # Specific angle/focus for the post
    custom_instructions: Optional[str] = Field(default=None, alias="customInstructions")
    target_word_count: Optional[int] = Field(default=None, alias="targetWordCount")  # Resolved word count
    channel: Optional[str] = None  # Content channel: blog, linkedin, facebook
    include_image_placeholder: Optional[bool] = Field(default=False, alias="includeImagePlaceholder")
    link_attachment: Optional[str] = Field(default=None, alias="linkAttachment")  # URL for link preview
    linking_config: Optional[dict] = Field(default=None, alias="linkingConfig")  # Internal/external linking config

    class Config:
        populate_by_name = True


class SEOMetadata(BaseModel):
    """SEO-optimized metadata (Stage 3 output)."""
    seo_title: Optional[str] = Field(default=None, alias="seoTitle")  # 50-60 chars
    meta_description: Optional[str] = Field(default=None, alias="metaDescription")  # 150-160 chars
    url_slug: Optional[str] = Field(default=None, alias="urlSlug")  # kebab-case slug
    focus_keyword: Optional[str] = Field(default=None, alias="focusKeyword")  # Primary SEO keyword/phrase

    class Config:
        populate_by_name = True


class KPIMetric(BaseModel):
    """Key performance indicator for implementation tracking."""
    metric: str  # "turnaround time", "cost per claim", etc.
    direction: str  # "↑" (increase), "↓" (decrease), "→" (stable)
    target: Optional[str] = None  # "< 24 hours", "20% reduction", etc.

    class Config:
        populate_by_name = True


class TechnicalMetadata(BaseModel):
    """Technical implementation details for use-case posts."""
    data_inputs: List[str] = Field(default_factory=list, alias="dataInputs")  # ["EHR data", "lab results"]
    integrations: List[str] = Field(default_factory=list)  # ["FHIR/HL7", "PACS/DICOM"]
    kpis: List[KPIMetric] = Field(default_factory=list)  # Measurable success metrics

    class Config:
        populate_by_name = True


class GuardrailsMetadata(BaseModel):
    """Compliance and safety considerations for sensitive domains."""
    data_privacy_notes: Optional[str] = Field(default=None, alias="dataPrivacyNotes")
    compliance_requirements: List[str] = Field(default_factory=list, alias="complianceRequirements")  # ["HIPAA", "GDPR"]
    human_review_required: bool = Field(default=False, alias="humanReviewRequired")
    audit_trail_notes: Optional[str] = Field(default=None, alias="auditTrailNotes")

    class Config:
        populate_by_name = True


class SectionBudget(BaseModel):
    """Word budget allocation for a section."""
    section_index: int = Field(alias="sectionIndex")  # 0-based index
    heading: str  # Section heading text
    min_words: int = Field(alias="minWords")
    max_words: int = Field(alias="maxWords")
    actual_words: Optional[int] = Field(default=None, alias="actualWords")  # Filled after generation

    class Config:
        populate_by_name = True


class ContentQualityScore(BaseModel):
    """Post-generation quality metrics."""
    overall_score: float = Field(alias="overallScore")  # 0-100
    length_compliance: float = Field(alias="lengthCompliance")  # 0-100
    redundancy_score: float = Field(alias="redundancyScore")  # 0-100 (higher = less redundant)
    completeness_score: float = Field(alias="completenessScore")  # 0-100
    focus_score: float = Field(alias="focusScore")  # 0-100
    actionability_score: float = Field(alias="actionabilityScore")  # 0-100
    issues: List[str] = Field(default_factory=list)  # Human-readable quality issues

    class Config:
        populate_by_name = True


class InternalSEOAnalysis(BaseModel):
    """Internal SEO analysis results (Phase 1 - Starter plan)."""
    overall_score: float = Field(alias="overallScore")  # 0-100
    readability_score: float = Field(alias="readabilityScore")  # 0-100
    keyword_score: float = Field(alias="keywordScore")  # 0-100
    structure_score: float = Field(alias="structureScore")  # 0-100
    length_score: float = Field(alias="lengthScore")  # 0-100

    # Detailed metrics
    flesch_reading_ease: float = Field(alias="fleschReadingEase")
    reading_level: str = Field(alias="readingLevel")

    keyword_density: float = Field(alias="keywordDensity")
    keyword_count: int = Field(alias="keywordCount")
    keyword_in_title: bool = Field(alias="keywordInTitle")
    keyword_in_first_paragraph: bool = Field(alias="keywordInFirstParagraph")
    keyword_in_headings: int = Field(alias="keywordInHeadings")

    heading_count: Dict[str, int] = Field(alias="headingCount")
    paragraph_count: int = Field(alias="paragraphCount")
    sentence_count: int = Field(alias="sentenceCount")
    word_count: int = Field(alias="wordCount")

    avg_sentence_length: float = Field(alias="avgSentenceLength")
    avg_paragraph_length: float = Field(alias="avgParagraphLength")

    recommendations: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)

    analyzed_at: datetime = Field(default_factory=datetime.utcnow, alias="analyzedAt")
    target_keyword: Optional[str] = Field(default=None, alias="targetKeyword")

    class Config:
        populate_by_name = True


class PremiumSEOAudit(BaseModel):
    """Premium SEO audit results (Phase 3 - Professional plan)."""
    overall_score: float = Field(alias="overallScore")  # 0-100

    # SERP analysis (from third-party API)
    serp_competitor_data: Optional[dict] = Field(default=None, alias="serpCompetitorData")
    recommended_word_count: Optional[int] = Field(default=None, alias="recommendedWordCount")
    content_gap_analysis: Optional[List[str]] = Field(default=None, alias="contentGapAnalysis")

    # Top recommendations from AI/API
    top_recommendations: List[str] = Field(default_factory=list, alias="topRecommendations")

    analyzed_at: datetime = Field(default_factory=datetime.utcnow, alias="analyzedAt")
    target_keyword: str = Field(alias="targetKeyword")
    api_provider: str = Field(alias="apiProvider")  # "surfer", "marketmuse", "chatgpt", etc.

    class Config:
        populate_by_name = True


class Post(BaseModel):
    """Post model with embedded SEO data, links, and version history."""

    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    project_id: PyObjectId = Field(alias="projectId")
    user_id: PyObjectId = Field(alias="userId")
    status: PostStatus = PostStatus.DRAFT
    title: Optional[str] = None
    slug: Optional[str] = None
    body_md: Optional[str] = Field(default=None, alias="bodyMd")
    word_count: int = Field(default=0, alias="wordCount")

    # AI Generation fields (Release 0.5)
    generation_config: Optional[GenerationConfig] = Field(default=None, alias="generationConfig")
    ai_provider_details: Optional[AIProviderDetails] = Field(default=None, alias="aiProviderDetails")
    content_blocks: List[ContentBlock] = Field(default_factory=list, alias="contentBlocks")
    seo_metadata: Optional[SEOMetadata] = Field(default=None, alias="seoMetadata")
    link_metadata: Optional[LinkMetadata] = Field(default=None, alias="linkMetadata")

    # Quality & Implementation Metadata (Release 0.6)
    technical_metadata: Optional[TechnicalMetadata] = Field(default=None, alias="technicalMetadata")
    guardrails_metadata: Optional[GuardrailsMetadata] = Field(default=None, alias="guardrailsMetadata")
    section_budgets: List[SectionBudget] = Field(default_factory=list, alias="sectionBudgets")
    quality_score: Optional[ContentQualityScore] = Field(default=None, alias="qualityScore")

    # SEO Analysis (Phase 1 & 3)
    internal_seo_analysis: Optional[InternalSEOAnalysis] = Field(default=None, alias="internalSeoAnalysis")
    premium_seo_audit: Optional[PremiumSEOAudit] = Field(default=None, alias="premiumSeoAudit")

    # Source-Grounded Generation (Sprint 2)
    needs_input: List[NeedsInputMarker] = Field(default_factory=list, alias="needsInput")  # Markers for insufficient data
    source_tokens_used: Optional[int] = Field(default=None, alias="sourceTokensUsed")  # Tokens from RAG retrieval
    source_truncated: bool = Field(default=False, alias="sourceTruncated")  # Whether sources were truncated
    source_grounded: bool = Field(default=True, alias="sourceGrounded")  # S3-01: True if generated from uploaded sources, False if brief-first (AI knowledge)

    # Embedded documents
    seo: Optional[SEOData] = None
    links: List[Link] = Field(default_factory=list)
    versions: List[PostVersion] = Field(default_factory=list)

    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")
    deleted_at: Optional[datetime] = Field(default=None, alias="deletedAt")  # Soft delete timestamp

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        use_enum_values = True
