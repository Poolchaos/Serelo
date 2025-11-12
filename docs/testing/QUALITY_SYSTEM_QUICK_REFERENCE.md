# Quality System Quick Reference

**Quick guide for developers integrating the quality system**

---

## Import Statement

```python
from app.core.quality import (
    # Budget & Planning
    calculate_section_budgets,
    get_length_targets,

    # Context Tracking
    SectionContext,

    # Validation
    validate_section,
    SectionValidationResult,

    # Scoring
    calculate_focus_score,
    calculate_redundancy_score,
    score_post_quality,
    passes_quality_gate,

    # CTA Enforcement
    validate_cta_quality,
    get_conclusion_template,

    # Compliance
    detect_content_domain,
    generate_guardrails_requirements,
    validate_guardrails_compliance,

    # Utilities
    count_words,
    extract_key_concepts,
    extract_technical_metadata_from_section
)
```

---

## Common Workflows

### 1. Calculate Section Budgets

```python
# After generating outline, calculate word budgets
budgets = calculate_section_budgets(
    target_length="feature",  # "snippet", "feature", "deep-dive", "pillar"
    num_sections=5,
    headings=["Introduction", "Core1", "Core2", "Core3", "Conclusion"]
)

# Returns: List[SectionBudget]
# budget[0] = SectionBudget(
#     sectionIndex=0,
#     heading="Introduction",
#     minWords=112,
#     maxWords=168,
#     actualWords=None
# )
```

### 2. Track Context During Generation

```python
# Initialize context accumulator
context = SectionContext()

for idx, section in enumerate(outline["sections"]):
    budget = budgets[idx]

    # Generate section with exclusions
    content = await generate_section(
        heading=section["h2"],
        word_budget=(budget.minWords, budget.maxWords),
        excluded_concepts=list(context.generated_concepts),  # Avoid repetition
        previous_context=context.get_previous_summaries()   # Maintain flow
    )

    # Add to context for next section
    context.add_section(section["h2"], content)

# Get stats
stats = context.get_context_stats()
# Returns: {
#     "section_count": 5,
#     "total_concepts": 42,
#     "total_words": 980,
#     "avg_words_per_section": 196
# }
```

### 3. Validate Section Before Accepting

```python
# Validate generated section
result = validate_section(
    content=section_content,
    word_budget=(160, 240),
    section_context=context,  # For redundancy check
    technical_requirements={
        "needsDataInputs": True,
        "needsIntegrations": True,
        "needsKPIs": False
    }
)

if result.passed:
    # Accept section
    context.add_section(heading, section_content)
else:
    # Retry or log issues
    print(f"Validation failed: {result.issues}")
    # result.issues = [
    #     "Too long: 285 words (maximum: 264)",
    #     "Missing required data inputs/sources specification"
    # ]
```

### 4. Validate with Retry Logic

```python
max_retries = 3

for attempt in range(max_retries):
    content = await generate_section(...)

    validation = validate_section(content, budget, context, tech_reqs)

    if validation.passed:
        context.add_section(heading, content)
        break
    else:
        if attempt < max_retries - 1:
            logger.warning(f"Retry {attempt+1}: {validation.issues}")
            # Regenerate with stricter prompt
        else:
            logger.error(f"Failed after {max_retries} attempts")
            # Accept with issues or fail generation
```

### 5. Check Focus Score

```python
# Check if section heading is related to main topic
focus = calculate_focus_score(
    main_topic="AI in Healthcare",
    section_heading="Predictive Analytics for Patient Care"
)

if focus >= 0.7:
    print(f"Section is focused (score: {focus:.2f})")
else:
    print(f"Section is off-topic (score: {focus:.2f})")
    # Consider rejecting or regenerating
```

### 6. Check Redundancy

```python
# Check if new section is too similar to previous ones
is_redundant, similarity = context.check_redundancy_with_previous(
    new_content=section_content,
    threshold=0.75
)

if is_redundant:
    print(f"Redundant content detected (similarity: {similarity:.2f})")
    # Regenerate with stricter exclusions
```

### 7. Score Final Post Quality

```python
# After all sections generated
post_dict = {
    "content": "\n\n".join(sections),
    "technicalMetadata": {
        "dataInputs": ["EHR records", "Lab results"],
        "integrations": ["FHIR/HL7"],
        "kpis": [{"metric": "Turnaround time", "target": "<24h"}]
    },
    "sectionBudgets": budgets
}

quality_score = score_post_quality(post_dict, "feature")

print(f"Overall Score: {quality_score.overallScore}/100")
print(f"Length: {quality_score.lengthCompliance}/100")
print(f"Redundancy: {quality_score.redundancyScore}/100")
print(f"Completeness: {quality_score.completenessScore}/100")
print(f"Focus: {quality_score.focusScore}/100")
print(f"Actionability: {quality_score.actionabilityScore}/100")

if quality_score.issues:
    print(f"Issues: {quality_score.issues}")
```

### 8. Check Quality Gate

```python
if passes_quality_gate(quality_score):
    # Publish post
    await publish_post(post)
else:
    # Show issues to user or regenerate
    if quality_score.overallScore < 75:
        print("Failed: Overall score below threshold")
    if quality_score.lengthCompliance < 60:
        print("Critical: Length way off target")
    if quality_score.redundancyScore < 50:
        print("Critical: High redundancy detected")
```

### 9. Validate CTA Quality

```python
# Check conclusion for strong call-to-action
passes, issues, score = validate_cta_quality(conclusion_content)

if not passes:
    # Regenerate with CTA template
    template = get_conclusion_template(
        main_topic="AI in Healthcare",
        key_sections=["Predictive Analytics", "Medical Imaging", "Drug Discovery"],
        voice="Professional",
        target_action="implement pilot program"
    )

    # Use template to regenerate conclusion
    conclusion = await llm.generate(template)
```

### 10. Detect Domain and Apply Guardrails

```python
# Detect if content requires compliance guardrails
domain, confidence = detect_content_domain(
    topic="AI Diagnostics in Hospital Emergency Rooms",
    sources=sources
)

if domain:
    print(f"Detected domain: {domain} (confidence: {confidence:.2f})")

    # Generate required guardrails
    guardrails = generate_guardrails_requirements(domain, confidence)

    print(f"Privacy notes: {guardrails['dataPrivacyNotes']}")
    print(f"Compliance: {guardrails['complianceRequirements']}")
    print(f"Human review required: {guardrails['humanReviewRequired']}")

    # Add disclaimer to post
    post.content += f"\n\n---\n\n**Disclaimer**: {guardrails['disclaimer_text']}"

    # Validate compliance
    compliant, issues = validate_guardrails_compliance(post.content, domain)
    if not compliant:
        print(f"Compliance issues: {issues}")
```

---

## Thresholds & Targets

| Metric | Threshold | Target | Notes |
|--------|-----------|--------|-------|
| **Word Budget Tolerance** | ±10% | Within range | 200-word budget allows 180-220 |
| **Focus Score** | ≥0.7 | ≥0.8 | Below 0.7 = off-topic |
| **Redundancy Similarity** | <0.75 | <0.5 | Above 0.75 = too similar |
| **Overall Quality** | ≥75/100 | ≥85/100 | Below 75 fails gate |
| **Length Compliance** | ≥60/100 | ≥80/100 | Below 60 = critical failure |
| **Redundancy Score** | ≥50/100 | ≥70/100 | Below 50 = critical failure |
| **CTA Score** | ≥60/100 | ≥80/100 | Below 60 = weak CTA |
| **Domain Confidence** | ≥0.3 | ≥0.5 | Below 0.3 = ignore |

---

## Weight Configuration

### Section Budget Weights
- **Intro**: 0.7x (lighter)
- **Core**: 1.0x (standard)
- **Conclusion**: 0.8x (medium)

### Quality Score Weights
- **Length Compliance**: 30%
- **Redundancy**: 25%
- **Completeness**: 20%
- **Focus**: 15%
- **Actionability**: 10%

---

## Error Handling

```python
try:
    budgets = calculate_section_budgets(target_length, num_sections, headings)
except ValueError as e:
    # Handle invalid target_length or num_sections
    logger.error(f"Budget calculation failed: {e}")
    # Fall back to default budgets

try:
    score = calculate_focus_score(topic, heading)
except Exception as e:
    # Handle model loading failures
    logger.error(f"Focus scoring failed: {e}")
    # Fall back to keyword matching or skip validation

try:
    quality_score = score_post_quality(post_dict, target_length)
except Exception as e:
    # Handle scoring failures
    logger.error(f"Quality scoring failed: {e}")
    # Proceed without quality score (but log for review)
```

---

## Performance Considerations

1. **Lazy Loading**: sentence-transformers model loads on first use (~500MB)
   - First call may take 2-3 seconds
   - Subsequent calls are fast (<100ms)

2. **Caching**: Consider caching embeddings for common topics/headings

3. **Batch Processing**: Calculate focus scores for all sections at once if possible

4. **Async Operations**: All LLM calls should be async to avoid blocking

---

## Integration Checklist

- [ ] Import quality functions in `generation.py`
- [ ] Calculate section budgets after outline generation
- [ ] Initialize `SectionContext` before section loop
- [ ] Pass word budgets to section prompt
- [ ] Pass excluded concepts to section prompt
- [ ] Validate each section before accepting
- [ ] Implement retry logic for failed validations
- [ ] Extract technical metadata from sections
- [ ] Score final post quality
- [ ] Check quality gate before publishing
- [ ] Detect domain and apply guardrails
- [ ] Store quality score in post model
- [ ] Add quality score display to UI (P2 task)

---

## Examples from Codebase

See detailed examples in:
- `docs/plans/QUALITY_SYSTEM_IMPLEMENTATION.md` - Full system documentation
- `docs/plans/CONTENT_QUALITY_IMPROVEMENTS.md` - Original problem analysis
- `backend/app/core/quality.py` - Function implementations with docstrings
- `backend/app/prompts/v1_0/section.py` - Enhanced section prompt
- `backend/app/prompts/v1_0/outline.py` - Enhanced outline prompt
