# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Gold Standard Examples - Reference Templates for AI Generation

These examples represent "bulletproof" content that embodies all constraints:
- Strict word limits (300-500 words)
- Disciplined structure (5 stages, 2 sentences each)
- Unique KPI per stage
- Strategic placement of Buy vs Build, HITL, compliance
- Executive tone
- Zero vendor names or buzzwords
- Clear CTA

The AI uses these as learning benchmarks to understand what "excellent" looks like.
"""

GOLD_STANDARD_FRAMEWORK_POST = {
    "title": "From Prototype to Production in 90 Days: A 5-Step Framework for Operationalizing AI in Hospitals",
    "word_count": 487,
    "format": "framework",
    "content": """## From Prototype to Production in 90 Days: A 5-Step Framework for Operationalizing AI in Hospitals

Deployed AI doesn't automatically deliver value. Successful operationalization requires a disciplined framework to bridge the gap between a promising model and a production-ready, ROI-positive system that clinicians actually use. This framework ensures you move from a technical success to a strategic asset in under 90 days.

### The 5-Stage Framework

**1. Use Case Selection**
Select a high-impact clinical or operational problem where AI can drive a specific, measurable outcome, and ensure the required data is accessible and of sufficient quality. Choosing a low-impact use case or one with poor data quality leads to a "solution in search of a problem," wasting resources and eroding clinical trust.
*   **KPI:** Time-to-Go-Live (e.g., < 30-45 days)

**2. Data Access & Integration**
Establish robust, automated pipelines to integrate data from core systems like EHRs (using FHIR/HL7 standards), imaging archives (PACS/DICOM), and scheduling feeds. Manual data pulls and fragmented integration create data latency and inconsistencies, making real-time predictions unreliable and scaling impossible.
*   **KPI:** Turnaround Time (e.g., < 24 hours for data sync)

**3. Pilot Build or Configure**
Develop a pilot model that fits directly into the existing clinical workflow, validating its outputs against historical data and clinician expertise. Building a model in isolation from end-users results in a tool that disrupts workflows, has a steep learning curve, and fails to gain adoption.
*   **KPI:** Model Accuracy (e.g., > 95% vs. human baseline)
*   ***Note on Buy vs. Build:*** *Buying a vendor solution offers speed but less control over the model's logic and data. Building internally provides full control and customization but requires significant time and specialized talent.*

**4. Deploy & Monitor**
Implement the model with explicit human-in-the-loop (HITL) oversight for validation and exception handling, while maintaining a complete audit trail for compliance. Failure to embed human expertise and robust monitoring exposes the organization to clinical risk, erodes trust, and can lead to regulatory penalties.
*   **KPI:** Clinician Adoption % (e.g., > 80% weekly active users)

**5. Scale & Governance**
Assess the pilot's performance against its initial ROI targets and establish a clear governance structure before scaling. Scaling without proven ROI and clear oversight leads to runaway costs, inconsistent application, and an inability to measure the true impact on patient care or operational efficiency.
*   **KPI:** Cost Per Encounter or ROI %

---

**Run this framework with one use case this week to avoid 12-month AI failures.**""",
    "key_characteristics": {
        "structure": "5 stages, each with 2 sentences (what to do + what can go wrong)",
        "word_economy": "~97 words per stage (strict budget)",
        "kpi_uniqueness": "Each stage has exactly 1 unique KPI",
        "buy_vs_build_placement": "Stage 3 ONLY",
        "human_in_loop_placement": "Stage 4 (Deploy & Monitor)",
        "compliance_placement": "Stage 4 (audit trail, regulatory penalties)",
        "cta": "Clear, actionable, time-bound",
        "tone": "Executive-level strategic brief",
        "anti_patterns": {
            "no_vendor_names": True,
            "no_buzzwords": True,
            "no_repetitive_intros": True,
            "no_framework_repetition": True,
            "no_tangential_topics": True
        }
    }
}

FRAMEWORK_CONSTRAINTS = {
    "word_limit": {
        "min": 300,
        "max": 500,
        "tolerance": 0  # Zero tolerance - must be exact
    },
    "structure": {
        "stages": 5,
        "sentences_per_stage": 2,
        "kpis_per_stage": 1,
        "stages_format": "What to do + What can go wrong"
    },
    "required_elements": {
        "hook": "Contrast 'deployed' vs 'successful' AI or similar strategic framing",
        "stage_3_only": "Buy vs Build note (speed vs control)",
        "stage_4_required": ["human-in-the-loop", "audit trail", "compliance"],
        "stage_5_required": ["ROI assessment", "governance"],
        "cta": "Actionable, time-bound call-to-action"
    },
    "forbidden_elements": {
        "vendor_names": ["Salesforce", "AWS", "Azure", "Google", "OpenAI", "Microsoft"],
        "buzzwords": ["synergy", "paradigm shift", "revolutionary", "game-changer"],
        "repetitive_phrases": ["Deploying AI does not", "Deployed AI does not equate"],
        "tangential_topics": ["ethics", "future trends", "philosophical implications"]
    },
    "tone_guidelines": {
        "audience": "CIO/CMIO level executives",
        "style": "Strategic brief, not technical tutorial",
        "reading_level": "Executive summary",
        "format": "Scannable, direct, specific"
    }
}

# Structured stage definitions for programmatic access
GOLD_STANDARD_STAGES = [
    {
        "number": 1,
        "title": "Use Case Selection",
        "what_to_do": "Select a high-impact clinical or operational problem where AI can drive a specific, measurable outcome, and ensure the required data is accessible and of sufficient quality.",
        "what_can_go_wrong": "Choosing a low-impact use case or one with poor data quality leads to a 'solution in search of a problem,' wasting resources and eroding clinical trust.",
        "kpi": "Time-to-Go-Live (e.g., < 30-45 days)",
        "word_count": 97
    },
    {
        "number": 2,
        "title": "Data Access & Integration",
        "what_to_do": "Establish robust, automated pipelines to integrate data from core systems like EHRs (using FHIR/HL7 standards), imaging archives (PACS/DICOM), and scheduling feeds.",
        "what_can_go_wrong": "Manual data pulls and fragmented integration create data latency and inconsistencies, making real-time predictions unreliable and scaling impossible.",
        "kpi": "Turnaround Time (e.g., < 24 hours for data sync)",
        "word_count": 95
    },
    {
        "number": 3,
        "title": "Pilot Build or Configure",
        "what_to_do": "Develop a pilot model that fits directly into the existing clinical workflow, validating its outputs against historical data and clinician expertise.",
        "what_can_go_wrong": "Building a model in isolation from end-users results in a tool that disrupts workflows, has a steep learning curve, and fails to gain adoption.",
        "kpi": "Model Accuracy (e.g., > 95% vs. human baseline)",
        "buy_vs_build": "Buying a vendor solution offers speed but less control over the model's logic and data. Building internally provides full control and customization but requires significant time and specialized talent.",
        "word_count": 120
    },
    {
        "number": 4,
        "title": "Deploy & Monitor",
        "what_to_do": "Implement the model with explicit human-in-the-loop (HITL) oversight for validation and exception handling, while maintaining a complete audit trail for compliance.",
        "what_can_go_wrong": "Failure to embed human expertise and robust monitoring exposes the organization to clinical risk, erodes trust, and can lead to regulatory penalties.",
        "kpi": "Clinician Adoption % (e.g., > 80% weekly active users)",
        "required_elements": ["human-in-the-loop", "audit trail", "compliance"],
        "word_count": 99
    },
    {
        "number": 5,
        "title": "Scale & Governance",
        "what_to_do": "Assess the pilot's performance against its initial ROI targets and establish a clear governance structure before scaling.",
        "what_can_go_wrong": "Scaling without proven ROI and clear oversight leads to runaway costs, inconsistent application, and an inability to measure the true impact on patient care or operational efficiency.",
        "kpi": "Cost Per Encounter or ROI %",
        "required_elements": ["ROI assessment", "governance"],
        "word_count": 93
    }
]


def validate_word_count(text: str, min_words: int, max_words: int) -> tuple[bool, int]:
    """
    Validate that text is within word count limits.

    Args:
        text: Text to validate
        min_words: Minimum word count
        max_words: Maximum word count

    Returns:
        Tuple of (is_valid, actual_word_count)
    """
    # Simple word count (split on whitespace)
    word_count = len(text.split())
    is_valid = min_words <= word_count <= max_words
    return is_valid, word_count


def get_gold_standard_reference() -> str:
    """
    Returns a formatted reference text for inclusion in system prompts.
    Teaches the AI what excellent, constraint-adhering content looks like.
    """
    return f"""
**GOLD STANDARD EXAMPLE** (Framework Post):

Title: {GOLD_STANDARD_FRAMEWORK_POST["title"]}
Word Count: {GOLD_STANDARD_FRAMEWORK_POST["word_count"]} words (STRICT 300-500 limit)

{GOLD_STANDARD_FRAMEWORK_POST["content"]}

**Why This Example is GOLD STANDARD**:
✅ Crisp hook: Contrasts "deployed" vs "successful" AI
✅ Exactly 5 stages, each with 2 sentences (what to do + what can go wrong)
✅ Unique KPI per stage with specific metrics (Time-to-Go-Live: < 30-45 days, Turnaround Time: < 24 hours, Model Accuracy: > 95%, Adoption: > 80%, ROI %)
✅ Buy vs Build appears ONLY in Stage 3
✅ Human-in-the-loop + audit trail + compliance explicitly in Stage 4
✅ Executive tone (strategic brief, not tutorial)
✅ Zero vendor names
✅ Zero buzzwords
✅ No repetitive intros ("Deploying AI does not..." only appears once)
✅ Clear, time-bound CTA at end
✅ Within 300-500 word limit

**FRAMEWORK CONSTRAINTS TO FOLLOW**:
- Word Limit: {FRAMEWORK_CONSTRAINTS["word_limit"]["min"]}-{FRAMEWORK_CONSTRAINTS["word_limit"]["max"]} words (STRICT)
- Structure: {FRAMEWORK_CONSTRAINTS["structure"]["stages"]} stages, {FRAMEWORK_CONSTRAINTS["structure"]["sentences_per_stage"]} sentences each
- KPIs: {FRAMEWORK_CONSTRAINTS["structure"]["kpis_per_stage"]} unique KPI per stage
- Stage 3 ONLY: {FRAMEWORK_CONSTRAINTS["required_elements"]["stage_3_only"]}
- Stage 4 MUST include: {", ".join(FRAMEWORK_CONSTRAINTS["required_elements"]["stage_4_required"])}
- Stage 5 MUST include: {", ".join(FRAMEWORK_CONSTRAINTS["required_elements"]["stage_5_required"])}
- CTA: {FRAMEWORK_CONSTRAINTS["required_elements"]["cta"]}
- FORBIDDEN: Vendor names, buzzwords, repetitive intros, framework repetition, tangential topics

When generating framework-style posts, USE THIS EXAMPLE AS YOUR BENCHMARK.
"""


def is_framework_topic(topic: str, custom_instructions: str | None = None, target_length: str | None = None) -> bool:
    """
    Detects if a topic is requesting a framework-style post.

    Framework enforcement is DISABLED if:
    1. User provides detailed custom instructions with their own structure
    2. User explicitly specifies a target_length (snippet, feature, deep-dive, pillar)
       - Framework constraints should NOT override explicit length choices

    Framework indicators:
    - Strong: "framework", "steps", "stages", "process"
    - Contextual: "how to [verb]", timeframes with action verbs

    NOT frameworks:
    - Lists: "10 deployments", "top 5", "best practices"
    - Single actions without process: "deploy AI", "implement system"
    - User has provided custom structure in Additional Instructions
    - User has explicitly set target_length parameter

    Args:
        topic: The post topic string
        custom_instructions: Optional user-provided Additional Instructions
        target_length: Optional explicit target length (snippet, feature, deep-dive, pillar)

    Returns:
        bool: True if topic appears to be requesting a framework post AND user hasn't provided custom structure or explicit length
    """
    # If user explicitly specifies a target length, respect it - don't enforce framework
    if target_length and target_length in ["snippet", "feature", "deep-dive", "pillar"]:
        return False  # User chose explicit length, disable framework enforcement

    # If user provides detailed custom structure, respect it - don't enforce framework
    if custom_instructions:
        custom_lower = custom_instructions.lower()
        # Check if user is specifying their own structure
        custom_structure_indicators = [
            "5 areas", "10 items", "10 deployments", "list 10", "list 5",
            "1.", "2.", "3.",  # Numbered lists
            "1)", "2)", "3)",  # Alternative numbering
            "group into", "categories", "sections:",
            "hook:", "cta:", "each 1 sentence"  # Detailed format specs
        ]
        if any(indicator in custom_lower for indicator in custom_structure_indicators):
            return False  # User wants custom structure, disable framework enforcement

    topic_lower = topic.lower()

    # Strong framework indicators (always trigger if no custom structure)
    strong_indicators = ["framework", "-step", " step ", "stages", "stage "]
    if any(indicator in topic_lower for indicator in strong_indicators):
        return True

    # Exclude list-style topics (listicles)
    list_patterns = ["top 10", "top 5", "first 10", "first 5", "10 ways", "5 ways",
                     "10 deployments", "5 deployments", "best practices"]
    if any(pattern in topic_lower for pattern in list_patterns):
        return False

    # Contextual indicators (only if not a list)
    contextual_indicators = ["how to", "how-to", "operationalize",
                            "from prototype to production", "from concept to"]

    return any(indicator in topic_lower for indicator in contextual_indicators)


def get_framework_specific_instructions() -> str:
    """
    Returns specific instructions for generating framework-style posts.
    To be appended to outline/section prompts when framework detected.
    """
    return """
**FRAMEWORK POST DETECTED - APPLY THESE CONSTRAINTS**:

1. **Strict Word Limit**: 300-500 words TOTAL (not per section)
2. **Structure**: 5 stages exactly, each with:
   - 2 sentences: (1) What to do, (2) What can go wrong
   - 1 unique KPI with metric (e.g., "Time-to-Go-Live: < 30-45 days")
3. **Stage 3 ONLY**: Include "Buy vs Build" note (speed vs control)
4. **Stage 4 MUST**: Include human-in-the-loop, audit trail, compliance
5. **Stage 5 MUST**: Include ROI assessment and governance
6. **Hook**: Start with strategic contrast (e.g., "Deployed AI ≠ Successful AI")
7. **CTA**: End with clear, time-bound call-to-action
8. **Tone**: Executive-level strategic brief (CIO/CMIO audience)
9. **FORBIDDEN**:
   - NO vendor names (Salesforce, AWS, etc.)
   - NO buzzwords (synergy, paradigm shift, etc.)
   - NO repetitive intros (don't repeat "Deployed AI does not..." multiple times)
   - NO framework repetition (don't list the 5 stages multiple times)
   - NO tangential topics (ethics, future trends unless core to topic)

**VALIDATION BEFORE RESPONDING**:
- Count total words (must be 300-500)
- Verify 5 stages with 2 sentences each
- Confirm unique KPI per stage
- Check Buy vs Build in Stage 3 only
- Confirm HITL + compliance in Stage 4
- Confirm ROI + governance in Stage 5
- Verify CTA is present and actionable

If your output doesn't meet ALL constraints above, regenerate silently until it does.
"""


def get_stage_by_number(stage_num: int) -> dict | None:
    """
    Get structured stage data by stage number.

    Args:
        stage_num: Stage number (1-5)

    Returns:
        Stage dict or None if not found
    """
    for stage in GOLD_STANDARD_STAGES:
        if stage["number"] == stage_num:
            return stage
    return None


def get_all_stages() -> list[dict]:
    """
    Get all structured stage definitions.

    Returns:
        List of stage dicts
    """
    return GOLD_STANDARD_STAGES


def get_stage_kpis() -> list[str]:
    """
    Get all KPIs from the gold standard stages.

    Returns:
        List of KPI strings
    """
    return [stage["kpi"] for stage in GOLD_STANDARD_STAGES]


def validate_stage_completeness(stage_content: str, stage_num: int) -> tuple[bool, list[str]]:
    """
    Validate that a generated stage has all required elements.

    Args:
        stage_content: Generated content for a specific stage
        stage_num: Stage number (1-5)

    Returns:
        Tuple of (is_valid, list_of_missing_elements)
    """
    missing = []
    stage_def = get_stage_by_number(stage_num)

    if not stage_def:
        return False, [f"Invalid stage number: {stage_num}"]

    stage_lower = stage_content.lower()

    # Check for KPI presence
    if "kpi" not in stage_lower:
        missing.append("KPI")

    # Check for required elements in specific stages
    if "required_elements" in stage_def:
        for element in stage_def["required_elements"]:
            if element.lower().replace("-", " ") not in stage_lower:
                missing.append(element)

    # Check for Buy vs Build in Stage 3
    if stage_num == 3:
        if "buy" not in stage_lower and "build" not in stage_lower:
            missing.append("Buy vs Build note")

    is_valid = len(missing) == 0
    return is_valid, missing
