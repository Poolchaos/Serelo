# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Post generation and retrieval API endpoints."""
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Any

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status, UploadFile, File, Form
from fastapi.responses import StreamingResponse
import asyncio
import json
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.v1.users import get_current_user
from app.db.mongodb import get_database
from app.models.job import JobType, JobStatus
from app.models.post import PostStatus, PostVersion
from app.core.config import settings
from app.schemas.post import (
    PostGenerateRequest,
    PostGenerateResponse,
    PostResponse,
    PostListResponse,
    PostUpdateRequest,
    PostStatusUpdateRequest,
    PostVersionResponse,
    ContentBlockResponse,
    AIProviderDetailsResponse,
    GenerationConfigResponse,
    SEOMetadataResponse,
    BulkGenerationRequest,
    BulkJobResponse,
    BulkJobProgressResponse,
    BulkPostItem,
    BulkPostStatus,
    MagicEditRequest,
    PostRegenerateRequest,
)
from app.tasks.generation import generate_post
from app.core.csv_parser import parse_bulk_csv, generate_csv_template, validate_source_filenames, CSVValidationError
from app.core.concurrency import get_concurrency_manager, ConcurrencyManager
from app.core.safeguards import get_system_safeguards, SystemSafeguards
from app.core.plan_gating import Feature, has_feature_access, check_bulk_generation_limit
from app.core.feature_utils import get_user_plan
from app.core.social_metadata import generate_social_metadata
from app.schemas.billing import PlanType

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/posts", tags=["Posts"])

# Import rate limiter from core module (configured with test mode support)
from app.core.rate_limit import limiter


@router.post("/generate", response_model=PostGenerateResponse, status_code=status.HTTP_202_ACCEPTED, response_model_by_alias=True)
@limiter.limit("10/hour")
async def create_post_generation(
    request: Request,
    gen_request: PostGenerateRequest,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Generate a new post using AI (Release 0.5 MVP).

    Creates a placeholder post and background job, then enqueues Celery task
    for 3-stage generation pipeline:
    1. Outline generation (H1, H2s, H3s)
    2. Section drafting (sequential with context continuity)
    3. SEO metadata generation (title, description, slug)

    **Validation**:
    - Project must exist and belong to user
    - At least 1 source must be provided
    - All sources must exist, belong to project, and be parsed
    - Voice must be one of: Professional, Casual, Witty, Technical

    **Progress Tracking**:
    - Poll GET /jobs/{jobId} for status and progress updates
    - Job logs include per-section progress: "(1/8) Drafting Section: 'Title'"

    **Cost Estimate**: ~$0.08 per post (800-2000 words)
    **Time Estimate**: 45-90 seconds for typical post

    Returns:
        202 Accepted with job_id and post_id for tracking
    """
    user_id = current_user["_id"]  # Keep as ObjectId for MongoDB queries

    # Validate project ownership
    project = await db.projects.find_one({
        "_id": ObjectId(gen_request.project_id),
        "userId": user_id  # Already ObjectId from current_user
    })
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or access denied"
        )

    # Check for existing active generation jobs for this project
    active_job = await db.jobs.find_one({
        "projectId": ObjectId(gen_request.project_id),
        "userId": user_id,
        "jobType": JobType.POST_GENERATION.value,
        "status": {"$in": [JobStatus.PENDING.value, JobStatus.RUNNING.value]}
    })

    if active_job:
        # Check if job is stale (older than 10 minutes)
        job_created_at = active_job.get('createdAt')
        if job_created_at:
            job_age = datetime.utcnow() - job_created_at
            logger.warning(f"Found active job {active_job['_id']}: status={active_job['status']}, age={job_age.total_seconds():.1f}s, threshold=600s")

            if job_age > timedelta(minutes=10):
                # Mark stale job as failed
                logger.info(f"Marking stale job {active_job['_id']} as FAILED (age: {job_age.total_seconds():.1f}s)")
                await db.jobs.update_one(
                    {"_id": active_job["_id"]},
                    {
                        "$set": {
                            "status": JobStatus.FAILED.value,
                            "errorMessage": "Job timeout - exceeded 10 minute duration",
                            "completedAt": datetime.utcnow(),
                            "updatedAt": datetime.utcnow()
                        }
                    }
                )
                # Allow new generation to proceed (job was stale)
            else:
                # Job is recent and likely still active
                logger.warning(f"Blocking generation: job {active_job['_id']} is still active (age: {job_age.total_seconds():.1f}s < 600s)")
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={
                        "message": "A post is already being generated for this project.",
                        "jobId": str(active_job['_id']),
                        "age": int(job_age.total_seconds()),
                    }
                )
        else:
            # No createdAt field - shouldn't happen, but treat as active
            logger.error(f"Job {active_job['_id']} has no createdAt field - treating as active. Status: {active_job['status']}")
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "message": "A post is already being generated for this project.",
                    "jobId": str(active_job['_id']),
                    "age": 0,
                }
            )

    # Validate voice preset
    from app.core.voices import is_valid_voice, requires_upgrade, get_available_voices

    if not is_valid_voice(gen_request.voice):
        allowed = ["Professional", "Casual", "Witty", "Technical", "Gen Z", "Academic", "Corporate", "Storytelling", "Humorous", "Inspirational", "Conversational"]
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid voice. Allowed: {', '.join(allowed)}"
        )

    # Check plan gating for voice - fetch current plan from DB (not JWT token)
    user_email = current_user.get("email", "unknown")
    user_id = current_user.get("_id")

    # Get actual current plan from database/subscription (JWT may be stale)
    actual_plan = await get_user_plan(current_user, db)

    logger.info(f"User {user_email} (ID: {user_id}) - actual plan from DB: '{actual_plan}', Voice requested: '{gen_request.voice}'")
    if requires_upgrade(gen_request.voice, actual_plan):
        logger.warning(f"Voice upgrade required - actual_plan: '{actual_plan}', voice: '{gen_request.voice}'")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Voice '{gen_request.voice}' requires a Starter or Pro plan. Upgrade to unlock."
        )

    # ═══════════════════════════════════════════════════════════════════
    # WORD COUNT RESOLUTION: Use defaults if not specified
    # Priority: 1) targetWordCount, 2) target_length preset, 3) channel default
    # ═══════════════════════════════════════════════════════════════════
    from app.core.defaults import get_default_word_count

    target_word_count = gen_request.target_word_count
    if not target_word_count:
        # Fall back to defaults (channel-based or legacy preset)
        target_word_count = get_default_word_count(
            channel=gen_request.channel or "blog",
            target_length=gen_request.target_length
        )
        logger.info(f"Using default word count: {target_word_count} (channel={gen_request.channel}, target_length={gen_request.target_length})")

    # ═══════════════════════════════════════════════════════════════════
    # WORD COUNT LIMIT VALIDATION (New: Phase 1)
    # Prevent cost overruns by enforcing per-plan word count limits
    # ═══════════════════════════════════════════════════════════════════
    from app.models.billing import get_max_words_for_plan

    max_words = get_max_words_for_plan(actual_plan)

    # Hard rejection if user requests more than plan allows
    if target_word_count > max_words:
        plan_name = actual_plan.value if hasattr(actual_plan, 'value') else str(actual_plan)
        upgrade_plan = "Starter" if plan_name == "free" else "Pro"
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Request for {target_word_count} words exceeds your {plan_name.capitalize()} plan's "
                f"maximum of {max_words} words per post. Please lower the target word count or "
                f"upgrade to {upgrade_plan}."
            )
        )

    # ═══════════════════════════════════════════════════════════════════
    # QUOTA CHECK: Verify user has sufficient word quota before generation
    # Checks organization subscription first if project belongs to organization
    # ═══════════════════════════════════════════════════════════════════
    from app.services.usage_service import usage_service

    # Get organization_id from project if it exists
    organization_id = project.get("organization_id")
    if organization_id:
        organization_id = str(organization_id)

    try:
        await usage_service.check_usage_limit(
            user_id=str(user_id),
            estimated_words=target_word_count,
            organization_id=organization_id
        )
    except HTTPException as quota_error:
        # Re-raise with additional context
        logger.warning(f"Quota check failed for user {user_id}: {quota_error.detail}")
        raise quota_error

    # Validate sources (now optional for brief-first workflow)
    sources = []
    if gen_request.source_ids and len(gen_request.source_ids) > 0:
        # Check that all sources exist, belong to project, and are parsed
        source_object_ids = [ObjectId(sid) for sid in gen_request.source_ids]
        sources = await db.sources.find({
            "_id": {"$in": source_object_ids},
            "projectId": ObjectId(gen_request.project_id),
            "userId": user_id,
        }).to_list(length=None)

        if len(sources) != len(gen_request.source_ids):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="One or more sources not found or access denied"
            )

        # Check parsing status
        unparsed = [s for s in sources if s.get("status") != "parsed"]
        if unparsed:
            unparsed_names = [s.get("fileName", "Unknown") for s in unparsed]
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Sources must be parsed before generation. Unparsed: {', '.join(unparsed_names[:3])}"
            )

    # Create placeholder post
    post_doc = {
        "projectId": ObjectId(gen_request.project_id),
        "userId": user_id,
        "organization_id": ObjectId(organization_id) if organization_id else None,  # Track org for billing
        "status": PostStatus.DRAFT.value,  # Will change to GENERATING when task starts
        "title": None,
        "slug": None,
        "bodyMd": None,
        "wordCount": 0,
        "generationConfig": {
            "topic": gen_request.topic,
            "sourceIds": gen_request.source_ids or [],
            "voice": gen_request.voice,
            "targetLength": gen_request.target_length,
            "customInstructions": gen_request.custom_instructions,
            "targetWordCount": target_word_count,
            "channel": gen_request.channel or "blog",
            "includeImagePlaceholder": gen_request.include_image_placeholder or False,
            "linkAttachment": gen_request.link_attachment,
            "linkingConfig": gen_request.linking_config.model_dump(by_alias=True) if gen_request.linking_config else None,
        },
        "aiProviderDetails": None,
        "contentBlocks": [],
        "seoMetadata": None,
        "seo": None,
        "links": [],
        "versions": [],
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
    }

    post_result = await db.posts.insert_one(post_doc)
    post_id = str(post_result.inserted_id)

    # Create tracking job
    job_doc = {
        "userId": user_id,
        "projectId": ObjectId(gen_request.project_id),
        "jobType": JobType.POST_GENERATION.value,
        "status": JobStatus.PENDING.value,
        "celeryTaskId": None,  # Will be set when task starts
        "progress": 0,
        "totalItems": 1,
        "completedItems": 0,
        "result": None,
        "resultPostIds": [],
        "errorMessage": None,
        "logs": [f"Post generation queued: '{gen_request.topic}'"],
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "completedAt": None,
    }

    job_result = await db.jobs.insert_one(job_doc)
    job_id = str(job_result.inserted_id)

    # Enqueue Celery task (async, returns immediately)
    # Ensure all arguments are JSON-serializable (convert ObjectIds to strings)
    task_args = [
        post_id,  # Already a string
        job_id,  # Already a string
        str(user_id),  # Convert ObjectId to string for JSON serialization
        gen_request.source_ids or [],  # List of strings (or empty list)
        gen_request.topic,  # String
        gen_request.voice,  # String
        target_word_count,  # Integer: resolved word count (from user input or defaults)
        gen_request.custom_instructions,  # Optional string: user-specific guidance
    ]

    # Add linking config if provided (convert to dict for JSON serialization)
    if gen_request.linking_config:
        task_args.append(gen_request.linking_config.model_dump(by_alias=True))
    else:
        task_args.append(None)

    # Add social media specific parameters
    task_args.append(gen_request.channel or "blog")  # String: blog, linkedin, facebook
    task_args.append(gen_request.include_image_placeholder or False)  # Boolean
    task_args.append(gen_request.link_attachment)  # Optional string: URL

    task = generate_post.apply_async(
        args=task_args,
        queue="generation",  # Dedicated queue for generation tasks
    )

    # Update job with Celery task ID
    await db.jobs.update_one(
        {"_id": ObjectId(job_id)},
        {"$set": {"celeryTaskId": task.id, "updatedAt": datetime.utcnow()}}
    )

    return PostGenerateResponse(
        message="Post generation started. Poll /jobs/{jobId} for progress.",
        job_id=job_id,
        post_id=post_id,
    )


@router.get("/bulk-csv-template")
async def download_bulk_csv_template(
    current_user: dict = Depends(get_current_user)
):
    """
    Download a CSV template for bulk post generation.

    Returns a CSV file with example data showing the required format:
    - topic (required): Main topic/title for the post
    - voice (optional): Professional, Casual, Witty, Technical
    - custom_instructions (optional): Specific guidance for the post
    - source_filenames (optional): Comma-separated list of source files
    """
    template_content = generate_csv_template()

    from fastapi.responses import Response
    return Response(
        content=template_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=bulk-generation-template.csv"
        }
    )


@router.get("/bulk-excel-template")
async def download_bulk_excel_template(
    current_user: dict = Depends(get_current_user)
):
    """
    Download an Excel template for bulk post generation with dropdown validation.

    Features:
    - Voice column has data validation dropdown (prevents typos)
    - Example rows with sample data
    - Column headers with helpful descriptions
    - Can be saved as CSV after filling in

    Returns:
        Excel (.xlsx) file with data validation for voice presets
    """
    from app.core.csv_parser import generate_excel_template
    from app.core.voices import get_all_voices

    # Get all valid voice options
    allowed_voices = get_all_voices()

    # Generate Excel template with voice dropdown
    excel_content = generate_excel_template(allowed_voices)

    from fastapi.responses import Response
    return Response(
        content=excel_content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": "attachment; filename=bulk-generation-template.xlsx"
        }
    )


@router.get("/{post_id}", response_model=PostResponse)
async def get_post(
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Retrieve a single post by ID.

    **Ownership Validation**: User must own the post

    Returns:
        Post document with all fields (status, content, metadata, AI details)
    """
    user_id = current_user["_id"]

    try:
        post_obj_id = ObjectId(post_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid post ID format"
        )

    post = await db.posts.find_one({
        "_id": post_obj_id,
        "userId": user_id
    })

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found or access denied"
        )

    # Transform MongoDB document to response schema
    return _transform_post_doc(post)


@router.get("/projects/{project_id}/posts", response_model=PostListResponse)
@limiter.limit("100/minute")
async def list_project_posts(
    request: Request,
    project_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100, alias="pageSize"),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    List all posts for a project with pagination and filtering.

    **Query Parameters**:
    - page: Page number (1-indexed)
    - pageSize: Items per page (1-100, default 20)
    - status: Filter by post status (draft, generating, generated, review, etc.)

    **Ownership Validation**: User must own the project

    Returns:
        Paginated list of posts with total count
    """
    user_id = current_user["_id"]

    # Validate project ownership
    try:
        project_obj_id = ObjectId(project_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid project ID format"
        )

    project = await db.projects.find_one({
        "_id": project_obj_id,
        "userId": user_id
    })
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or access denied"
        )

    # Build query filter
    query_filter = {
        "projectId": project_obj_id,
        "userId": user_id,
        "deletedAt": None,  # Exclude soft-deleted posts
    }

    # Exclude empty draft/failed posts (from failed generation attempts)
    # Only show posts that either:
    # 1. Have content (bodyMd is not None), OR
    # 2. Are actively generating, OR
    # 3. User explicitly filtered by status
    if not status_filter:
        query_filter["$or"] = [
            {"bodyMd": {"$ne": None}},  # Has content
            {"status": "generating"},   # Currently generating
        ]

    if status_filter:
        # Validate status
        valid_statuses = ["draft", "generating", "generated", "review", "scheduled", "published", "failed"]
        if status_filter.lower() not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status. Allowed: {', '.join(valid_statuses)}"
            )
        query_filter["status"] = status_filter.lower()

    # Get total count
    total = await db.posts.count_documents(query_filter)

    # Calculate pagination
    skip = (page - 1) * page_size

    # Fetch posts (sorted by most recent first)
    posts_cursor = db.posts.find(query_filter).sort("createdAt", -1).skip(skip).limit(page_size)
    posts = await posts_cursor.to_list(length=page_size)

    # Transform documents
    post_responses = [_transform_post_doc(post) for post in posts]

    return PostListResponse(
        posts=post_responses,
        total=total,
        page=page,
        page_size=page_size,
    )


def _transform_post_doc(post: dict) -> PostResponse:
    """
    Transform MongoDB post document to API response schema.

    Handles:
    - ObjectId to string conversion
    - Field aliasing (snake_case ↔ camelCase)
    - Nested document transformation
    """
    # Transform content blocks
    content_blocks = []
    for block in post.get("contentBlocks", []):
        content_blocks.append(ContentBlockResponse(
            heading=block["heading"],
            level=block["level"],
            content=block["content"],
            word_count=block.get("wordCount", 0),
        ))

    # Transform AI provider details
    ai_details = None
    if post.get("aiProviderDetails"):
        ai = post["aiProviderDetails"]
        ai_details = AIProviderDetailsResponse(
            provider=ai["provider"],
            model=ai["model"],
            prompt_version=ai.get("promptVersion", "unknown"),
            total_tokens=ai.get("totalTokens", 0),
            prompt_tokens=ai.get("promptTokens", 0),
            completion_tokens=ai.get("completionTokens", 0),
            generation_time_seconds=ai.get("generationTimeSeconds"),
            estimated_cost_usd=ai.get("estimatedCostUsd"),
        )

    # Transform generation config
    gen_config = None
    if post.get("generationConfig"):
        gc = post["generationConfig"]
        gen_config = GenerationConfigResponse(
            topic=gc["topic"],
            source_ids=gc["sourceIds"],
            voice=gc["voice"],
            custom_instructions=gc.get("customInstructions"),
        )

    # Transform SEO metadata and generate social metadata
    seo_meta = None
    if post.get("seoMetadata"):
        sm = post["seoMetadata"]
        title = sm.get("seoTitle") or post.get("title", "")
        description = sm.get("metaDescription", "")
        canonical = sm.get("canonicalUrl")  # May be stored if set manually

        # Generate OG, Twitter, and Schema.org metadata
        social_meta = generate_social_metadata(
            title=title,
            description=description,
            url_slug=sm.get("urlSlug"),
            canonical_url=canonical,
            word_count=post.get("wordCount"),
            keywords=post.get("keywords"),
            date_published=post.get("createdAt").isoformat() if post.get("createdAt") else None,
            date_modified=post.get("updatedAt").isoformat() if post.get("updatedAt") else None,
        )

        seo_meta = SEOMetadataResponse(
            seo_title=sm.get("seoTitle"),
            meta_description=sm.get("metaDescription"),
            url_slug=sm.get("urlSlug"),
            focus_keyword=sm.get("focusKeyword"),
            canonical_url=social_meta.get("canonical"),
            og_json=social_meta["og"],
            twitter_json=social_meta["twitter"],
            schema_json=social_meta["schema"],
        )

    return PostResponse(
        id=str(post["_id"]),
        project_id=str(post["projectId"]),
        user_id=str(post["userId"]),
        status=post["status"],
        title=post.get("title"),
        slug=post.get("slug"),
        body_md=post.get("bodyMd"),
        word_count=post.get("wordCount", 0),
        generation_config=gen_config,
        ai_provider_details=ai_details,
        content_blocks=content_blocks,
        seo_metadata=seo_meta,
        created_at=post["createdAt"],
        updated_at=post["updatedAt"],
    )


# ============================================================================
# POST MANAGEMENT ENDPOINTS (Release 0.6)
# ============================================================================

@router.put("/{post_id}", response_model=PostResponse)
async def update_post(
    post_id: str,
    request: PostUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Update post content (title, body, SEO metadata).

    Creates a version snapshot before updating.
    Only the post owner can update.
    Returns 404 (not 403) for unauthorized access.
    """
    user_id = current_user["_id"]

    # Validate post exists and user owns it
    post = await db.posts.find_one({
        "_id": ObjectId(post_id),
        "userId": user_id,
        "deletedAt": None,  # Exclude soft-deleted posts
    })

    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    # Determine which fields changed
    changed_fields = []
    if request.title is not None and request.title != post.get("title"):
        changed_fields.append("title")
    if request.body_md is not None and request.body_md != post.get("bodyMd"):
        changed_fields.append("bodyMd")
    if request.seo_metadata is not None:
        changed_fields.append("seoMetadata")

    # Only create version if something changed
    if changed_fields:
        # Get current version number (highest versionNum + 1, or 1 if no versions)
        current_versions = post.get("versions", [])
        next_version_num = max([v.get("versionNum", 0) for v in current_versions], default=0) + 1

        # Create version snapshot
        version_snapshot = {
            "versionNum": next_version_num,
            "title": post.get("title"),
            "bodyMd": post.get("bodyMd"),
            "seoMetadata": post.get("seoMetadata"),
            "changedFields": changed_fields,
            "createdAt": datetime.utcnow(),
            "createdBy": str(user_id),
        }

        # Prepare update document
        update_doc = {
            "$set": {
                "updatedAt": datetime.utcnow(),
            },
            "$push": {
                "versions": version_snapshot,
            },
        }

        # Add changed fields to update
        if request.title is not None:
            update_doc["$set"]["title"] = request.title
        if request.body_md is not None:
            update_doc["$set"]["bodyMd"] = request.body_md
            # Recalculate word count
            update_doc["$set"]["wordCount"] = len(request.body_md.split())
        if request.seo_metadata is not None:
            update_doc["$set"]["seoMetadata"] = request.seo_metadata

        # Update post
        await db.posts.update_one(
            {"_id": ObjectId(post_id)},
            update_doc,
        )

    # Fetch updated post
    updated_post = await db.posts.find_one({"_id": ObjectId(post_id)})
    return _transform_post_doc(updated_post)


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Soft delete a post (sets deletedAt timestamp).

    Only the post owner can delete.
    Returns 404 (not 403) for unauthorized access.
    """
    user_id = current_user["_id"]

    # Validate post exists and user owns it
    post = await db.posts.find_one({
        "_id": ObjectId(post_id),
        "userId": user_id,
        "deletedAt": None,  # Already deleted
    })

    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    # Soft delete by setting deletedAt timestamp
    await db.posts.update_one(
        {"_id": ObjectId(post_id)},
        {"$set": {"deletedAt": datetime.utcnow()}},
    )

    # 204 No Content (no response body)
    return None


@router.patch("/{post_id}/status", response_model=PostResponse)
async def update_post_status(
    post_id: str,
    request: PostStatusUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Update post status (draft → review → published).

    Validates allowed status transitions.
    Only the post owner can update status.
    Returns 404 (not 403) for unauthorized access.
    """
    user_id = current_user["_id"]

    # Validate status value
    valid_statuses = ["draft", "generating", "generated", "review", "scheduled", "published", "failed"]
    if request.status.lower() not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Allowed: {', '.join(valid_statuses)}",
        )

    # Validate post exists and user owns it
    post = await db.posts.find_one({
        "_id": ObjectId(post_id),
        "userId": user_id,
        "deletedAt": None,
    })

    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    # Validate status transition (basic rules)
    current_status = post.get("status", "draft")
    new_status = request.status.lower()

    # Define allowed transitions
    allowed_transitions = {
        "draft": ["review", "generating"],
        "generating": ["generated", "failed"],
        "generated": ["review", "draft"],
        "review": ["scheduled", "published", "draft"],
        "scheduled": ["published", "draft"],
        "published": ["draft"],  # Allow unpublishing
        "failed": ["draft"],  # Allow retry
    }

    if new_status not in allowed_transitions.get(current_status, []):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot transition from '{current_status}' to '{new_status}'",
        )

    # Update status
    await db.posts.update_one(
        {"_id": ObjectId(post_id)},
        {"$set": {
            "status": new_status,
            "updatedAt": datetime.utcnow(),
        }},
    )

    # Fetch updated post
    updated_post = await db.posts.find_one({"_id": ObjectId(post_id)})
    return _transform_post_doc(updated_post)


@router.patch("/{post_id}/markers/{marker_index}/resolve", response_model=PostResponse)
async def resolve_needs_input_marker(
    post_id: str,
    marker_index: int,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Resolve a [NEEDS_INPUT] marker (Sprint 2: Source-grounded generation).

    Marks the marker as resolved and updates status from REVIEW to DRAFT if all markers resolved.
    Only the post owner can resolve markers.
    Returns 404 (not 403) for unauthorized access.
    """
    user_id = current_user["_id"]

    # Validate post exists and user owns it
    post = await db.posts.find_one({
        "_id": ObjectId(post_id),
        "userId": user_id,
        "deletedAt": None,
    })

    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    # Get needs_input array
    needs_input = post.get("needsInput", [])

    if marker_index < 0 or marker_index >= len(needs_input):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid marker index. Post has {len(needs_input)} markers.",
        )

    # Mark marker as resolved
    needs_input[marker_index]["resolved"] = True
    needs_input[marker_index]["resolvedAt"] = datetime.utcnow()
    needs_input[marker_index]["resolvedBy"] = user_id

    # Check if all markers are resolved
    all_resolved = all(marker.get("resolved", False) for marker in needs_input)

    # Update post
    update_data = {
        "needsInput": needs_input,
        "updatedAt": datetime.utcnow(),
    }

    # If all markers resolved and status is REVIEW, transition to DRAFT
    if all_resolved and post.get("status") == "review":
        update_data["status"] = "draft"

    await db.posts.update_one(
        {"_id": ObjectId(post_id)},
        {"$set": update_data},
    )

    # Fetch updated post
    updated_post = await db.posts.find_one({"_id": ObjectId(post_id)})
    return _transform_post_doc(updated_post)


@router.post("/{post_id}/regenerate", response_model=PostGenerateResponse, status_code=status.HTTP_202_ACCEPTED, response_model_by_alias=True)
@limiter.limit("10/hour")
async def regenerate_post(
    post_id: str,
    request: Request,
    regen_request: PostRegenerateRequest,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Regenerate a post with optional configuration modifications.

    Accepts a request body with any generation config fields you want to override.
    Fields not provided will use the original post's config.
    Creates a new independent post, preserves original.
    Only the post owner can regenerate.

    **Plan Requirements**: Starter or Professional plan required.
    """
    user_id = current_user["_id"]

    # Check if user has an active subscription that is soft-cancelled (cancel_at_period_end)
    # This allows graceful degradation for users who cancelled but still have time left
    subscription = await db.subscriptions.find_one({
        "user_id": user_id,
        "status": "active"
    })
    if subscription and subscription.get("cancel_at_period_end"):
        next_billing_date = subscription.get("next_billing_date")
        if next_billing_date:
            end_date = next_billing_date.strftime("%B %d, %Y") if isinstance(next_billing_date, datetime) else str(next_billing_date)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Your subscription is cancelled and will end on {end_date}. Post regeneration is no longer available. Please reactivate your subscription to continue using this feature."
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your subscription is cancelled. Post regeneration is no longer available. Please reactivate your subscription to continue using this feature."
            )

    # Check for hard-cancelled subscriptions (status: "cancelled")
    if not subscription:
        cancelled_sub = await db.subscriptions.find_one({
            "user_id": user_id,
            "status": "cancelled"
        })
        if cancelled_sub:
            next_billing_date = cancelled_sub.get("next_billing_date")
            if next_billing_date:
                end_date = next_billing_date.strftime("%B %d, %Y") if isinstance(next_billing_date, datetime) else str(next_billing_date)
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Your subscription is cancelled and will end on {end_date}. Post regeneration is no longer available. Please reactivate your subscription to continue using this feature."
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Your subscription is cancelled. Post regeneration is no longer available. Please reactivate your subscription to continue using this feature."
                )

    # Get user's subscription plan
    user_plan = await get_user_plan(current_user, db)

    # Check if user has access to post regeneration feature
    if not has_feature_access(user_plan, Feature.POST_REGENERATION):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Post regeneration is not available on the Free plan. Please upgrade to Starter or Professional."
        )

    # Validate post exists and user owns it
    original_post = await db.posts.find_one({
        "_id": ObjectId(post_id),
        "userId": user_id,
        "deletedAt": None,
    })

    if not original_post:
        raise HTTPException(status_code=404, detail="Post not found")

    # Check if post has generation config
    if not original_post.get("generationConfig"):
        raise HTTPException(
            status_code=400,
            detail="Post does not have generation config (manually created post)",
        )

    # Start with original config, then apply overrides from request
    original_config = original_post["generationConfig"]

    # Convert any ObjectId instances in sourceIds to strings
    if original_config.get("sourceIds"):
        original_config["sourceIds"] = [
            str(sid) if isinstance(sid, ObjectId) else sid
            for sid in original_config["sourceIds"]
        ]

    # Build merged config: use request values if provided, else fall back to original
    merged_config = {
        "topic": regen_request.topic if regen_request.topic is not None else original_config.get("topic"),
        "sourceIds": regen_request.source_ids if regen_request.source_ids is not None else original_config.get("sourceIds", []),
        "voice": regen_request.voice if regen_request.voice is not None else original_config.get("voice"),
        "customInstructions": regen_request.custom_instructions if regen_request.custom_instructions is not None else original_config.get("customInstructions"),
        "targetLength": regen_request.target_length if regen_request.target_length is not None else original_config.get("targetLength"),
        "targetWordCount": regen_request.target_word_count if regen_request.target_word_count is not None else original_config.get("targetWordCount"),
        "channel": regen_request.channel if regen_request.channel is not None else original_config.get("channel", "blog"),
        "includeImagePlaceholder": regen_request.include_image_placeholder if regen_request.include_image_placeholder is not None else original_config.get("includeImagePlaceholder", False),
        "linkAttachment": regen_request.link_attachment if regen_request.link_attachment is not None else original_config.get("linkAttachment"),
        "linkingConfig": regen_request.linking_config.model_dump(by_alias=True) if regen_request.linking_config else original_config.get("linkingConfig"),
    }

    # Validate sources if provided (same validation as in generate endpoint)
    if merged_config["sourceIds"] and len(merged_config["sourceIds"]) > 0:
        source_object_ids = [ObjectId(sid) for sid in merged_config["sourceIds"]]
        sources = await db.sources.find({
            "_id": {"$in": source_object_ids},
            "projectId": original_post["projectId"],
            "userId": user_id,
        }).to_list(length=None)

        if len(sources) != len(merged_config["sourceIds"]):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="One or more sources not found or access denied"
            )

        # Check parsing status
        unparsed = [s for s in sources if s.get("status") != "parsed"]
        if unparsed:
            unparsed_names = [s.get("fileName", "Unknown") for s in unparsed]
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Sources must be parsed before generation. Unparsed: {', '.join(unparsed_names[:3])}"
            )

    # Create new placeholder post with merged config
    new_post_doc = {
        "projectId": original_post["projectId"],
        "userId": user_id,
        "organization_id": original_post.get("organization_id"),  # Preserve org for billing
        "status": PostStatus.DRAFT.value,
        "generationConfig": merged_config,
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "wordCount": 0,
        "contentBlocks": [],
        "versions": [],
    }

    new_post_result = await db.posts.insert_one(new_post_doc)
    new_post_id = str(new_post_result.inserted_id)

    # Create tracking job
    job_doc = {
        "userId": user_id,
        "projectId": original_post["projectId"],
        "jobType": JobType.POST_GENERATION.value,
        "status": JobStatus.PENDING.value,
        "progress": 0,
        "logs": [],
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
    }

    job_result = await db.jobs.insert_one(job_doc)
    job_id = str(job_result.inserted_id)

    # Prepare linking config for Celery task (must be JSON serializable)
    linking_config_for_task = None
    if merged_config.get("linkingConfig"):
        from app.schemas.linking import LinkingConfiguration
        linking_obj = LinkingConfiguration(**merged_config["linkingConfig"])
        # Convert Pydantic model to dict for Celery serialization
        linking_config_for_task = linking_obj.dict()

    # Enqueue Celery task with merged config
    task = generate_post.apply_async(
        args=[
            new_post_id,  # String
            job_id,  # String
            str(user_id),  # Convert ObjectId to string
            merged_config["sourceIds"] or [],  # List of strings
            merged_config["topic"],  # String
            merged_config["voice"],  # String
            merged_config.get("targetLength", "medium"),  # Default to medium if not specified
            linking_config_for_task,  # Dict or None (JSON serializable)
        ],
        queue="generation",
    )

    # Update job with Celery task ID
    await db.jobs.update_one(
        {"_id": ObjectId(job_id)},
        {"$set": {"celeryTaskId": task.id}},
    )

    return PostGenerateResponse(
        message=f"Post regeneration started with modified config (original: {post_id}). Poll /jobs/{job_id} for progress.",
        job_id=job_id,
        post_id=new_post_id,
    )


@router.get("/{post_id}/versions", response_model=list[PostVersionResponse])
async def get_post_versions(
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Get version history for a post.

    Returns all edit snapshots with timestamps and changed fields.
    Only the post owner can view versions.
    Returns 404 (not 403) for unauthorized access.
    """
    user_id = current_user["_id"]

    # Validate post exists and user owns it
    post = await db.posts.find_one({
        "_id": ObjectId(post_id),
        "userId": user_id,
        "deletedAt": None,
    })

    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    # Get versions array
    versions = post.get("versions", [])

    # Transform to response schema
    version_responses = []
    for v in versions:
        version_responses.append(PostVersionResponse(
            version_num=v["versionNum"],
            title=v.get("title"),
            body_md=v.get("bodyMd"),
            seo_metadata=v.get("seoMetadata"),
            changed_fields=v.get("changedFields", []),
            created_at=v["createdAt"],
            created_by=v.get("createdBy"),
        ))

    # Sort by version number (newest first)
    version_responses.sort(key=lambda x: x.version_num, reverse=True)

    return version_responses


# ============================================================================
# EXPORT ENDPOINTS
# ============================================================================

@router.get("/{post_id}/export")
async def export_post(
    post_id: str,
    format: str = Query(..., description="Export format: 'markdown' or 'html'"),
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Export post in specified format.

    Supports:
    - markdown: Markdown with YAML frontmatter (.md file) - Available on all plans
    - html: Styled HTML with SEO meta tags (.html file) - Requires Starter or Professional plan

    Returns downloadable file via streaming response.

    Note: Professional tier users get white-label exports (no "Generated by Serelo" branding).

    **Plan Requirements**:
    - Markdown export: All plans
    - HTML export: Starter or Professional plan
    """
    from fastapi.responses import StreamingResponse
    from io import BytesIO
    from app.core.export import format_post_as_markdown, format_post_as_html, get_html_template
    from app.core.export.formatters import sanitize_filename
    from app.core.feature_utils import has_white_label_access

    # Get user's plan to check white-label access and feature gating
    user_plan = await get_user_plan(current_user, db)

    # Validate format
    valid_formats = ["markdown", "html"]
    if format.lower() not in valid_formats:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid format. Must be one of: {', '.join(valid_formats)}"
        )

    # Check if subscription is cancelled FIRST (for paid features - takes priority)
    if format.lower() == "html":
        subscription = await db.subscriptions.find_one({"user_id": current_user["_id"]})
        if subscription and subscription.get("status") == "cancelled":
            next_billing_date = subscription.get("next_billing_date")
            if next_billing_date:
                end_date = next_billing_date.strftime("%B %d, %Y") if isinstance(next_billing_date, datetime) else str(next_billing_date)
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Your subscription is cancelled and will end on {end_date}. HTML export is no longer available. Please reactivate your subscription or use markdown format."
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Your subscription is cancelled. HTML export is no longer available. Please reactivate your subscription or use markdown format."
                )

    # Check plan access for HTML export (markdown is free)
    if format.lower() == "html" and not has_feature_access(user_plan, Feature.HTML_EXPORT):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="HTML export is not available on the Free plan. Please upgrade to Starter or Professional, or use markdown format instead."
        )

    # Validate ObjectId
    try:
        post_oid = ObjectId(post_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    # Find post with ownership check (exclude deleted)
    user_id = current_user["_id"]  # Already an ObjectId from UserInDB model
    post = await db.posts.find_one({
        "_id": post_oid,
        "userId": user_id,
        "deletedAt": None
    })

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    # Generate content based on format
    format_lower = format.lower()

    if format_lower == "markdown":
        content = format_post_as_markdown(post)
        media_type = "text/markdown"
        extension = "md"
    else:  # html
        template = get_html_template()
        white_label = has_white_label_access(user_plan)
        content = format_post_as_html(post, template, white_label=white_label)
        media_type = "text/html"
        extension = "html"

    # Create filename from post title
    title = post.get("title", "untitled")
    safe_title = sanitize_filename(title)
    filename = f"{safe_title}.{extension}"

    # Create streaming response
    content_bytes = content.encode('utf-8')
    stream = BytesIO(content_bytes)

    return StreamingResponse(
        stream,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(content_bytes))
        }
    )


@router.get("/projects/{project_id}/export")
async def export_project_posts(
    project_id: str,
    format: str = Query("markdown", description="Export format: 'markdown' or 'html'"),
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Export all posts in a project as ZIP archive.

    Creates ZIP file containing all posts in specified format.
    Files are named using post slugs or sanitized titles.

    Note: Professional tier users get white-label exports (no "Generated by Serelo" branding).

    **Plan Requirements**:
    - Markdown export: All plans
    - HTML export: Starter or Professional plan
    """
    from fastapi.responses import StreamingResponse
    from io import BytesIO
    import zipfile
    from app.core.export import format_post_as_markdown, format_post_as_html, get_html_template
    from app.core.export.formatters import sanitize_filename
    from app.core.feature_utils import has_white_label_access

    # Get user's plan to check white-label access and feature gating
    user_plan = await get_user_plan(current_user, db)

    # Validate format
    valid_formats = ["markdown", "html"]
    if format.lower() not in valid_formats:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid format. Must be one of: {', '.join(valid_formats)}"
        )

    # Check if subscription is cancelled FIRST (for paid features - takes priority)
    if format.lower() == "html":
        subscription = await db.subscriptions.find_one({"user_id": current_user["_id"]})
        if subscription and subscription.get("status") == "cancelled":
            next_billing_date = subscription.get("next_billing_date")
            if next_billing_date:
                end_date = next_billing_date.strftime("%B %d, %Y") if isinstance(next_billing_date, datetime) else str(next_billing_date)
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Your subscription is cancelled and will end on {end_date}. HTML export is no longer available. Please reactivate your subscription or use markdown format."
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Your subscription is cancelled. HTML export is no longer available. Please reactivate your subscription or use markdown format."
                )

    # Check plan access for HTML export (markdown is free)
    if format.lower() == "html" and not has_feature_access(user_plan, Feature.HTML_EXPORT):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="HTML export is not available on the Free plan. Please upgrade to Starter or Professional, or use markdown format instead."
        )

    # Validate ObjectId
    try:
        project_oid = ObjectId(project_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    # Verify project exists and user owns it
    user_id = current_user["_id"]  # Already an ObjectId from MongoDB document
    project = await db.projects.find_one({
        "_id": project_oid,
        "userId": user_id
    })

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    # Get all non-deleted posts for this project
    posts = await db.posts.find({
        "projectId": project_oid,
        "userId": user_id,
        "deletedAt": None
    }).to_list(length=None)

    if not posts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No posts found in this project"
        )

    # Create ZIP file in memory
    zip_buffer = BytesIO()

    white_label = has_white_label_access(user_plan)

    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        format_lower = format.lower()
        extension = "md" if format_lower == "markdown" else "html"
        template = get_html_template() if format_lower == "html" else None

        # Add each post to ZIP
        for post in posts:
            # Generate content
            if format_lower == "markdown":
                content = format_post_as_markdown(post)
            else:  # html
                content = format_post_as_html(post, template, white_label=white_label)

            # Create filename
            title = post.get("title", "untitled")
            safe_title = sanitize_filename(title)

            # Use slug if available, otherwise sanitized title
            seo = post.get("seoMetadata", {})
            slug = seo.get("slug")
            if slug:
                filename = f"{slug}.{extension}"
            else:
                # Add post ID to prevent duplicates
                post_id_short = str(post["_id"])[:8]
                filename = f"{safe_title}-{post_id_short}.{extension}"

            # Add to ZIP
            zip_file.writestr(filename, content)

    # Reset buffer position
    zip_buffer.seek(0)

    # Create ZIP filename from project name
    project_name = project.get("name", "project")
    safe_project_name = sanitize_filename(project_name)
    zip_filename = f"{safe_project_name}-posts.zip"

    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{zip_filename}"'
        }
    )

@router.get("/projects/{project_id}/active-bulk-job")
async def get_active_bulk_job(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Get the user's active bulk generation job for a project, if any.

    Returns 204 No Content if no active bulk job exists.
    Returns 200 with job details if an active bulk job is found.
    """
    user_id = current_user["_id"]

    # Find active bulk job for this project and user
    active_bulk_job = await db.jobs.find_one({
        "userId": user_id,
        "projectId": ObjectId(project_id),
        "jobType": JobType.BULK_GENERATION.value,
        "status": {"$in": [JobStatus.PENDING.value, JobStatus.RUNNING.value]}
    })

    if not active_bulk_job:
        # No active job - return 204 No Content
        from fastapi.responses import Response
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    # Return the active job details
    return {
        "bulkJobId": str(active_bulk_job["_id"]),
        "status": active_bulk_job.get("status"),
        "totalPosts": active_bulk_job.get("totalItems", 0),
        "createdAt": active_bulk_job.get("createdAt").isoformat() if active_bulk_job.get("createdAt") else None
    }


@router.post("/projects/{project_id}/generate-bulk", response_model=BulkJobResponse, status_code=status.HTTP_202_ACCEPTED)
@limiter.limit("3/hour")  # Lower limit for bulk operations
async def create_bulk_generation(
    project_id: str,
    request: Request,
    csv_file: UploadFile = File(...),
    template_id: Optional[str] = Form(None),
    default_voice: str = Query(default="Professional"),
    default_target_length: str = Query(default="medium"),
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
    concurrency_mgr: Any = Depends(get_concurrency_manager),
    safeguards: Any = Depends(get_system_safeguards),
):
    """
    Generate multiple posts from CSV upload (Agency Feature).

    Creates individual generation jobs for each row in the CSV file.
    Supports parallel processing with user-plan-based concurrency limits.

    **CSV Format (Without Template)**:
    - topic (required): Main topic/title for the post
    - voice (optional): Professional, Casual, Witty, Technical
    - custom_instructions (optional): Specific guidance for the post
    - source_filenames (optional): Comma-separated source files from project

    **CSV Format (With Template)**:
    - topic (required): Main topic/title for the post
    - [variable_name] (required): One column per template variable
    - Additional template variables as defined in the template structure

    **Template Integration (STARTER+ Feature)**:
    - Optional template_id parameter to use a content template
    - Template variables are replaced with values from CSV columns
    - CSV must contain columns matching all template variable names
    - Template prompt overrides custom_instructions field

    **Processing**:
    - Validates CSV format and content
    - Validates template access (user's personal + system templates)
    - Applies template variable substitution per row
    - Creates individual jobs for each valid row
    - Enforces concurrency limits based on user plan
    - Provides real-time progress tracking via SSE

    **Limits**:
    - Max 1000 rows per CSV
    - Max 2000 pending jobs per user
    - Concurrency: Free(1), Starter(3), Pro(10)

    Returns:
        202 Accepted with bulk job tracking information
    """
    user_id = current_user["_id"]

    # Get user's subscription plan
    user_plan = await get_user_plan(current_user, db)
    logger.info(f"Bulk generation request: user_id={user_id}, plan={user_plan}")

    # Check if user has access to bulk generation feature
    if not has_feature_access(user_plan, Feature.BULK_GENERATION):
        logger.warning(f"User {user_id} denied bulk generation access - plan: {user_plan}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bulk generation is not available on the Free plan. Please upgrade to Starter or Professional."
        )

    # ═══════════════════════════════════════════════════════════════════
    # WORD COUNT LIMIT VALIDATION (New: Phase 1)
    # Prevent cost overruns in bulk generation by enforcing per-plan word limits
    # ═══════════════════════════════════════════════════════════════════
    from app.models.billing import get_max_words_for_plan

    max_words = get_max_words_for_plan(user_plan)

    # Map target_length to approximate max words
    target_word_estimates = {
        "snippet": 550,      # 300-500 words + 10% tolerance
        "medium": 1320,      # 800-1200 words + 10% tolerance
        "feature": 1320,     # Alias for medium
        "deep-dive": 2200,   # 1500-2000 words + 10% tolerance
        "pillar": 3850,      # 2500-3500 words + 10% tolerance
    }

    estimated_words = target_word_estimates.get(default_target_length, 1320)

    if estimated_words > max_words:
        plan_name = user_plan.value if hasattr(user_plan, 'value') else str(user_plan)
        upgrade_plan = "Starter" if plan_name == "free" else "Pro"
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Your {plan_name.capitalize()} plan allows up to {max_words} words per post. "
                f"The '{default_target_length}' length targets ~{estimated_words} words. "
                f"Please upgrade to {upgrade_plan} for longer content, or select a shorter length option."
            )
        )

    # CRITICAL: Check if user has an active subscription (strict enforcement)
    # Get the active subscription - there should only be one at a time
    subscription = await db.subscriptions.find_one({
        "user_id": user_id,
        "status": "active"
    })
    logger.info(f"Subscription check: user_id={user_id}, has_active_subscription={subscription is not None}, plan={user_plan}")

    # If no active subscription found for paid plans, deny access
    # FREE users are already blocked by the feature access check above
    if not subscription and user_plan != PlanType.FREE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No active subscription found. Please reactivate or upgrade your subscription to continue using bulk generation."
        )

    # Validate project ownership
    project = await db.projects.find_one({
        "_id": ObjectId(project_id),
        "userId": user_id
    })
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or access denied"
        )

    # Validate and fetch template if provided
    template = None
    template_variables = []
    if template_id:
        # Verify template exists and user has access (personal templates + system templates)
        template = await db.templates.find_one({
            "_id": ObjectId(template_id),
            "$or": [
                {"userId": user_id},  # User's personal template
                {"type": "system"}    # System template (available to all)
            ],
            "isDeleted": False
        })

        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found or access denied"
            )

        # Extract variable names from template for CSV validation
        template_variables = [var["name"] for var in template.get("structure", {}).get("variables", [])]
        logger.info(f"Using template '{template['name']}' with variables: {template_variables}")

    # Validate CSV file
    if not csv_file.filename.endswith('.csv'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a CSV file"
        )

    # Read CSV content
    try:
        csv_bytes = await csv_file.read()

        # Validate file size (10MB max for bulk CSV)
        MAX_CSV_SIZE = 10 * 1024 * 1024  # 10MB
        if len(csv_bytes) > MAX_CSV_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"CSV file too large. Maximum size is {MAX_CSV_SIZE // 1024 // 1024} MB."
            )

        csv_content = csv_bytes.decode('utf-8')
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV file must be UTF-8 encoded"
        )

    if not csv_content.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV file is empty"
        )

    # Parse and validate CSV
    from app.core.voices import get_all_voices
    allowed_voices = get_all_voices()
    try:
        parsed_posts, validation_errors = parse_bulk_csv(csv_content, allowed_voices)
    except CSVValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"CSV validation error: {e.message}"
        )

    # If template is provided, validate CSV has required variable columns
    if template and template_variables:
        import csv
        import io
        csv_reader = csv.DictReader(io.StringIO(csv_content))
        csv_headers = csv_reader.fieldnames or []

        missing_variables = []
        for var_name in template_variables:
            if var_name not in csv_headers:
                missing_variables.append(var_name)

        if missing_variables:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": f"CSV is missing required template variables",
                    "missing_variables": missing_variables,
                    "required_variables": template_variables,
                    "csv_headers": list(csv_headers)
                }
            )

    # Check for validation errors
    if validation_errors:
        from app.core.error_helpers import CSVErrorHelper

        error_summary_stats = CSVErrorHelper.create_error_summary(validation_errors)
        error_summary = f"CSV validation failed: {error_summary_stats['errors']} errors, {error_summary_stats['warnings']} warnings in {error_summary_stats['affected_rows']} rows"
        error_details = validation_errors[:20]  # Show first 20 errors

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": error_summary,
                "errors": error_details,
                "summary": error_summary_stats,
                "total_errors": len(validation_errors),
                "docs_url": "/help-center/articles/08-bulk-generation-csv"
            }
        )

    # Check plan-based bulk generation limits
    num_posts = len(parsed_posts)
    check_bulk_generation_limit(user_plan, num_posts)

    if len(parsed_posts) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No valid posts found in CSV file"
        )

    # System safeguard checks

    # 1. Check bulk request size limit
    if not await safeguards.validate_bulk_request_size(len(parsed_posts)):
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Bulk request too large: {len(parsed_posts)} posts exceeds maximum of {safeguards.max_bulk_posts} posts per request"
        )

    # 2. Check pending job queue limit
    if not await safeguards.check_pending_job_limit():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="System is at capacity. Please try again later when job queue has space."
        )

    # 3. Clean up any stale jobs before proceeding
    cleaned_jobs = await safeguards.cleanup_stale_jobs()
    if cleaned_jobs > 0:
        logger.info(f"Cleaned up {cleaned_jobs} stale jobs before processing bulk request")

    # Enforce row limit
    if len(parsed_posts) > 1000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Too many posts: {len(parsed_posts)}. Maximum allowed: 1000"
        )

    # Check pending job queue limit (2000 per user)
    pending_jobs_count = await db.jobs.count_documents({
        "userId": user_id,
        "status": {"$in": [JobStatus.PENDING.value, JobStatus.RUNNING.value]}
    })

    if pending_jobs_count + len(parsed_posts) > 2000:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many pending jobs. Current: {pending_jobs_count}, would add: {len(parsed_posts)}, limit: 2000"
        )

    # Get project sources for filename validation
    sources = await db.sources.find({
        "projectId": ObjectId(project_id),
        "userId": user_id,
        "status": "parsed"  # Only include successfully parsed sources
    }).to_list(length=None)

    # Create master bulk job
    bulk_job = {
        "userId": user_id,
        "projectId": ObjectId(project_id),
        "jobType": JobType.BULK_GENERATION.value,
        "status": JobStatus.PENDING.value,
        "totalItems": len(parsed_posts),
        "completedItems": 0,
        "progress": 0,
        "result": {
            "csv_filename": csv_file.filename,
            "total_posts": len(parsed_posts),
            "default_voice": default_voice,
            "default_target_length": default_target_length
        },
        "resultPostIds": [],
        "logs": [f"Bulk generation started with {len(parsed_posts)} posts"],
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow()
    }

    bulk_job_result = await db.jobs.insert_one(bulk_job)
    bulk_job_id = str(bulk_job_result.inserted_id)

    logger.info(f"✅ Bulk job created: bulk_job_id={bulk_job_id}, user_id={user_id}, total_posts={len(parsed_posts)}")

    # Parse CSV rows once for template variable access (if template is used)
    csv_rows = []
    if template:
        import csv
        import io
        csv_reader = csv.DictReader(io.StringIO(csv_content))
        csv_rows = list(csv_reader)
        logger.info(f"Parsed {len(csv_rows)} CSV rows for template variable substitution")

    # Create individual generation jobs
    individual_jobs = []
    posts_status = []

    for row_index, post_item in enumerate(parsed_posts):
        # Validate source filenames if provided
        source_ids = []
        if post_item.source_filenames:
            valid_ids, missing_files = validate_source_filenames(post_item.source_filenames, sources)
            if missing_files:
                # Mark this post as failed due to missing sources
                posts_status.append(BulkPostStatus(
                    rowIndex=row_index,
                    topic=post_item.topic,
                    status="failed",
                    errorMessage=f"Missing source files: {', '.join(missing_files)}"
                ))
                continue
            source_ids = valid_ids

        # Use post-specific voice or default
        voice = post_item.voice or default_voice

        # Validate voice and check plan gating
        from app.core.voices import is_valid_voice, requires_upgrade
        if not is_valid_voice(voice):
            posts_status.append(BulkPostStatus(
                rowIndex=row_index,
                topic=post_item.topic,
                status="failed",
                errorMessage=f"Invalid voice: {voice}"
            ))
            continue

        if requires_upgrade(voice, user_plan):
            posts_status.append(BulkPostStatus(
                rowIndex=row_index,
                topic=post_item.topic,
                status="failed",
                errorMessage=f"Voice '{voice}' requires a Starter or Pro plan"
            ))
            continue

        # Apply template if provided
        generation_topic = post_item.topic
        generation_instructions = post_item.custom_instructions

        if template and csv_rows and row_index < len(csv_rows):
            row_data = csv_rows[row_index]

            # Apply template prompt with variable substitution
            template_prompt = template["structure"]["prompt"]
            applied_prompt = template_prompt

            # Replace each {{variable_name}} with actual value from CSV
            for var_name in template_variables:
                placeholder = f"{{{{{var_name}}}}}"  # {{variable_name}}
                value = row_data.get(var_name, "")
                applied_prompt = applied_prompt.replace(placeholder, value)

            # Override custom_instructions with applied template
            generation_instructions = applied_prompt
            logger.debug(f"Applied template to row {row_index}: {applied_prompt[:100]}...")

        # Create individual post generation job
        individual_job = {
            "userId": user_id,
            "projectId": ObjectId(project_id),
            "jobType": JobType.POST_GENERATION.value,
            "status": JobStatus.PENDING.value,
            "result": {
                "bulk_job_id": bulk_job_id,
                "row_index": row_index,
                "topic": generation_topic,
                "voice": voice,
                "custom_instructions": generation_instructions,
                "source_ids": source_ids,
                "target_length": default_target_length,
                "template_id": str(template["_id"]) if template else None
            },
            "logs": [f"Queued from bulk job: {generation_topic}"],
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        }

        job_result = await db.jobs.insert_one(individual_job)
        job_id = str(job_result.inserted_id)
        individual_jobs.append(job_id)

        # Create placeholder post for this generation job
        post_doc = {
            "projectId": ObjectId(project_id),
            "userId": user_id,
            "status": PostStatus.DRAFT.value,
            "title": None,
            "slug": None,
            "bodyMd": None,
            "wordCount": 0,
            "generationConfig": {
                "topic": post_item.topic,
                "sourceIds": source_ids,
                "voice": voice,
                "customInstructions": post_item.custom_instructions,
            },
            "aiProviderDetails": None,
            "contentBlocks": [],
            "seoMetadata": None,
            "seo": None,
            "links": [],
            "versions": [],
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow(),
        }
        post_result = await db.posts.insert_one(post_doc)
        post_id = str(post_result.inserted_id)

        # Add to status tracking
        posts_status.append(BulkPostStatus(
            rowIndex=row_index,
            topic=post_item.topic,
            status="pending",
            jobId=job_id,
            postId=post_id  # Include post_id in status tracking
        ))

        # Enqueue Celery task for background processing with all required parameters
        # Concurrency is now managed by Celery worker (--concurrency flag), not at API level
        try:
            # Build task arguments matching generate_post signature
            task_args = [
                post_id,  # Post placeholder ID
                job_id,  # Job tracking ID
                str(user_id),  # User ID as string for JSON serialization
                source_ids,  # List of source IDs
                post_item.topic,  # Topic/title
                voice,  # Voice preset
                default_target_length,  # Target length (from bulk job config)
                post_item.custom_instructions,  # Optional custom instructions
                None,  # linking_config (not supported in bulk yet)
                "blog",  # channel (default to blog)
                False,  # include_image_placeholder
                None,  # link_attachment
            ]

            task = generate_post.apply_async(
                args=task_args,
                queue="generation",
            )

            # Update job with Celery task ID
            await db.jobs.update_one(
                {"_id": ObjectId(job_id)},
                {"$set": {"celeryTaskId": task.id, "updatedAt": datetime.utcnow()}}
            )

            logger.info(f"✅ Enqueued Celery task {task.id} for bulk job {job_id}, post {post_id}, topic: '{post_item.topic}'")
        except Exception as e:
            logger.error(f"Failed to enqueue task for job {job_id}: {e}")
            # Update job status to failed
            await db.jobs.update_one(
                {"_id": ObjectId(job_id)},
                {
                    "$set": {
                        "status": "failed",
                        "result.error": f"Failed to start generation: {str(e)}",
                        "updatedAt": datetime.utcnow()
                    }
                }
            )

    # Update bulk job with individual job IDs
    await db.jobs.update_one(
        {"_id": ObjectId(bulk_job_id)},
        {
            "$set": {
                "result.individual_job_ids": individual_jobs,
                "updatedAt": datetime.utcnow()
            }
        }
    )

    logger.info(f"✅ Bulk job updated with {len(individual_jobs)} individual job IDs: bulk_job_id={bulk_job_id}")

    return BulkJobResponse(
        bulkJobId=bulk_job_id,
        totalPosts=len(parsed_posts),
        individualJobs=individual_jobs,
        postsStatus=posts_status
    )


@router.post("/bulk-jobs/{bulk_job_id}/cancel")
async def cancel_bulk_job(
    bulk_job_id: str,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
    concurrency_mgr: Any = Depends(get_concurrency_manager),
):
    """
    Cancel a bulk generation job.

    Marks the bulk job and all pending/running individual jobs as cancelled.
    Releases concurrency slots so new jobs can start.
    Already completed posts remain completed.
    """
    user_id = current_user["_id"]

    # Get bulk job
    bulk_job = await db.jobs.find_one({
        "_id": ObjectId(bulk_job_id),
        "userId": user_id,
        "jobType": JobType.BULK_GENERATION.value
    })

    if not bulk_job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bulk job not found or access denied"
        )

    # Check if already completed or failed
    if bulk_job.get("status") in [JobStatus.COMPLETED.value, JobStatus.FAILED.value, JobStatus.CANCELLED.value]:
        return {
            "message": f"Bulk job already in '{bulk_job.get('status')}' state",
            "bulkJobId": bulk_job_id,
            "status": bulk_job.get("status")
        }

    # Get individual job IDs
    individual_job_ids = bulk_job.get("result", {}).get("individual_job_ids", [])

    # Cancel all pending/running individual jobs AND release their concurrency slots
    cancelled_count = 0
    slots_released = 0

    if individual_job_ids:
        # Find all jobs that need cancellation
        jobs_to_cancel = await db.jobs.find({
            "_id": {"$in": [ObjectId(jid) for jid in individual_job_ids]},
            "status": {"$in": [JobStatus.PENDING.value, JobStatus.RUNNING.value]}
        }).to_list(length=None)

        # Update their status in database
        if jobs_to_cancel:
            result = await db.jobs.update_many(
                {
                    "_id": {"$in": [job["_id"] for job in jobs_to_cancel]}
                },
                {
                    "$set": {
                        "status": JobStatus.CANCELLED.value,
                        "errorMessage": "Cancelled by user",
                        "updatedAt": datetime.utcnow(),
                        "completedAt": datetime.utcnow()
                    }
                }
            )
            cancelled_count = result.modified_count

            # Release concurrency slots for each cancelled job
            for job in jobs_to_cancel:
                job_id = str(job["_id"])
                try:
                    released = await concurrency_mgr.release_job_slot(str(user_id), job_id)
                    if released:
                        slots_released += 1
                except Exception as e:
                    logger.error(f"Error releasing slot for job {job_id}: {e}")

    # Update bulk job status
    await db.jobs.update_one(
        {"_id": ObjectId(bulk_job_id)},
        {
            "$set": {
                "status": JobStatus.CANCELLED.value,
                "errorMessage": f"Cancelled by user. {cancelled_count} jobs stopped, {slots_released} slots released.",
                "updatedAt": datetime.utcnow(),
                "completedAt": datetime.utcnow()
            },
            "$push": {
                "logs": f"Bulk job cancelled by user at {datetime.utcnow().isoformat()} - {slots_released} concurrency slots released"
            }
        }
    )

    logger.info(f"✅ Cancelled bulk job {bulk_job_id}: stopped {cancelled_count} jobs, released {slots_released} concurrency slots")

    return {
        "message": "Bulk job cancelled successfully",
        "bulkJobId": bulk_job_id,
        "cancelledJobs": cancelled_count,
        "status": "cancelled"
    }


@router.post("/bulk-jobs/{bulk_job_id}/retry-failed", response_model=BulkJobResponse)
@limiter.limit("10/hour")  # Prevent retry spam
async def retry_failed_bulk_posts(
    bulk_job_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
    concurrency_mgr: Any = Depends(get_concurrency_manager),
):
    """
    Retry all failed posts in a bulk job that have retriable errors.

    - Only retries posts with errorType='retriable'
    - Respects max 3 retry attempts per post
    - Uses original job configuration (template, voice, etc.)
    - Charges quota for each retry attempt
    - Refunds quota if retry also fails with retriable error
    """
    from app.services.quota_service import check_user_quota, deduct_quota
    from app.services.template_versioning import fetch_template_by_version

    user_id = current_user["_id"]
    user_plan = await get_user_plan(current_user, db)

    # Fetch bulk job
    try:
        bulk_job = await db.jobs.find_one({
            "_id": ObjectId(bulk_job_id),
            "userId": user_id,
            "jobType": JobType.BULK_GENERATION.value
        })
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid bulk job ID")

    if not bulk_job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bulk job not found or access denied"
        )

    posts_status = bulk_job.get("postsStatus", [])

    # Filter posts eligible for retry
    retriable_posts = [
        post for post in posts_status
        if post.get("status") == "failed"
        and post.get("errorType") == "retriable"
        and post.get("retryCount", 0) < 3  # Max 3 retries
    ]

    if not retriable_posts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No retriable failed posts found. All posts either succeeded, are permanent failures, or have reached max retry limit."
        )

    # Check quota
    has_quota, remaining = await check_user_quota(db, user_id, len(retriable_posts))
    if not has_quota:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Insufficient quota. Need {len(retriable_posts)} credits, have {remaining}."
        )

    # Get original job configuration
    job_config = bulk_job.get("config", {})
    project_id = str(bulk_job["projectId"])

    # Fetch template if it was used
    template_data = None
    if job_config.get("template_id") and job_config.get("template_version"):
        template_data = await fetch_template_by_version(
            db,
            job_config["template_id"],
            job_config["template_version"]
        )
        if not template_data:
            logger.warning(f"Template {job_config['template_id']} v{job_config['template_version']} not found for retry")

    # Fetch project sources for validation
    sources = await db.sources.find({"projectId": ObjectId(project_id)}).to_list(length=1000)

    # Create retry jobs
    retry_job_ids = []
    retry_count = 0

    for post in retriable_posts:
        # Deduct quota before creating job
        if not await deduct_quota(db, user_id, 1):
            logger.error(f"Failed to deduct quota for retry, user_id={user_id}")
            break

        # Get original post data
        row_index = post["rowIndex"]
        topic = post["topic"]
        voice = job_config.get("default_voice", "Professional")
        target_length = job_config.get("default_target_length", "medium")

        # Apply template if it was used
        custom_instructions = post.get("customInstructions")
        if template_data:
            # Re-apply template with same data
            csv_content = bulk_job.get("csvContent", "")
            if csv_content:
                import csv
                import io
                csv_reader = csv.DictReader(io.StringIO(csv_content))
                csv_rows = list(csv_reader)
                if row_index < len(csv_rows):
                    row_data = csv_rows[row_index]
                    template_prompt = template_data["structure"]["prompt"]
                    applied_prompt = template_prompt
                    for var in template_data["structure"].get("variables", []):
                        var_name = var["name"]
                        placeholder = f"{{{{{var_name}}}}}"
                        value = row_data.get(var_name, "")
                        applied_prompt = applied_prompt.replace(placeholder, value)
                    custom_instructions = applied_prompt

        # Create individual retry job
        retry_job = {
            "userId": user_id,
            "projectId": ObjectId(project_id),
            "jobType": JobType.POST_GENERATION.value,
            "status": JobStatus.PENDING.value,
            "result": {
                "bulk_job_id": bulk_job_id,
                "row_index": row_index,
                "topic": topic,
                "voice": voice,
                "custom_instructions": custom_instructions,
                "source_ids": post.get("sourceIds", []),
                "target_length": target_length,
                "template_id": job_config.get("template_id"),
                "template_version": job_config.get("template_version"),
                "is_retry": True,
                "original_job_id": post["jobId"]
            },
            "logs": [f"Retry attempt {post.get('retryCount', 0) + 1} for row {row_index}: {topic}"],
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        }

        job_result = await db.jobs.insert_one(retry_job)
        job_id = str(job_result.inserted_id)
        retry_job_ids.append(job_id)

        # Update postsStatus with retry metadata
        await db.jobs.update_one(
            {"_id": ObjectId(bulk_job_id)},
            {
                "$set": {
                    f"postsStatus.{row_index}.status": "pending",
                    f"postsStatus.{row_index}.jobId": job_id,
                    f"postsStatus.{row_index}.errorMessage": None,
                    f"postsStatus.{row_index}.lastRetryAt": datetime.utcnow(),
                },
                "$inc": {
                    f"postsStatus.{row_index}.retryCount": 1
                }
            }
        )

        # Enqueue retry task to Celery (concurrency managed by worker)
        try:
            # Enqueue Celery task
            task_args = [
                post.get("postId"),  # Existing post ID
                job_id,  # New retry job ID
                str(user_id),
                post.get("sourceIds", []),
                topic,
                voice,
                target_length,
                custom_instructions,
                None,  # linking_config
                "blog",  # channel
                False,  # include_image_placeholder
                None,  # link_attachment
            ]

            task = generate_post.apply_async(
                args=task_args,
                queue="generation",
            )

            await db.jobs.update_one(
                {"_id": ObjectId(job_id)},
                {"$set": {"celeryTaskId": task.id, "updatedAt": datetime.utcnow()}}
            )

            retry_count += 1
            logger.info(f"✅ Enqueued retry task {task.id} for bulk job {bulk_job_id}, row {row_index}")
        except Exception as e:
            logger.error(f"Failed to enqueue retry task for job {job_id}: {e}")

    logger.info(f"✅ Created {retry_count} retry jobs for bulk job {bulk_job_id}")

    # Return updated bulk job status
    updated_bulk_job = await db.jobs.find_one({"_id": ObjectId(bulk_job_id)})
    return BulkJobResponse(
        bulkJobId=bulk_job_id,
        totalPosts=len(posts_status),
        individualJobs=retry_job_ids,
        postsStatus=[BulkPostStatus(**post) for post in updated_bulk_job["postsStatus"]]
    )


@router.get("/bulk-jobs/{bulk_job_id}/progress", response_model=BulkJobProgressResponse)
async def get_bulk_job_progress(
    bulk_job_id: str,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Get progress of a bulk generation job.

    Returns overall progress and detailed status of each individual post.
    Used for real-time progress tracking in the UI.
    """
    user_id = current_user["_id"]

    # Get bulk job
    bulk_job = await db.jobs.find_one({
        "_id": ObjectId(bulk_job_id),
        "userId": user_id,
        "jobType": JobType.BULK_GENERATION.value
    })

    if not bulk_job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bulk job not found or access denied"
        )

    # Get individual job IDs from bulk job result
    individual_job_ids = bulk_job.get("result", {}).get("individual_job_ids", [])

    if not individual_job_ids:
        # No individual jobs yet, return basic status
        return BulkJobProgressResponse(
            bulkJobId=bulk_job_id,
            totalPosts=bulk_job.get("totalItems", 0),
            completedPosts=0,
            failedPosts=0,
            runningPosts=0,
            pendingPosts=0,
            postsStatus=[],
            overallStatus=bulk_job.get("status", "pending")
        )

    # Get status of all individual jobs
    individual_jobs = await db.jobs.find({
        "_id": {"$in": [ObjectId(jid) for jid in individual_job_ids]}
    }).to_list(length=None)

    # Count statuses
    completed_posts = 0
    failed_posts = 0
    running_posts = 0
    pending_posts = 0
    posts_status = []

    for job in individual_jobs:
        job_status = job.get("status", "pending")
        row_index = job.get("result", {}).get("row_index", 0)
        topic = job.get("result", {}).get("topic", "Unknown")

        if job_status == JobStatus.COMPLETED.value:
            completed_posts += 1
        elif job_status == JobStatus.FAILED.value:
            failed_posts += 1
        elif job_status == JobStatus.RUNNING.value:
            running_posts += 1
        else:
            pending_posts += 1

        # Get post ID if completed
        post_id = None
        if job_status == JobStatus.COMPLETED.value:
            post_ids = job.get("resultPostIds", [])
            if post_ids:
                post_id = post_ids[0]

        posts_status.append(BulkPostStatus(
            rowIndex=row_index,
            topic=topic,
            status=job_status,
            postId=post_id,
            jobId=str(job["_id"]),
            errorMessage=job.get("errorMessage"),
            progressMessage=job.get("logs", [])[-1] if job.get("logs") else None
        ))

    # Sort by row index
    posts_status.sort(key=lambda x: x.row_index)

    # Determine overall status
    total_posts = len(individual_jobs)
    if completed_posts + failed_posts == total_posts:
        overall_status = "completed"
    elif running_posts > 0 or pending_posts > 0:
        overall_status = "running"
    else:
        overall_status = "pending"

    return BulkJobProgressResponse(
        bulkJobId=bulk_job_id,
        totalPosts=total_posts,
        completedPosts=completed_posts,
        failedPosts=failed_posts,
        runningPosts=running_posts,
        pendingPosts=pending_posts,
        postsStatus=posts_status,
        overallStatus=overall_status
    )


@router.get("/bulk-jobs/{bulk_job_id}/progress/stream")
async def stream_bulk_job_progress(
    bulk_job_id: str,
    token: str = Query(..., description="JWT access token for authentication"),
    db: Any = Depends(get_database),
):
    """
    Stream real-time progress updates for a bulk generation job using Server-Sent Events.

    Sends periodic updates about job progress until completion or client disconnection.
    Updates include overall progress and individual post status changes.

    **Note**: EventSource API doesn't support custom headers, so authentication token
    must be passed as a query parameter.
    """
    # Authenticate user from token query parameter (SSE doesn't support headers)
    from app.core.security import decode_token

    logger.info(f"Progress stream request for bulk_job_id={bulk_job_id}, token={token[:20]}...")

    payload = decode_token(token)

    logger.info(f"Token decode result: payload={'present' if payload else 'None'}")

    if not payload or payload.get("type") != "access":
        logger.warning(f"Invalid token for progress stream: payload={payload}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or expired token"
        )

    user_id_str = payload.get("sub")
    logger.info(f"Authenticated user_id={user_id_str} for progress stream")

    if not user_id_str:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid token payload"
        )

    # Convert user_id to ObjectId for MongoDB query
    user_id = ObjectId(user_id_str)

    # Verify access to bulk job
    bulk_job = await db.jobs.find_one({
        "_id": ObjectId(bulk_job_id),
        "userId": user_id,
        "jobType": JobType.BULK_GENERATION.value
    })

    if not bulk_job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bulk job not found or access denied"
        )

    async def generate_progress_stream():
        """Generate SSE stream with progress updates."""
        try:
            last_update_time = 0

            while True:
                # Get current progress
                try:
                    # Re-fetch bulk job to check if it still exists
                    current_bulk_job = await db.jobs.find_one({
                        "_id": ObjectId(bulk_job_id),
                        "userId": user_id,
                        "jobType": JobType.BULK_GENERATION.value
                    })

                    if not current_bulk_job:
                        # Job deleted or access revoked
                        yield f"data: {json.dumps({'type': 'error', 'message': 'Job no longer accessible'})}\n\n"
                        break

                    # Get individual job IDs
                    individual_job_ids = current_bulk_job.get("result", {}).get("individual_job_ids", [])

                    if individual_job_ids:
                        # Get status of all individual jobs
                        individual_jobs = await db.jobs.find({
                            "_id": {"$in": [ObjectId(jid) for jid in individual_job_ids]}
                        }).to_list(length=None)

                        # Build progress data (same logic as progress endpoint)
                        completed_posts = sum(1 for job in individual_jobs if job.get("status") == JobStatus.COMPLETED.value)
                        failed_posts = sum(1 for job in individual_jobs if job.get("status") == JobStatus.FAILED.value)
                        running_posts = sum(1 for job in individual_jobs if job.get("status") == JobStatus.RUNNING.value)
                        pending_posts = len(individual_jobs) - completed_posts - failed_posts - running_posts

                        # Determine overall status
                        total_posts = len(individual_jobs)
                        if completed_posts + failed_posts == total_posts:
                            overall_status = "completed"
                        elif running_posts > 0 or pending_posts > 0:
                            overall_status = "running"
                        else:
                            overall_status = "pending"

                        # Build posts status list
                        posts_status = []
                        for job in individual_jobs:
                            job_status = job.get("status", "pending")
                            row_index = job.get("result", {}).get("row_index", 0)
                            topic = job.get("result", {}).get("topic", "Unknown")

                            # Get post ID if completed
                            post_id = None
                            if job_status == JobStatus.COMPLETED.value:
                                post_ids = job.get("resultPostIds", [])
                                if post_ids:
                                    post_id = post_ids[0]

                            posts_status.append({
                                "rowIndex": row_index,
                                "topic": topic,
                                "status": job_status,
                                "postId": post_id,
                                "jobId": str(job["_id"]),
                                "errorMessage": job.get("errorMessage"),
                                "progressMessage": job.get("logs", [])[-1] if job.get("logs") else None
                            })

                        # Sort by row index
                        posts_status.sort(key=lambda x: x["rowIndex"])

                        progress_data = {
                            "type": "progress",
                            "bulkJobId": bulk_job_id,
                            "totalPosts": total_posts,
                            "completedPosts": completed_posts,
                            "failedPosts": failed_posts,
                            "runningPosts": running_posts,
                            "pendingPosts": pending_posts,
                            "postsStatus": posts_status,
                            "overallStatus": overall_status,
                            "timestamp": int(asyncio.get_event_loop().time())
                        }
                    else:
                        # No individual jobs yet
                        progress_data = {
                            "type": "progress",
                            "bulkJobId": bulk_job_id,
                            "totalPosts": current_bulk_job.get("totalItems", 0),
                            "completedPosts": 0,
                            "failedPosts": 0,
                            "runningPosts": 0,
                            "pendingPosts": 0,
                            "postsStatus": [],
                            "overallStatus": current_bulk_job.get("status", "pending"),
                            "timestamp": int(asyncio.get_event_loop().time())
                        }

                    # Send update
                    yield f"data: {json.dumps(progress_data)}\n\n"

                    # Break if job is completed
                    if progress_data.get("overallStatus") == "completed":
                        logger.info(f"Bulk job {bulk_job_id} completed, ending SSE stream")
                        break

                    # Wait before next update (2 second intervals)
                    await asyncio.sleep(2)

                except Exception as e:
                    logger.error(f"Error in SSE stream for bulk job {bulk_job_id}: {e}")
                    yield f"data: {json.dumps({'type': 'error', 'message': 'Internal server error'})}\n\n"
                    break

        except asyncio.CancelledError:
            logger.info(f"SSE stream cancelled for bulk job {bulk_job_id}")
        except Exception as e:
            logger.error(f"Unexpected error in SSE stream for bulk job {bulk_job_id}: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': 'Stream ended unexpectedly'})}\n\n"

    return StreamingResponse(
        generate_progress_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Cache-Control"
        }
    )


@router.get("/system/health")
async def get_system_health(
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
    safeguards: Any = Depends(get_system_safeguards),
):
    """
    Get system health status for monitoring bulk generation capacity.

    Returns current job queue status, capacity utilization, and system metrics.
    Useful for administrators to monitor system load and performance.
    """
    # Note: In production, you might want to restrict this endpoint to admin users only
    # For now, any authenticated user can view system health

    health_status = await safeguards.get_system_health_status()

    return {
        "status": "healthy" if health_status.get("capacity_used_percent", 0) < 90 else "near_capacity",
        "metrics": health_status
    }


@router.post("/{post_id}/analyze-seo", response_model=dict)
async def analyze_post_seo(
    post_id: str,
    target_keyword: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Run internal SEO analysis on a post.

    This is the Phase 1 "Starter Plan" feature that analyzes:
    - Readability (Flesch Reading Ease)
    - Keyword density and placement
    - Content structure (headings, paragraphs)
    - Content length optimization

    Does NOT include SERP analysis or competitor data (that's Phase 3).

    **Query Parameters**:
    - target_keyword: Optional keyword to analyze for density and placement

    Returns:
        SEO analysis results with overall score and actionable recommendations
    """
    from app.core.seo_analysis import get_seo_analyzer

    user_id = current_user["_id"]

    # Validate post ID and ownership
    try:
        post_oid = ObjectId(post_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid post ID format"
        )

    post = await db.posts.find_one({
        "_id": post_oid,
        "userId": user_id
    })

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found or access denied"
        )

    # Check that post has content
    body_md = post.get("bodyMd")
    if not body_md:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Post has no content to analyze"
        )

    # Run SEO analysis
    analyzer = get_seo_analyzer()
    title = post.get("title")

    try:
        result = analyzer.analyze(
            content=body_md,
            title=title,
            target_keyword=target_keyword
        )
    except Exception as e:
        logger.error(f"SEO analysis failed for post {post_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to analyze post content"
        )

    # Save analysis results to post
    analysis_data = result.to_dict()
    analysis_data["targetKeyword"] = target_keyword
    analysis_data["analyzedAt"] = datetime.utcnow()

    await db.posts.update_one(
        {"_id": post_oid},
        {
            "$set": {
                "internalSeoAnalysis": analysis_data,
                "updatedAt": datetime.utcnow()
            }
        }
    )

    logger.info(f"SEO analysis completed for post {post_id}: score={result.overall_score:.1f}")

    return {
        "success": True,
        "postId": post_id,
        "analysis": analysis_data
    }


@router.get("/{post_id}/seo-analysis", response_model=dict)
async def get_post_seo_analysis(
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Get the stored SEO analysis for a post.

    Returns the most recent internal SEO analysis results,
    or null if the post hasn't been analyzed yet.
    """
    user_id = current_user["_id"]

    # Validate post ID and ownership
    try:
        post_oid = ObjectId(post_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid post ID format"
        )

    post = await db.posts.find_one({
        "_id": post_oid,
        "userId": user_id
    }, {
        "internalSeoAnalysis": 1,
        "premiumSeoAudit": 1
    })

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found or access denied"
        )

    return {
        "postId": post_id,
        "analysis": post.get("internalSeoAnalysis"),
        "premiumAudit": post.get("premiumSeoAudit")
    }


# ============================================================================
# Link Validation Endpoints
# ============================================================================

@router.post("/{post_id}/validate-links", response_model=dict)
@limiter.limit("10/minute")
async def validate_post_links(
    request: Request,
    post_id: str,
    force_recheck: bool = Query(False, description="Bypass cache and re-validate all links"),
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Validate all links in a post's content.

    Extracts URLs from the post body, validates each one, and returns
    a health summary with details on broken links. Results are cached
    for 7 days unless force_recheck is True.

    Returns:
        - totalLinks: Number of links found
        - validLinks: Links that returned 2xx status
        - brokenLinks: Links with errors (4xx, 5xx, timeout)
        - validationResults: Detailed results per link
    """
    from app.services.post_link_validation import PostLinkValidationService

    user_id = current_user["_id"]

    # Validate post ID format
    try:
        post_oid = ObjectId(post_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid post ID format"
        )

    # Verify post ownership
    post = await db.posts.find_one({
        "_id": post_oid,
        "userId": user_id
    }, {"_id": 1})

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found or access denied"
        )

    # Run validation
    validation_service = PostLinkValidationService(db)

    try:
        health = await validation_service.validate_post_links(
            post_id,
            force_recheck=force_recheck
        )
        return health.to_dict()
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Link validation failed for post {post_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to validate links"
        )


@router.get("/{post_id}/link-health", response_model=dict)
async def get_post_link_health(
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Get cached link health status for a post.

    Returns the most recent link validation results without
    re-validating. Use POST /validate-links to trigger new validation.
    """
    from app.services.post_link_validation import PostLinkValidationService

    user_id = current_user["_id"]

    # Validate post ID format
    try:
        post_oid = ObjectId(post_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid post ID format"
        )

    # Verify post ownership
    post = await db.posts.find_one({
        "_id": post_oid,
        "userId": user_id
    }, {"_id": 1, "linkHealth": 1})

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found or access denied"
        )

    # Return cached health or empty result
    if "linkHealth" in post and post["linkHealth"]:
        return post["linkHealth"]

    return {
        "totalLinks": 0,
        "validLinks": 0,
        "brokenLinks": 0,
        "uncheckedLinks": 0,
        "lastValidated": None,
        "validationResults": [],
        "notValidatedYet": True
    }


@router.post("/{post_id}/edit-selection")
async def edit_post_selection(
    request: Request,
    post_id: str,
    edit_request: MagicEditRequest,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Magic Edit: Stream partial regeneration of selected text via SSE.

    Supports actions: rewrite, expand, shorten, simplify, custom.
    Returns text/event-stream with chunks of regenerated content.

    Creates version snapshot before modification (rolling 10-version limit).
    """
    from app.core.llm import get_llm_with_fallback, LLMMessage
    from app.security.prompt_injection import PromptInjectionFilter, validate_llm_output
    import os

    user_id = current_user["_id"]

    # Validate post ownership
    try:
        post_oid = ObjectId(post_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid post ID format"
        )

    post = await db.posts.find_one({
        "_id": post_oid,
        "userId": user_id
    })

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found or access denied"
        )

    # Extract current content
    body_md = post.get("bodyMd", "")
    selection_text = edit_request.selection_text
    start = edit_request.start_offset
    end = edit_request.end_offset

    # Security: Validate selection text for prompt injection
    injection_filter = PromptInjectionFilter(strict_mode=True)
    is_valid_selection, selection_error, _ = injection_filter.filter_input(selection_text)

    if not is_valid_selection:
        logger.warning(f"Prompt injection detected in Magic Edit selection for user {user_id}: {selection_error}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid input detected. Please select different text."
        )

    # Security: Validate custom instruction if provided
    if edit_request.custom_instruction:
        is_valid_instruction, instruction_error, _ = injection_filter.filter_input(edit_request.custom_instruction)
        if not is_valid_instruction:
            logger.warning(f"Prompt injection detected in Magic Edit custom instruction for user {user_id}: {instruction_error}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid custom instruction. Please rephrase your request."
            )

    # Validate offsets
    if start < 0 or end > len(body_md) or start >= end:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid selection offsets"
        )

    # Build prompt based on action
    action = edit_request.action.lower()
    tone = edit_request.tone or post.get("generationConfig", {}).get("voice", "professional")

    prompt_templates = {
        "rewrite": f"Rewrite the following text in a {tone.lower()} tone, maintaining the same length and meaning:\n\n{selection_text}",
        "expand": f"Expand the following text with more details and examples, in a {tone.lower()} tone:\n\n{selection_text}",
        "shorten": f"Condense the following text to its essential points, in a {tone.lower()} tone:\n\n{selection_text}",
        "simplify": f"Simplify the following text for easier understanding, in a {tone.lower()} tone:\n\n{selection_text}",
        "custom": f"{edit_request.custom_instruction}\n\nText to edit:\n{selection_text}"
    }

    if action not in prompt_templates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid action. Must be one of: {', '.join(prompt_templates.keys())}"
        )

    prompt = prompt_templates[action]

    # Check quota - Magic Edit uses AI generation and should count towards limit
    subscription = await db.subscriptions.find_one({
        "user_id": user_id,
        "status": {"$in": ["active", "pending"]}
    })

    # Word-based quota check for Magic Edit
    if subscription:
        words_used = subscription.get("words_used", 0)
        words_limit = subscription.get("words_limit", 0)

        # Skip check for unlimited plans (words_limit == -1)
        if words_limit != -1 and words_used >= words_limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Monthly word limit reached ({words_used:,}/{words_limit:,}). Upgrade your plan or wait for quota reset."
            )

    # Create version snapshot BEFORE edit
    version_num = len(post.get("versionHistory", [])) + 1
    version = {
        "versionNum": version_num,
        "title": post.get("title"),
        "bodyMd": body_md,
        "seoMetadata": post.get("seoMetadata"),
        "changedFields": ["bodyMd"],
        "createdAt": datetime.utcnow(),
        "createdBy": str(user_id)
    }

    # SSE streaming generator with fallback support
    async def generate():
        try:
            # Initialize fallback service (multi-provider with automatic failover)
            fallback_service = get_llm_with_fallback()

            # Send initial event
            yield f"data: {json.dumps({'type': 'start', 'action': action})}\n\n"

            # Generate with fallback (non-streaming for now - multi-provider streaming is complex)
            # TODO: Add provider-specific streaming in future iteration
            messages = [
                LLMMessage(role="system", content="You are a professional content editor. Respond ONLY with the edited text, no explanations or metadata."),
                LLMMessage(role="user", content=prompt)
            ]

            response = await fallback_service.generate_with_fallback(
                messages=messages,
                temperature=0.7,
            )

            accumulated_text = response.content

            # Send content as single chunk (simulates streaming for backward compatibility)
            yield f"data: {json.dumps({'type': 'chunk', 'content': accumulated_text})}\n\n"

            # Security: Validate generated output
            is_valid_output, output_error = validate_llm_output(accumulated_text)
            if not is_valid_output:
                logger.warning(f"Invalid LLM output detected in Magic Edit for user {user_id}: {output_error}")
                yield f"data: {json.dumps({'type': 'error', 'message': 'Generated content failed safety checks. Please try again.'})}\n\n"
                return

            # DON'T auto-save - let frontend decide via Accept button
            # Just return the generated text for preview

            # Send completion event with generated text only
            yield f"data: {json.dumps({'type': 'done', 'newText': accumulated_text, 'provider': response.provider})}\n\n"

        except Exception as e:
            logger.error(f"Magic Edit error (with fallback): {str(e)}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@router.post("/{post_id}/apply-edit")
async def apply_magic_edit(
    post_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Apply accepted Magic Edit changes to the post.

    Called when user clicks Accept button in Magic Edit preview.
    Creates version snapshot and updates post content.
    """
    from app.security.prompt_injection import validate_llm_output

    user_id = current_user["_id"]

    # Parse request body
    body = await request.json()
    new_text = body.get("newText")
    start_offset = body.get("startOffset")
    end_offset = body.get("endOffset")

    if new_text is None or start_offset is None or end_offset is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing required fields: newText, startOffset, endOffset"
        )

    # Security: Validate the replacement text one more time before applying
    is_valid, error_msg = validate_llm_output(new_text)
    if not is_valid:
        logger.warning(f"Invalid replacement text in apply-edit for user {user_id}: {error_msg}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Replacement text failed safety validation"
        )    # Validate post ownership
    try:
        post_oid = ObjectId(post_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid post ID format"
        )

    post = await db.posts.find_one({
        "_id": post_oid,
        "userId": user_id
    })

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found or access denied"
        )

    body_md = post.get("bodyMd", "")

    # Validate offsets
    if start_offset < 0 or end_offset > len(body_md) or start_offset >= end_offset:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid selection offsets"
        )

    # Create version snapshot BEFORE edit
    version_num = len(post.get("versionHistory", [])) + 1
    version = {
        "versionNum": version_num,
        "title": post.get("title"),
        "bodyMd": body_md,
        "seoMetadata": post.get("seoMetadata"),
        "changedFields": ["bodyMd"],
        "createdAt": datetime.utcnow(),
        "createdBy": str(user_id)
    }

    # Replace selection in document
    new_body_md = body_md[:start_offset] + new_text + body_md[end_offset:]

    # Update post with new content and version history
    version_history = post.get("versionHistory", [])
    version_history.append(version)

    # Keep only last 10 versions
    if len(version_history) > 10:
        version_history = version_history[-10:]

    await db.posts.update_one(
        {"_id": post_oid},
        {
            "$set": {
                "bodyMd": new_body_md,
                "versionHistory": version_history,
                "updatedAt": datetime.utcnow()
            }
        }
    )

    # Increment quota - Magic Edit counts as post generation
    subscription = await db.subscriptions.find_one({
        "user_id": user_id,
        "status": {"$in": ["active", "pending"]}
    })

    # Note: Word-based quota tracking now handled via usage_service
    # Magic Edit word count should be tracked separately if needed
    if subscription:
        logger.info(f"Magic Edit applied for user {user_id}")

    return {
        "success": True,
        "versionNum": version_num,
        "message": "Edit applied successfully"
    }


@router.get("/{post_id}/versions", response_model=List[PostVersionResponse])
async def get_post_versions(
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Get version history for a post.

    Returns up to 10 most recent versions with snapshots.
    """

    user_id = current_user["_id"]

    try:
        post_oid = ObjectId(post_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid post ID format"
        )

    post = await db.posts.find_one({
        "_id": post_oid,
        "userId": user_id
    }, {
        "versionHistory": 1
    })

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found or access denied"
        )

    versions = post.get("versionHistory", [])

    # Convert to response format
    return [
        PostVersionResponse(
            versionNum=v["versionNum"],
            title=v.get("title"),
            bodyMd=v.get("bodyMd"),
            seoMetadata=v.get("seoMetadata"),
            changedFields=v.get("changedFields", []),
            createdAt=v["createdAt"],
            createdBy=v.get("createdBy")
        )
        for v in versions
    ]


@router.post("/{post_id}/restore-version/{version_num}")
async def restore_post_version(
    post_id: str,
    version_num: int,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Restore a post to a specific version.

    Creates a new version snapshot before restoring.
    """
    user_id = current_user["_id"]

    try:
        post_oid = ObjectId(post_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid post ID format"
        )

    post = await db.posts.find_one({
        "_id": post_oid,
        "userId": user_id
    })

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found or access denied"
        )

    versions = post.get("versionHistory", [])
    target_version = None

    for v in versions:
        if v["versionNum"] == version_num:
            target_version = v
            break

    if not target_version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version {version_num} not found"
        )

    # Create snapshot of current state
    new_version_num = len(versions) + 1
    current_snapshot = {
        "versionNum": new_version_num,
        "title": post.get("title"),
        "bodyMd": post.get("bodyMd"),
        "seoMetadata": post.get("seoMetadata"),
        "changedFields": ["bodyMd", "title"],
        "createdAt": datetime.utcnow(),
        "createdBy": str(user_id)
    }

    versions.append(current_snapshot)

    # Keep only last 10 versions
    if len(versions) > 10:
        versions = versions[-10:]

    # Restore to target version
    await db.posts.update_one(
        {"_id": post_oid},
        {
            "$set": {
                "title": target_version.get("title"),
                "bodyMd": target_version.get("bodyMd"),
                "seoMetadata": target_version.get("seoMetadata"),
                "versionHistory": versions,
                "updatedAt": datetime.utcnow()
            }
        }
    )

    return {
        "success": True,
        "restoredVersionNum": version_num,
        "newVersionNum": new_version_num
    }
