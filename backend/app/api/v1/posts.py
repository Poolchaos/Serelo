"""Post generation and retrieval API endpoints."""
from datetime import datetime, timedelta
from typing import Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.api.v1.users import get_current_user
from app.db.mongodb import get_database
from app.models.job import JobType, JobStatus
from app.models.post import PostStatus, PostVersion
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
)
from app.tasks.generation import generate_post

router = APIRouter(prefix="/posts", tags=["Posts"])

# Import rate limiter from core module (configured with test mode support)
from app.core.rate_limit import limiter


@router.post("/generate", response_model=PostGenerateResponse, status_code=status.HTTP_202_ACCEPTED)
@limiter.limit("10/hour")
async def create_post_generation(
    request: Request,
    gen_request: PostGenerateRequest,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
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

            if job_age > timedelta(minutes=10):
                # Mark stale job as failed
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
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"A post is already being generated for this project. Job ID: {str(active_job['_id'])}"
                )
        else:
            # No createdAt field - shouldn't happen, but treat as active
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A post is already being generated for this project. Job ID: {str(active_job['_id'])}"
            )

    # Validate voice preset
    allowed_voices = ["Professional", "Casual", "Witty", "Technical"]
    if gen_request.voice not in allowed_voices:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid voice. Allowed: {', '.join(allowed_voices)}"
        )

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
        "status": PostStatus.DRAFT.value,  # Will change to GENERATING when task starts
        "title": None,
        "slug": None,
        "bodyMd": None,
        "wordCount": 0,
        "generationConfig": {
            "topic": gen_request.topic,
            "sourceIds": gen_request.source_ids or [],
            "voice": gen_request.voice,
            "customInstructions": gen_request.custom_instructions,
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
    task = generate_post.apply_async(
        args=[
            post_id,  # Already a string
            job_id,  # Already a string
            str(user_id),  # Convert ObjectId to string for JSON serialization
            gen_request.source_ids or [],  # List of strings (or empty list)
            gen_request.topic,  # String
            gen_request.voice,  # String
            gen_request.target_length or "medium",  # String: short, medium, long
        ],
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


@router.get("/{post_id}", response_model=PostResponse)
async def get_post(
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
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
    db=Depends(get_database),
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
    }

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

    # Transform SEO metadata
    seo_meta = None
    if post.get("seoMetadata"):
        sm = post["seoMetadata"]
        seo_meta = SEOMetadataResponse(
            seo_title=sm.get("seoTitle"),
            meta_description=sm.get("metaDescription"),
            url_slug=sm.get("urlSlug"),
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
    db=Depends(get_database),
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
    db=Depends(get_database),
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
    db=Depends(get_database),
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


@router.post("/{post_id}/regenerate", response_model=PostGenerateResponse, status_code=status.HTTP_202_ACCEPTED)
@limiter.limit("10/hour")
async def regenerate_post(
    post_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
):
    """
    Regenerate a post using its original GenerationConfig.

    Creates a new post with same config, preserves original post.
    Only the post owner can regenerate.
    Returns 404 (not 403) for unauthorized access.
    """
    user_id = current_user["_id"]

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

    gen_config = original_post["generationConfig"]

    # Convert any ObjectId instances in sourceIds to strings for JSON serialization
    if gen_config.get("sourceIds"):
        gen_config["sourceIds"] = [
            str(sid) if isinstance(sid, ObjectId) else sid
            for sid in gen_config["sourceIds"]
        ]

    # Create new placeholder post
    new_post_doc = {
        "projectId": original_post["projectId"],
        "userId": user_id,
        "status": PostStatus.DRAFT.value,
        "generationConfig": gen_config,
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

    # Enqueue Celery task
    # Ensure all arguments are JSON-serializable
    task = generate_post.apply_async(
        args=[
            new_post_id,  # String
            job_id,  # String
            str(user_id),  # Convert ObjectId to string for JSON serialization
            gen_config["sourceIds"] or [],  # List of strings (or empty list)
            gen_config["topic"],  # String
            gen_config["voice"]  # String
        ],
        queue="generation",
    )

    # Update job with Celery task ID
    await db.jobs.update_one(
        {"_id": ObjectId(job_id)},
        {"$set": {"celeryTaskId": task.id}},
    )

    return PostGenerateResponse(
        message=f"Post regeneration started (original: {post_id}). Poll /jobs/{job_id} for progress.",
        job_id=job_id,
        post_id=new_post_id,
    )


@router.get("/{post_id}/versions", response_model=list[PostVersionResponse])
async def get_post_versions(
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database),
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
    current_user: dict = Depends(get_current_user)
):
    """
    Export post in specified format.

    Supports:
    - markdown: Markdown with YAML frontmatter (.md file)
    - html: Styled HTML with SEO meta tags (.html file)

    Returns downloadable file via streaming response.
    """
    from fastapi.responses import StreamingResponse
    from io import BytesIO
    from app.core.export import format_post_as_markdown, format_post_as_html, get_html_template
    from app.core.export.formatters import sanitize_filename

    db = get_database()

    # Validate format
    valid_formats = ["markdown", "html"]
    if format.lower() not in valid_formats:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid format. Must be one of: {', '.join(valid_formats)}"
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
    post = await db.posts.find_one({
        "_id": post_oid,
        "userId": ObjectId(current_user["_id"]),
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
        content = format_post_as_html(post, template)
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
    current_user: dict = Depends(get_current_user)
):
    """
    Export all posts in a project as ZIP archive.

    Creates ZIP file containing all posts in specified format.
    Files are named using post slugs or sanitized titles.
    """
    from fastapi.responses import StreamingResponse
    from io import BytesIO
    import zipfile
    from app.core.export import format_post_as_markdown, format_post_as_html, get_html_template
    from app.core.export.formatters import sanitize_filename

    db = get_database()

    # Validate format
    valid_formats = ["markdown", "html"]
    if format.lower() not in valid_formats:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid format. Must be one of: {', '.join(valid_formats)}"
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
    project = await db.projects.find_one({
        "_id": project_oid,
        "userId": ObjectId(current_user["_id"])
    })

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    # Get all non-deleted posts for this project
    posts = await db.posts.find({
        "projectId": project_oid,
        "userId": ObjectId(current_user["_id"]),
        "deletedAt": None
    }).to_list(length=None)

    if not posts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No posts found in this project"
        )

    # Create ZIP file in memory
    zip_buffer = BytesIO()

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
                content = format_post_as_html(post, template)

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

