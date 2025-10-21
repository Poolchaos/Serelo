# Implementation Plan 51: Output Length Control

**Target Gap:** GAP-PG04
**Priority:** MEDIUM - Post Generator
**Estimated Effort:** 3 days (Backend engineer)
**Owner:** Backend team

## Overview

Add precise word count control to post generation, allowing users to specify exact target lengths (e.g., "exactly 2500 words").

## Objectives

1. Add `word_count_target` parameter to generation config
2. Modify prompts to emphasize length requirements
3. Post-generation validation (warn if deviation >10%)
4. Frontend UI for length input
5. Analytics: Track length accuracy
6. Implement iterative refinement for length compliance

## Current State

**Problems:**
- ❌ Only approximate lengths (snippet/feature/deep-dive)
- ❌ Output often overshoots or undershoots target by 20-30%
- ❌ No user control for exact word count
- ❌ No validation or warnings

**Current Length Options:**
- `snippet`: 300-500 words
- `feature`: 1500-3000 words
- `deep-dive`: 3000-5000 words
- `pillar`: 5000-10000 words

## Implementation

### Phase 1: Schema Updates (0.5 days)

**File:** `backend/app/schemas/post_generation.py`

```python
from pydantic import BaseModel, Field, validator
from typing import Optional, Literal

class GenerationConfig(BaseModel):
    target_length: Literal['snippet', 'feature', 'deep-dive', 'pillar'] = 'feature'

    # NEW: Exact word count target (optional, overrides target_length)
    word_count_target: Optional[int] = Field(
        None,
        ge=100,
        le=15000,
        description="Exact word count target (±5% tolerance)"
    )

    # NEW: Strictness level
    length_strictness: Literal['flexible', 'strict'] = Field(
        'flexible',
        description="flexible: ±20% tolerance, strict: ±5% tolerance"
    )

    tone: Literal['professional', 'casual', 'academic', 'conversational'] = 'professional'
    writing_style: Literal['informative', 'persuasive', 'entertaining'] = 'informative'

    @validator('word_count_target')
    def validate_word_count(cls, v, values):
        """Ensure word count is reasonable"""
        if v is not None:
            if v < 100:
                raise ValueError("Minimum word count is 100")
            if v > 15000:
                raise ValueError("Maximum word count is 15,000 (consider breaking into multiple posts)")
        return v

    def get_effective_word_count_range(self) -> tuple:
        """Get min/max word count based on config"""
        if self.word_count_target:
            # Strict: ±5%, Flexible: ±20%
            tolerance = 0.05 if self.length_strictness == 'strict' else 0.20
            min_words = int(self.word_count_target * (1 - tolerance))
            max_words = int(self.word_count_target * (1 + tolerance))
            return (min_words, max_words)
        else:
            # Use predefined ranges
            ranges = {
                'snippet': (300, 500),
                'feature': (1500, 3000),
                'deep-dive': (3000, 5000),
                'pillar': (5000, 10000)
            }
            return ranges[self.target_length]
```

### Phase 2: Prompt Engineering (1 day)

**File:** `backend/app/prompts/v1_0/content.py` (modify existing)

```python
def build_content_prompt(
    outline: dict,
    config: GenerationConfig,
    sources: list
) -> str:
    """Build content generation prompt with length emphasis"""

    min_words, max_words = config.get_effective_word_count_range()
    target_words = config.word_count_target or (min_words + max_words) // 2

    # Length instruction based on strictness
    if config.word_count_target and config.length_strictness == 'strict':
        length_instruction = f"""
**CRITICAL REQUIREMENT: EXACT WORD COUNT**

You MUST generate content with EXACTLY {target_words} words (±5% tolerance).

Word Count Range: {min_words}-{max_words} words

INSTRUCTIONS FOR MEETING WORD COUNT:
1. Plan your content structure before writing
2. Allocate words per section:
   - Introduction: ~{int(target_words * 0.10)} words
   - Main body: ~{int(target_words * 0.75)} words (split across sections)
   - Conclusion: ~{int(target_words * 0.10)} words
   - CTA: ~{int(target_words * 0.05)} words

3. If you finish early:
   - Add more examples or case studies
   - Expand on key points with additional details
   - Include relevant statistics or research
   - Add transition paragraphs between sections

4. If you're running long:
   - Remove redundant explanations
   - Condense examples
   - Remove less important subsections
   - Tighten prose (remove filler words)

5. Count your words as you write. Stop when you reach {max_words} words.

VALIDATION: After generation, the word count will be validated. Content with word count outside the range will be rejected.
"""
    else:
        length_instruction = f"""
**TARGET LENGTH: {target_words} words**

Aim for approximately {target_words} words. Minor variations (±20%) are acceptable if needed for content quality.

Minimum: {min_words} words
Maximum: {max_words} words
"""

    prompt = f"""You are a professional content writer creating a blog post.

{length_instruction}

**Topic:** {outline['title']}

**Outline:**
{format_outline(outline)}

**Writing Style:**
- Tone: {config.tone}
- Style: {config.writing_style}

**Sources to Reference:**
{format_sources(sources)}

Write comprehensive, engaging content that follows the outline and meets the exact word count requirement.
"""

    return prompt
```

### Phase 3: Post-Generation Validation (0.5 days)

**File:** `backend/app/tasks/generation.py` (modify existing)

```python
async def stage_2_content_generation(
    job_id: str,
    outline: dict,
    config: GenerationConfig,
    sources: list
) -> dict:
    """Generate content with length validation"""

    # Generate content
    prompt = build_content_prompt(outline, config, sources)
    response = await llm_provider.generate(prompt)
    content_md = response['content']

    # Validate word count
    actual_word_count = count_words(content_md)
    min_words, max_words = config.get_effective_word_count_range()
    target_words = config.word_count_target or (min_words + max_words) // 2

    # Calculate deviation
    deviation_pct = abs(actual_word_count - target_words) / target_words

    validation_result = {
        'actual_word_count': actual_word_count,
        'target_word_count': target_words,
        'min_acceptable': min_words,
        'max_acceptable': max_words,
        'deviation_pct': deviation_pct,
        'in_range': min_words <= actual_word_count <= max_words
    }

    # If strict mode and out of range, retry once
    if config.length_strictness == 'strict' and not validation_result['in_range']:
        logger.warning(f"Length out of range: {actual_word_count} words (target: {target_words}). Retrying...")

        # Retry with more explicit instruction
        retry_prompt = prompt + f"""

**RETRY INSTRUCTION:**
Your previous attempt generated {actual_word_count} words, which is outside the acceptable range ({min_words}-{max_words}).

Please regenerate with the EXACT word count of {target_words} words.

Current status: {'TOO SHORT - ADD MORE CONTENT' if actual_word_count < min_words else 'TOO LONG - CONDENSE CONTENT'}
"""

        response = await llm_provider.generate(retry_prompt)
        content_md = response['content']
        actual_word_count = count_words(content_md)

        # Update validation
        validation_result['actual_word_count'] = actual_word_count
        validation_result['in_range'] = min_words <= actual_word_count <= max_words
        validation_result['retry_attempted'] = True

    # Add warning if still out of range
    if not validation_result['in_range']:
        logger.warning(f"⚠️ Word count validation failed: {actual_word_count} words (target: {min_words}-{max_words})")

    return {
        'content_md': content_md,
        'word_count': actual_word_count,
        'length_validation': validation_result
    }


def count_words(markdown: str) -> int:
    """
    Count words in markdown (excluding code blocks, headers, links).
    More accurate than simple split().
    """
    import re

    # Remove code blocks
    text = re.sub(r'```[\s\S]*?```', '', markdown)
    # Remove inline code
    text = re.sub(r'`[^`]+`', '', text)
    # Remove URLs
    text = re.sub(r'https?://[^\s]+', '', text)
    # Remove markdown syntax
    text = re.sub(r'[#*_\[\]()]', '', text)

    # Count words
    words = [w for w in text.split() if len(w) > 0]
    return len(words)
```

### Phase 4: Frontend UI (1 day)

**File:** `frontend/src/components/generation/LengthControl.tsx`

```tsx
import React, { useState } from 'react';
import {
  Box, TextField, Select, MenuItem, FormControl, FormLabel,
  RadioGroup, Radio, FormControlLabel, Slider, Typography, Alert
} from '@mui/material';

interface LengthControlProps {
  value: {
    target_length?: string;
    word_count_target?: number;
    length_strictness?: string;
  };
  onChange: (value: any) => void;
}

export function LengthControl({ value, onChange }: LengthControlProps) {
  const [mode, setMode] = useState<'preset' | 'custom'>(
    value.word_count_target ? 'custom' : 'preset'
  );

  const presetRanges = {
    snippet: '300-500 words (Quick read, 2-3 min)',
    feature: '1,500-3,000 words (Standard article, 8-15 min)',
    'deep-dive': '3,000-5,000 words (Comprehensive guide, 15-25 min)',
    pillar: '5,000-10,000 words (Ultimate guide, 25-50 min)'
  };

  const handleModeChange = (newMode: 'preset' | 'custom') => {
    setMode(newMode);
    if (newMode === 'preset') {
      onChange({
        target_length: 'feature',
        word_count_target: null,
        length_strictness: 'flexible'
      });
    } else {
      onChange({
        target_length: null,
        word_count_target: 2000,
        length_strictness: 'strict'
      });
    }
  };

  return (
    <Box>
      <FormControl component="fieldset">
        <FormLabel>Length Control</FormLabel>
        <RadioGroup
          row
          value={mode}
          onChange={(e) => handleModeChange(e.target.value as any)}
        >
          <FormControlLabel
            value="preset"
            control={<Radio />}
            label="Preset Lengths"
          />
          <FormControlLabel
            value="custom"
            control={<Radio />}
            label="Exact Word Count"
          />
        </RadioGroup>
      </FormControl>

      {mode === 'preset' ? (
        <Box sx={{ mt: 2 }}>
          <FormControl fullWidth>
            <FormLabel>Choose Length</FormLabel>
            <Select
              value={value.target_length || 'feature'}
              onChange={(e) => onChange({ ...value, target_length: e.target.value })}
            >
              {Object.entries(presetRanges).map(([key, label]) => (
                <MenuItem key={key} value={key}>
                  {label}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        </Box>
      ) : (
        <Box sx={{ mt: 2 }}>
          <FormLabel>Target Word Count</FormLabel>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mt: 1 }}>
            <Slider
              value={value.word_count_target || 2000}
              onChange={(_, newValue) => onChange({ ...value, word_count_target: newValue })}
              min={100}
              max={10000}
              step={100}
              marks={[
                { value: 100, label: '100' },
                { value: 2500, label: '2,500' },
                { value: 5000, label: '5,000' },
                { value: 10000, label: '10,000' }
              ]}
              sx={{ flex: 1 }}
            />
            <TextField
              type="number"
              value={value.word_count_target || 2000}
              onChange={(e) => onChange({ ...value, word_count_target: parseInt(e.target.value) })}
              inputProps={{ min: 100, max: 15000, step: 100 }}
              sx={{ width: 120 }}
            />
          </Box>

          <FormControl sx={{ mt: 2 }}>
            <FormLabel>Strictness</FormLabel>
            <RadioGroup
              row
              value={value.length_strictness || 'flexible'}
              onChange={(e) => onChange({ ...value, length_strictness: e.target.value })}
            >
              <FormControlLabel
                value="flexible"
                control={<Radio />}
                label="Flexible (±20%)"
              />
              <FormControlLabel
                value="strict"
                control={<Radio />}
                label="Strict (±5%)"
              />
            </RadioGroup>
          </FormControl>

          {value.length_strictness === 'strict' && (
            <Alert severity="info" sx={{ mt: 2 }}>
              <strong>Strict mode:</strong> AI will attempt to match exact word count. May require
              longer generation time. Acceptable range: {Math.floor((value.word_count_target || 2000) * 0.95)}-
              {Math.ceil((value.word_count_target || 2000) * 1.05)} words.
            </Alert>
          )}

          <Typography variant="caption" sx={{ display: 'block', mt: 1, color: '#666' }}>
            Estimated reading time: ~{Math.round((value.word_count_target || 2000) / 200)} minutes
          </Typography>
        </Box>
      )}
    </Box>
  );
}
```

**Display Length Validation in Post Review:**

```tsx
// frontend/src/components/posts/PostReview.tsx
function LengthValidationAlert({ validation }) {
  if (validation.in_range) {
    return (
      <Alert severity="success">
        ✅ Length: {validation.actual_word_count} words (target: {validation.target_word_count})
      </Alert>
    );
  }

  const deviation = Math.abs(validation.actual_word_count - validation.target_word_count);
  const deviationPct = (deviation / validation.target_word_count * 100).toFixed(1);

  return (
    <Alert severity="warning">
      ⚠️ Length: {validation.actual_word_count} words (target: {validation.target_word_count})
      <br />
      Deviation: {deviation} words ({deviationPct}%)
      <br />
      Acceptable range: {validation.min_acceptable}-{validation.max_acceptable} words
    </Alert>
  );
}
```

## Testing

### Unit Tests

```python
# tests/unit/test_length_control.py
import pytest
from app.tasks.generation import count_words

def test_count_words():
    # Basic text
    assert count_words("Hello world") == 2

    # With markdown
    assert count_words("# Hello\n\nThis is **bold** text.") == 4

    # With code blocks (should be excluded)
    text = "Some text\n```python\nprint('hello')\n```\nMore text"
    assert count_words(text) == 4  # "Some text More text"

    # With URLs (should be excluded)
    assert count_words("Check https://example.com for more") == 3

@pytest.mark.asyncio
async def test_length_validation():
    config = GenerationConfig(
        word_count_target=2000,
        length_strictness='strict'
    )

    # Generate content
    result = await stage_2_content_generation(
        job_id="test",
        outline={'title': 'Test'},
        config=config,
        sources=[]
    )

    # Validate
    validation = result['length_validation']
    assert validation['target_word_count'] == 2000
    assert 1900 <= validation['actual_word_count'] <= 2100  # ±5%
```

### Manual Testing

1. **Test preset lengths:**
   - Generate "snippet" → 300-500 words
   - Generate "feature" → 1500-3000 words

2. **Test exact word count:**
   - Set target: 2000 words, strict mode
   - Generate → verify within 1900-2100 words

3. **Test flexible vs strict:**
   - Flexible: Should accept ±20% deviation
   - Strict: Should retry if >±5% deviation

## Rollout

1. **Phase 1:** Schema updates (0.5 days)
2. **Phase 2:** Prompt engineering (1 day)
3. **Phase 3:** Validation logic (0.5 days)
4. **Phase 4:** Frontend UI (1 day)

## Success Criteria

- ✅ Users can specify exact word count (100-15,000)
- ✅ Strict mode achieves ±5% accuracy
- ✅ Flexible mode achieves ±20% accuracy
- ✅ Validation warnings shown if out of range
- ✅ Retry logic attempts to fix length issues
- ✅ Frontend UI intuitive (slider + text input)

## Estimated Time

- **Total:** 3 days (Backend engineer)
  - Schema: 0.5 days
  - Prompts: 1 day
  - Validation: 0.5 days
  - Frontend: 1 day

## Dependencies

- Existing generation pipeline
- LLM provider
- Frontend generation UI

## Future Enhancements

1. **Iterative Refinement:** If too short/long, automatically expand/condense
2. **Section-Level Control:** Specify length per section
3. **Length Prediction:** Estimate final length from outline
4. **Analytics:** Track length accuracy over time
5. **Auto-Split:** If >10k words, suggest splitting into series
