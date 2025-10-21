# Implementation Plan 45: Readability Analysis

**Target Gap:** GAP-SEO04
**Priority:** MEDIUM - SEO
**Estimated Effort:** 3 days (Backend + Frontend engineer)
**Owner:** Full-stack team

## Overview

Expose readability metrics (Flesch Reading Ease score) to users with actionable recommendations. Currently, readability is calculated internally but not shown in UI.

## Objectives

1. Display readability score in post editor
2. Provide grade-level interpretation
3. Give actionable improvement suggestions
4. Add readability target recommendations by platform
5. Track readability trends over time

## Current State

**Partial Implementation:**
- ✅ `InternalSEOAnalysis` model has `flesch_reading_ease` and `reading_level` fields
- ✅ Textstat library calculates scores
- ❌ Not displayed in UI
- ❌ No recommendations provided
- ❌ No platform-specific targets

**Flesch Reading Ease Scale:**
- 90-100: Very Easy (5th grade)
- 80-89: Easy (6th grade)
- 70-79: Fairly Easy (7th grade)
- 60-69: Standard (8th-9th grade) ← **Target for general audience**
- 50-59: Fairly Difficult (10th-12th grade)
- 30-49: Difficult (College)
- 0-29: Very Difficult (Graduate level)

## Implementation

### Phase 1: Backend - Enhanced Readability Service (1 day)

**File:** `backend/app/services/readability_service.py`

```python
from textstat import (
    flesch_reading_ease,
    flesch_kincaid_grade,
    smog_index,
    coleman_liau_index,
    automated_readability_index,
    dale_chall_readability_score,
    difficult_words,
    linsear_write_formula,
    gunning_fog,
    text_standard,
)
from typing import List, Dict
import re

class ReadabilityService:
    def analyze(self, text: str) -> Dict:
        """
        Comprehensive readability analysis.
        Returns scores, grade level, and recommendations.
        """
        # Clean text (remove markdown)
        clean_text = self._clean_markdown(text)

        # Calculate scores
        flesch_score = flesch_reading_ease(clean_text)
        fk_grade = flesch_kincaid_grade(clean_text)

        # Get interpretation
        interpretation = self._interpret_flesch_score(flesch_score)

        # Analyze text characteristics
        stats = self._get_text_stats(clean_text)

        # Generate recommendations
        recommendations = self._generate_recommendations(flesch_score, stats)

        return {
            'flesch_reading_ease': round(flesch_score, 1),
            'flesch_kincaid_grade': round(fk_grade, 1),
            'interpretation': interpretation,
            'text_stats': stats,
            'recommendations': recommendations,
            'target_range': {
                'min': 60,
                'max': 70,
                'label': 'Standard (8th-9th grade)'
            }
        }

    def _clean_markdown(self, text: str) -> str:
        """Remove markdown syntax for accurate word counting"""
        # Remove code blocks
        text = re.sub(r'```[\s\S]*?```', '', text)
        # Remove inline code
        text = re.sub(r'`[^`]+`', '', text)
        # Remove headers
        text = re.sub(r'#+\s', '', text)
        # Remove emphasis
        text = re.sub(r'[*_]{1,2}([^*_]+)[*_]{1,2}', r'\1', text)
        # Remove links
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
        # Remove list markers
        text = re.sub(r'^\s*[-*+]\s', '', text, flags=re.MULTILINE)
        return text

    def _interpret_flesch_score(self, score: float) -> Dict:
        """Interpret Flesch Reading Ease score"""
        if score >= 90:
            return {
                'level': 'Very Easy',
                'grade': '5th grade',
                'color': 'green',
                'emoji': '😊'
            }
        elif score >= 80:
            return {
                'level': 'Easy',
                'grade': '6th grade',
                'color': 'lightgreen',
                'emoji': '😃'
            }
        elif score >= 70:
            return {
                'level': 'Fairly Easy',
                'grade': '7th grade',
                'color': 'lightgreen',
                'emoji': '🙂'
            }
        elif score >= 60:
            return {
                'level': 'Standard',
                'grade': '8th-9th grade',
                'color': 'blue',
                'emoji': '👍'
            }
        elif score >= 50:
            return {
                'level': 'Fairly Difficult',
                'grade': '10th-12th grade',
                'color': 'orange',
                'emoji': '🤔'
            }
        elif score >= 30:
            return {
                'level': 'Difficult',
                'grade': 'College',
                'color': 'red',
                'emoji': '😰'
            }
        else:
            return {
                'level': 'Very Difficult',
                'grade': 'Graduate',
                'color': 'darkred',
                'emoji': '😱'
            }

    def _get_text_stats(self, text: str) -> Dict:
        """Get detailed text statistics"""
        sentences = text.count('.') + text.count('!') + text.count('?')
        words = len(text.split())
        syllables = textstat.syllable_count(text)
        difficult_words_count = difficult_words(text)

        avg_sentence_length = round(words / sentences, 1) if sentences > 0 else 0
        avg_syllables_per_word = round(syllables / words, 2) if words > 0 else 0

        return {
            'sentences': sentences,
            'words': words,
            'syllables': syllables,
            'difficult_words': difficult_words_count,
            'avg_sentence_length': avg_sentence_length,
            'avg_syllables_per_word': avg_syllables_per_word,
        }

    def _generate_recommendations(self, score: float, stats: Dict) -> List[Dict]:
        """Generate actionable recommendations"""
        recommendations = []

        # Target score: 60-70 (Standard, 8th-9th grade)
        if score < 60:
            # Too difficult
            if stats['avg_sentence_length'] > 20:
                recommendations.append({
                    'type': 'sentence_length',
                    'severity': 'high',
                    'message': f"Sentences are too long (avg {stats['avg_sentence_length']} words). Aim for 15-20 words per sentence.",
                    'action': 'Split long sentences with periods or semicolons.'
                })

            if stats['avg_syllables_per_word'] > 1.7:
                recommendations.append({
                    'type': 'word_complexity',
                    'severity': 'medium',
                    'message': f"Words are too complex (avg {stats['avg_syllables_per_word']} syllables/word). Use simpler alternatives.",
                    'action': 'Replace multi-syllable words with simpler synonyms. E.g., "utilize" → "use".'
                })

            if stats['difficult_words'] > stats['words'] * 0.1:
                recommendations.append({
                    'type': 'difficult_words',
                    'severity': 'medium',
                    'message': f"{stats['difficult_words']} difficult words detected. Simplify vocabulary.",
                    'action': 'Use everyday language. Avoid jargon unless necessary.'
                })

        elif score > 70:
            # Too easy (might lack depth)
            recommendations.append({
                'type': 'simplicity',
                'severity': 'low',
                'message': 'Content is very simple. Ensure it provides sufficient depth.',
                'action': 'Add nuance where appropriate, but maintain clarity.'
            })

        if not recommendations:
            # In target range
            recommendations.append({
                'type': 'success',
                'severity': 'none',
                'message': 'Readability is excellent for a general audience!',
                'action': None
            })

        return recommendations

    def get_platform_targets(self, platform: str) -> Dict:
        """Get readability targets by platform"""
        targets = {
            'linkedin': {
                'min_score': 50,
                'max_score': 70,
                'grade': '10th-12th grade',
                'reason': 'Professional audience, tolerates moderate complexity'
            },
            'twitter': {
                'min_score': 70,
                'max_score': 90,
                'grade': '6th-7th grade',
                'reason': 'Short-form, fast consumption. Keep it simple.'
            },
            'facebook': {
                'min_score': 60,
                'max_score': 80,
                'grade': '8th-9th grade',
                'reason': 'General audience, prefer straightforward content'
            },
            'instagram': {
                'min_score': 70,
                'max_score': 90,
                'grade': '6th-8th grade',
                'reason': 'Visual platform, text should be easy to scan'
            },
            'blog': {
                'min_score': 55,
                'max_score': 70,
                'grade': '9th-11th grade',
                'reason': 'Long-form, readers expect depth'
            }
        }

        return targets.get(platform, targets['blog'])
```

### Phase 2: API Endpoint (1 day)

**File:** `backend/app/api/v1/posts.py`

```python
from app.services.readability_service import ReadabilityService

@router.get("/{post_id}/readability")
async def get_readability_analysis(
    post_id: str,
    current_user: User = Depends(get_current_user),
    post_service: PostService = Depends(get_post_service),
    readability_service: ReadabilityService = Depends(get_readability_service)
):
    """
    Get readability analysis for post.

    **Returns:**
    - flesch_reading_ease: Score (0-100, higher = easier)
    - interpretation: Human-readable level (Easy, Standard, Difficult)
    - text_stats: Word count, sentence count, etc.
    - recommendations: Actionable suggestions to improve readability
    """
    post = await post_service.get_by_id(post_id)
    if not post or post.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Post not found")

    analysis = readability_service.analyze(post.body_md)

    # Add platform-specific target if post has target platform
    if post.target_platform:
        analysis['platform_target'] = readability_service.get_platform_targets(
            post.target_platform
        )

    return analysis

@router.post("/{post_id}/readability/analyze-text")
async def analyze_text_readability(
    text: str,
    current_user: User = Depends(get_current_user),
    readability_service: ReadabilityService = Depends(get_readability_service)
):
    """
    Analyze readability of arbitrary text (for live feedback in editor).
    No post_id required.
    """
    analysis = readability_service.analyze(text)
    return analysis
```

### Phase 3: Frontend - Readability Widget (1 day)

**File:** `frontend/src/components/posts/ReadabilityWidget.tsx`

```tsx
import React from 'react';
import { Box, Chip, Alert, LinearProgress, Tooltip, IconButton } from '@mui/material';
import { Info as InfoIcon } from '@mui/icons-material';
import { useQuery } from '@tanstack/react-query';
import { postService } from '@/services/api';

interface ReadabilityWidgetProps {
  postId: string;
}

export function ReadabilityWidget({ postId }: ReadabilityWidgetProps) {
  const { data: analysis, isLoading } = useQuery(
    ['readability', postId],
    () => postService.getReadabilityAnalysis(postId),
    { refetchInterval: 10000 } // Refetch every 10s while editing
  );

  if (isLoading) {
    return <Box><LinearProgress /></Box>;
  }

  if (!analysis) return null;

  const { flesch_reading_ease, interpretation, text_stats, recommendations, target_range } = analysis;
  const inTargetRange = flesch_reading_ease >= target_range.min && flesch_reading_ease <= target_range.max;

  return (
    <Box sx={{ border: '1px solid #ddd', borderRadius: 2, p: 2, mb: 2 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
        <h3 style={{ margin: 0 }}>Readability</h3>
        <Tooltip title="Flesch Reading Ease score. Higher = easier to read. Target: 60-70 for general audience.">
          <IconButton size="small" sx={{ ml: 1 }}>
            <InfoIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      </Box>

      {/* Score Display */}
      <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
        <Box sx={{ flex: 1, mr: 2 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
            <span style={{ fontSize: '2rem', fontWeight: 'bold', color: interpretation.color }}>
              {flesch_reading_ease}
            </span>
            <Chip
              label={interpretation.level}
              size="small"
              sx={{ bgcolor: interpretation.color, color: 'white' }}
            />
          </Box>

          <LinearProgress
            variant="determinate"
            value={flesch_reading_ease}
            sx={{
              height: 8,
              borderRadius: 4,
              bgcolor: '#f0f0f0',
              '& .MuiLinearProgress-bar': {
                bgcolor: interpretation.color
              }
            }}
          />

          <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 0.5, fontSize: '0.75rem', color: '#666' }}>
            <span>Very Difficult</span>
            <span>Easy</span>
          </Box>
        </Box>

        <Box sx={{ fontSize: '3rem' }}>{interpretation.emoji}</Box>
      </Box>

      {/* Grade Level */}
      <Alert severity={inTargetRange ? 'success' : 'warning'} sx={{ mb: 2 }}>
        <strong>Reading Level:</strong> {interpretation.grade}
        {inTargetRange ? ' (Perfect for general audience!)' : ' (Consider adjusting)'}
      </Alert>

      {/* Text Stats */}
      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 1, mb: 2 }}>
        <Box sx={{ textAlign: 'center', p: 1, bgcolor: '#f9f9f9', borderRadius: 1 }}>
          <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{text_stats.words}</div>
          <div style={{ fontSize: '0.75rem', color: '#666' }}>Words</div>
        </Box>
        <Box sx={{ textAlign: 'center', p: 1, bgcolor: '#f9f9f9', borderRadius: 1 }}>
          <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{text_stats.sentences}</div>
          <div style={{ fontSize: '0.75rem', color: '#666' }}>Sentences</div>
        </Box>
        <Box sx={{ textAlign: 'center', p: 1, bgcolor: '#f9f9f9', borderRadius: 1 }}>
          <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{text_stats.avg_sentence_length}</div>
          <div style={{ fontSize: '0.75rem', color: '#666' }}>Avg Words/Sentence</div>
        </Box>
      </Box>

      {/* Recommendations */}
      {recommendations.length > 0 && (
        <Box>
          <h4 style={{ marginTop: 0, marginBottom: 8 }}>Recommendations</h4>
          {recommendations.map((rec, index) => (
            <Alert
              key={index}
              severity={
                rec.severity === 'high' ? 'error' :
                rec.severity === 'medium' ? 'warning' :
                rec.severity === 'low' ? 'info' :
                'success'
              }
              sx={{ mb: 1 }}
            >
              <strong>{rec.message}</strong>
              {rec.action && <div style={{ marginTop: 4, fontSize: '0.875rem' }}>{rec.action}</div>}
            </Alert>
          ))}
        </Box>
      )}

      {/* Target Range Indicator */}
      <Box sx={{ mt: 2, p: 1, bgcolor: '#f0f7ff', borderRadius: 1, fontSize: '0.875rem' }}>
        <strong>Target Range:</strong> {target_range.min}-{target_range.max} ({target_range.label})
      </Box>
    </Box>
  );
}
```

**Integrate into Post Editor:**

```tsx
// frontend/src/pages/posts/EditPostPage.tsx
import { ReadabilityWidget } from '@/components/posts/ReadabilityWidget';

export function EditPostPage() {
  const { postId } = useParams();

  return (
    <Container>
      <Grid container spacing={2}>
        {/* Left Column: Editor */}
        <Grid item xs={12} md={8}>
          <h1>Edit Post</h1>
          <TitleField />
          <MarkdownEditor />
          <FeaturedImageUploader />
        </Grid>

        {/* Right Column: Sidebar Widgets */}
        <Grid item xs={12} md={4}>
          <ReadabilityWidget postId={postId} />
          <SEOScoreWidget postId={postId} />
          <PublishingOptionsWidget postId={postId} />
        </Grid>
      </Grid>
    </Container>
  );
}
```

## Testing

### Backend Testing

```python
# tests/unit/test_readability_service.py
import pytest
from app.services.readability_service import ReadabilityService

def test_analyze_simple_text():
    service = ReadabilityService()
    text = "The cat sat on the mat. It was a sunny day. Birds sang in the trees."

    result = service.analyze(text)

    assert result['flesch_reading_ease'] > 80  # Very easy
    assert result['interpretation']['level'] == 'Easy'
    assert result['text_stats']['sentences'] == 3
    assert result['text_stats']['words'] == 16

def test_analyze_complex_text():
    service = ReadabilityService()
    text = """
    The implementation of sophisticated algorithmic methodologies necessitates
    comprehensive evaluation of multifaceted parameters. Consequently, the
    optimization procedures facilitate enhanced performance characteristics.
    """

    result = service.analyze(text)

    assert result['flesch_reading_ease'] < 50  # Difficult
    assert result['interpretation']['level'] in ['Difficult', 'Very Difficult']
    assert len(result['recommendations']) > 0  # Should have suggestions

def test_markdown_cleaning():
    service = ReadabilityService()
    text = "# Header\n\nThis is **bold** and *italic* text with `code`."
    clean = service._clean_markdown(text)

    assert '#' not in clean
    assert '**' not in clean
    assert '`' not in clean
    assert 'bold' in clean  # Content preserved

def test_platform_targets():
    service = ReadabilityService()

    linkedin_target = service.get_platform_targets('linkedin')
    assert linkedin_target['min_score'] == 50

    twitter_target = service.get_platform_targets('twitter')
    assert twitter_target['min_score'] == 70  # Simpler for Twitter
```

### Frontend Testing

```typescript
// tests/components/ReadabilityWidget.test.tsx
import { render, screen, waitFor } from '@testing-library/react';
import { ReadabilityWidget } from '@/components/posts/ReadabilityWidget';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

test('displays readability score', async () => {
  const queryClient = new QueryClient();

  render(
    <QueryClientProvider client={queryClient}>
      <ReadabilityWidget postId="123" />
    </QueryClientProvider>
  );

  await waitFor(() => {
    expect(screen.getByText(/readability/i)).toBeInTheDocument();
    expect(screen.getByText(/65/)).toBeInTheDocument(); // Score
    expect(screen.getByText(/standard/i)).toBeInTheDocument(); // Level
  });
});

test('shows recommendations for low score', async () => {
  // Mock API to return low score
  render(<ReadabilityWidget postId="123" />);

  await waitFor(() => {
    expect(screen.getByText(/sentences are too long/i)).toBeInTheDocument();
  });
});
```

### Manual Testing Checklist

- [ ] Simple text (e.g., children's story) - Score >80, "Easy"
- [ ] Academic text (e.g., research paper) - Score <50, "Difficult"
- [ ] Standard blog post - Score 60-70, "Standard"
- [ ] Markdown syntax removed from word count
- [ ] Recommendations appear for difficult text
- [ ] Live updates as user edits (10s interval)
- [ ] Platform-specific targets shown (if set)

## Rollout

1. **Phase 1:** Backend service (1 day) - Deploy
2. **Phase 2:** API endpoint (1 day) - Deploy
3. **Phase 3:** Frontend widget (1 day) - Deploy

## Success Criteria

- ✅ Readability score displayed in post editor
- ✅ Grade-level interpretation shown (5th grade, College, etc.)
- ✅ Actionable recommendations provided
- ✅ Text statistics visible (word count, avg sentence length)
- ✅ Target range indicator (60-70 for general audience)
- ✅ Platform-specific targets (LinkedIn vs Twitter)
- ✅ Live updates as user types (with debouncing)

## Estimated Time

- **Total:** 3 days (1 full-stack engineer)
  - Backend service: 1 day
  - API endpoint: 0.5 days
  - Frontend widget: 1 day
  - Testing: 0.5 days

## Dependencies

- textstat Python library (already in use)
- React Query for polling updates

## Future Enhancements

1. **Readability Trends:** Chart showing readability over time for user's posts
2. **Competitor Analysis:** Compare readability to top-performing posts in niche
3. **AI Simplification:** "Simplify" button that rewrites difficult sentences with AI
4. **Readability Presets:** One-click adjust to target audience (kids, professionals, academics)
