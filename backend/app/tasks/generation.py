"""
Celery tasks for post generation using LLMs.

This module implements the 3-stage AI generation pipeline:
- Stage 1: Outline generation (H1, H2s, H3s)
- Stage 2: Section drafting (sequential with context continuity)
- Stage 3: SEO metadata generation (title, description, slug)

Key features:
- Per-section progress updates with descriptive text
- [NEEDS_INPUT] detection for insufficient source content
- 2 retry maximum (APPROVED cost control)
- Temperature 0.5 for drafting, 0.2 for metadata (APPROVED)
- Max 10 H2 sections enforced (APPROVED cost control)
- Real-time SSE updates via Redis Pub/Sub
"""
import asyncio
import json
import logging
import re
from datetime import datetime
from typing import Dict, List, Optional, Any
from bson import ObjectId
from pymongo import MongoClient

from app.core.celery_app import celery_app
from app.core.config import settings
from app.core.llm import get_llm_provider, LLMMessage, LLMInsufficientDataError
from app.core.redis_events import publish_job_event
from app.core.linking import process_link_opportunities
from app.schemas.linking import LinkingConfiguration, LinkMetadata
from app.prompts import (
    get_system_prompt,
    get_outline_prompt,
    get_section_prompt,
    get_metadata_prompt,
    get_active_version,
)
from app.models.job import JobStatus, JobType
from app.models.post import PostStatus

logger = logging.getLogger(__name__)


def _publish_event_sync(user_id: str, job_id: str, event_type: str, **kwargs):
    """
    Synchronous wrapper for publishing events from Celery tasks.

    Celery workers run synchronously, but publish_job_event is async.
    This creates a new event loop to run the async function.
    """
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(
                publish_job_event(user_id, job_id, event_type, **kwargs)
            )
        finally:
            loop.close()
    except Exception as e:
        # Don't fail the task if event publishing fails
        logger.warning(f"Failed to publish event: {e}")


def _get_mongo_db():
    """Get synchronous MongoDB client for Celery tasks."""
    client = MongoClient(settings.MONGODB_URL)
    return client[settings.MONGODB_DB_NAME]


def _update_job(job_id: str, updates: dict):
    """Update job document in MongoDB."""
    db = _get_mongo_db()
    updates["updatedAt"] = datetime.utcnow()
    db.jobs.update_one(
        {"_id": ObjectId(job_id)},
        {"$set": updates}
    )
    logger.debug(f"Job {job_id} updated: {updates}")


def _update_post(post_id: str, updates: dict):
    """Update post document in MongoDB."""
    db = _get_mongo_db()
    updates["updatedAt"] = datetime.utcnow()
    db.posts.update_one(
        {"_id": ObjectId(post_id)},
        {"$set": updates}
    )
    logger.debug(f"Post {post_id} updated: {updates}")


def _add_job_log(job_id: str, message: str):
    """Append log message to job."""
    db = _get_mongo_db()
    db.jobs.update_one(
        {"_id": ObjectId(job_id)},
        {
            "$push": {"logs": message},
            "$set": {"updatedAt": datetime.utcnow()}
        }
    )
    logger.info(f"Job {job_id}: {message}")


def _get_source_content(source_ids: List[str]) -> List[Dict[str, str]]:
    """
    Fetch source documents and prepare content for LLM.

    Returns list of dicts with 'title' and 'content' keys.
    Filters out unparsed sources.

    Raises:
        ValueError: If no parsed sources found
    """
    db = _get_mongo_db()

    # Fetch sources from database
    sources = list(db.sources.find({
        "_id": {"$in": [ObjectId(sid) for sid in source_ids]}
    }))

    if not sources:
        raise ValueError("No sources found with provided IDs")

    # Filter to only parsed sources
    parsed_sources = [
        s for s in sources
        if s.get("status") == "parsed" and s.get("parsedText")
    ]

    if not parsed_sources:
        unparsed_count = len(sources)
        raise ValueError(
            f"All {unparsed_count} sources are unparsed. "
            "Please wait for parsing to complete before generating posts."
        )

    # Prepare source content for LLM
    source_data = []
    for src in parsed_sources:
        source_data.append({
            "title": src.get("fileName", "Untitled"),
            "content": src["parsedText"]
        })

    logger.info(
        f"Loaded {len(source_data)} parsed sources "
        f"({sum(len(s['content']) for s in source_data)} total characters)"
    )

    return source_data


def _generate_outline(
    provider,
    topic: str,
    sources: List[Dict[str, str]],
    voice: str,
    target_length: str = "feature",
) -> Dict:
    """
    Stage 1: Generate outline structure (H1, H2s, H3s).

    Returns dict with:
        - h1: Main title
        - sections: List of dicts with 'h2' and 'h3s' keys

    Raises:
        LLMInsufficientDataError: [NEEDS_INPUT] signal detected
        ValueError: Invalid JSON response or section count exceeded
    """
    import asyncio

    system = get_system_prompt()
    outline_prompt = get_outline_prompt(topic, sources, voice, target_length)

    messages = [
        LLMMessage(role="system", content=system),
        LLMMessage(role="user", content=outline_prompt),
    ]

    logger.info("Stage 1: Generating outline...")

    # Run async LLM call in sync Celery task
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        response = loop.run_until_complete(
            provider.generate(
                messages,
                temperature=0.5,  # APPROVED: balanced creativity for structure
            )
        )
    finally:
        loop.close()

    # Parse JSON response (STRICT: reject code fences)
    response_text = response.content.strip()

    # CRITICAL: Reject fenced responses to enforce prompt compliance
    if response_text.startswith("```") or "```" in response_text:
        logger.error(f"LLM returned fenced response, violating JSON-only contract: {response.content}")
        raise ValueError("LLM response contains code fences - prompt contract violation")

    try:
        outline = json.loads(response_text)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse outline JSON: {response.content}")
        raise ValueError(f"Invalid JSON in outline response: {str(e)}")

    # STRICT: Validate outline schema contract
    if "h1" not in outline or "sections" not in outline:
        raise ValueError(
            "Outline missing required fields. "
            f"Expected 'h1' and 'sections', got: {list(outline.keys())}"
        )

    if not isinstance(outline["sections"], list):
        raise ValueError("Outline 'sections' field must be an array")

    for i, section in enumerate(outline["sections"]):
        if not isinstance(section, dict) or "h2" not in section:
            raise ValueError(f"Section {i} missing required 'h2' field")

    # Enforce maximum 10 H2 sections (APPROVED cost control)
    h2_count = len(outline["sections"])
    if h2_count > 10:
        logger.warning(
            f"Outline has {h2_count} H2 sections, exceeding max of 10. "
            "Truncating to first 10 sections."
        )
        outline["sections"] = outline["sections"][:10]

    logger.info(
        f"Outline generated: H1='{outline['h1']}', "
        f"{len(outline['sections'])} sections, "
        f"{response.total_tokens} tokens"
    )

    return {
        "outline": outline,
        "tokens": {
            "prompt": response.prompt_tokens,
            "completion": response.completion_tokens,
            "total": response.total_tokens,
        }
    }


def _generate_sections(
    provider,
    outline: Dict,
    sources: List[Dict[str, str]],
    voice: str,
    job_id: str,
    user_id: str,
    target_length: str = "feature",
) -> Dict:
    """
    Stage 2: Draft content for each section sequentially.

    Provides previous section context for continuity.
    Updates job progress with per-section descriptive messages.
    Publishes SSE events for real-time progress tracking.

    Returns dict with:
        - content_blocks: List of dicts with heading, level, content, word_count
        - full_draft: Combined Markdown content
        - tokens: Total token usage across all sections

    Raises:
        LLMInsufficientDataError: [NEEDS_INPUT] signal detected
    """
    import asyncio

    system = get_system_prompt()
    content_blocks = []
    full_draft_parts = []
    previous_context = None

    # Track token usage across all sections
    total_prompt_tokens = 0
    total_completion_tokens = 0

    # Calculate total sections for progress (H1 + all H2s + all H3s)
    h1_count = 1
    h2_count = len(outline["sections"])
    h3_count = sum(len(sec.get("h3s", [])) for sec in outline["sections"])
    total_sections = h1_count + h2_count + h3_count
    section_num = 0

    logger.info(f"Stage 2: Drafting {total_sections} sections...")

    # Draft H1 introduction
    section_num += 1
    progress_value = int((section_num / total_sections) * 70) + 10  # 10-80% range
    section_message = f"({section_num}/{total_sections}) Drafting Section: '{outline['h1']}'"

    _publish_event_sync(
        user_id=user_id,
        job_id=job_id,
        event_type="job_update",
        status="processing",
        progress=progress_value / 100.0,
        message=section_message
    )
    _update_job(job_id, {
        "progress": progress_value,
        "logs": [section_message]
    })

    section_prompt = get_section_prompt(
        heading=outline["h1"],
        heading_level="H1",
        sources=sources,
        voice=voice,
        previous_context=None,
        target_length=target_length,
    )

    messages = [
        LLMMessage(role="system", content=system),
        LLMMessage(role="user", content=section_prompt),
    ]

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        response = loop.run_until_complete(
            provider.generate(
                messages,
                temperature=0.5,  # APPROVED: balanced creativity for drafting
            )
        )
    finally:
        loop.close()

    # Extract content and track tokens
    h1_content = response.content.strip()
    total_prompt_tokens += response.prompt_tokens
    total_completion_tokens += response.completion_tokens

    content_blocks.append({
        "heading": outline["h1"],
        "level": 1,
        "content": h1_content,
        "wordCount": len(h1_content.split()),
    })
    full_draft_parts.append(h1_content)
    previous_context = h1_content[-500:] if len(h1_content) > 500 else h1_content

    # Draft each H2 section (and nested H3s)
    for section in outline["sections"]:
        h2_heading = section["h2"]
        section_num += 1

        # Update progress with descriptive message and SSE event
        progress_value = int((section_num / total_sections) * 70) + 10
        section_message = f"({section_num}/{total_sections}) Drafting Section: '{h2_heading}'"

        _publish_event_sync(
            user_id=user_id,
            job_id=job_id,
            event_type="job_update",
            status="processing",
            progress=progress_value / 100.0,
            message=section_message
        )
        _update_job(job_id, {
            "progress": progress_value,
            "logs": [section_message]
        })

        # Draft H2 content
        section_prompt = get_section_prompt(
            heading=h2_heading,
            heading_level="H2",
            sources=sources,
            voice=voice,
            previous_context=previous_context,
            target_length=target_length,
        )

        messages = [
            LLMMessage(role="system", content=system),
            LLMMessage(role="user", content=section_prompt),
        ]

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            response = loop.run_until_complete(
                provider.generate(
                    messages,
                    temperature=0.5,  # APPROVED
                )
            )
        finally:
            loop.close()

        h2_content = response.content.strip()
        total_prompt_tokens += response.prompt_tokens
        total_completion_tokens += response.completion_tokens

        content_blocks.append({
            "heading": h2_heading,
            "level": 2,
            "content": h2_content,
            "wordCount": len(h2_content.split()),
        })
        full_draft_parts.append(h2_content)
        previous_context = h2_content[-500:] if len(h2_content) > 500 else h2_content

        # Draft H3 subsections if present
        for h3_heading in section.get("h3s", []):
            section_num += 1

            progress_value = int((section_num / total_sections) * 70) + 10
            section_message = f"({section_num}/{total_sections}) Drafting Subsection: '{h3_heading}'"

            _publish_event_sync(
                user_id=user_id,
                job_id=job_id,
                event_type="job_update",
                status="processing",
                progress=progress_value / 100.0,
                message=section_message
            )
            _update_job(job_id, {
                "progress": progress_value,
                "logs": [section_message]
            })

            section_prompt = get_section_prompt(
                heading=h3_heading,
                heading_level="H3",
                sources=sources,
                voice=voice,
                previous_context=previous_context,
                target_length=target_length,
            )

            messages = [
                LLMMessage(role="system", content=system),
                LLMMessage(role="user", content=section_prompt),
            ]

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                response = loop.run_until_complete(
                    provider.generate(
                        messages,
                        temperature=0.5,  # APPROVED
                    )
                )
            finally:
                loop.close()

            h3_content = response.content.strip()
            total_prompt_tokens += response.prompt_tokens
            total_completion_tokens += response.completion_tokens

            content_blocks.append({
                "heading": h3_heading,
                "level": 3,
                "content": h3_content,
                "wordCount": len(h3_content.split()),
            })
            full_draft_parts.append(h3_content)
            previous_context = h3_content[-500:] if len(h3_content) > 500 else h3_content

    full_draft = "\n\n".join(full_draft_parts)
    total_words = sum(block["wordCount"] for block in content_blocks)

    logger.info(
        f"Sections drafted: {len(content_blocks)} blocks, {total_words} words, "
        f"{total_prompt_tokens + total_completion_tokens} tokens"
    )

    return {
        "content_blocks": content_blocks,
        "full_draft": full_draft,
        "tokens": {
            "prompt": total_prompt_tokens,
            "completion": total_completion_tokens,
            "total": total_prompt_tokens + total_completion_tokens,
        }
    }


def _generate_metadata(provider, full_draft: str) -> Dict:
    """
    Stage 3: Generate SEO metadata (title, description, slug).

    Uses temperature=0.2 (APPROVED) for deterministic results.

    Returns dict with:
        - seo_title: 50-60 character title
        - meta_description: 150-160 character description
        - url_slug: kebab-case URL slug
        - tokens: Token usage

    Raises:
        ValueError: Invalid JSON or missing required fields
    """
    import asyncio

    system = get_system_prompt()
    metadata_prompt = get_metadata_prompt(full_draft)

    messages = [
        LLMMessage(role="system", content=system),
        LLMMessage(role="user", content=metadata_prompt),
    ]

    logger.info("Stage 3: Generating SEO metadata...")

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        response = loop.run_until_complete(
            provider.generate(
                messages,
                temperature=0.2,  # APPROVED: deterministic for SEO consistency
            )
        )
    finally:
        loop.close()

    # Parse JSON response (STRICT: reject code fences)
    response_text = response.content.strip()

    # CRITICAL: Reject fenced responses to enforce prompt compliance
    if response_text.startswith("```") or "```" in response_text:
        logger.error(f"LLM returned fenced response, violating JSON-only contract: {response.content}")
        raise ValueError("LLM response contains code fences - prompt contract violation")

    try:
        metadata = json.loads(response_text)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse metadata JSON: {response.content}")
        raise ValueError(f"Invalid JSON in metadata response: {str(e)}")

    # STRICT: Validate metadata schema contract
    required = ["seo_title", "meta_description", "url_slug"]
    missing = [field for field in required if field not in metadata]
    if missing:
        raise ValueError(
            f"Metadata missing required fields: {missing}. "
            f"Got: {list(metadata.keys())}"
        )

    # Validate field types
    for field in required:
        if not isinstance(metadata[field], str):
            raise ValueError(f"Metadata field '{field}' must be string, got {type(metadata[field])}")
        if not metadata[field].strip():
            raise ValueError(f"Metadata field '{field}' cannot be empty")

    # Validate character limits (soft warnings, don't fail)
    title_len = len(metadata["seo_title"])
    desc_len = len(metadata["meta_description"])

    if title_len > 70:
        logger.warning(
            f"SEO title exceeds 70 characters ({title_len}). "
            "May be truncated in search results."
        )

    if desc_len > 165:
        logger.warning(
            f"Meta description exceeds 165 characters ({desc_len}). "
            "May be truncated in search results."
        )

    logger.info(
        f"Metadata generated: title={title_len} chars, "
        f"desc={desc_len} chars, slug='{metadata['url_slug']}', "
        f"{response.total_tokens} tokens"
    )

    return {
        **metadata,
        "tokens": {
            "prompt": response.prompt_tokens,
            "completion": response.completion_tokens,
            "total": response.total_tokens,
        }
    }


@celery_app.task(
    bind=True,
    max_retries=2,  # APPROVED: 2 retries max due to LLM costs
    default_retry_delay=60,  # 1 minute delay between retries
    time_limit=600,  # 10 minute timeout
)
def generate_post(
    self,
    post_id: str,
    job_id: str,
    user_id: str,
    source_ids: List[str],
    topic: str,
    voice: str,
    target_length: str = "feature",
    linking_config: Optional[Dict[str, Any]] = None,
):
    """
    Main Celery task for 3-stage post generation pipeline.

    Args:
        post_id: MongoDB ObjectId of placeholder post
        job_id: MongoDB ObjectId of tracking job
        user_id: User ID for SSE event publishing
        source_ids: List of source document IDs to use
        topic: User-specified topic/title
        voice: Voice preset (Professional, Casual, Witty, Technical)
        target_length: Target word count (snippet: 300-500, feature: 800-1200, deep-dive: 1500-2000, pillar: 2500+)
        linking_config: Optional dict with linking configuration (enableInternalLinking, densities, etc.)

    Pipeline:
        1. Load and validate source content
        2. Stage 1: Generate outline (H1, H2s, H3s)
        3. Stage 2: Draft sections sequentially with context continuity
        4. Stage 3: Generate SEO metadata
        5. Stage 4: Process link opportunities (if enabled)
        6. Update post and job with results

    Error Handling:
        - LLMInsufficientDataError: Mark as FAILED with user-friendly message
        - ValueError: Mark as FAILED (validation/parsing errors)
        - Exception: Retry up to 2 times, then mark as FAILED

    Real-Time Updates:
        - Publishes SSE events at each stage for live progress tracking
    """
    start_time = datetime.utcnow()

    logger.info(
        f"Starting post generation: post={post_id}, job={job_id}, "
        f"topic='{topic}', voice={voice}, sources={len(source_ids)}"
    )

    try:
        # ========== START: Publish initial event ==========
        _publish_event_sync(
            user_id=user_id,
            job_id=job_id,
            event_type="job_update",
            status="processing",
            progress=0.0,
            message="Starting post generation pipeline..."
        )

        # Update job to RUNNING
        _update_job(job_id, {
            "status": JobStatus.RUNNING.value,
            "progress": 0,
            "logs": ["Starting post generation pipeline..."]
        })
        _update_post(post_id, {"status": PostStatus.GENERATING.value})

        # Initialize LLM provider
        _add_job_log(job_id, "Initializing AI provider...")
        provider = get_llm_provider()

        # Load source content (if provided)
        sources = []
        if source_ids and len(source_ids) > 0:
            _publish_event_sync(
                user_id=user_id,
                job_id=job_id,
                event_type="job_update",
                status="processing",
                progress=0.05,
                message="Loading source documents..."
            )
            _update_job(job_id, {
                "progress": 5,
                "logs": ["Loading source documents..."]
            })
            sources = _get_source_content(source_ids)
        else:
            # Brief-first generation (no sources)
            _add_job_log(job_id, "Generating post from topic only (no source documents)")

        # Stage 1: Generate outline
        _publish_event_sync(
            user_id=user_id,
            job_id=job_id,
            event_type="job_update",
            status="processing",
            progress=0.1,
            message="Generating outline structure..."
        )
        _update_job(job_id, {
            "progress": 10,
            "logs": ["Generating outline..."]
        })
        outline_result = _generate_outline(provider, topic, sources, voice, target_length)
        outline = outline_result["outline"]
        outline_tokens = outline_result["tokens"]

        # Stage 2: Draft sections
        # Progress 10-80% handled inside _generate_sections (with SSE events)
        sections_result = _generate_sections(provider, outline, sources, voice, job_id, user_id, target_length)
        content_blocks = sections_result["content_blocks"]
        full_draft = sections_result["full_draft"]
        sections_tokens = sections_result["tokens"]

        # Stage 3: Generate metadata
        _publish_event_sync(
            user_id=user_id,
            job_id=job_id,
            event_type="job_update",
            status="processing",
            progress=0.85,
            message="Generating SEO metadata..."
        )
        _update_job(job_id, {
            "progress": 85,
            "logs": ["Generating SEO metadata..."]
        })
        metadata_result = _generate_metadata(provider, full_draft)
        metadata_tokens = metadata_result["tokens"]

        # Stage 4: Process link opportunities (if linking enabled)
        link_metadata = None
        final_body_md = full_draft  # Default to unmodified content

        if linking_config:
            try:
                _publish_event_sync(
                    user_id=user_id,
                    job_id=job_id,
                    event_type="job_update",
                    status="processing",
                    progress=0.90,
                    message="Processing link opportunities..."
                )
                _update_job(job_id, {
                    "progress": 90,
                    "logs": ["Processing link opportunities..."]
                })

                # Parse linking config from dict
                config = LinkingConfiguration(**linking_config)

                # Load link library for this project
                db = _get_mongo_db()
                project_id = ObjectId(db.posts.find_one({"_id": ObjectId(post_id)})["projectId"])
                link_library_docs = list(db.internal_links.find({"projectId": project_id}))

                # Convert to InternalLink models
                from app.models.internal_link import InternalLink
                link_library = []
                for doc in link_library_docs:
                    doc["_id"] = str(doc["_id"])
                    doc["projectId"] = str(doc["projectId"])
                    link_library.append(InternalLink(**doc))

                logger.info(f"Loaded {len(link_library)} links from library for project {project_id}")

                # Process links
                final_body_md, link_metadata = process_link_opportunities(
                    content=full_draft,
                    word_count=total_words,
                    link_library=link_library,
                    config=config
                )

                # Log linking results
                internal_count = link_metadata.internal_links_inserted
                external_count = link_metadata.external_links_inserted

                if internal_count > 0 or external_count > 0:
                    link_message = f"✓ {internal_count} internal, {external_count} external links added"
                    _add_job_log(job_id, link_message)
                    logger.info(f"Linking complete: {internal_count} internal, {external_count} external")
                else:
                    _add_job_log(job_id, "No links added (no opportunities matched)")
                    logger.info("Linking complete: no links added")

                # Log warnings if any
                if link_metadata.warnings:
                    for warning in link_metadata.warnings:
                        logger.warning(f"Linking warning: {warning}")

            except Exception as e:
                # Don't fail generation if linking fails
                logger.error(f"Link processing failed: {e}", exc_info=True)
                _add_job_log(job_id, f"⚠ Link processing failed: {str(e)}")
                final_body_md = full_draft  # Use original content
                link_metadata = None

        # Calculate total statistics
        end_time = datetime.utcnow()
        generation_time = (end_time - start_time).total_seconds()

        total_tokens = (
            outline_tokens["total"] +
            sections_tokens["total"] +
            metadata_tokens["total"]
        )
        total_prompt_tokens = (
            outline_tokens["prompt"] +
            sections_tokens["prompt"] +
            metadata_tokens["prompt"]
        )
        total_completion_tokens = (
            outline_tokens["completion"] +
            sections_tokens["completion"] +
            metadata_tokens["completion"]
        )

        # Estimate cost (using GPT-4o pricing: $5/1M input, $15/1M output)
        estimated_cost = (
            (total_prompt_tokens / 1_000_000) * 5.0 +
            (total_completion_tokens / 1_000_000) * 15.0
        )

        total_words = sum(block["wordCount"] for block in content_blocks)

        # Update post with generated content
        _publish_event_sync(
            user_id=user_id,
            job_id=job_id,
            event_type="job_update",
            status="processing",
            progress=0.95,
            message="Saving generated content..."
        )
        _update_job(job_id, {
            "progress": 95,
            "logs": ["Saving generated content..."]
        })

        # Prepare post update data
        post_update = {
            "status": PostStatus.GENERATED.value,
            "title": outline["h1"],
            "slug": metadata_result["url_slug"],
            "bodyMd": final_body_md,  # Use linked content if available
            "wordCount": total_words,
            "contentBlocks": content_blocks,
            "seoMetadata": {
                "seoTitle": metadata_result["seo_title"],
                "metaDescription": metadata_result["meta_description"],
                "urlSlug": metadata_result["url_slug"],
            },
            "aiProviderDetails": {
                "provider": "openai",
                "model": provider.default_model,
                "promptVersion": get_active_version(),
                "totalTokens": total_tokens,
                "promptTokens": total_prompt_tokens,
                "completionTokens": total_completion_tokens,
                "generationTimeSeconds": generation_time,
                "estimatedCostUsd": estimated_cost,
            },
        }

        # Add link metadata if available
        if link_metadata:
            post_update["linkMetadata"] = link_metadata.model_dump(by_alias=True)

        _update_post(post_id, post_update)

        # Mark job as COMPLETED
        _update_job(job_id, {
            "status": JobStatus.COMPLETED.value,
            "progress": 100,
            "completedAt": end_time,
            "resultPostIds": [post_id],
            "result": {
                "postId": post_id,
                "wordCount": total_words,
                "tokens": total_tokens,
                "cost": estimated_cost,
                "generationTime": generation_time,
            },
            "logs": [
                f"✓ Post generated successfully! {total_words} words, "
                f"{total_tokens} tokens, ${estimated_cost:.4f} cost, "
                f"{generation_time:.1f}s"
            ]
        })

        # ========== USAGE TRACKING: Increment posts_used ==========
        try:
            db = _get_mongo_db()
            user_object_id = ObjectId(user_id)

            # Increment posts_used for the user's subscription
            result = db.subscriptions.update_one(
                {"user_id": user_object_id},
                {"$inc": {"posts_used": 1}}
            )

            if result.matched_count > 0:
                logger.info(f"Incremented posts_used for user {user_id}")
            else:
                logger.warning(f"No subscription found for user {user_id} - usage not tracked")
        except Exception as e:
            # Don't fail the generation if usage tracking fails
            logger.error(f"Failed to track usage for user {user_id}: {e}")

        # ========== COMPLETION: Publish final event ==========
        _publish_event_sync(
            user_id=user_id,
            job_id=job_id,
            event_type="job_complete",
            status="completed",
            progress=1.0,
            message=f"✓ Post generated! {total_words} words in {generation_time:.1f}s",
            post_id=post_id
        )

        logger.info(
            f"Post generation completed: post={post_id}, "
            f"{total_words} words, {total_tokens} tokens, "
            f"${estimated_cost:.4f}, {generation_time:.1f}s"
        )

        return {
            "post_id": post_id,
            "status": "success",
            "word_count": total_words,
            "tokens": total_tokens,
            "cost": estimated_cost,
        }

    except LLMInsufficientDataError as e:
        # Source content insufficient - NOT retryable
        logger.warning(f"Insufficient source content: {str(e)}")

        error_msg = (
            "Source content is insufficient for post generation. "
            "Please add more sources or provide additional context."
        )

        _update_post(post_id, {"status": PostStatus.FAILED.value})
        _update_job(job_id, {
            "status": JobStatus.FAILED.value,
            "errorMessage": error_msg,
            "completedAt": datetime.utcnow(),
            "logs": [f"✗ {error_msg}"]
        })

        # ========== FAILURE: Publish error event ==========
        _publish_event_sync(
            user_id=user_id,
            job_id=job_id,
            event_type="job_failed",
            status="failed",
            error=error_msg
        )

        return {
            "post_id": post_id,
            "status": "insufficient_data",
            "error": error_msg,
        }

    except ValueError as e:
        # Validation/parsing errors - NOT retryable
        logger.error(f"Validation error: {str(e)}")

        error_msg = f"Generation failed due to validation error: {str(e)}"

        _update_post(post_id, {"status": PostStatus.FAILED.value})
        _update_job(job_id, {
            "status": JobStatus.FAILED.value,
            "errorMessage": error_msg,
            "completedAt": datetime.utcnow(),
            "logs": [f"✗ {error_msg}"]
        })

        # ========== FAILURE: Publish error event ==========
        _publish_event_sync(
            user_id=user_id,
            job_id=job_id,
            event_type="job_failed",
            status="failed",
            error=str(e)
        )

        return {
            "post_id": post_id,
            "status": "validation_error",
            "error": str(e),
        }

    except Exception as e:
        # Unexpected errors - retry up to 2 times
        logger.error(f"Generation error (attempt {self.request.retries + 1}/3): {str(e)}")

        if self.request.retries < 2:
            # Retry after delay
            _add_job_log(
                job_id,
                f"Error occurred, retrying in 60 seconds... (attempt {self.request.retries + 2}/3)"
            )
            raise self.retry(exc=e, countdown=60)
        else:
            # Max retries exceeded, mark as FAILED
            error_msg = f"Generation failed after 3 attempts: {str(e)}"

            _update_post(post_id, {"status": PostStatus.FAILED.value})
            _update_job(job_id, {
                "status": JobStatus.FAILED.value,
                "errorMessage": error_msg,
                "completedAt": datetime.utcnow(),
                "logs": [f"✗ {error_msg}"]
            })

            # ========== FAILURE: Publish error event ==========
            _publish_event_sync(
                user_id=user_id,
                job_id=job_id,
                event_type="job_failed",
                status="failed",
                error=str(e)
            )

            return {
                "post_id": post_id,
                "status": "error",
                "error": str(e),
            }
