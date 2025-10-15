# Content Quality Improvements - Implementation Plan

**Date:** 2025-10-14
**Status:** Planning
**Priority:** P0 (Critical Quality Issues)

## Executive Summary

Analysis of generated content reveals systematic quality issues:
- Length creep (3000+ words for 800-1200 targets)
- Concept repetition across sections
- Missing technical details (data inputs, integrations, KPIs)
- Topic drift and tangential sections
- No compliance considerations
- Missing actionable CTAs

This plan addresses these through systematic improvements to prompts, models, and validation.

---

## Problem Analysis

### 1. Length Exceeds Target (CRITICAL)
**Current:** 3000+ words generated for 800-1200 word target
**Root Cause:** Section word counts multiply without budget control
**Impact:** Poor user experience, wasted tokens, unfocused content

### 2. Repetition Within Posts
**Current:** Same concepts repeated 5+ times across sections
**Root Cause:** No context sharing between section generations
**Impact:** Redundant content, poor readability, wasted words

### 3. Missing Technical Details
**Current:** Generic benefits without implementation specifics
**Root Cause:** No structured metadata requirements
**Impact:** Low actionability, surface-level content

### 4. Topic Drift
**Current:** Extra sections on ethics, future trends, etc.
**Root Cause:** No semantic relevance checking during outline
**Impact:** Unfocused posts, length bloat

### 5. No Compliance Considerations
**Current:** Healthcare/finance content lacks privacy/regulatory notes
**Root Cause:** No domain-aware guardrails
**Impact:** Potentially risky content

### 6. Missing CTAs
**Current:** Posts end with generic summaries
**Root Cause:** No CTA enforcement in conclusion sections
**Impact:** Low reader engagement

---

## Solution Architecture

### Phase 1: Data Model Extensions (P0)

**1.1 Extended Post Metadata**
```python
class TechnicalMetadata(BaseModel):
    """Technical implementation details."""
    data_inputs: List[str] = Field(default_factory=list, alias="dataInputs")
    integrations: List[str] = Field(default_factory=list)
    kpis: List[KPIMetric] = Field(default_factory=list)

class KPIMetric(BaseModel):
    """Key performance indicator."""
    metric: str  # "turnaround time", "cost per claim"
    direction: str  # "↑", "↓", "stable"
    target: Optional[str] = None  # "< 24 hours", "20% reduction"

class GuardrailsMetadata(BaseModel):
    """Compliance and safety considerations."""
    data_privacy_notes: Optional[str] = Field(default=None, alias="dataPrivacyNotes")
    compliance_requirements: List[str] = Field(default_factory=list, alias="complianceRequirements")
    human_review_required: bool = Field(default=False, alias="humanReviewRequired")
    audit_trail_notes: Optional[str] = Field(default=None, alias="auditTrailNotes")
```

**1.2 Section Budget Tracking**
```python
class SectionBudget(BaseModel):
    """Word budget allocation for sections."""
    section_index: int = Field(alias="sectionIndex")
    heading: str
    min_words: int = Field(alias="minWords")
    max_words: int = Field(alias="maxWords")
    actual_words: Optional[int] = Field(default=None, alias="actualWords")
```

**1.3 Quality Scores**
```python
class ContentQualityScore(BaseModel):
    """Post-generation quality metrics."""
    overall_score: float = Field(alias="overallScore")  # 0-100
    length_compliance: float = Field(alias="lengthCompliance")  # 0-100
    redundancy_score: float = Field(alias="redundancyScore")  # 0-100 (higher = less redundant)
    completeness_score: float = Field(alias="completenessScore")  # 0-100
    focus_score: float = Field(alias="focusScore")  # 0-100
    actionability_score: float = Field(alias="actionabilityScore")  # 0-100
    issues: List[str] = Field(default_factory=list)
```

---

### Phase 2: Outline Generation Improvements (P0)

**2.1 Core Angle Definition**
- Add `coreAngle` field to generation request
- Require user to specify ONE clear angle: "Benefits of AI", "Implementation steps", "Use cases comparison"
- Reject outlines where sections deviate from core angle

**2.2 Section Budget Calculator**
```python
def calculate_section_budgets(target_length: str, num_sections: int) -> List[SectionBudget]:
    """
    Allocate word budget per section.

    Example for 'feature' (800-1200 words):
    - 5 sections → 160-240 words each
    - Intro section: 120-180 words (lighter)
    - Core sections: 180-260 words
    - Conclusion: 140-200 words (lighter, includes CTA)
    """
    length_targets = {
        "snippet": (300, 500),
        "feature": (800, 1200),
        "deep-dive": (1500, 2000),
        "pillar": (2500, 3500)
    }
    min_total, max_total = length_targets[target_length]

    # Allocate with section weighting
    intro_weight = 0.7
    core_weight = 1.0
    conclusion_weight = 0.8

    # Calculate per-section budgets...
```

**2.3 Focus Score Calculation**
```python
def calculate_focus_score(main_topic: str, section_heading: str) -> float:
    """
    Use sentence embeddings to measure semantic similarity.
    Return score 0.0-1.0.
    """
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer('all-MiniLM-L6-v2')

    topic_embedding = model.encode(main_topic)
    section_embedding = model.encode(section_heading)

    similarity = cosine_similarity(topic_embedding, section_embedding)
    return float(similarity)
```

**2.4 Updated Outline Prompt Template**
```
TASK: Generate outline for post on: {topic}
CORE ANGLE: {coreAngle}
TARGET LENGTH: {totalWords} words
SECTIONS: {numSections} sections

STRICT REQUIREMENTS:
1. EVERY section must directly support the core angle
2. Section budgets (STRICT):
   - Intro: {introMinWords}-{introMaxWords} words
   - Section 2-{n-1}: {coreMinWords}-{coreMaxWords} words each
   - Conclusion: {conclusionMinWords}-{conclusionMaxWords} words
3. NO tangential topics (ethics, future trends unless specified in core angle)
4. For {domain} topics, include guardrails section

OUTPUT SCHEMA:
{
  "h1": "string (50-70 chars)",
  "coreAngle": "string (verified match to input)",
  "sections": [
    {
      "h2": "string (3-8 words)",
      "h3s": ["string"],
      "focusScore": float,  // Auto-calculated, must be > 0.7
      "wordBudget": {"min": int, "max": int},
      "technicalRequirements": {
        "needsDataInputs": bool,
        "needsIntegrations": bool,
        "needsKPIs": bool
      }
    }
  ]
}

REJECTION CRITERIA:
- Any section with focusScore < 0.7
- Total sections exceeding {maxSections}
- Missing technical requirements for use-case posts
```

---

### Phase 3: Section Generation Improvements (P0)

**3.1 Context Accumulator**
```python
class SectionContext:
    """Track generated content to prevent repetition."""
    def __init__(self):
        self.generated_concepts = set()
        self.section_summaries = []
        self.key_phrases = []

    def add_section(self, heading: str, content: str):
        """Extract and store key concepts from generated section."""
        # Extract noun phrases, key concepts
        concepts = extract_key_concepts(content)
        self.generated_concepts.update(concepts)

        # Store summary
        summary = summarize_section(content, max_words=50)
        self.section_summaries.append({
            "heading": heading,
            "summary": summary
        })

    def get_exclusions(self) -> str:
        """Format exclusions for next section prompt."""
        return "\n".join([
            f"- {concept}" for concept in self.generated_concepts
        ])
```

**3.2 Updated Section Prompt Template**
```
Draft content for: {heading}

PREVIOUS CONTEXT:
{previousSectionSummaries}

CONCEPTS ALREADY COVERED (DO NOT REPEAT):
{excludedConcepts}

WORD BUDGET: {minWords}-{maxWords} words (STRICT)

TECHNICAL REQUIREMENTS:
{if needsDataInputs}
- Data Inputs: List 2-4 specific data sources/types
{endif}
{if needsIntegrations}
- Integration Points: Specify systems/standards (FHIR/HL7, PACS/DICOM, etc.)
{endif}
{if needsKPIs}
- KPIs: Provide 1-2 measurable metrics with direction (↑/↓)
{endif}

{if domain == 'healthcare' or domain == 'finance'}
COMPLIANCE NOTE: Include brief mention of data privacy/compliance requirements
{endif}

RULES:
1. Stay within {minWords}-{maxWords} words
2. Do NOT repeat concepts from previous sections
3. Focus ONLY on {heading} - no tangents
4. Include ALL required technical elements
5. Use concrete examples, not generic statements

Generate section now.
```

**3.3 Post-Section Validation**
```python
def validate_section(
    section_content: str,
    budget: SectionBudget,
    requirements: dict,
    context: SectionContext
) -> ValidationResult:
    """Validate generated section meets requirements."""

    issues = []
    word_count = count_words(section_content)

    # Length check
    if word_count > budget.max_words * 1.1:  # 10% tolerance
        issues.append(f"Exceeds budget: {word_count} > {budget.max_words}")

    # Redundancy check
    similarity = check_semantic_similarity(section_content, context.section_summaries)
    if similarity > 0.75:  # Too similar to existing content
        issues.append(f"High redundancy detected: {similarity:.2f}")

    # Technical requirements check
    if requirements.get("needsDataInputs"):
        if not extract_data_inputs(section_content):
            issues.append("Missing data inputs specification")

    if requirements.get("needsKPIs"):
        kpis = extract_kpis(section_content)
        if len(kpis) == 0:
            issues.append("Missing KPIs")

    return ValidationResult(
        passed=len(issues) == 0,
        issues=issues,
        word_count=word_count
    )
```

---

### Phase 4: Post-Generation Quality Checks (P0)

**4.1 Overall Quality Scorer**
```python
def score_post_quality(post: Post) -> ContentQualityScore:
    """Calculate comprehensive quality score."""

    # 1. Length Compliance (30%)
    target_min, target_max = get_length_targets(post.generation_config.targetLength)
    actual = post.word_count
    if target_min <= actual <= target_max:
        length_score = 100
    elif actual <= target_max * 1.1:  # 10% tolerance
        length_score = 80
    else:
        length_score = max(0, 100 - (actual - target_max) / target_max * 100)

    # 2. Redundancy (25%)
    redundancy_score = calculate_redundancy_score(post.content_blocks)

    # 3. Completeness (20%)
    completeness_score = calculate_completeness(
        post.technical_metadata,
        post.guardrails_metadata
    )

    # 4. Focus (15%)
    focus_score = calculate_overall_focus(
        post.generation_config.topic,
        post.content_blocks
    )

    # 5. Actionability (10%)
    actionability_score = check_cta_presence(post.content_blocks[-1])

    overall = (
        length_score * 0.30 +
        redundancy_score * 0.25 +
        completeness_score * 0.20 +
        focus_score * 0.15 +
        actionability_score * 0.10
    )

    issues = []
    if length_score < 80: issues.append(f"Length: {actual} words (target: {target_min}-{target_max})")
    if redundancy_score < 70: issues.append("High redundancy detected")
    if completeness_score < 70: issues.append("Missing technical details")
    if focus_score < 70: issues.append("Topic drift detected")
    if actionability_score < 50: issues.append("Weak or missing CTA")

    return ContentQualityScore(
        overall_score=overall,
        length_compliance=length_score,
        redundancy_score=redundancy_score,
        completeness_score=completeness_score,
        focus_score=focus_score,
        actionability_score=actionability_score,
        issues=issues
    )
```

**4.2 Quality Gate**
```python
def apply_quality_gate(post: Post, quality_score: ContentQualityScore) -> bool:
    """
    Determine if post passes quality gate.

    Pass threshold: 75/100
    Critical issues: Auto-fail
    """
    if quality_score.overall_score < 75:
        return False

    # Critical failures
    if quality_score.length_compliance < 60:  # >40% off target
        return False

    if quality_score.redundancy_score < 50:  # Extremely redundant
        return False

    return True
```

---

### Phase 5: CTA Enforcement (P1)

**5.1 Conclusion Section Template**
```
Draft conclusion for post titled: {h1}

REQUIREMENTS:
1. Summary: 2-3 sentences recapping key points (50-80 words)
2. Action Steps: 3-5 specific, actionable next steps
3. Timeline: Urgency indicator ("this week", "next quarter", etc.)

ACTION STEP FORMAT:
Each step must:
- Start with action verb (Assess, Implement, Schedule, Review, etc.)
- Be specific and concrete
- Be achievable by target audience

WORD BUDGET: {minWords}-{maxWords} words

Example:
## Next Steps

Hospitals can deploy these AI pilots in 90 days with measurable ROI. Here's how to start:

1. **Assess current state**: Audit your top 3 operational bottlenecks this week
2. **Select pilot**: Choose 1-2 use cases aligned with strategic priorities
3. **Secure stakeholders**: Schedule kick-off meetings with IT, clinical, and compliance teams
4. **Define success metrics**: Set baseline KPIs for 30/60/90 day milestones
5. **Allocate budget**: Reserve $50K-$150K for pilot phase

Generate conclusion now.
```

**5.2 CTA Validator**
```python
def validate_cta(conclusion_content: str) -> ActionabilityScore:
    """Check for quality CTA in conclusion."""

    # Extract action steps
    action_verbs = [
        'assess', 'implement', 'schedule', 'review', 'start', 'begin',
        'identify', 'secure', 'define', 'allocate', 'contact', 'download'
    ]

    sentences = sent_tokenize(conclusion_content.lower())
    action_count = 0

    for sentence in sentences:
        if any(verb in sentence for verb in action_verbs):
            action_count += 1

    # Check for timeline indicators
    timeline_indicators = [
        'this week', 'next week', 'this month', 'this quarter',
        '90 days', 'today', 'now', 'immediately'
    ]
    has_timeline = any(indicator in conclusion_content.lower()
                       for indicator in timeline_indicators)

    score = 0
    if action_count >= 3: score += 60
    elif action_count >= 1: score += 30

    if has_timeline: score += 40

    return ActionabilityScore(
        score=score,
        action_steps_count=action_count,
        has_timeline=has_timeline
    )
```

---

## Implementation Roadmap

### Sprint 1 (Week 1): Data Models & Infrastructure
- [ ] Add TechnicalMetadata, GuardrailsMetadata models
- [ ] Add SectionBudget tracking to Post model
- [ ] Add ContentQualityScore model
- [ ] Database migration for new fields
- [ ] Update API schemas

### Sprint 2 (Week 1-2): Outline Generation Improvements
- [ ] Implement section budget calculator
- [ ] Add focus score calculation (sentence-transformers)
- [ ] Update outline prompt with budget enforcement
- [ ] Add semantic filtering for irrelevant sections
- [ ] Update outline validation logic

### Sprint 3 (Week 2): Section Generation Improvements
- [ ] Implement SectionContext accumulator
- [ ] Update section prompt with exclusions
- [ ] Add post-section validation
- [ ] Implement technical requirements extraction
- [ ] Add retry logic for failed validations

### Sprint 4 (Week 3): Quality Scoring System
- [ ] Implement redundancy detector
- [ ] Implement completeness checker
- [ ] Implement focus score calculator
- [ ] Build overall quality scorer
- [ ] Add quality gate enforcement

### Sprint 5 (Week 3): CTA & Compliance
- [ ] Create conclusion template
- [ ] Implement CTA validator
- [ ] Add domain detection (healthcare, finance, etc.)
- [ ] Implement guardrails requirements
- [ ] Update prompts with compliance notes

### Sprint 6 (Week 4): Testing & Refinement
- [ ] Generate test posts across all lengths
- [ ] Validate quality scores
- [ ] Tune thresholds and weights
- [ ] Performance optimization
- [ ] Documentation updates

---

## Success Metrics

### Quality Improvements
- **Length Compliance**: 90%+ posts within ±10% of target
- **Redundancy**: < 20% semantic similarity between sections
- **Completeness**: 85%+ posts include required technical metadata
- **Focus**: 90%+ sections with focus score > 0.7
- **CTA Presence**: 95%+ posts include actionable next steps

### Performance
- **Generation Time**: < 20% increase vs. current
- **Token Usage**: < 10% increase (smarter, not longer prompts)
- **Quality Gate Pass Rate**: 80%+ on first generation

### User Satisfaction
- **Post Rating**: Average 8+/10
- **Edit Reduction**: 30% fewer words deleted by users
- **Publish Rate**: 50%+ posts published without major edits

---

## Risks & Mitigation

### Risk 1: Performance Degradation
**Mitigation**: Implement quality checks asynchronously where possible. Cache embeddings for focus scoring.

### Risk 2: False Positives in Redundancy Detection
**Mitigation**: Tune similarity thresholds carefully. Allow legitimate concept repetition (e.g., topic in intro + conclusion).

### Risk 3: Over-Constrained Prompts
**Mitigation**: A/B test prompt variations. Maintain balance between constraints and creativity.

### Risk 4: Technical Metadata Extraction Failures
**Mitigation**: Implement fallback to manual field population. Provide clear UX for users to add missing details.

---

## Open Questions

1. Should quality scores be visible to users or internal only?
2. What's the UX for failed quality gates? Regenerate auto or show user issues?
3. Do we need per-industry templates (healthcare, SaaS, finance) or one flexible system?
4. Should we implement auto-retry with adjusted prompts for failed validations?

---

## Appendix: Example Implementations

### A. Redundancy Detection
```python
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

model = SentenceTransformer('all-MiniLM-L6-v2')

def calculate_redundancy_score(content_blocks: List[ContentBlock]) -> float:
    """
    Calculate redundancy across sections.
    Returns 0-100 where 100 = no redundancy.
    """
    if len(content_blocks) < 2:
        return 100.0

    # Get embeddings for each section
    embeddings = []
    for block in content_blocks:
        emb = model.encode(block.content)
        embeddings.append(emb)

    # Calculate pairwise similarities
    similarities = []
    for i in range(len(embeddings)):
        for j in range(i + 1, len(embeddings)):
            sim = cosine_similarity([embeddings[i]], [embeddings[j]])[0][0]
            similarities.append(sim)

    if not similarities:
        return 100.0

    avg_similarity = sum(similarities) / len(similarities)

    # Convert to 0-100 score (lower similarity = higher score)
    score = (1.0 - avg_similarity) * 100
    return max(0.0, min(100.0, score))
```

### B. KPI Extraction
```python
import re

def extract_kpis(content: str) -> List[KPIMetric]:
    """Extract KPIs from content using pattern matching."""
    kpis = []

    # Patterns for KPI indicators
    patterns = [
        r'(\w+)\s+(↑|↓|increases?|decreases?|reduces?)',
        r'KPI[:\s]+(.+?)(?:\n|$)',
        r'(?:reduces?|lowers?|improves?)\s+(.+?)\s+by\s+(\d+%?)',
    ]

    for pattern in patterns:
        matches = re.finditer(pattern, content, re.IGNORECASE)
        for match in matches:
            metric = match.group(1).strip()
            direction = '↓' if 'decreas' in match.group(0).lower() or 'reduc' in match.group(0).lower() else '↑'

            kpis.append(KPIMetric(
                metric=metric,
                direction=direction,
                target=match.group(2) if len(match.groups()) > 1 else None
            ))

    return kpis
```

---

**Document Version:** 1.0
**Last Updated:** 2025-10-14
**Next Review:** After Sprint 3 completion
