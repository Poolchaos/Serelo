"""
Outline generation prompt - Stage 1 of the generation pipeline.

Creates the structural skeleton (H1, H2s, optional H3s) that guides section drafting.
"""


def get_outline_prompt(
    topic: str,
    sources: list[dict],
    voice: str,
    target_length: str = "medium",
) -> str:
    """
    Generate prompt for Stage 1: Outline generation.

    Enforces strict JSON-only output with no markdown fences.
    """
    # Map target length to section count
    length_config = {
        "snippet": {"sections": "2-3", "words_per_section": "100-150"},
        "feature": {"sections": "4-6", "words_per_section": "200-300"},
        "deep-dive": {"sections": "6-8", "words_per_section": "300-400"},
        "pillar": {"sections": "8-12", "words_per_section": "350-500"},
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
2. Create a comprehensive outline with:
   - One H1 title (engaging, SEO-friendly, 50-70 characters)
   - {config["sections"]} H2 sections (target {config["words_per_section"]} words per section)
   - Optional H3 subsections under H2s if needed for complex topics
3. Ensure outline flows logically and covers key points from sources
4. Adapt tone/style to match the specified voice preset

**IMPORTANT**: If source materials are insufficient (too short, irrelevant to topic, lacking depth), respond ONLY with:
```
[NEEDS_INPUT]
```"""
    else:
        # Brief-first generation: No sources, rely on LLM's knowledge
        sources_section = """**Source Materials**: None (generating from topic only using your knowledge)

**Instructions**:
1. Use your knowledge to create a comprehensive outline on the topic
2. Create a comprehensive outline with:
   - One H1 title (engaging, SEO-friendly, 50-70 characters)
   - {config["sections"]} H2 sections (target {config["words_per_section"]} words per section)
   - Optional H3 subsections under H2s if needed for complex topics
3. Ensure outline flows logically and provides valuable insights
4. Adapt tone/style to match the specified voice preset"""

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

{sources_section}

OUTPUT SCHEMA (return exactly these keys):
- h1: string (engaging title, 50-70 characters)
- sections: array of objects, each with:
  - h2: string (section heading, 3-8 words)
  - h3s: array of strings (optional subsections, 2-6 words each)

CONSTRAINTS:
- Maximum 10 H2 sections (enforce strictly)
- H2 headings: 3-8 words, descriptive
- H3 headings: 2-6 words, specific
- No markdown formatting in JSON strings

VALIDATION INSTRUCTION:
Before responding, verify your output against the schema requirements. If invalid, regenerate silently.

VALID OUTPUT EXAMPLE (no code fences):
{{"h1":"Understanding Python Programming","sections":[{{"h2":"Introduction to Python","h3s":["History","Key Features"]}},{{"h2":"Getting Started","h3s":[]}}]}}

Your response must be pure JSON starting with {{ and ending with }}. Generate the outline now."""

    return prompt
