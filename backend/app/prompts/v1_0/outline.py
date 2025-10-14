"""
Outline generation prompt - Stage 1 of the generation pipeline.

Creates the structural skeleton (H1, H2s, optional H3s) that guides section drafting.
"""


def get_outline_prompt(
    topic: str,
    sources: list[dict],
    voice: str,
    target_length: str = "medium",
    core_angle: str | None = None,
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
    """
    # Map target length to section count
    length_config = {
        "snippet": {"sections": "2-3", "words_per_section": "150-200", "total_words": "300-500"},
        "feature": {"sections": "4-5", "words_per_section": "180-250", "total_words": "800-1200"},
        "deep-dive": {"sections": "5-7", "words_per_section": "250-300", "total_words": "1500-2000"},
        "pillar": {"sections": "7-10", "words_per_section": "300-350", "total_words": "2500-3500"},
    }
    config = length_config.get(target_length, length_config["feature"])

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
   - One H1 title (engaging, SEO-friendly, 50-70 characters)
   - {config["sections"]} H2 sections (target {config["words_per_section"]} words per section)
   - Optional H3 subsections under H2s if needed for complex topics
   - **Target total post length: {config["total_words"]} words**
3. Each H2 section must cover a DISTINCT aspect (no repetition or overlap)
4. Focus on ONE clear angle - avoid trying to cover everything about the topic
5. Ensure outline flows logically and covers key points from sources
6. Adapt tone/style to match the specified voice preset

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
   - One H1 title (engaging, SEO-friendly, 50-70 characters)
   - {config["sections"]} H2 sections (target {config["words_per_section"]} words per section)
   - Optional H3 subsections under H2s if needed for complex topics
   - **Target total post length: {config["total_words"]} words**
3. Each H2 section must cover a DISTINCT aspect (no repetition or overlap)
4. Focus on ONE clear angle - avoid trying to cover everything about the topic
5. Ensure outline flows logically and provides valuable insights
6. Adapt tone/style to match the specified voice preset"""

    prompt = f"""You are a structured-output generator. Your ONLY job is to return valid JSON.

OUTPUT RULES (CRITICAL):
- Return JSON only; no explanations, no markdown, no code fences, no backticks
- Your reply must START with "{{" and END with "}}"
- Keys exactly as specified; do not add or rename keys
- Use null for unknown scalars; use empty arrays [] for none
- Do not include trailing commas; ensure valid UTF-8
- Be literal; temperature 0; no stylistic variation

TASK: Generate a blog post outline for this topic.

Topic: {topic}
Voice: {voice}
{f'Core Angle: {core_angle}' if core_angle else 'Core Angle: Comprehensive overview'}

{sources_section}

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
