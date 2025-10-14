"""
Section drafting prompt - Stage 2 of the generation pipeline.

Generates content for individual sections with context continuity.
"""


def get_section_prompt(
    heading: str,
    heading_level: str,
    sources: list[dict],
    voice: str,
    previous_context: str | None = None,
    target_length: str = "medium",
    word_budget: tuple[int, int] | None = None,
    excluded_concepts: list[str] | None = None,
    technical_requirements: dict | None = None,
    domain: str | None = None,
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

    Returns:
        Formatted prompt string for LLM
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

    prompt = f"""Draft content for the following section heading:

**Heading**: {heading}
**Level**: {heading_level}
**Voice**: {voice}
**Word Budget**: {words_range} words (STRICT LIMIT - do not exceed)

{sources_section}
{context_section}
{exclusions_section}
{technical_section}
{compliance_section}
**Instructions**:
1. Write focused, non-redundant content for THIS section only
{sources_instruction}
3. Match the specified voice preset:
   - Professional: Formal, authoritative, third-person
   - Casual: Conversational, friendly, second-person
   - Witty: Playful, clever, light humor
   - Technical: Precise, detailed, code examples
4. STRICT WORD LIMIT: Stay within the word budget specified above
5. Use Markdown formatting (bold, italics, lists, code blocks)
6. Include the heading as a Markdown header (## for H2, ### for H3)
7. DO NOT repeat concepts listed in "CONCEPTS ALREADY COVERED" section
8. MUST include all items from "TECHNICAL REQUIREMENTS" if specified
9. Stay tightly focused on this section's specific topic - avoid tangents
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
