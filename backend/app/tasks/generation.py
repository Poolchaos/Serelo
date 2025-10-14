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
    core_angle: Optional[str] = None,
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
    outline_prompt = get_outline_prompt(topic, sources, voice, target_length, core_angle)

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
    section_budgets: Optional[List] = None,
    domain: Optional[str] = None,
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
        max_retries = 3
        h2_content = None
        validation_passed = False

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
                        temperature=0.5,
                    )
                )
            finally:
                loop.close()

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
                    logger.warning(
                        f"Section '{h2_heading}' failed validation (attempt {attempt + 1}/{max_retries}): "
                        f"{validation_result.issues}"
                    )

                    if attempt < max_retries - 1:
                        # Retry with stricter prompt
                        continue
                    else:
                        # Accept content after max retries
                        logger.error(f"Section '{h2_heading}' failed validation after {max_retries} attempts, accepting anyway")
                        break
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
        outline_result = _generate_outline(provider, topic, sources, voice, target_length, core_angle=None)
        outline = outline_result["outline"]
        outline_tokens = outline_result["tokens"]

        # Calculate section budgets after outline generated
        section_headings = [outline["h1"]] + [s["h2"] for s in outline["sections"]]
        section_budgets = calculate_section_budgets(
            target_length=target_length,
            num_sections=len(section_headings),
            headings=section_headings
        )
        logger.info(f"Calculated budgets for {len(section_budgets)} sections")

        # Stage 2: Draft sections with quality controls
        # Progress 10-80% handled inside _generate_sections (with SSE events)
        sections_result = _generate_sections(
            provider, outline, sources, voice, job_id, user_id, target_length,
            section_budgets=section_budgets,
            domain=domain
        )
        content_blocks = sections_result["content_blocks"]
        full_draft = sections_result["full_draft"]
        sections_tokens = sections_result["tokens"]
        section_context = sections_result["section_context"]
        validation_stats = sections_result["validation_stats"]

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
