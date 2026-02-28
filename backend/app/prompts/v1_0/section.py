# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Section drafting prompt - Stage 2 of the generation pipeline.

Generates content for individual sections with context continuity.
"""

import logging
from .gold_standard import FRAMEWORK_CONSTRAINTS, is_framework_topic

logger = logging.getLogger(__name__)


def get_section_prompt(
    heading: str,
    heading_level: str,
    sources: list[dict],
    voice: str,
    previous_context: str | None = None,
    target_length: str = "feature",
    word_budget: tuple[int, int] | None = None,
    excluded_concepts: list[str] | None = None,
    technical_requirements: dict | None = None,
    domain: str | None = None,
    custom_instructions: str | None = None,
    topic: str | None = None,
    source_context: str | None = None,
) -> str:
    """
    Generate prompt for Stage 2: Section content drafting.

    Creates a targeted prompt for drafting a single section:
    - Provides heading and level (H2 or H3)
    - Supplies source materials for grounding
    - Includes previous section context for continuity
    - Enforces voice consistency
    - Guides word count based on target length or explicit budget
    - Excludes concepts already covered in previous sections
    - Enforces technical requirements (data, integrations, KPIs)
    - Adds compliance notes for sensitive domains
    - Applies user-provided custom instructions

    Args:
        heading: Section heading text (e.g., "What is Python?")
        heading_level: Heading level ("H2" or "H3")
        sources: List of source dicts with 'title' and 'content' keys
        voice: Voice preset (Professional, Casual, Witty, Technical)
        previous_context: Content from previous sections for flow continuity
        target_length: Target length preset (snippet/feature/deep-dive/pillar)
        word_budget: Optional tuple of (min_words, max_words) for strict budget
        excluded_concepts: Optional list of concepts to avoid repeating
        technical_requirements: Optional dict with needsDataInputs, needsIntegrations, needsKPIs
        domain: Optional domain for compliance notes (healthcare, finance, legal)
        custom_instructions: Optional user-provided specific guidance
        topic: Optional topic for framework detection
        source_context: RAG-extracted source content (Sprint 2)

    Returns:
        Formatted prompt string for LLM
    """
    # Detect if this is a framework post
    # Framework enforcement is disabled if user provides custom structure or explicit target_length
    is_framework = False
    if topic:
        is_framework = is_framework_topic(topic, custom_instructions, target_length)
        logger.info(f"[SECTION] Framework detection for topic '{topic}': {is_framework}, heading='{heading}', target_length='{target_length}'")
        if custom_instructions and not is_framework:
            logger.info(f"[SECTION] Framework detection disabled - user provided custom structure")
        if target_length and not is_framework:
            logger.info(f"[SECTION] Framework detection disabled - user specified target_length='{target_length}'")

    # Add framework-specific enforcement if detected
    framework_enforcement = ""
    if is_framework:
        logger.info(f"[SECTION] ✅ INJECTING ZERO-DEVIATION CONTRACT for heading '{heading}'")
        # Determine stage-specific requirements
        stage_specific_note = ""
        heading_lower = heading.lower()

        if "stage 3" in heading_lower or "pilot" in heading_lower or "build" in heading_lower or "configure" in heading_lower:
            stage_specific_note = """
**STAGE 3 SPECIFIC REQUIREMENT**:
You MUST include a one-line note about "Buy vs Build (speed vs control)" within your 2 sentences.
This note must ONLY appear in Stage 3. Do NOT mention it in any other stage.
"""
        elif "stage 4" in heading_lower or "deploy" in heading_lower or "monitor" in heading_lower:
            stage_specific_note = """
**STAGE 4 SPECIFIC REQUIREMENT**:
You MUST explicitly mention: human-in-the-loop, audit trail, and HIPAA (by name) within your 2 sentences.
These elements must ONLY appear in Stage 4. Do NOT mention them in other stages.
"""
        elif "stage 5" in heading_lower or "scale" in heading_lower or "decision" in heading_lower:
            stage_specific_note = """
**STAGE 5 SPECIFIC REQUIREMENT**:
You MUST explicitly mention: ROI assessment and governance within your 2 sentences.
These elements must ONLY appear in Stage 5. Do NOT mention them in other stages.
"""

        framework_enforcement = f"""
═══════════════════════════════════════════════════════════════════════════
INSTRUCTION: ZERO-DEVIATION CONTRACT - FRAMEWORK STAGE (STRICT ENFORCEMENT)
THIS IS AN INSTRUCTION BLOCK. DO NOT COPY THIS HEADING INTO YOUR OUTPUT.
DO NOT USE EMOJIS IN YOUR OUTPUT UNLESS SPECIFICALLY REQUESTED.
═══════════════════════════════════════════════════════════════════════════

YOU ARE WRITING **ONE STAGE** OF A 5-STAGE EXECUTIVE FRAMEWORK POST.

ABSOLUTE RULES (ANY VIOLATION = REJECTION):

1. Write EXACTLY 2 sentences (not 3, not 1, exactly 2):
   • Sentence 1: What to do for this stage (actionable, specific guidance)
   • Sentence 2: What can go wrong if this is not done right (specific risk/pitfall)

2. Add EXACTLY 1 KPI line immediately after the 2 sentences:
   Format: **KPI**: [Unique Metric Name] (e.g., < [specific target] or > [specific target])

3. Total output for this stage: ~50-60 words MAX (2 sentences + KPI line)

4. DO NOT USE EMOJIS unless user explicitly requests them in Additional Instructions.

5. DO NOT WRITE ANY OF THE FOLLOWING (AUTOMATIC REJECTION):
   ❌ Subsections, subheadings, or H3s under this stage
   ❌ Bullet lists or numbered lists expanding on the stage
   ❌ Subsections, subheadings, or H3s under this stage
   ❌ Bullet lists or numbered lists expanding on the stage
   ❌ "Implementation tips" or "common pitfalls" as separate paragraphs
   ❌ Multiple paragraphs beyond the required 2 sentences
   ❌ Vendor names: Salesforce, AWS, Azure, Epic, Google, OpenAI, Microsoft
   ❌ Buzzwords: synergy, paradigm shift, revolutionary, game-changer
   ❌ Technical jargon dumps (FHIR/HL7, PACS/DICOM, etc.) unless genuinely essential to the 2-sentence guidance

5. Your KPI must be UNIQUE to this stage (not duplicated across stages)
{stage_specific_note}
EXAMPLE OF PERFECT OUTPUT:
Select a high-impact clinical or operational problem that can be tackled in 30-45 days-ideally one where existing data pipelines are stable and stakeholders are aligned. Choosing a low-impact use case or one with fragmented data will prolong time-to-value and erode confidence in your AI roadmap. **KPI**: Time-to-Go-Live (e.g., < 30-45 days from concept to pilot)

YOUR OUTPUT MUST MATCH THIS EXACT STRUCTURE: 2 sentences + 1 KPI line. NOTHING MORE.
═══════════════════════════════════════════════════════════════════════════
"""

    # Use explicit word budget if provided, otherwise fall back to length config
    if word_budget:
        min_words, max_words = word_budget
        words_range = f"{min_words}-{max_words}"
    else:
        # Map target length to word counts
        length_config = {
            "snippet": {"words": "150-200"},
            "feature": {"words": "180-250"},
            "deep-dive": {"words": "250-300"},
            "pillar": {"words": "300-350"},
        }
        config = length_config.get(target_length, length_config["feature"])
        words_range = config["words"]
    # Format source materials (if available)
    if sources and len(sources) > 0:
        sources_text = "\n\n".join([
            f"**Source {i+1}: {src['title']}**\n{src['content']}"
            for i, src in enumerate(sources)
        ])
        sources_instruction = """2. Ground ALL content in provided source materials (no hallucinations)"""
        insufficient_check = """
**IMPORTANT**: If source materials lack sufficient information for this specific section, respond ONLY with:
```
[NEEDS_INPUT]
```"""
        sources_section = f"""**Source Materials**:
{sources_text}"""
    else:
        # Brief-first generation: No sources
        sources_instruction = """2. Use your knowledge to provide accurate, valuable information"""
        insufficient_check = ""
        sources_section = """**Source Materials**: None (use your knowledge)"""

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
1. **USE ONLY** the information provided in the uploaded source content above
2. **DO NOT** generate content based on your general knowledge or assumptions
3. If sources lack specific information for this section, you MUST use inline markers:

   **Format**: [NEEDS_INPUT: explanation of what's missing]

   **Examples**:
   - "Our pricing starts at [NEEDS_INPUT: specific pricing tiers not provided in sources]"
   - "Companies like [NEEDS_INPUT: specific customer names not mentioned in sources] have seen success"
   - "Integration with [NEEDS_INPUT: specific systems not detailed in sources] is straightforward"
   - "The ROI averages [NEEDS_INPUT: no ROI data or statistics in sources]"

4. **When to use [NEEDS_INPUT]**:
   - Sources mention a topic but provide no details (e.g., "we offer integrations" but don't list them)
   - Sources make claims without supporting evidence (e.g., "high performance" with no benchmarks)
   - Sources reference case studies/testimonials but don't include actual examples
   - You would normally add specific data, but sources don't contain it

5. **Continue writing** after placing a marker - don't stop the section mid-sentence
6. **Be specific** in your markers - explain exactly what information is missing
7. **Don't apologize** or break character - maintain the article's tone and voice

**Your Responsibility**:
- Write as much as you can from sources
- Mark gaps honestly and specifically
- DO NOT invent facts, statistics, case studies, or technical specifications
- Better to have [NEEDS_INPUT] than hallucinated content

═══════════════════════════════════════════════════════════════════════════
"""

    # Include previous context if available
    context_section = ""
    if previous_context:
        context_section = f"""
**Previous Section Context** (for flow continuity):
{previous_context}

(Write this section to flow naturally from the above content. Avoid redundancy but maintain narrative coherence.)
"""

    # Include exclusions if provided
    exclusions_section = ""
    if excluded_concepts and len(excluded_concepts) > 0:
        concepts_list = "\n".join([f"- {concept}" for concept in excluded_concepts])
        exclusions_section = f"""
**CONCEPTS ALREADY COVERED** (DO NOT REPEAT):
{concepts_list}

These topics/concepts have been thoroughly discussed in previous sections. Focus on NEW information and perspectives for THIS section.
"""

    # Include technical requirements if provided
    technical_section = ""
    if technical_requirements:
        tech_items = []
        if technical_requirements.get("needsDataInputs"):
            tech_items.append("- **Data Inputs**: List 2-4 specific data sources/types required (e.g., 'EHR patient records', 'Real-time sensor data')")
        if technical_requirements.get("needsIntegrations"):
            tech_items.append("- **Integrations**: Specify 2-3 systems/APIs needed (e.g., 'FHIR/HL7 interface', 'Salesforce API')")
        if technical_requirements.get("needsKPIs"):
            tech_items.append("- **KPIs**: Define 2-4 measurable outcomes with targets (e.g., 'Response time: <2s', 'Accuracy: >95%')")

        if tech_items:
            technical_section = f"""
**TECHNICAL REQUIREMENTS** (MUST INCLUDE):
{chr(10).join(tech_items)}

These elements are REQUIRED for this section. Include them naturally in your content.
"""

    # Include compliance notes for sensitive domains
    compliance_section = ""
    if domain:
        compliance_notes = {
            "healthcare": "**COMPLIANCE NOTE**: Include data privacy considerations (HIPAA, patient consent). Flag if human review needed for medical advice.",
            "finance": "**COMPLIANCE NOTE**: Include security considerations (PCI-DSS, data encryption). Flag if financial advice requires disclosure.",
            "legal": "**COMPLIANCE NOTE**: Include disclaimer that content is informational only. Flag if legal interpretation requires attorney review."
        }
        if domain.lower() in compliance_notes:
            compliance_section = f"\n{compliance_notes[domain.lower()]}\n"

    # Include custom user instructions if provided
    custom_section = ""
    if custom_instructions:
        custom_section = f"""
**ADDITIONAL INSTRUCTIONS FROM USER** (HIGHEST PRIORITY):
{custom_instructions}

IMPORTANT CONSTRAINTS FOR CUSTOM INSTRUCTIONS:
- Use ONLY the information and context explicitly provided in the user's instructions and source materials
- DO NOT add details, examples, or technologies (APIs, systems, integrations) that are NOT mentioned
- DO NOT hallucinate specific implementations (e.g., "Salesforce API", "EHR patient records") unless explicitly stated by the user
- If the user mentions a specific project/story, stick EXACTLY to that story - do not add unrelated use cases or examples
- Keep content focused ONLY on what the user specified - do not expand beyond their scope

Follow these instructions precisely while maintaining the structure and requirements above.
"""

    # Voice-specific section drafting guidance
    voice_section_guidance = {
        "Professional": "Clear, authoritative tone. Use third-person. Include data/statistics where available. Keep sentences to 15-20 words. Use plain language - replace jargon with simpler alternatives ('use' not 'utilize', 'help' not 'facilitate'). One idea per sentence.",
        "Casual": "Write like talking to a friend. Use 'you' frequently. Include relatable examples. Ask rhetorical questions. Keep paragraphs short (2-3 sentences).",
        "Witty": "Start with a clever hook or wordplay. Include 1-2 pop culture references or puns. Balance humor with substance. Don't force jokes-be naturally playful.",
        "Technical": "Include code snippets or technical examples. Use precise terminology. Add 'Note:' or 'Important:' callouts for key technical points. Assume expert-level audience.",
        "Gen Z": "Short sentences (under 15 words). Use current slang naturally ('no cap', 'lowkey', 'it's giving'). Avoid capitalization for casual feel. High energy. Use sentence fragments if natural.",
        "Academic": "Begin with topic sentence. Include evidence with citations (Author, Year). Use hedging language ('suggests', 'indicates', 'may'). Conclude with scholarly implications. Complex sentence structure.",
        "Corporate": "Lead with key insight/takeaway. Use bullet points for metrics or action items. Reference business outcomes/ROI. Include strategic implications. Data-driven language.",
        "Storytelling": "Use narrative elements: character, conflict, resolution. Include sensory details. Show don't tell. Create emotional connection. Use dialogue or quotes where appropriate.",
        "Humorous": "Open with comedic observation. Use satire or irony. Self-deprecating humor okay. Balance comedy with information-reader should learn AND laugh. Avoid offensive topics.",
        "Inspirational": "Start with empowering statement. Challenge reader to envision possibilities. Use aspirational language. Include powerful quotes. End with call to action or encouragement.",
        "Conversational": "Write like chatting over coffee. Use questions to engage reader. Simple vocabulary (6-8th grade level). Short paragraphs. Warm, encouraging tone. Use transitions like 'So,', 'Here's the thing...'."
    }
    voice_guidance = voice_section_guidance.get(voice, voice_section_guidance["Professional"])

    # Add anti-repetition and brevity constraints
    brevity_section = f"""
**BREVITY & CLARITY RULES**:
- STRICT: Do not exceed the word budget ({words_range} words)
- Each sentence must add NEW information (no repetition)
- Avoid phrases like "In today's digital age", "In conclusion", "It's important to note"
- Get straight to the point - no throat-clearing
- FORBIDDEN vendor names: {", ".join(FRAMEWORK_CONSTRAINTS["forbidden_elements"]["vendor_names"])}
- FORBIDDEN buzzwords: {", ".join(FRAMEWORK_CONSTRAINTS["forbidden_elements"]["buzzwords"])}

**VOICE-SPECIFIC GUIDANCE FOR "{voice}"**:
{voice_guidance}
"""

    prompt = f"""Draft content for the following section heading:
{framework_enforcement}
**Heading**: {heading}
**Level**: {heading_level}
**Voice**: {voice}
**Word Budget**: {words_range} words (STRICT LIMIT - do not exceed)

**READABILITY GUIDELINES**:
- Keep sentences to 15-20 words on average. Avoid sentences over 25 words.
- Use active voice: "The team built X" not "X was built by the team"
- One idea per sentence. Split compound sentences into two.
- Keep paragraphs to 2-4 sentences
- Use plain language where possible, but domain-specific terms are fine when they add precision

{sources_section}
{source_grounding_section}
{context_section}
{exclusions_section}
{technical_section}
{compliance_section}
{custom_section}
{brevity_section}
**Instructions**:
1. Write focused, non-redundant content for THIS section only
{sources_instruction}
3. Match the specified voice preset - see "VOICE-SPECIFIC GUIDANCE" above
4. STRICT WORD LIMIT: Stay within the word budget specified above
5. Use Markdown formatting (bold, italics, lists, code blocks)
6. Include the heading as a Markdown header (## for H2, ### for H3)
7. DO NOT repeat concepts listed in "CONCEPTS ALREADY COVERED" section
8. MUST include all items from "TECHNICAL REQUIREMENTS" if specified
9. Stay tightly focused on this section's specific topic - avoid tangents
10. **DO NOT USE EMOJIS** unless user explicitly requests them in Additional Instructions
{insufficient_check}

**Output Format** (Markdown):
Return ONLY the Markdown content for this section, starting with the heading. Do NOT wrap your response in code fences. Example:

## What is Python?

Python is a high-level, interpreted programming language known for its simplicity and readability...

**Key Features:**
- Simple syntax
- Extensive libraries
- Cross-platform support

Python was created by Guido van Rossum in 1991...

**Rules**:
- Start with the heading (## or ###)
- No explanatory text outside the Markdown content
- No code fences around the content (```markdown is forbidden)
- Natural, readable prose (not bullet-point lists unless appropriate)
- Cite specific facts/statistics from sources when available

Draft the section now."""

    return prompt
