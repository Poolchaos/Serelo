# Post Length Options Update

**Date:** October 14, 2025
**Status:** ✅ Complete

## Overview

Updated post length options based on industry research showing optimal engagement ranges for blog content. Replaced generic "short/medium/long" with research-backed tiers.

## Research Rationale

Based on multiple studies:
- **300-500 words (Snippet):** Quick insights that drive engagement without commitment
- **800-1200 words (Feature):** Optimal range for standard blog articles (matches SEO best practices)
- **1500-2000 words (Deep Dive):** Comprehensive guides that establish authority
- **2500+ words (Pillar):** Evergreen content that ranks well and becomes reference material

This aligns with:
- Previous QA analysis recommending 1,200-1,800 words for blog posts
- SEO research showing pillar content (2,500+) ranks better
- User reading behavior (most prefer 4-8 minute reads)

## Changes Made

### Frontend Updates

#### 1. Type Definitions
**File:** `frontend/src/services/postService.ts`
- Changed `targetLength` type from `'short' | 'medium' | 'long'` to `'snippet' | 'feature' | 'deep-dive' | 'pillar'`

#### 2. Project Generation Page
**File:** `frontend/src/pages/projects/ProjectGenerate.tsx`
- Updated dropdown options:
  - ✅ **Snippet** (300-500 words) - Quick insight, ~2-3 min read
  - ✅ **Feature** (800-1200 words) - Standard article, ~4-6 min read
  - ✅ **Deep Dive** (1500-2000 words) - Comprehensive guide, ~8-10 min read
  - ✅ **Pillar** (2500+ words) - Evergreen content, ~12+ min read
- Changed default from `'medium'` to `'feature'`

#### 3. Bulk Generation Component
**File:** `frontend/src/components/BulkGenerationComponent.tsx`
- Updated dropdown with same options as above
- Changed default from `'medium'` to `'feature'`

#### 4. Legacy Project Detail Page
**File:** `frontend/src/pages/ProjectDetailPage.tsx`
- Updated for backward compatibility
- Same dropdown options and default

#### 5. Generation Tips
**File:** `frontend/src/pages/GeneratePage.tsx`
- Updated tip text to reference new length options

### Backend Updates

#### 1. API Schema
**File:** `backend/app/schemas/post.py`
- Updated `PostGenerateRequest.target_length` comment: `# snippet, feature, deep-dive, pillar`
- Changed default from `"medium"` to `"feature"`

#### 2. Outline Generation Prompt
**File:** `backend/app/prompts/v1_0/outline.py`
- Updated `length_config` mapping:
  ```python
  "snippet": {"sections": "2-3", "words_per_section": "100-150"},
  "feature": {"sections": "4-6", "words_per_section": "200-300"},
  "deep-dive": {"sections": "6-8", "words_per_section": "300-400"},
  "pillar": {"sections": "8-12", "words_per_section": "350-500"},
  ```

#### 3. Section Generation Prompt
**File:** `backend/app/prompts/v1_0/section.py`
- Updated `length_config` mapping:
  ```python
  "snippet": {"words": "100-150"},
  "feature": {"words": "200-300"},
  "deep-dive": {"words": "300-400"},
  "pillar": {"words": "350-500"},
  ```

#### 4. Generation Task
**File:** `backend/app/tasks/generation.py`
- Updated function defaults from `"medium"` to `"feature"`
- Updated docstring word count ranges
- Functions updated:
  - `_generate_outline()`
  - `_generate_sections()`
  - `generate_post()` (main Celery task)

## Expected Word Count Ranges

| Length Option | Sections | Words/Section | Total Words | Read Time |
|--------------|----------|---------------|-------------|-----------|
| **Snippet**  | 2-3      | 100-150       | 300-500     | 2-3 min   |
| **Feature**  | 4-6      | 200-300       | 800-1,200   | 4-6 min   |
| **Deep Dive**| 6-8      | 300-400       | 1,500-2,000 | 8-10 min  |
| **Pillar**   | 8-12     | 350-500       | 2,500+      | 12+ min   |

## Backward Compatibility

⚠️ **Breaking Change:** Existing API requests using `"short"`, `"medium"`, or `"long"` will need to update to the new values.

**Migration Path:**
- `"short"` → `"snippet"`
- `"medium"` → `"feature"`
- `"long"` → `"deep-dive"` or `"pillar"`

The backend will gracefully handle unknown values by falling back to `"feature"` (the new default).

## Testing Checklist

- [ ] Test single post generation with each length option
- [ ] Verify bulk generation uses default length correctly
- [ ] Check word counts match expected ranges
- [ ] Verify reading time calculations are accurate
- [ ] Test backward compatibility with old API clients
- [ ] Validate all dropdowns display correctly
- [ ] Ensure no TypeScript errors in frontend

## Related Documentation

- Research source: Industry data on optimal blog post length
- Previous QA analysis: `docs/SESSION_SUMMARY_2025-10-11.md` (recommended 1,200-1,800 words)
- SEO best practices: Pillar content at 2,500+ words

## Files Changed

### Frontend (5 files)
1. `frontend/src/services/postService.ts`
2. `frontend/src/pages/projects/ProjectGenerate.tsx`
3. `frontend/src/components/BulkGenerationComponent.tsx`
4. `frontend/src/pages/ProjectDetailPage.tsx`
5. `frontend/src/pages/GeneratePage.tsx`

### Backend (4 files)
1. `backend/app/schemas/post.py`
2. `backend/app/prompts/v1_0/outline.py`
3. `backend/app/prompts/v1_0/section.py`
4. `backend/app/tasks/generation.py`

**Total:** 9 files modified

## Next Steps

1. Deploy backend changes first (backward compatible with frontend)
2. Deploy frontend changes
3. Monitor generated post lengths for accuracy
4. Update user documentation/help text
5. Consider adding length validation warnings if user's topic is too broad/narrow for selected length
