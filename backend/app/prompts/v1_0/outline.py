# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Outline generation prompt - Stage 1 of the generation pipeline.

Creates the structural skeleton (H1, H2s, optional H3s) that guides section drafting.
"""

import logging
from .gold_standard import is_framework_topic, get_framework_specific_instructions

logger = logging.getLogger(__name__)


def get_outline_prompt(
    topic: str,
    sources: list[dict],
    voice: str,
    target_length: str = "feature",
    core_angle: str | None = None,
    custom_instructions: str | None = None,
    source_context: str | None = None,
) -> str:
    """
    Generate prompt for Stage 1: Outline generation.

    Enforces strict JSON-only output with no markdown fences.
    Now includes section budgets and focus requirements.

    Args:
        topic: Main topic/title
        sources: Source materials (if any)
        voice: Voice preset
        target_length: Target length preset
        core_angle: Specific angle to focus on (optional)
        custom_instructions: User-provided specific guidance (optional)
        source_context: RAG-extracted source content (Sprint 2)
    """
    # Map target length to section count
    length_config = {
        "snippet": {"sections": "2-3", "words_per_section": "150-200", "total_words": "300-500"},
        "feature": {"sections": "4-5", "words_per_section": "180-250", "total_words": "800-1200"},
        "deep-dive": {"sections": "5-7", "words_per_section": "250-300", "total_words": "1500-2000"},
        "pillar": {"sections": "7-10", "words_per_section": "300-350", "total_words": "2500-3500"},
    }
    config = length_config.get(target_length, length_config["feature"])

    # Detect if this is a framework-style post
    # Framework enforcement is disabled if user provides custom structure in Additional Instructions
    # OR if user explicitly specifies target_length (respect user's choice)
    is_framework = is_framework_topic(topic, custom_instructions, target_length)

    # DIAGNOSTIC LOGGING
    logger.info(f"[OUTLINE] Framework detection for topic '{topic}': {is_framework}, target_length='{target_length}'")
    if custom_instructions and not is_framework:
        logger.info(f"[OUTLINE] Framework detection disabled - user provided custom structure")
    if target_length and not is_framework:
        logger.info(f"[OUTLINE] Framework detection disabled - user specified target_length='{target_length}'")

    # Add framework-specific instructions if detected
    framework_instructions = ""
    framework_config_override = {}
    if is_framework:
        logger.info("[OUTLINE] ✅ INJECTING ZERO-DEVIATION CONTRACT into outline prompt")
        # Override config for framework posts
        framework_config_override = {
            "sections": 5,
            "words_per_section": 100,  # 5 stages * 100 words = 500 words total
            "total_words": 500
        }
        framework_instructions = f"""
═══════════════════════════════════════════════════════════════════════════
INSTRUCTION: ZERO-DEVIATION CONTRACT — FRAMEWORK POST (STRICT ENFORCEMENT)
THIS IS AN INSTRUCTION BLOCK. DO NOT COPY THIS HEADING INTO YOUR OUTPUT.
DO NOT USE EMOJIS IN YOUR OUTPUT UNLESS SPECIFICALLY REQUESTED.
═══════════════════════════════════════════════════════════════════════════

YOU ARE GENERATING AN EXECUTIVE FRAMEWORK POST.

MANDATORY OUTPUT STRUCTURE (NOTHING ELSE):
{{
  "h1": "Title (50-70 chars, NO EMOJIS)",
  "coreAngle": "Brief angle description",
  "sections": [
    {{"h2": "Stage 1 — Use Case Selection", "h3s": [], "needsTechnicalDetails": false}},
    {{"h2": "Stage 2 — Data Access & Integration", "h3s": [], "needsTechnicalDetails": false}},
    {{"h2": "Stage 3 — Pilot Build or Configure", "h3s": [], "needsTechnicalDetails": false}},
    {{"h2": "Stage 4 — Deploy + Monitor", "h3s": [], "needsTechnicalDetails": false}},
    {{"h2": "Stage 5 — Scale Decision", "h3s": [], "needsTechnicalDetails": false}}
  ]
}}

CRITICAL: sections array MUST have EXACTLY 5 objects. NO MORE. NO LESS.
CRITICAL: ALL h3s arrays MUST be empty []. NO SUBSECTIONS ALLOWED.
CRITICAL: ALL needsTechnicalDetails MUST be false.
CRITICAL: DO NOT USE EMOJIS unless user explicitly requests them in Additional Instructions.

IF YOU RETURN MORE THAN 5 SECTIONS, YOUR OUTPUT WILL BE REJECTED.
IF YOU ADD ANY H3 SUBSECTIONS, YOUR OUTPUT WILL BE REJECTED.
IF YOU ADD SECTIONS LIKE "KPI Alignment", "Data Availability", "FHIR/HL7", "Claims Feeds", "Model Setup", "Workflow Fit", "Real-Time Feedback", "Audit Trail", "ROI Analysis", "Change Management", "Governance" — YOUR OUTPUT WILL BE REJECTED.

THE 5 STAGES ARE THE ENTIRE BODY. NOTHING ELSE.

{get_framework_specific_instructions()}

═══════════════════════════════════════════════════════════════════════════
"""

    # Use framework config override if available
    effective_config = {**config, **framework_config_override}

    # Voice-specific outline guidance
    voice_outline_guidance = {
        "Professional": "Structure: Problem → Analysis → Solution. Use formal headings. Include executive summary section.",
        "Casual": "Structure: Hook → Story → Insights. Use conversational, question-based headings where appropriate.",
        "Witty": "Structure: Creative hook → Clever breakdowns. Use playful headings with wordplay or pop culture references.",
        "Technical": "Structure: Overview → Deep Dive → Implementation. Use precise, technical headings. Include architecture/setup sections.",
        "Gen Z": "Structure: Hook → Quick insights → Action steps. Headings should be short, punchy, use current language.",
        "Academic": "Structure: Thesis → Literature Review → Analysis → Conclusion. Headings should follow scholarly conventions.",
        "Corporate": "Structure: Executive Summary → Strategic Analysis → ROI/Impact. Headings should emphasize business outcomes.",
        "Storytelling": "Structure: Setup → Conflict → Resolution. Headings should follow narrative progression, create suspense.",
        "Humorous": "Structure: Setup → Comedic insights → Punchline. Headings can be funny but still informative.",
        "Inspirational": "Structure: Current State → Vision → Path Forward. Headings should be empowering and aspirational.",
        "Conversational": "Structure: Friendly intro → Helpful walkthrough → Encouraging close. Headings like friendly questions or observations."
    }
    voice_guidance = voice_outline_guidance.get(voice, voice_outline_guidance["Professional"])

    # Format source materials for context
    if sources and len(sources) > 0:
        sources_text = "\n\n".join([
            f"**Source {i+1}: {src['title']}**\n{src['content']}"
            for i, src in enumerate(sources)
        ])
        sources_section = f"""**Source Materials**:
{sources_text}

**Instructions**:
1. Analyze the provided source materials carefully
2. Create a focused, non-redundant outline with:
   - One H1 title (engaging, SEO-friendly, 50-70 characters, NO EMOJIS unless requested)
   - {effective_config["sections"]} H2 sections (target {effective_config["words_per_section"]} words per section)
   - Optional H3 subsections under H2s if needed for complex topics
   - **Target total post length: {effective_config["total_words"]} words**
3. Each H2 section must cover a DISTINCT aspect (no repetition or overlap)
4. Focus on ONE clear angle - avoid trying to cover everything about the topic
5. Ensure outline flows logically and covers key points from sources
6. **Voice-Specific Structure for "{voice}" voice**: {voice_guidance}

**IMPORTANT**: If source materials are insufficient (too short, irrelevant to topic, lacking depth), respond ONLY with:
```
[NEEDS_INPUT]
```"""
    else:
        # Brief-first generation: No sources, rely on LLM's knowledge
        sources_section = f"""**Source Materials**: None (generating from topic only using your knowledge)

**Instructions**:
1. Use your knowledge to create a focused, non-redundant outline on the topic
2. Create an outline with:
   - One H1 title (engaging, SEO-friendly, 50-70 characters, NO EMOJIS unless requested)
   - {effective_config["sections"]} H2 sections (target {effective_config["words_per_section"]} words per section)
   - Optional H3 subsections under H2s if needed for complex topics
   - **Target total post length: {effective_config["total_words"]} words**
3. Each H2 section must cover a DISTINCT aspect (no repetition or overlap)
4. Focus on ONE clear angle - avoid trying to cover everything about the topic
5. Ensure outline flows logically and provides valuable insights
6. **Voice-Specific Structure for "{voice}" voice**: {voice_guidance}"""

    # Add source-grounded generation instructions (Sprint 2)
    source_grounding_section = ""
    if source_context:
        source_grounding_section = f"""
═══════════════════════════════════════════════════════════════════════════
CRITICAL: SOURCE-GROUNDED GENERATION (Sprint 2)
═══════════════════════════════════════════════════════════════════════════

**Uploaded Source Content**:
{source_context}

**SOURCE-GROUNDING RULES** (MANDATORY):
1. **USE ONLY the information provided in the uploaded source content above**
2. **DO NOT** generate content based on your general knowledge
3. If the sources lack sufficient information for a section, you MUST:
   - Include that section in your outline
   - Mark it by setting a flag in your response (we'll handle detection separately)
4. **Examples of insufficient data**:
   - Sources mention "pricing" but provide no actual prices
   - Sources reference "case studies" but include no specific examples
   - Sources list "benefits" without details or evidence
   - Sources claim "integrations" but don't specify which systems

**Your Responsibility**: Create an honest outline that reflects what CAN be written from sources.
DO NOT hallucinate data. DO NOT invent statistics, case studies, or specific facts.

═══════════════════════════════════════════════════════════════════════════
"""

    prompt = f"""You are a structured-output generator. Your ONLY job is to return valid JSON.

OUTPUT RULES (CRITICAL):
- Return JSON only; no explanations, no markdown, no code fences, no backticks
- Your reply must START with "{{" and END with "}}"
- Keys exactly as specified; do not add or rename keys
- Use null for unknown scalars; use empty arrays [] for none
- Do not include trailing commas; ensure valid UTF-8
- Be literal; temperature 0; no stylistic variation
{framework_instructions}
TASK: Generate a blog post outline for this topic.

Topic: {topic}
Voice: {voice}
{f'Core Angle: {core_angle}' if core_angle else 'Core Angle: Comprehensive overview'}
{f'**User Instructions**: {custom_instructions}' if custom_instructions else ''}

{sources_section}
{source_grounding_section}

OUTPUT SCHEMA (return exactly these keys):
- h1: string (engaging title, 50-70 characters)
- coreAngle: string (the specific angle being covered)
- sections: array of objects, each with:
  - h2: string (section heading, 3-8 words)
  - h3s: array of strings (optional subsections, 2-6 words each)
  - needsTechnicalDetails: boolean (true if section should include data/integration/KPI details)

CONSTRAINTS:
- Maximum 10 H2 sections (enforce strictly)
- H2 headings: 3-8 words, descriptive, MUST be distinct from each other
- H3 headings: 2-6 words, specific
- No markdown formatting in JSON strings
- Each section must be directly relevant to the topic and core angle
- Avoid tangential topics (ethics, future trends) unless specified in core angle
- Set needsTechnicalDetails=true for use-case, implementation, or "how-to" sections

VALIDATION INSTRUCTION:
Before responding, verify your output against the schema requirements. If invalid, regenerate silently.

VALID OUTPUT EXAMPLE (no code fences):
{{"h1":"7 AI Use Cases for Hospitals","coreAngle":"Practical implementation use cases","sections":[{{"h2":"Predictive Analytics for Admissions","h3s":["Data Requirements","Integration Points"],"needsTechnicalDetails":true}},{{"h2":"Automated Medical Imaging","h3s":[],"needsTechnicalDetails":true}}]}}

Your response must be pure JSON starting with {{ and ending with }}. Generate the outline now."""

    return prompt
