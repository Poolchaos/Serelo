# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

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
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
from bson import ObjectId
from pymongo import MongoClient

from app.core.celery_app import celery_app
from app.core.config import settings
from app.core.concurrency import release_job_slot_sync
from app.core.llm import get_llm_provider, get_llm_with_fallback, LLMMessage, LLMInsufficientDataError
from app.core.llm.exceptions import LLMProviderError, LLMRateLimitError
from app.core.redis_events import publish_job_event
from app.core.linking import process_link_opportunities
from app.db.redis_client import get_redis_client
from app.services.circuit_breaker_service import get_circuit_breaker
from app.services.analytics import analytics_service
from app.security.prompt_injection import PromptInjectionFilter, validate_llm_output
from app.core.error_categorization import categorize_error
from app.services.quota_service import refund_quota_for_failed_post
from app.core.quality import (
    SectionContext,
    calculate_section_budgets,
    validate_section,
    score_post_quality,
    passes_quality_gate,
    detect_content_domain,
    generate_guardrails_requirements,
    validate_guardrails_compliance,
    extract_technical_metadata_from_section,
)
from app.schemas.linking import LinkingConfiguration, LinkMetadata
from app.services.rag_service import rag_service
from app.prompts import (
    get_system_prompt,
    get_outline_prompt,
    get_section_prompt,
    get_metadata_prompt,
    get_active_version,
)
from app.prompts.v1_0.gold_standard import is_framework_topic
from app.models.job import JobStatus, JobType
from app.models.post import PostStatus

logger = logging.getLogger(__name__)


# S2-03: Task-local event loop management to reduce GC pressure
# Instead of creating/destroying loops per async call, reuse a single loop per task
import threading
_task_local = threading.local()


def _get_task_loop() -> asyncio.AbstractEventLoop:
    """Get or create a task-local event loop for reuse within a Celery task."""
    if not hasattr(_task_local, 'loop') or _task_local.loop is None or _task_local.loop.is_closed():
        _task_local.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_task_local.loop)
    return _task_local.loop


def _close_task_loop():
    """Close the task-local event loop. Call at end of task."""
    if hasattr(_task_local, 'loop') and _task_local.loop is not None and not _task_local.loop.is_closed():
        _task_local.loop.close()
        _task_local.loop = None


def _run_async(coro):
    """Run an async coroutine using the task-local event loop."""
    loop = _get_task_loop()
    return loop.run_until_complete(coro)


# NOTE: _generate_with_retry removed - LLMFallbackService handles retries and failover internally


def _publish_event_sync(user_id: str, job_id: str, event_type: str, **kwargs):
    """
    Synchronous wrapper for publishing events from Celery tasks.

    Uses task-local event loop to reduce GC pressure from repeated loop creation.
    """
    try:
        _run_async(publish_job_event(user_id, job_id, event_type, **kwargs))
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


def _update_bulk_job_status_if_needed(job_id: str, error_type: str):
    """
    Update bulk job's postsStatus array with error type if this is a retry.

    Args:
        job_id: The current job ID (may be a retry job)
        error_type: 'retriable' or 'permanent'
    """
    try:
        db = _get_mongo_db()

        # Fetch current job to check if it's part of a bulk generation
        job = db.jobs.find_one({"_id": ObjectId(job_id)})
        if not job:
            return

        # Check if this job has bulk job metadata
        result = job.get("result", {})
        bulk_job_id = result.get("bulk_job_id")
        row_index = result.get("row_index")

        if bulk_job_id is None or row_index is None:
            # Not a bulk job retry, skip
            return

        # Update the bulk job's postsStatus array
        db.jobs.update_one(
            {"_id": ObjectId(bulk_job_id)},
            {
                "$set": {
                    f"postsStatus.{row_index}.errorType": error_type,
                    "updatedAt": datetime.utcnow()
                }
            }
        )

        logger.info(f"✓ Updated bulk job {bulk_job_id} postsStatus[{row_index}].errorType = {error_type}")

    except Exception as e:
        # Don't fail the task if bulk job update fails
        logger.error(f"Failed to update bulk job status for job {job_id}: {e}")


def _format_for_social_media(
    content: str,
    channel: str,
    include_image_placeholder: bool = False,
    link_attachment: Optional[str] = None,
) -> str:
    """
    Format blog content for social media platforms.

    Args:
        content: The full markdown content to format
        channel: Target platform ('linkedin' or 'facebook')
        include_image_placeholder: Add [IMAGE: description] tag
        link_attachment: Optional URL to append as link preview

    Returns:
        Formatted content suitable for the target platform

    Character limits:
        - LinkedIn: 3000 characters max
        - Facebook: 63,206 characters max (practically unlimited)
    """
    # Define character limits per platform
    LIMITS = {
        "linkedin": 3000,
        "facebook": 63206,
    }

    # Get the limit for this channel
    char_limit = LIMITS.get(channel, 3000)

    # Remove markdown formatting that doesn't work well on social
    # Convert headings to plain text with line breaks
    formatted = re.sub(r'^#{1,6}\s+(.+)$', r'\1\n', content, flags=re.MULTILINE)

    # Convert bold/italic to simple emphasis (keep asterisks for LinkedIn/Facebook)
    # LinkedIn and Facebook support *bold* and _italic_

    # Remove code blocks (not well supported)
    formatted = re.sub(r'```[\s\S]*?```', '', formatted)
    formatted = re.sub(r'`([^`]+)`', r'\1', formatted)

    # Convert bullet lists to simple format
    formatted = re.sub(r'^\s*[-*]\s+', '• ', formatted, flags=re.MULTILINE)

    # Remove extra blank lines (more than 2 consecutive)
    formatted = re.sub(r'\n{3,}', '\n\n', formatted)

    # Trim to character limit if needed
    if len(formatted) > char_limit:
        # Try to cut at a sentence boundary
        truncated = formatted[:char_limit-3]
        last_period = truncated.rfind('.')
        last_newline = truncated.rfind('\n')
        cut_point = max(last_period, last_newline)

        if cut_point > char_limit * 0.8:  # If we found a good break point
            formatted = truncated[:cut_point+1]
        else:
            formatted = truncated + '...'

    # Add image placeholder if requested
    if include_image_placeholder:
        # Generate AI-powered contextual image description
        try:
            fallback_service = get_llm_with_fallback()

            # Create a concise prompt for image description
            image_prompt = [
                LLMMessage(
                    role="system",
                    content="You are an expert at creating concise, vivid image descriptions for social media posts. Generate a 2-sentence description of what image would best accompany this content. Be specific and visual."
                ),
                LLMMessage(
                    role="user",
                    content=f"Create a 2-sentence image description for this social media post:\n\n{formatted[:500]}"
                )
            ]

            # Generate description with low temperature for consistency (with automatic failover)
            response = asyncio.run(fallback_service.generate_with_fallback(
                messages=image_prompt,
                temperature=0.3,
                max_tokens=100
            ))

            image_description = response.content.strip()

        except Exception as e:
            logger.warning(f"Failed to generate AI image description: {e}")
            # Fallback to generic description
            image_description = "Relevant visual representation of the content"

        # Insert near the top (after first paragraph)
        paragraphs = formatted.split('\n\n')
        if len(paragraphs) > 1:
            # Add after first paragraph
            image_tag = f"\n\n[IMAGE: {image_description}]\n\n"
            formatted = paragraphs[0] + image_tag + '\n\n'.join(paragraphs[1:])
        else:
            # Add at the end if only one paragraph
            formatted += f"\n\n[IMAGE: {image_description}]"

    # Add link attachment if provided
    if link_attachment:
        # Add link at the bottom with spacing
        formatted = formatted.rstrip() + f"\n\n🔗 {link_attachment}"

    return formatted.strip()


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


def validate_total_constraints(
    content_blocks: list,
    target_length: str | int,  # Can be word count (int) or legacy preset (str)
    custom_instructions: str | None = None,
    topic: str | None = None,
) -> tuple[bool, list[str], list[str]]:
    """
    Validate entire post against constraints BEFORE saving.

    NEW BEHAVIOR (Soft Constraints Model):
    - Word count deviations are WARNINGS, not failures
    - Only structural/quality issues cause hard failures
    - Posts complete successfully with warnings in metadata

    Checks:
    - Total word count within target range (SOFT WARNING if violated)
    - Total section count within limits (HARD FAILURE if violated)
    - Framework post specific constraints (SOFT WARNING for word count, HARD for structure)
    - Custom instruction constraints (context-dependent)

    Args:
        content_blocks: List of section dicts with 'wordCount' key
        target_length: Target word count (int) or legacy preset string (snippet/feature/deep-dive/pillar)
        custom_instructions: Optional user-provided constraints
        topic: Optional topic (for framework detection)

    Returns:
        Tuple of (is_valid, list_of_hard_violations, list_of_warnings)
        - is_valid: True if no HARD violations, False if post should be rejected
        - list_of_hard_violations: Structural issues that prevent post completion
        - list_of_warnings: Informational warnings (e.g., word count deviations)
    """
    hard_violations = []
    warnings = []
    total_words = sum(block["wordCount"] for block in content_blocks)
    total_sections = len(content_blocks)

    # ═══════════════════════════════════════════════════════════════════
    # NORMALIZE TARGET TO WORD COUNT
    # ═══════════════════════════════════════════════════════════════════
    if isinstance(target_length, int):
        # Direct word count - use it directly
        target_min = int(target_length * 0.8)  # 20% tolerance below
        target_max = target_length
        max_allowed_sections = 15  # Reasonable default
    else:
        # Legacy preset string - map to ranges
        target_config = {
            "snippet": {"min": 300, "max": 500, "max_sections": 7},
            "feature": {"min": 800, "max": 1200, "max_sections": 10},
            "deep-dive": {"min": 1500, "max": 2000, "max_sections": 12},
            "pillar": {"min": 2500, "max": 3500, "max_sections": 15},
        }
        config = target_config.get(target_length, target_config["feature"])
        target_min = config["min"]
        target_max = config["max"]
        max_allowed_sections = config["max_sections"]

    # ═══════════════════════════════════════════════════════════════════
    # WORD COUNT: Soft Warnings (Not Hard Failures)
    # User Experience: Show warnings, let user decide if they want shorter/longer
    # ═══════════════════════════════════════════════════════════════════
    # Check if word count significantly deviates (>20% difference)
    deviation_threshold = 0.20
    min_with_threshold = target_min * (1 - deviation_threshold)
    max_with_threshold = target_max * (1 + deviation_threshold)

    if total_words < min_with_threshold:
        warnings.append(
            f"Generated post is {total_words} words, which is shorter than your {target_min}-word target. "
            f"The AI determined this length fully covers the topic. Use Magic Edit if you need more content."
        )
    elif total_words > max_with_threshold:
        warnings.append(
            f"Generated post is {total_words} words, which is longer than your {target_max}-word target. "
            f"The AI needed more space to fully cover this topic. Use Magic Edit if you need it shorter."
        )

    # ═══════════════════════════════════════════════════════════════════
    # SECTION COUNT: Hard Failure (Structural Quality Issue)
    # This indicates the AI failed to properly structure the content
    # ═══════════════════════════════════════════════════════════════════
    if total_sections > max_allowed_sections:
        hard_violations.append(
            f"Too many sections: {total_sections} sections "
            f"(maximum: {max_allowed_sections} sections)"
        )

    # ═══════════════════════════════════════════════════════════════════
    # FRAMEWORK POSTS: Special handling (word count = warning, structure = hard)
    # Only apply framework validation if user hasn't specified explicit target_length
    # ═══════════════════════════════════════════════════════════════════
    if topic and is_framework_topic(topic, custom_instructions, target_length if isinstance(target_length, str) else None):
        # Framework word count: Soft warning (user can adjust)
        if total_words < 300 or total_words > 550:  # 10% tolerance on 300-500 range
            warnings.append(
                f"Framework post is {total_words} words (typical range: 300-500 words). "
                f"This may affect readability. Consider using Magic Edit to adjust."
            )

        # Framework H2 structure: Hard failure (affects framework functionality)
        h2_count = sum(1 for block in content_blocks if block.get("level") == "H2")
        if h2_count > 5:
            hard_violations.append(
                f"Framework post has too many H2 sections: {h2_count} "
                f"(framework posts must have exactly 5 stages/H2s)"
            )

    # ═══════════════════════════════════════════════════════════════════
    # CUSTOM INSTRUCTIONS: Context-dependent (structure = hard, guidance = warning)
    # ═══════════════════════════════════════════════════════════════════
    if custom_instructions:
        custom_hard, custom_warnings = _validate_custom_structure(
            content_blocks, custom_instructions
        )
        hard_violations.extend(custom_hard)
        warnings.extend(custom_warnings)

    is_valid = len(hard_violations) == 0

    if hard_violations:
        logger.error(
            f"[VALIDATION] ❌ Post has HARD constraint violations:\n  - "
            + "\n  - ".join(hard_violations)
        )
    if warnings:
        logger.warning(
            f"[VALIDATION] ⚠️  Post has warnings (not failures):\n  - "
            + "\n  - ".join(warnings)
        )
    if is_valid and not warnings:
        logger.info(
            f"[VALIDATION] ✅ Post passed all constraints: "
            f"{total_words} words, {total_sections} sections"
        )

    return (is_valid, hard_violations, warnings)


def _validate_custom_structure(
    content_blocks: list,
    custom_instructions: str
) -> tuple[list[str], list[str]]:
    """
    Validate content against user's EXPLICIT custom structure constraints.

    NEW BEHAVIOR (Soft Constraints Model):
    - Returns (hard_violations, warnings)
    - Structural constraints become hard violations
    - Guidance constraints become warnings

    Only validates clear, unambiguous constraints:
    - "EXACTLY 5 sections" → HARD violation if exceeded
    - "5 sections maximum" → HARD violation if exceeded
    - "Maximum 2 sentences per section" → WARNING if significantly exceeded

    Ignores descriptive/formatting instructions like:
    - "List 10 items" (content formatting, not structure)
    - "Group into 3 categories" (organizational guidance)
    - "each 1 sentence: what + KPI" (list item formatting)

    Returns tuple of (hard_violations, warnings).
    """
    hard_violations = []
    warnings = []
    text = custom_instructions.lower()
    import re

    # Section count constraints: HARD violations (structural)
    explicit_section_patterns = [
        r"exactly\s+(\d+)\s+(?:sections|areas)",
        r"(\d+)\s+(?:sections|areas)\s+(?:max|maximum|only)",
        r"(?:max|maximum)\s+(\d+)\s+(?:sections|areas)",
    ]

    for pattern in explicit_section_patterns:
        match = re.search(pattern, text)
        if match:
            expected_sections = int(match.group(1))
            actual_sections = len(content_blocks)
            # Allow 1 section tolerance (for intro/outro flexibility)
            max_allowed = expected_sections + 1
            if actual_sections > max_allowed:
                hard_violations.append(
                    f"User requested maximum {expected_sections} sections, but post has "
                    f"{actual_sections} sections (structural constraint violation)"
                )
            break

    # Sentence count constraints: WARNINGS (guidance, not structural)
    explicit_sentence_patterns = [
        r"(?:max|maximum)\s+(\d+)\s+sentences?\s+per\s+section",
        r"(\d+)\s+sentences?\s+per\s+section\s+(?:max|maximum)",
    ]

    for pattern in explicit_sentence_patterns:
        match = re.search(pattern, text)
        if match:
            max_sentences = int(match.group(1))
            # Allow 50% tolerance for natural language flow
            tolerance = int(max_sentences * 1.5)
            for block in content_blocks:
                sentence_count = len(re.findall(r'[.!?]+', block.get("content", "")))
                if sentence_count > tolerance:
                    warnings.append(
                        f"Section '{block.get('heading', 'Untitled')}' has "
                        f"{sentence_count} sentences (target was {max_sentences}). "
                        f"Consider using Magic Edit to shorten."
                    )
            break

    return hard_violations, warnings


def _generate_outline(
    fallback_service,
    topic: str,
    sources: List[Dict[str, str]],
    voice: str,
    target_length: str = "feature",
    core_angle: Optional[str] = None,
    custom_instructions: Optional[str] = None,
    source_context: Optional[str] = None,
) -> Dict:
    """
    Stage 1: Generate outline structure (H1, H2s, H3s).

    Returns dict with:
        - h1: Main title
        - sections: List of dicts with 'h2' and 'h3s' keys
        - coreAngle: Verified focus angle
        - (per section) needsTechnicalDetails: Boolean flag

    Raises:
        LLMInsufficientDataError: [NEEDS_INPUT] signal detected
        ValueError: Invalid JSON response or section count exceeded
    """
    import asyncio

    system = get_system_prompt()
    outline_prompt = get_outline_prompt(
        topic,
        sources,
        voice,
        target_length,
        core_angle,
        custom_instructions,
        source_context
    )

    messages = [
        LLMMessage(role="system", content=system),
        LLMMessage(role="user", content=outline_prompt),
    ]

    logger.info("Stage 1: Generating outline...")

    # Run async LLM call in sync Celery task (with automatic failover)
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        response = loop.run_until_complete(
            fallback_service.generate_with_fallback(
                messages,
                temperature=0.5,  # APPROVED: balanced creativity for structure
            )
        )
    finally:
        loop.close()

    # Validate LLM output for prompt leakage
    is_safe, leak_reason = validate_llm_output(response.content)
    if not is_safe:
        logger.error(f"LLM output validation failed: {leak_reason}")
        raise ValueError(f"LLM output contains potential prompt leakage: {leak_reason}")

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

    # ═══════════════════════════════════════════════════════════════════
    # CRITICAL: OUTLINE SECTION COUNT VALIDATION (Fix #2)
    # Prevents outline from creating 20-30 sections due to H3 expansion
    # ═══════════════════════════════════════════════════════════════════

    # Count total sections (H2s + all H3s)
    h2_count = len(outline["sections"])
    h3_count = sum(len(section.get("h3s", [])) for section in outline["sections"])
    total_sections = h2_count + h3_count

    # Define max sections based on target length
    max_sections_config = {
        "snippet": 7,
        "feature": 10,
        "deep-dive": 12,
        "pillar": 15,
    }
    max_allowed_sections = max_sections_config.get(target_length, 10)

    if total_sections > max_allowed_sections:
        logger.error(
            f"[OUTLINE] ❌ Outline has too many sections: {total_sections} "
            f"({h2_count} H2s + {h3_count} H3s) - maximum allowed: {max_allowed_sections}"
        )

        # Strategy: Remove H3 subsections first, then truncate H2s if still over
        if h3_count > 0:
            logger.warning(
                f"[OUTLINE] Removing {h3_count} H3 subsections to reduce section count"
            )
            for section in outline["sections"]:
                section["h3s"] = []
            total_sections = h2_count

        # If still over limit after removing H3s, truncate H2s
        if total_sections > max_allowed_sections:
            logger.warning(
                f"[OUTLINE] Truncating H2 sections from {h2_count} to {max_allowed_sections}"
            )
            outline["sections"] = outline["sections"][:max_allowed_sections]
            h2_count = len(outline["sections"])
            total_sections = h2_count

    logger.info(
        f"[OUTLINE] Outline validated: H1='{outline['h1']}', "
        f"{h2_count} H2 sections, {h3_count} H3 subsections, "
        f"{total_sections} total sections (limit: {max_allowed_sections}), "
        f"{response.total_tokens} tokens"
    )

    return {
        "outline": outline,
        "tokens": {
            "prompt": response.prompt_tokens,
            "completion": response.completion_tokens,
            "total": response.total_tokens,
        },
        "provider": response.provider,
        "model": response.model,
    }


def _generate_sections(
    fallback_service,
    outline: Dict,
    sources: List[Dict[str, str]],
    voice: str,
    job_id: str,
    user_id: str,
    target_length: str = "feature",
    section_budgets: Optional[List] = None,
    domain: Optional[str] = None,
    custom_instructions: Optional[str] = None,
    topic: Optional[str] = None,
    source_context: Optional[str] = None,
) -> Dict:
    """
    Stage 2: Draft content for each section sequentially with quality controls.

    Provides previous section context for continuity.
    Updates job progress with per-section descriptive messages.
    Publishes SSE events for real-time progress tracking.

    NEW: Integrates quality controls:
    - Section budgets for word limits
    - Context accumulation to prevent redundancy
    - Validation with retry logic
    - Technical metadata extraction

    Returns dict with:
        - content_blocks: List of dicts with heading, level, content, word_count
        - full_draft: Combined Markdown content
        - tokens: Total token usage across all sections
        - section_context: SectionContext object with accumulated metadata
        - validation_stats: Dict with retry counts and validation results

    Raises:
        LLMInsufficientDataError: [NEEDS_INPUT] signal detected
    """
    import asyncio

    system = get_system_prompt()
    content_blocks = []
    full_draft_parts = []
    previous_context = None

    # Initialize quality context tracking
    section_context = SectionContext()
    validation_stats = {
        "total_retries": 0,
        "failed_validations": 0,
        "passed_validations": 0
    }

    # Track token usage across all sections
    total_prompt_tokens = 0
    total_completion_tokens = 0

    # Calculate total sections for progress (H1 + all H2s + all H3s)
    h1_count = 1
    h2_count = len(outline["sections"])
    h3_count = sum(len(sec.get("h3s", [])) for sec in outline["sections"])
    total_sections = h1_count + h2_count + h3_count
    section_num = 0

    logger.info(f"Stage 2: Drafting {total_sections} sections with quality controls...")

    # Get budget for H1 (index 0)
    h1_budget = section_budgets[0] if section_budgets else None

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

    # Generate H1 with budget if available
    section_prompt = get_section_prompt(
        heading=outline["h1"],
        heading_level="H1",
        sources=sources,
        voice=voice,
        previous_context=None,
        target_length=target_length,
        word_budget=(h1_budget.min_words, h1_budget.max_words) if h1_budget else None,
        domain=domain,
        custom_instructions=custom_instructions,
        topic=topic,
        source_context=source_context,
    )

    messages = [
        LLMMessage(role="system", content=system),
        LLMMessage(role="user", content=section_prompt),
    ]

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        response = loop.run_until_complete(
            fallback_service.generate_with_fallback(
                messages,
                temperature=0.5,  # APPROVED: balanced creativity for drafting
            )
        )
    finally:
        loop.close()

    # Validate LLM output for prompt leakage
    is_safe, leak_reason = validate_llm_output(response.content)
    if not is_safe:
        logger.error(f"LLM output validation failed for H1: {leak_reason}")
        raise ValueError(f"LLM output contains potential prompt leakage: {leak_reason}")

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

    # Add H1 to context (no validation for intro)
    section_context.add_section(outline["h1"], h1_content)

    # Draft each H2 section (and nested H3s) with validation
    h2_budget_offset = 1  # H1 is index 0
    for section_idx, section in enumerate(outline["sections"]):
        h2_heading = section["h2"]
        section_num += 1

        # Get budget for this H2
        budget_idx = h2_budget_offset + section_idx
        h2_budget = section_budgets[budget_idx] if section_budgets and budget_idx < len(section_budgets) else None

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

        # Draft H2 content with quality controls and retry logic
        max_retries = 5  # Increased from 3 to 5 for better compliance
        h2_content = None
        validation_passed = False
        constraint_violation_prefix = None  # For retry emphasis

        for attempt in range(max_retries):
            # Draft H2 with context and exclusions
            section_prompt = get_section_prompt(
                heading=h2_heading,
                heading_level="H2",
                sources=sources,
                voice=voice,
                previous_context=section_context.get_previous_summaries() if attempt > 0 else previous_context,
                target_length=target_length,
                word_budget=(h2_budget.min_words, h2_budget.max_words) if h2_budget else None,
                excluded_concepts=list(section_context.generated_concepts) if attempt > 0 else None,
                technical_requirements={
                    "needsDataInputs": section.get("needsTechnicalDetails", False),
                    "needsIntegrations": section.get("needsTechnicalDetails", False),
                    "needsKPIs": section.get("needsTechnicalDetails", False),
                } if section.get("needsTechnicalDetails") else None,
                domain=domain,
                custom_instructions=custom_instructions,
                topic=topic,
                source_context=source_context,
            )

            # If retry due to constraint violation, add strong warning prefix
            if attempt > 0 and constraint_violation_prefix:
                section_prompt = constraint_violation_prefix + "\n\n" + section_prompt

            messages = [
                LLMMessage(role="system", content=system),
                LLMMessage(role="user", content=section_prompt),
            ]

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                response = loop.run_until_complete(
                    fallback_service.generate_with_fallback(
                        messages,
                        temperature=0.5,
                    )
                )
            finally:
                loop.close()

            # Validate LLM output for prompt leakage
            is_safe, leak_reason = validate_llm_output(response.content)
            if not is_safe:
                logger.error(f"LLM output validation failed for section '{h2_heading}': {leak_reason}")
                # Continue with retry logic - treat as validation failure
                h2_content = ""
                validation_stats["failed_validations"] += 1
                validation_stats["total_retries"] += 1
                if attempt < max_retries - 1:
                    constraint_violation_prefix = "⚠️ Previous response was rejected due to security concerns. Please regenerate the content following the guidelines strictly."
                    continue
                else:
                    raise ValueError(f"LLM output contains potential prompt leakage after {max_retries} attempts: {leak_reason}")

            h2_content = response.content.strip()
            total_prompt_tokens += response.prompt_tokens
            total_completion_tokens += response.completion_tokens

            # Validate section if budget provided
            if h2_budget:
                validation_result = validate_section(
                    content=h2_content,
                    word_budget=(h2_budget.min_words, h2_budget.max_words),
                    section_context=section_context,
                    technical_requirements={
                        "needsDataInputs": section.get("needsTechnicalDetails", False),
                        "needsIntegrations": section.get("needsTechnicalDetails", False),
                        "needsKPIs": section.get("needsTechnicalDetails", False),
                    } if section.get("needsTechnicalDetails") else None
                )

                if validation_result.passed:
                    validation_passed = True
                    validation_stats["passed_validations"] += 1
                    logger.info(f"Section '{h2_heading}' passed validation on attempt {attempt + 1}")
                    break
                else:
                    validation_stats["failed_validations"] += 1
                    validation_stats["total_retries"] += 1

                    section_words = validation_result.metrics.get("word_count", 0)
                    min_allowed = int(h2_budget.min_words * 0.9)  # 10% tolerance
                    max_allowed = int(h2_budget.max_words * 1.1)  # 10% tolerance

                    logger.warning(
                        f"Section '{h2_heading}' failed validation (attempt {attempt + 1}/{max_retries}): "
                        f"{validation_result.issues}"
                    )

                    if attempt < max_retries - 1:
                        # Retry with STRONG constraint emphasis
                        if section_words > max_allowed:
                            overage = section_words - max_allowed
                            constraint_violation_prefix = f"""
🚨 CRITICAL CONSTRAINT VIOLATION 🚨

Your previous section had {section_words} words.
The ABSOLUTE MAXIMUM is {max_allowed} words (you wrote {overage} words over).

THIS SECTION WILL BE REJECTED IF IT EXCEEDS {max_allowed} WORDS.

REQUIRED ACTIONS:
1. Count words as you write
2. Remove redundant explanations
3. Use shorter, more concise sentences
4. Focus ONLY on core message
5. Remove non-essential examples
6. Stop writing immediately when you reach {max_allowed} words

HARD LIMIT: {max_allowed} words. NO EXCEPTIONS.
"""
                        else:
                            # Other validation issues (redundancy, missing elements)
                            constraint_violation_prefix = f"""
🚨 VALIDATION FAILURE 🚨

Your previous section failed validation:
{chr(10).join('- ' + issue for issue in validation_result.issues)}

THIS SECTION WILL BE REJECTED IF IT FAILS VALIDATION AGAIN.

Fix all issues above and regenerate the section.
"""
                        continue
                    else:
                        # REJECT post after max retries (changed from "accepting anyway")
                        error_msg = (
                            f"Section '{h2_heading}' failed validation after {max_retries} attempts. "
                            f"Issues: {', '.join(validation_result.issues)}. "
                            f"Word count: {section_words} (budget: {h2_budget.min_words}-{h2_budget.max_words})"
                        )
                        logger.error(f"[SECTION-VALIDATION] ❌ {error_msg}")

                        # Publish failure event (caller will handle job/post updates)
                        _publish_event_sync(
                            user_id=user_id,
                            job_id=job_id,
                            event_type="job_failed",
                            status="failed",
                            message=f"Section word count exceeded budget after {max_retries} attempts. Please try generating again with shorter sections."
                        )

                        # Raise exception - caller will handle job/post status updates
                        raise ValueError(f"Section generation failed: {error_msg}")
            else:
                # No budget, accept content
                break

        # Store H2 content
        content_blocks.append({
            "heading": h2_heading,
            "level": 2,
            "content": h2_content,
            "wordCount": len(h2_content.split()),
        })
        full_draft_parts.append(h2_content)
        previous_context = h2_content[-500:] if len(h2_content) > 500 else h2_content

        # Extract technical metadata and add to context
        tech_meta = extract_technical_metadata_from_section(h2_content)
        section_context.add_section(h2_heading, h2_content, tech_meta)

        # Draft H3 subsections if present (simplified - no validation for H3s)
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
                custom_instructions=custom_instructions,
                topic=topic,
                source_context=source_context,
            )

            messages = [
                LLMMessage(role="system", content=system),
                LLMMessage(role="user", content=section_prompt),
            ]

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                response = loop.run_until_complete(
                    fallback_service.generate_with_fallback(
                        messages,
                        temperature=0.5,  # APPROVED
                    )
                )
            finally:
                loop.close()

            # Validate LLM output for prompt leakage
            is_safe, leak_reason = validate_llm_output(response.content)
            if not is_safe:
                logger.error(f"LLM output validation failed for H3 '{h3_heading}': {leak_reason}")
                raise ValueError(f"LLM output contains potential prompt leakage: {leak_reason}")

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

    # For framework posts, add the mandatory CTA
    # Framework enforcement is disabled if user provides custom structure or explicit target_length
    if topic and is_framework_topic(topic, custom_instructions, target_length):
        logger.info("[GENERATION] ✅ Adding mandatory CTA for framework post")
        cta_text = "\n\n**Run this framework with one use case this week to avoid 12-month AI failures.**"
        full_draft_parts.append(cta_text)

    full_draft = "\n\n".join(full_draft_parts)
    total_words = sum(block["wordCount"] for block in content_blocks)

    logger.info(
        f"Sections drafted: {len(content_blocks)} blocks, {total_words} words, "
        f"{total_prompt_tokens + total_completion_tokens} tokens, "
        f"Quality stats: {validation_stats['passed_validations']} passed, "
        f"{validation_stats['failed_validations']} failed, {validation_stats['total_retries']} retries"
    )

    return {
        "content_blocks": content_blocks,
        "full_draft": full_draft,
        "tokens": {
            "prompt": total_prompt_tokens,
            "completion": total_completion_tokens,
            "total": total_prompt_tokens + total_completion_tokens,
        },
        "section_context": section_context,
        "validation_stats": validation_stats,
    }


def _generate_metadata(fallback_service, full_draft: str) -> Dict:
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
            fallback_service.generate_with_fallback(
                messages,
                temperature=0.2,  # APPROVED: deterministic for SEO consistency
            )
        )
    finally:
        loop.close()

    # Validate LLM output for prompt leakage
    is_safe, leak_reason = validate_llm_output(response.content)
    if not is_safe:
        logger.error(f"LLM output validation failed for metadata: {leak_reason}")
        raise ValueError(f"LLM output contains potential prompt leakage: {leak_reason}")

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
    required = ["seo_title", "meta_description", "url_slug", "focus_keyword"]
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
    target_length: str | int = "feature",  # Can be int (word count) or str (legacy preset)
    custom_instructions: Optional[str] = None,
    linking_config: Optional[Dict[str, Any]] = None,
    channel: str = "blog",
    include_image_placeholder: bool = False,
    link_attachment: Optional[str] = None,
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
        target_length: Target word count (int) or legacy preset string (snippet/feature/deep-dive/pillar)
        custom_instructions: Optional user-provided specific guidance for content structure, style, or requirements
        linking_config: Optional dict with linking configuration (enableInternalLinking, densities, etc.)
        channel: Content channel (blog, linkedin, facebook) - default: blog
        include_image_placeholder: Add [IMAGE: description] tags for social posts - default: False
        link_attachment: Optional URL to attach as link preview (social only) - default: None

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

    # ========== NORMALIZE TARGET_LENGTH TO WORD COUNT ==========
    # Support both new int (word count) and legacy string (preset) formats
    from app.core.defaults import get_default_word_count

    # NEW: Preserve the original preset string for prompts that need it
    target_length_preset = None  # Will be set if we can determine the preset

    if isinstance(target_length, int):
        # New format: direct word count from API
        target_word_count = target_length

        # Map word count back to preset for prompts (best-effort)
        if target_word_count <= 500:
            target_length_preset = "snippet"
        elif target_word_count <= 1200:
            target_length_preset = "feature"
        elif target_word_count <= 2000:
            target_length_preset = "deep-dive"
        else:
            target_length_preset = "pillar"

        logger.info(f"Using explicit target word count: {target_word_count}, mapped to preset: '{target_length_preset}'")
    elif isinstance(target_length, str):
        # Legacy format: preset string (snippet, feature, etc.)
        target_length_preset = target_length
        target_word_count = get_default_word_count(
            channel=channel,
            target_length=target_length
        )
        logger.info(f"Converted legacy preset '{target_length}' to word count: {target_word_count}")
    else:
        # Fallback to channel default
        target_length_preset = "feature"
        target_word_count = get_default_word_count(channel=channel)
        logger.warning(f"Invalid target_length type: {type(target_length)}, using channel default: {target_word_count}")

    logger.info(
        f"Starting post generation: post={post_id}, job={job_id}, "
        f"topic='{topic}', voice={voice}, target={target_word_count} words, sources={len(source_ids)}"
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

        # ========== PROMPT INJECTION PROTECTION ==========
        # Initialize filter in strict mode to block any injection attempts
        injection_filter = PromptInjectionFilter(strict_mode=True)

        # Sanitize user inputs before using in prompts
        allowed, safe_topic, rejection_reason = injection_filter.filter_input(topic)
        if not allowed:
            error_msg = f"Input validation failed: {rejection_reason}"
            logger.warning(f"Topic blocked by prompt injection filter: job={job_id}")
            _add_job_log(job_id, f"Security: Topic rejected for safety concerns")

            # Mark job as FAILED
            _update_job(job_id, {
                "status": JobStatus.FAILED.value,
                "errorMessage": error_msg,
                "completedAt": datetime.utcnow(),
                "logs": ["Topic blocked due to security validation"]
            })
            _update_post(post_id, {"status": PostStatus.FAILED.value})
            return

        safe_custom_instructions = None
        if custom_instructions:
            allowed, safe_custom_instructions, rejection_reason = injection_filter.filter_input(custom_instructions)
            if not allowed:
                error_msg = f"Input validation failed: {rejection_reason}"
                logger.warning(f"Custom instructions blocked by prompt injection filter: job={job_id}")
                _add_job_log(job_id, f"Security: Instructions rejected for safety concerns")

                # Mark job as FAILED
                _update_job(job_id, {
                    "status": JobStatus.FAILED.value,
                    "errorMessage": error_msg,
                    "completedAt": datetime.utcnow(),
                    "logs": ["Instructions blocked due to security validation"]
                })
                _update_post(post_id, {"status": PostStatus.FAILED.value})
                return

        # Log if any inputs were sanitized or blocked
        if injection_filter.blocked_count > 0 or injection_filter.sanitized_count > 0:
            logger.info(
                f"Prompt injection filter applied: job={job_id}, "
                f"blocked={injection_filter.blocked_count}, "
                f"sanitized={injection_filter.sanitized_count}"
            )
            if injection_filter.sanitized_count > 0:
                _add_job_log(job_id, "Security: Sanitized user input for safety")

        # ========== CIRCUIT BREAKER CHECK ==========
        # Check if OpenAI API is healthy before making expensive API calls
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            redis_client = loop.run_until_complete(get_redis_client())
            circuit_breaker = loop.run_until_complete(get_circuit_breaker(redis_client))
            is_tripped = loop.run_until_complete(circuit_breaker.is_tripped())

            if is_tripped:
                # Circuit breaker is tripped - move to queued state
                logger.warning(
                    f"Circuit breaker TRIPPED - queueing job {job_id} for later processing"
                )

                _update_job(job_id, {
                    "status": JobStatus.QUEUED_FOR_PROCESSING.value,
                    "errorMessage": None,  # Clear any previous errors
                    "logs": [
                        "AI provider is currently experiencing issues.",
                        "Your generation request has been queued and will be processed automatically when service is restored.",
                        f"Queued at: {datetime.utcnow().isoformat()}"
                    ]
                })

                _update_post(post_id, {
                    "status": PostStatus.PENDING.value  # Back to pending
                })

                # Publish SSE event to notify frontend
                loop.run_until_complete(
                    publish_job_event(
                        user_id,
                        job_id,
                        "queued_for_processing",
                        message="AI provider experiencing issues. Your request is queued and will process automatically when restored.",
                        status="queued_for_processing"
                    )
                )

                # DO NOT raise exception - this is a successful outcome
                # Job will be picked up by recovery task
                return
        finally:
            loop.close()

        # Initialize LLM fallback service (multi-provider with automatic failover)
        _add_job_log(job_id, "Initializing AI provider with fallback...")
        fallback_service = get_llm_with_fallback()
        logger.info(f"Fallback service initialized for job {job_id} with chain: {fallback_service.fallback_chain}")

        # ========== INPUT MODERATION: Check before LLM call ==========
        from app.services.moderation_service import get_moderation_service

        moderation_service = get_moderation_service()
        moderation_result = asyncio.run(moderation_service.check_generation_input(
            topic=topic,
            custom_instructions=custom_instructions
        ))

        if moderation_result.decision == "block":
            error_msg = moderation_service.get_user_friendly_error_message(moderation_result)
            logger.warning(f"Input moderation BLOCKED generation: job={job_id}, categories={moderation_result.get_flagged_categories()}")
            _add_job_log(job_id, f"Content policy check: Request blocked")

            # Mark job as FAILED with policy violation
            _update_job(job_id, {
                "status": JobStatus.FAILED.value,
                "errorMessage": error_msg,
                "completedAt": datetime.utcnow(),
                "logs": [f"Generation blocked due to content policy violation"]
            })
            _update_post(post_id, {"status": PostStatus.FAILED.value})

            _publish_event_sync(
                user_id=user_id,
                job_id=job_id,
                event_type="job_failed",
                status="failed",
                error=error_msg
            )

            raise ValueError(f"Content policy violation: {moderation_result.get_flagged_categories()}")

        logger.info(f"Input moderation PASSED: job={job_id}")
        _add_job_log(job_id, "Content policy check: Passed")

        # Load source content (if provided)
        sources = []
        source_context_text = None
        source_tokens_used = None
        source_truncated = False
        source_filenames = []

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

            # Extract RAG context from parsed sources (Sprint 2)
            try:
                logger.info(f"Extracting RAG context for {len(source_ids)} source(s)")
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    source_context = loop.run_until_complete(
                        rag_service.get_source_context(
                            source_ids=source_ids,
                            topic=topic,
                            max_tokens=8000
                        )
                    )
                finally:
                    loop.close()

                source_context_text = source_context["combined_text"]
                source_tokens_used = source_context["token_count"]
                source_truncated = source_context["truncated"]
                source_filenames = source_context.get("source_filenames", [])

                _add_job_log(
                    job_id,
                    f"📄 Loaded {len(source_context['sources'])} source(s) "
                    f"({source_tokens_used} tokens)"
                )

                if source_truncated:
                    _add_job_log(
                        job_id,
                        "⚠ Sources truncated to fit token budget - consider splitting into multiple posts"
                    )

            except Exception as e:
                logger.error(f"RAG service failed: {str(e)}", exc_info=True)
                _add_job_log(job_id, f"⚠ Warning: Could not extract source context - {str(e)}")
                source_context_text = None
        else:
            # Brief-first generation (no sources)
            _add_job_log(job_id, "Generating post from topic only (no source documents)")

        # Track post generation started event
        analytics_service.track(
            user_id=user_id,
            event="post_generation_started",
            properties={
                "job_id": job_id,
                "post_id": post_id,
                "target_word_count": target_word_count,
                "sources_count": len(source_ids),
                "voice": voice,
                "channel": channel,
                "has_custom_instructions": custom_instructions is not None,
                "has_linking": linking_config is not None
            }
        )

        # Stage 0: Detect domain for compliance guardrails
        domain, domain_confidence = detect_content_domain(topic, sources)
        guardrails_metadata = None

        if domain:
            logger.info(f"Detected domain: {domain} (confidence: {domain_confidence:.2f})")
            guardrails_metadata = generate_guardrails_requirements(domain, domain_confidence)
            _add_job_log(job_id, f"⚠ Sensitive domain detected: {domain} - compliance checks will be applied")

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
        outline_result = _generate_outline(
            fallback_service,
            safe_topic,
            sources,
            voice,
            target_length_preset,  # Use preset string for prompt configuration
            core_angle=None,
            custom_instructions=safe_custom_instructions,
            source_context=source_context_text
        )
        outline = outline_result["outline"]
        outline_tokens = outline_result["tokens"]
        provider_used = outline_result["provider"]
        model_used = outline_result["model"]

        # Calculate section budgets after outline generated
        section_headings = [outline["h1"]] + [s["h2"] for s in outline["sections"]]
        section_budgets = calculate_section_budgets(
            target_length=target_length_preset,  # Use preset string for budget lookup
            num_sections=len(section_headings),
            section_headings=section_headings
        )
        logger.info(f"Calculated budgets for {len(section_budgets)} sections")

        # Stage 2: Draft sections with quality controls
        # Progress 10-80% handled inside _generate_sections (with SSE events)
        sections_result = _generate_sections(
            fallback_service,
            outline, sources, voice, job_id, user_id, target_length_preset,  # Use preset string
            section_budgets=section_budgets,
            domain=domain,
            custom_instructions=safe_custom_instructions,
            topic=safe_topic,
            source_context=source_context_text
        )
        content_blocks = sections_result["content_blocks"]
        full_draft = sections_result["full_draft"]
        sections_tokens = sections_result["tokens"]
        section_context = sections_result["section_context"]
        validation_stats = sections_result["validation_stats"]

        # Calculate total_words for later use in link processing
        total_words = sum(block["wordCount"] for block in content_blocks)

        # ═══════════════════════════════════════════════════════════════════
        # CRITICAL: POST-GENERATION CONSTRAINT VALIDATION (Soft Constraints Model)
        # NEW BEHAVIOR:
        # - Word count deviations = WARNINGS (post completes)
        # - Structural issues = HARD FAILURES (post rejected)
        # ═══════════════════════════════════════════════════════════════════
        logger.info("[VALIDATION] Validating total post constraints...")
        is_valid, hard_violations, warnings = validate_total_constraints(
            content_blocks=content_blocks,
            target_length=target_word_count,  # Now using resolved word count
            custom_instructions=custom_instructions,
            topic=topic
        )

        if not is_valid:
            # Post has HARD violations (structural/quality issues) - REJECT and fail
            violation_msg = "Post violated hard constraints:\n  - " + "\n  - ".join(hard_violations)
            logger.error(f"[VALIDATION] ❌ {violation_msg}")

            _publish_event_sync(
                user_id=user_id,
                job_id=job_id,
                event_type="job_failed",
                status="failed",
                message=f"Generated post violated structural constraints. {hard_violations[0]}"
            )
            _update_job(job_id, {
                "status": JobStatus.FAILED,
                "error": violation_msg,
                "progress": 100
            })
            _update_post(post_id, {
                "status": PostStatus.FAILED
            })

            raise ValueError(f"Post generation failed: {violation_msg}")

        # Post passed hard constraints! Continue to save it.
        if warnings:
            logger.warning(
                f"[VALIDATION] ⚠️  Post has {len(warnings)} warning(s) but will complete:\n  - "
                + "\n  - ".join(warnings)
            )
        else:
            logger.info(f"[VALIDATION] ✅ Post passed all constraints with no warnings")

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
        metadata_result = _generate_metadata(fallback_service, full_draft)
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

        # Apply social media formatting if channel is not blog
        if channel != "blog":
            _publish_event_sync(
                user_id=user_id,
                job_id=job_id,
                event_type="job_update",
                status="processing",
                progress=0.92,
                message=f"Formatting content for {channel}..."
            )
            _update_job(job_id, {
                "progress": 92,
                "logs": [f"Formatting content for {channel}..."]
            })

            try:
                final_body_md = _format_for_social_media(
                    content=final_body_md,
                    channel=channel,
                    include_image_placeholder=include_image_placeholder,
                    link_attachment=link_attachment
                )
                _add_job_log(job_id, f"✓ Content formatted for {channel}")
            except Exception as e:
                logger.error(f"Social media formatting failed: {e}", exc_info=True)
                _add_job_log(job_id, f"⚠ Social formatting failed: {str(e)}")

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

        # Stage 5: Calculate quality score
        logger.info("Calculating quality score...")
        post_dict_for_scoring = {
            "content": final_body_md,
            "technicalMetadata": section_context.get_covered_technical_elements(),
            "sectionBudgets": [
                {
                    "sectionIndex": b.section_index,
                    "heading": b.heading,
                    "minWords": b.min_words,
                    "maxWords": b.max_words,
                    "actualWords": next(
                        (cb["wordCount"] for cb in content_blocks if cb["heading"] == b.heading),
                        None
                    )
                }
                for b in section_budgets
            ]
        }

        quality_score = score_post_quality(post_dict_for_scoring, target_length)
        passes_gate = passes_quality_gate(quality_score)

        logger.info(
            f"Quality Score: {quality_score.overall_score:.1f}/100 "
            f"(Length: {quality_score.length_compliance:.1f}, Redundancy: {quality_score.redundancy_score:.1f}, "
            f"Completeness: {quality_score.completeness_score:.1f}, Focus: {quality_score.focus_score:.1f}, "
            f"Actionability: {quality_score.actionability_score:.1f})"
        )

        if not passes_gate:
            _add_job_log(job_id, f"⚠ Quality score {quality_score.overall_score:.1f}/100 below threshold (75)")
            if quality_score.issues:
                for issue in quality_score.issues[:3]:  # Log first 3 issues
                    _add_job_log(job_id, f"  - {issue}")
        else:
            _add_job_log(job_id, f"✓ Quality score: {quality_score.overall_score:.1f}/100")

        # Validate guardrails if domain detected
        if domain and guardrails_metadata:
            compliant, compliance_issues = validate_guardrails_compliance(final_body_md, domain)
            if not compliant:
                _add_job_log(job_id, f"⚠ Compliance issues detected for {domain} domain:")
                for issue in compliance_issues[:2]:
                    _add_job_log(job_id, f"  - {issue}")

        # OUTPUT MODERATION: Check generated content before saving
        output_moderation_result = asyncio.run(moderation_service.check_generation_output(final_body_md))

        if output_moderation_result.decision == "block":
            error_msg = moderation_service.get_user_friendly_error_message(output_moderation_result)
            logger.warning(
                f"Output BLOCKED for user {user_id}, job {job_id}. "
                f"Flagged categories: {output_moderation_result.get_flagged_categories()}"
            )
            _update_job(job_id, {
                "status": "failed",
                "error": error_msg,
                "progress": 0,
            })
            _publish_event_sync(
                user_id=user_id,
                channel=f"job:{job_id}",
                event="job_failed",
                message=error_msg
            )
            raise ValueError(f"Output moderation blocked: {error_msg}")

        logger.info(
            f"Output moderation PASSED for user {user_id}, job {job_id}. "
            f"Decision: {output_moderation_result.decision}"
        )

        # ═══════════════════════════════════════════════════════════════════
        # SEO QUALITY REFINEMENT: Auto-refine if SEO score < 80
        # Runs SEO analysis early, and if the score is below threshold,
        # sends content back to LLM with specific issues to fix.
        # Up to 2 refinement attempts. Keeps the best-scoring version.
        # ═══════════════════════════════════════════════════════════════════
        seo_analysis_result = None  # Will be reused by auto-SEO block later
        seo_target_keyword = None
        seo_suggested_keywords = None

        SEO_QUALITY_THRESHOLD = 80
        MAX_REFINEMENT_ATTEMPTS = 2

        try:
            from app.core.seo_analysis import get_seo_analyzer, extract_keywords_from_title
            from app.prompts import get_refinement_prompt

            post_title = outline["h1"]
            seo_suggested_keywords = extract_keywords_from_title(post_title)
            seo_target_keyword = seo_suggested_keywords[0] if seo_suggested_keywords else post_title

            analyzer = get_seo_analyzer()
            seo_analysis_result = analyzer.analyze(
                content=final_body_md,
                title=post_title,
                target_keyword=seo_target_keyword
            )

            logger.info(
                f"Initial SEO score: {seo_analysis_result.overall_score:.1f}/100 "
                f"(readability: {seo_analysis_result.readability_score:.1f}, "
                f"keywords: {seo_analysis_result.keyword_score:.1f}, "
                f"density: {seo_analysis_result.keyword_density:.2f}%)"
            )

            if seo_analysis_result.overall_score < SEO_QUALITY_THRESHOLD:
                _add_job_log(
                    job_id,
                    f"⚠ SEO score {seo_analysis_result.overall_score:.0f}/100 below threshold ({SEO_QUALITY_THRESHOLD}). "
                    f"Starting auto-refinement..."
                )

                best_score = seo_analysis_result.overall_score
                best_content = final_body_md
                best_analysis = seo_analysis_result

                for attempt in range(1, MAX_REFINEMENT_ATTEMPTS + 1):
                    logger.info(f"SEO refinement attempt {attempt}/{MAX_REFINEMENT_ATTEMPTS}...")

                    _publish_event_sync(
                        user_id=user_id,
                        job_id=job_id,
                        event_type="job_update",
                        status="processing",
                        progress=0.92 + (attempt * 0.01),
                        message=f"Refining content for SEO quality (attempt {attempt}/{MAX_REFINEMENT_ATTEMPTS})..."
                    )
                    _update_job(job_id, {
                        "progress": 92 + attempt,
                        "logs": [f"Refining for SEO quality (attempt {attempt}/{MAX_REFINEMENT_ATTEMPTS})..."]
                    })

                    # Build targeted refinement prompt from specific issues
                    refinement_prompt = get_refinement_prompt(
                        content=best_content,
                        title=post_title,
                        target_keyword=seo_target_keyword,
                        overall_score=best_analysis.overall_score,
                        readability_score=best_analysis.readability_score,
                        keyword_score=best_analysis.keyword_score,
                        keyword_density=best_analysis.keyword_density,
                        reading_level=best_analysis.reading_level,
                        recommendations=best_analysis.recommendations,
                        warnings=best_analysis.warnings,
                        voice=voice,
                    )

                    system = get_system_prompt()
                    messages = [
                        LLMMessage(role="system", content=system),
                        LLMMessage(role="user", content=refinement_prompt),
                    ]

                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    try:
                        refinement_response = loop.run_until_complete(
                            fallback_service.generate_with_fallback(
                                messages,
                                temperature=0.3,  # Low temperature for precise refinement
                            )
                        )
                    finally:
                        loop.close()

                    refined_content = refinement_response.content.strip()

                    # Strip code fences if LLM wrapped the response
                    if refined_content.startswith("```markdown"):
                        refined_content = refined_content[len("```markdown"):].strip()
                    if refined_content.startswith("```"):
                        refined_content = refined_content[3:].strip()
                    if refined_content.endswith("```"):
                        refined_content = refined_content[:-3].strip()

                    # Track refinement tokens
                    total_prompt_tokens += refinement_response.prompt_tokens
                    total_completion_tokens += refinement_response.completion_tokens

                    # Re-analyze the refined content
                    refined_analysis = analyzer.analyze(
                        content=refined_content,
                        title=post_title,
                        target_keyword=seo_target_keyword
                    )

                    logger.info(
                        f"Refinement attempt {attempt} score: {refined_analysis.overall_score:.1f}/100 "
                        f"(was {best_score:.1f})"
                    )

                    # Keep the better version
                    if refined_analysis.overall_score > best_score:
                        best_score = refined_analysis.overall_score
                        best_content = refined_content
                        best_analysis = refined_analysis
                        _add_job_log(
                            job_id,
                            f"✓ Refinement {attempt}: SEO score improved to {best_score:.0f}/100"
                        )
                    else:
                        _add_job_log(
                            job_id,
                            f"⚠ Refinement {attempt}: No improvement ({refined_analysis.overall_score:.0f}/100). Keeping previous version."
                        )

                    # Stop early if we've crossed the threshold
                    if best_score >= SEO_QUALITY_THRESHOLD:
                        logger.info(f"SEO score {best_score:.1f} meets threshold. Stopping refinement.")
                        break

                # Apply the best refined version if it improved
                if best_content != final_body_md:
                    final_body_md = best_content
                    seo_analysis_result = best_analysis

                    # Rebuild content_blocks from refined markdown
                    # Parse sections by headings
                    import re
                    refined_blocks = []
                    lines = final_body_md.split('\n')
                    current_heading = outline["h1"]
                    current_level = 1
                    current_lines = []

                    for line in lines:
                        heading_match = re.match(r'^(#{1,3})\s+(.+)$', line)
                        if heading_match:
                            # Save previous block
                            if current_lines:
                                block_content = '\n'.join(current_lines).strip()
                                refined_blocks.append({
                                    "heading": current_heading,
                                    "level": current_level,
                                    "content": block_content,
                                    "wordCount": len(block_content.split()),
                                })
                                current_lines = []
                            current_level = len(heading_match.group(1))
                            current_heading = heading_match.group(2).strip()
                        else:
                            current_lines.append(line)

                    # Save last block
                    if current_lines:
                        block_content = '\n'.join(current_lines).strip()
                        refined_blocks.append({
                            "heading": current_heading,
                            "level": current_level,
                            "content": block_content,
                            "wordCount": len(block_content.split()),
                        })

                    if refined_blocks:
                        content_blocks = refined_blocks
                        total_words = sum(b["wordCount"] for b in content_blocks)

                    logger.info(
                        f"SEO refinement complete: {seo_analysis_result.overall_score:.1f}/100 "
                        f"(improved from initial score). Words: {total_words}"
                    )
                else:
                    logger.info("No refinement improvement. Keeping original content.")

        except Exception as e:
            # Don't fail generation if SEO refinement fails — it's an enhancement
            logger.error(f"SEO refinement failed for post {post_id}: {e}", exc_info=True)
            _add_job_log(job_id, f"⚠ SEO refinement skipped: {str(e)[:100]}")

        # ═══════════════════════════════════════════════════════════════════
        # [NEEDS_INPUT] DETECTION (Sprint 2 - Source-Grounded Generation)
        # ═══════════════════════════════════════════════════════════════════
        needs_input_markers = []
        detected_status = PostStatus.GENERATED.value  # Default status

        if source_context_text:  # Only check if sources were provided
            try:
                markers = rag_service.parse_needs_input_markers(final_body_md)

                if markers:
                    logger.info(f"Detected {len(markers)} [NEEDS_INPUT] marker(s)")
                    _add_job_log(job_id, f"⚠ Detected {len(markers)} section(s) needing additional input")

                    # Convert markers to NeedsInputMarker format
                    for marker in markers:
                        section_heading = rag_service.extract_section_from_location(
                            final_body_md,
                            marker["location"]
                        )

                        needs_input_markers.append({
                            "section": section_heading,
                            "reason": marker["reason"],
                            "location": marker["location"],
                            "markerText": marker["marker_text"],
                            "detectedAt": datetime.utcnow(),
                            "resolved": False,
                            "resolvedAt": None,
                            "resolvedBy": None
                        })

                    # Set status to REVIEW if markers detected
                    detected_status = PostStatus.REVIEW.value
                    _add_job_log(
                        job_id,
                        f"Status set to REVIEW - user input needed for {len(markers)} section(s)"
                    )
            except Exception as e:
                logger.error(f"[NEEDS_INPUT] detection failed: {str(e)}", exc_info=True)
                _add_job_log(job_id, f"⚠ Warning: Could not detect [NEEDS_INPUT] markers - {str(e)}")

        # Recalculate token totals and cost (may have changed from SEO refinement)
        total_tokens = total_prompt_tokens + total_completion_tokens
        estimated_cost = (
            (total_prompt_tokens / 1_000_000) * 5.0 +
            (total_completion_tokens / 1_000_000) * 15.0
        )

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
            "status": detected_status,  # GENERATED or REVIEW if markers detected
            "title": outline["h1"],
            "slug": metadata_result["url_slug"],
            "bodyMd": final_body_md,  # Use linked content if available
            "wordCount": total_words,
            "contentBlocks": content_blocks,
            "needsInput": needs_input_markers,  # Sprint 2: [NEEDS_INPUT] markers
            "sourceTokensUsed": source_tokens_used,  # Sprint 2: RAG token usage
            "sourceTruncated": source_truncated,  # Sprint 2: Whether sources were truncated
            "sourceGrounded": bool(source_ids and len(source_ids) > 0),  # S3-01: True if sources provided, False if brief-first
            "generationWarnings": warnings if warnings else [],  # NEW: Soft constraint warnings
            "seoMetadata": {
                "seoTitle": metadata_result["seo_title"],
                "metaDescription": metadata_result["meta_description"],
                "urlSlug": metadata_result["url_slug"],
                "focusKeyword": metadata_result.get("focus_keyword", ""),
            },
            "aiProviderDetails": {
                "provider": provider_used,  # Dynamic based on which provider succeeded
                "model": model_used,  # Model used by successful provider
                "promptVersion": get_active_version(),
                "totalTokens": total_tokens,
                "promptTokens": total_prompt_tokens,
                "completionTokens": total_completion_tokens,
                "generationTimeSeconds": generation_time,
                "estimatedCostUsd": estimated_cost,
            },
            "qualityScore": {
                "overallScore": quality_score.overall_score,
                "lengthCompliance": quality_score.length_compliance,
                "redundancyScore": quality_score.redundancy_score,
                "completenessScore": quality_score.completeness_score,
                "focusScore": quality_score.focus_score,
                "actionabilityScore": quality_score.actionability_score,
                "issues": quality_score.issues,
            },
            "sectionBudgets": [
                {
                    "sectionIndex": b.section_index,
                    "heading": b.heading,
                    "minWords": b.min_words,
                    "maxWords": b.max_words,
                    "actualWords": next(
                        (cb["wordCount"] for cb in content_blocks if cb["heading"] == b.heading),
                        None
                    )
                }
                for b in section_budgets
            ],
            "validationStats": validation_stats,
        }

        # Add guardrails metadata if domain detected
        if guardrails_metadata:
            post_update["guardrailsMetadata"] = {
                "dataPrivacyNotes": guardrails_metadata["dataPrivacyNotes"],
                "complianceRequirements": guardrails_metadata["complianceRequirements"],
                "humanReviewRequired": guardrails_metadata["humanReviewRequired"],
                "auditTrailNotes": guardrails_metadata["auditTrailNotes"],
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

        # ========== USAGE TRACKING: Record word count ==========
        # Note: Word-based usage tracking is now handled via usage_service.record_usage()
        # after successful generation (see the record_usage call further below)

        # ========== AUTO-RUN SEO ANALYSIS: Zero-friction UX ==========
        # Reuse pre-computed analysis from refinement loop if available,
        # otherwise run fresh analysis.
        try:
            if seo_analysis_result is None:
                from app.core.seo_analysis import get_seo_analyzer, extract_keywords_from_title

                logger.info(f"Auto-running SEO analysis for post {post_id}...")

                post_title = outline["h1"]
                seo_suggested_keywords = extract_keywords_from_title(post_title)
                seo_target_keyword = seo_suggested_keywords[0] if seo_suggested_keywords else post_title

                analyzer = get_seo_analyzer()
                seo_analysis_result = analyzer.analyze(
                    content=final_body_md,
                    title=post_title,
                    target_keyword=seo_target_keyword
                )
            else:
                logger.info(f"Using pre-computed SEO analysis (score: {seo_analysis_result.overall_score:.1f}/100)")

            # Store analysis with suggested keywords for user refinement
            seo_data = {
                "internalSeoAnalysis": {
                    **seo_analysis_result.to_dict(),
                    "targetKeyword": seo_target_keyword,
                    "analyzedAt": datetime.utcnow().isoformat(),
                    "suggestedKeywords": seo_suggested_keywords or [],
                    "autoGenerated": True,
                },
            }

            _update_post(post_id, seo_data)
            logger.info(f"✓ SEO analysis saved (score: {seo_analysis_result.overall_score}/100)")

        except Exception as e:
            # Don't fail generation if SEO analysis fails - it's a bonus feature
            logger.error(f"Auto SEO analysis failed for post {post_id}: {e}")
            # Continue to completion event

        # ========== COMPLETION: Publish final event ==========
        # Record success with circuit breaker
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            redis_client = loop.run_until_complete(get_redis_client())
            circuit_breaker = loop.run_until_complete(get_circuit_breaker(redis_client))
            loop.run_until_complete(circuit_breaker.record_success())
        except Exception as breaker_error:
            # Don't fail the task if breaker recording fails
            logger.warning(f"Failed to record success with circuit breaker: {breaker_error}")
        finally:
            loop.close()

        # ========== CONCURRENCY: Release job slot on success ==========
        try:
            released = release_job_slot_sync(user_id, job_id)
            if released:
                logger.info(f"Released concurrency slot for completed job {job_id}")
            else:
                logger.warning(f"Failed to release concurrency slot for job {job_id}")
        except Exception as slot_error:
            logger.error(f"Error releasing slot for job {job_id}: {slot_error}")

        # ========== USAGE TRACKING: Record word count for billing ==========
        try:
            from app.services.usage_service import usage_service

            # Get organization_id from post if it exists
            organization_id = None
            try:
                post_doc = db.posts.find_one({"_id": ObjectId(post_id)})
                if post_doc and post_doc.get("organization_id"):
                    organization_id = str(post_doc["organization_id"])
            except Exception as e:
                logger.warning(f"Could not retrieve organization_id from post: {e}")

            # Use synchronous version for Celery tasks
            usage_recorded = usage_service.record_usage_sync(
                user_id=user_id,
                word_count=total_words,
                action="post_generated",
                resource_type="blog_post",
                resource_id=post_id,
                organization_id=organization_id
            )
            if usage_recorded:
                logger.info(f"✓ Recorded {total_words} characters usage for user {user_id}" +
                           (f" (org: {organization_id})" if organization_id else ""))
            else:
                logger.warning(f"Failed to record usage for user {user_id}")
        except Exception as usage_error:
            # Don't fail the task if usage recording fails
            logger.error(f"Error recording usage for job {job_id}: {usage_error}")

        _publish_event_sync(
            user_id=user_id,
            job_id=job_id,
            event_type="job_complete",
            status="completed",
            progress=1.0,
            message=f"✓ Post generated! {total_words} words in {generation_time:.1f}s",
            post_id=post_id
        )

        # Track post generation success event
        analytics_service.track(
            user_id=user_id,
            event="post_generated",
            properties={
                "job_id": job_id,
                "post_id": post_id,
                "word_count": total_words,
                "duration_seconds": generation_time,
                "target_word_count": target_word_count,
                "sources_count": len(source_ids),
                "voice": voice,
                "channel": channel,
                "tokens_used": total_tokens,
                "estimated_cost": estimated_cost,
                "h2_count": len(outline.get("sections", [])),
                "has_seo_analysis": True  # Auto-generated
            }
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

    except LLMRateLimitError as e:
        # ═══════════════════════════════════════════════════════════════════
        # INTELLIGENT RATE LIMIT HANDLING (Celery-Native Retry)
        #
        # When OpenAI rate limit is hit, we DON'T fail the task.
        # Instead, we use Celery's retry mechanism to:
        # 1. Put the task back in the queue with a delay
        # 2. Free up this worker to process other tasks immediately
        # 3. Automatically stagger API calls without reducing concurrency
        #
        # This is production-grade, scalable, and self-healing.
        # ═══════════════════════════════════════════════════════════════════
        retry_count = self.request.retries
        max_rate_limit_retries = 10  # Higher limit for rate limits vs general errors

        # Calculate exponential backoff with jitter
        # Start at 10s, double each time, max 120s
        base_delay = min(10 * (2 ** retry_count), 120)
        import random
        jitter = random.uniform(0, 5)  # Add 0-5s jitter to prevent thundering herd
        countdown = base_delay + jitter

        logger.warning(
            f"[RATE LIMIT] OpenAI rate limit hit for job {job_id} "
            f"(attempt {retry_count + 1}/{max_rate_limit_retries}). "
            f"Retrying in {countdown:.1f}s. Worker freed to process other tasks."
        )

        _add_job_log(
            job_id,
            f"⏳ API rate limit reached. Automatically retrying in {int(countdown)}s... "
            f"(attempt {retry_count + 1}/{max_rate_limit_retries})"
        )

        # Update status to RETRYING to distinguish from actively running tasks
        _update_post(post_id, {"status": PostStatus.RETRYING.value})
        _update_job(job_id, {"status": JobStatus.RETRYING.value})

        # Record with circuit breaker for monitoring
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            redis_client = loop.run_until_complete(get_redis_client())
            circuit_breaker = loop.run_until_complete(get_circuit_breaker(redis_client))
            loop.run_until_complete(circuit_breaker.record_failure())
        except Exception as breaker_error:
            logger.warning(f"Failed to record rate limit with circuit breaker: {breaker_error}")
        finally:
            loop.close()

        if retry_count < max_rate_limit_retries:
            # Retry with exponential backoff - worker is immediately freed
            raise self.retry(exc=e, countdown=countdown, max_retries=max_rate_limit_retries)
        else:
            # Even rate limits have limits - fail after 10 attempts
            error_msg = f"Rate limit exceeded after {max_rate_limit_retries} retry attempts"
            logger.error(f"[RATE LIMIT] {error_msg} for job {job_id}")

            _update_post(post_id, {"status": PostStatus.FAILED.value})
            _update_job(job_id, {
                "status": JobStatus.FAILED.value,
                "errorMessage": error_msg,
                "errorType": "retriable",  # Still retriable, just exhausted auto-retries
                "completedAt": datetime.utcnow(),
                "logs": [f"✗ {error_msg}"]
            })

            _update_bulk_job_status_if_needed(job_id, "retriable")

            # Release slot and refund quota
            try:
                released = release_job_slot_sync(user_id, job_id)
                if released:
                    logger.info(f"Released concurrency slot for rate-limited job {job_id}")
            except Exception as slot_error:
                logger.error(f"Error releasing slot: {slot_error}")

            try:
                refund_quota_for_failed_post(user_id, job_id)
            except Exception as refund_error:
                logger.error(f"Error refunding quota: {refund_error}")

            return {
                "post_id": post_id,
                "status": "error",
                "error": error_msg
            }

    except LLMInsufficientDataError as e:
        # Source content insufficient - NOT retryable
        logger.warning(f"Insufficient source content: {str(e)}")

        error_msg = (
            "Source content is insufficient for post generation. "
            "Please add more sources or provide additional context."
        )

        # Categorize error (always permanent for insufficient data)
        error_type = "permanent"

        _update_post(post_id, {"status": PostStatus.FAILED.value})
        _update_job(job_id, {
            "status": JobStatus.FAILED.value,
            "errorMessage": error_msg,
            "errorType": error_type,
            "completedAt": datetime.utcnow(),
            "logs": [f"✗ {error_msg}"]
        })

        # Update bulk job postsStatus if this is a bulk generation retry
        _update_bulk_job_status_if_needed(job_id, error_type)

        # ========== CONCURRENCY: Release job slot on failure ==========
        try:
            released = release_job_slot_sync(user_id, job_id)
            if released:
                logger.info(f"Released concurrency slot for failed job {job_id}")
            else:
                logger.warning(f"Failed to release concurrency slot for job {job_id}")
        except Exception as slot_error:
            logger.error(f"Error releasing slot for job {job_id}: {slot_error}")

        # ========== FAILURE: Publish error event ==========
        _publish_event_sync(
            user_id=user_id,
            job_id=job_id,
            event_type="job_failed",
            status="failed",
            error=error_msg
        )

        # Track post generation failure
        analytics_service.track(
            user_id=user_id,
            event="post_generation_failed",
            properties={
                "job_id": job_id,
                "post_id": post_id,
                "error_type": "insufficient_sources",
                "error_message": error_msg,
                "sources_count": len(source_ids),
                "voice": voice,
                "channel": channel,
                "target_word_count": target_word_count
            }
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

        # Categorize error (always permanent for validation errors)
        error_type = "permanent"

        _update_post(post_id, {"status": PostStatus.FAILED.value})
        _update_job(job_id, {
            "status": JobStatus.FAILED.value,
            "errorMessage": error_msg,
            "errorType": error_type,
            "completedAt": datetime.utcnow(),
            "logs": [f"✗ {error_msg}"]
        })

        # Update bulk job postsStatus if this is a bulk generation retry
        _update_bulk_job_status_if_needed(job_id, error_type)

        # ========== CONCURRENCY: Release job slot on failure ==========
        try:
            released = release_job_slot_sync(user_id, job_id)
            if released:
                logger.info(f"Released concurrency slot for failed job {job_id}")
            else:
                logger.warning(f"Failed to release concurrency slot for job {job_id}")
        except Exception as slot_error:
            logger.error(f"Error releasing slot for job {job_id}: {slot_error}")

        # ========== FAILURE: Publish error event ==========
        _publish_event_sync(
            user_id=user_id,
            job_id=job_id,
            event_type="job_failed",
            status="failed",
            error=str(e)
        )

        # Track post generation failure
        analytics_service.track(
            user_id=user_id,
            event="post_generation_failed",
            properties={
                "job_id": job_id,
                "post_id": post_id,
                "error_type": "validation_error",
                "error_message": str(e),
                "sources_count": len(source_ids),
                "voice": voice,
                "channel": channel,
                "target_word_count": target_word_count
            }
        )

        return {
            "post_id": post_id,
            "status": "validation_error",
            "error": str(e),
        }

    except Exception as e:
        # Unexpected errors - retry up to 2 times
        logger.error(f"Generation error (attempt {self.request.retries + 1}/3): {str(e)}")

        # Record failure with circuit breaker if it's an LLM error (NOT rate limits - handled above)
        if isinstance(e, LLMProviderError):
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                redis_client = loop.run_until_complete(get_redis_client())
                circuit_breaker = loop.run_until_complete(get_circuit_breaker(redis_client))
                loop.run_until_complete(circuit_breaker.record_failure())
            except Exception as breaker_error:
                logger.warning(f"Failed to record failure with circuit breaker: {breaker_error}")
            finally:
                loop.close()

        if self.request.retries < 2:
            # Retry after delay
            _add_job_log(
                job_id,
                f"Error occurred, retrying in 60 seconds... (attempt {self.request.retries + 2}/3)"
            )

            # Update status to RETRYING
            _update_post(post_id, {"status": PostStatus.RETRYING.value})
            _update_job(job_id, {"status": JobStatus.RETRYING.value})

            raise self.retry(exc=e, countdown=60)
        else:
            # Max retries exceeded, mark as FAILED
            error_msg = f"Generation failed after 3 attempts: {str(e)}"

            # Categorize error to determine if retriable
            error_code = None
            if hasattr(e, 'status_code'):
                error_code = e.status_code
            elif hasattr(e, 'code'):
                error_code = e.code

            error_type = categorize_error(
                error_message=str(e),
                error_code=error_code,
                error_type=type(e).__name__
            )

            logger.info(f"Error categorized as: {error_type} for job {job_id}")

            _update_post(post_id, {"status": PostStatus.FAILED.value})
            _update_job(job_id, {
                "status": JobStatus.FAILED.value,
                "errorMessage": error_msg,
                "errorType": error_type,
                "completedAt": datetime.utcnow(),
                "logs": [f"✗ {error_msg}"]
            })

            # Update bulk job postsStatus if this is a bulk generation retry
            _update_bulk_job_status_if_needed(job_id, error_type)

            # ========== CONCURRENCY: Release job slot on failure ==========
            try:
                released = release_job_slot_sync(user_id, job_id)
                if released:
                    logger.info(f"Released concurrency slot for failed job {job_id}")
                else:
                    logger.warning(f"Failed to release concurrency slot for job {job_id}")
            except Exception as slot_error:
                logger.error(f"Error releasing slot for job {job_id}: {slot_error}")

            # Refund quota for retriable errors
            if error_type == "retriable":
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    try:
                        db = _get_mongo_db()
                        refund_success = loop.run_until_complete(
                            refund_quota_for_failed_post(db, user_id, 1, error_msg)
                        )
                        if refund_success:
                            logger.info(f"✓ Refunded 1 quota credit for retriable failure: job {job_id}")
                        else:
                            logger.warning(f"Failed to refund quota for job {job_id}")
                    finally:
                        loop.close()
                except Exception as refund_error:
                    logger.error(f"Error during quota refund for job {job_id}: {refund_error}")

            # ========== FAILURE: Publish error event ==========
            _publish_event_sync(
                user_id=user_id,
                job_id=job_id,
                event_type="job_failed",
                status="failed",
                error=str(e)
            )

            # Track post generation failure
            analytics_service.track(
                user_id=user_id,
                event="post_generation_failed",
                properties={
                    "job_id": job_id,
                    "post_id": post_id,
                    "error_type": error_type,
                    "error_message": str(e),
                    "retry_count": self.request.retries,
                    "sources_count": len(source_ids),
                    "voice": voice,
                    "channel": channel,
                    "target_word_count": target_word_count
                }
            )

            return {
                "post_id": post_id,
                "status": "error",
                "error": str(e),
            }


@celery_app.task(name="recover_queued_jobs")
def recover_queued_jobs():
    """
    Celery Beat task to automatically recover queued jobs.

    Runs every 5 minutes. Checks if circuit breaker is OPEN,
    and if so, re-enqueues all QUEUED_FOR_PROCESSING jobs.
    """
    logger.info("🔄 Running queued job recovery task...")

    # Check circuit breaker status
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        redis_client = loop.run_until_complete(get_redis_client())
        circuit_breaker = loop.run_until_complete(get_circuit_breaker(redis_client))
        is_tripped = loop.run_until_complete(circuit_breaker.is_tripped())

        if is_tripped:
            logger.info("Circuit breaker still TRIPPED - skipping recovery")
            return

        logger.info("✅ Circuit breaker is OPEN - recovering queued jobs...")
    finally:
        loop.close()

    # Find all queued jobs
    db = _get_mongo_db()
    queued_jobs = db.jobs.find({
        "status": JobStatus.QUEUED_FOR_PROCESSING.value
    })

    recovered_count = 0

    for job_doc in queued_jobs:
        try:
            job_id = str(job_doc["_id"])

            # Get post to extract generation parameters
            post_id = job_doc.get("resultPostIds", [])[0] if job_doc.get("resultPostIds") else None
            if not post_id:
                logger.warning(f"Job {job_id} has no post ID - skipping")
                continue

            post_doc = db.posts.find_one({"_id": ObjectId(post_id)})
            if not post_doc:
                logger.warning(f"Post {post_id} not found for job {job_id} - skipping")
                continue

            # Extract parameters from post's generationConfig
            gen_config = post_doc.get("generationConfig", {})

            # Re-enqueue the generation task
            task = generate_post.apply_async(
                args=[
                    post_id,
                    job_id,
                    str(job_doc["userId"]),
                    gen_config.get("sourceIds", []),
                    gen_config.get("topic", ""),
                    gen_config.get("voice", "Professional"),
                    gen_config.get("targetLength", "feature"),
                    gen_config.get("customInstructions"),
                    gen_config.get("linkingConfig"),
                    gen_config.get("channel", "blog"),
                    gen_config.get("includeImagePlaceholder", False),
                    gen_config.get("linkAttachment"),
                ],
                queue="generation",
            )

            # Update job status back to PENDING
            db.jobs.update_one(
                {"_id": job_doc["_id"]},
                {
                    "$set": {
                        "status": JobStatus.PENDING.value,
                        "celeryTaskId": task.id,
                        "updatedAt": datetime.utcnow()
                    },
                    "$push": {
                        "logs": f"✅ Service restored - resuming generation at {datetime.utcnow().isoformat()}"
                    }
                }
            )

            logger.info(f"✅ Recovered job {job_id} - new task {task.id}")
            recovered_count += 1

        except Exception as e:
            logger.error(f"Failed to recover job {job_id}: {e}")

    logger.info(f"🎉 Recovered {recovered_count} queued jobs")
