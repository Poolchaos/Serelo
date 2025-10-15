# Post Regeneration with Variants

**Status**: Planning
**Priority**: Medium
**Estimated Effort**: 5-10 days (phased approach)

## Overview

Enable users to view the generation configuration used to create a post, edit those parameters, and regenerate the post with different settings. Support creating multiple variants of a post with different configurations, organized as a parent-child relationship tree.

## Problem Statement

Currently, once a post is generated, users cannot:
- See what parameters were used to generate it
- Regenerate the post with different settings
- Create and compare multiple versions with different configurations
- Experiment with different voices, lengths, or source materials

This limits flexibility and makes it difficult to iterate on content.

## Goals

1. **Transparency**: Show users exactly what configuration created each post
2. **Flexibility**: Allow editing parameters and regenerating without starting from scratch
3. **Experimentation**: Enable creating multiple variants to compare approaches
4. **Organization**: Keep related post variants grouped together

## Non-Goals (for initial implementation)

- Full version history with diff comparison
- Automatic A/B testing of variants
- Merging content from multiple variants
- Real-time regeneration preview

## User Stories

**As a content creator, I want to:**
- See the exact prompt, voice, length, and sources used to generate a post
- Edit the generation configuration and create a new version
- Compare multiple variants of the same post
- Keep related post variants organized together

**As a team member, I want to:**
- Understand what parameters produced a particular post
- Reproduce similar posts with slight variations
- Experiment with different approaches for the same topic

## Proposed Solution

### Phase 1: Display Generation Configuration (1-2 days)

**Goal**: Show generation parameters on post view page

**UI Changes**:
- Add collapsible "Generation Details" section on post view page
- Display read-only configuration:
  - Topic/prompt
  - Voice/style
  - Target length
  - Sources used
  - Additional data sources
  - Linking configuration
  - Generation timestamp

**Backend Changes**:
- Add `generation_config` JSONB field to `Post` model
- Store generation parameters during post creation in `generation.py`
- Add config to `/api/posts/{id}` response

**Database Migration**:
```sql
ALTER TABLE posts
ADD COLUMN generation_config JSONB;
```

### Phase 2: Simple Regeneration (2-3 days)

**Goal**: Allow regenerating with edited parameters (creates new independent post)

**UI Changes**:
- Add "Regenerate" button in Generation Details section
- Open modal with editable configuration form
- Pre-fill form with current post's configuration
- Submit triggers new generation job
- Redirect to new post when complete

**Backend Changes**:
- New endpoint: `POST /api/posts/{id}/regenerate`
- Accepts modified generation config
- Creates new generation job with new parameters
- Returns new post ID

**API Endpoint**:
```
POST /api/posts/{post_id}/regenerate
Body: {
  "topic": "Updated topic",
  "voice_id": "professional",
  "target_length": 1500,
  "source_ids": [1, 2, 3],
  "additional_data": {...},
  "linking_strategy": "moderate"
}
Response: {
  "job_id": "uuid",
  "new_post_id": 123
}
```

### Phase 3: Variant Management (3-5 days)

**Goal**: Link related posts as variants with parent-child relationships

**UI Changes**:
- Add "Variants" section on post view page
- Show variant tree (parent → children)
- Display variant labels ("Original", "Shorter version", "Technical focus")
- Add "Create Variant" option (same as regenerate but links posts)
- Navigate between variants easily

**Backend Changes**:
- Add fields to `Post` model:
  - `parent_post_id` (nullable FK to posts)
  - `variant_label` (string, e.g., "Technical version")
  - `generation_display_config` (JSONB with human-readable labels)
- New endpoints:
  - `GET /api/posts/{id}/variants` - List all variants
  - `POST /api/posts/{id}/variants` - Create new variant
  - `PATCH /api/posts/{id}/variant-label` - Update variant label

**Database Schema**:
```sql
ALTER TABLE posts
ADD COLUMN parent_post_id INTEGER REFERENCES posts(id),
ADD COLUMN variant_label VARCHAR(100),
ADD COLUMN generation_display_config JSONB;

CREATE INDEX idx_posts_parent ON posts(parent_post_id);
```

## Technical Implementation

### Database Changes

**Post Model Updates** (`backend/app/models/post.py`):
```python
class Post(Base):
    __tablename__ = "posts"

    # Existing fields...

    # Phase 1
    generation_config = Column(JSONB, nullable=True)

    # Phase 3
    parent_post_id = Column(Integer, ForeignKey("posts.id"), nullable=True)
    variant_label = Column(String(100), nullable=True)
    generation_display_config = Column(JSONB, nullable=True)

    # Relationships
    parent = relationship("Post", remote_side=[id], backref="variants")
```

**Generation Config Schema**:
```json
{
  "topic": "The future of AI in healthcare",
  "voice_id": "professional",
  "target_length": 1500,
  "core_angle": "cost savings",
  "source_ids": [1, 2, 3],
  "additional_data": {
    "data_input_ids": [10, 11],
    "data_pattern_ids": [5]
  },
  "linking_strategy": "moderate",
  "generated_at": "2025-10-14T10:30:00Z",
  "quality_score": 82.5
}
```

### API Endpoints

**Phase 1**: Update existing endpoint
```
GET /api/posts/{id}
Response includes: generation_config
```

**Phase 2**: New regeneration endpoint
```
POST /api/posts/{id}/regenerate
Body: Modified generation config
Returns: { job_id, new_post_id }
```

**Phase 3**: Variant management endpoints
```
GET /api/posts/{id}/variants
Returns: [{ id, title, variant_label, created_at, quality_score }]

POST /api/posts/{id}/variants
Body: { variant_label, config }
Returns: { job_id, new_post_id }

PATCH /api/posts/{id}/variant-label
Body: { variant_label }
Returns: Updated post
```

### Frontend Components

**Phase 1**: `PostGenerationDetails.tsx`
- Collapsible section
- Read-only display of generation config
- Format dates, lengths, source names nicely

**Phase 2**: `RegeneratePostModal.tsx`
- Form with all generation parameters
- Pre-filled with current values
- Validation
- Submit triggers regeneration
- Progress tracking

**Phase 3**: `PostVariantsTree.tsx`
- Visual tree/list of related posts
- Navigate between variants
- Quick comparison view
- Create new variant button

## Alternative Approaches Considered

### Option A: Version History (Like Git)
- Store every generation as a new version
- Full history with diffs
- **Pros**: Complete history, can rollback
- **Cons**: More complex, storage overhead, unclear UI
- **Decision**: Too complex for initial use case

### Option B: Inline Regeneration
- Regenerate and replace existing post
- Keep history in separate table
- **Pros**: Simpler UI, less clutter
- **Cons**: Lose original, can't compare variants
- **Decision**: Variants more useful for experimentation

### Option C: Fork Model
- "Fork" posts like code repositories
- Each fork is independent with shared ancestry
- **Pros**: Clear mental model for developers
- **Cons**: Unfamiliar to non-technical users
- **Decision**: Use simpler "variant" terminology

## Implementation Plan

### Week 1: Phase 1 + Phase 2
**Days 1-2**: Display generation config
- [ ] Database migration for `generation_config` field
- [ ] Update `generation.py` to store config
- [ ] Update Post API response
- [ ] Create `PostGenerationDetails` component
- [ ] Test and deploy

**Days 3-5**: Simple regeneration
- [ ] Design regeneration API endpoint
- [ ] Implement `POST /api/posts/{id}/regenerate`
- [ ] Create `RegeneratePostModal` component
- [ ] Add "Regenerate" button to post view
- [ ] Test regeneration flow
- [ ] Update documentation

### Week 2: Phase 3 (Optional based on feedback)
**Days 1-3**: Variant relationships
- [ ] Database migration for parent/variant fields
- [ ] Update Post model with relationships
- [ ] Create variant management endpoints
- [ ] Add variant linking to regeneration flow

**Days 4-5**: Variant UI
- [ ] Create `PostVariantsTree` component
- [ ] Add variant navigation
- [ ] Update post view layout
- [ ] Test variant management
- [ ] Documentation

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Storage overhead from duplicated posts | Medium | Add post cleanup policies, archive old variants |
| Confusing UI with too many variants | High | Limit to 10 variants per parent, clear labeling |
| Performance with deep variant trees | Medium | Limit depth to 2 levels, optimize queries |
| Users accidentally deleting parent post | High | Cascade delete with warning, or prevent deletion |

## Success Metrics

**Phase 1**:
- ✅ Generation config displayed on all post views
- ✅ No performance impact on post loading

**Phase 2**:
- ✅ Users can successfully regenerate posts
- ✅ Regeneration success rate >90%
- Track: % of posts that get regenerated

**Phase 3**:
- ✅ Users create and navigate variants
- Track: Average variants per post
- Track: % of projects using variants

## Open Questions

1. **Should variants count toward user's post quota?**
   - Proposal: Yes, each variant is a full post

2. **How deep should variant trees be allowed?**
   - Proposal: Limit to 2 levels (parent → child → grandchild)

3. **Should we allow editing published posts' configs?**
   - Proposal: Yes, but regeneration creates new draft post

4. **What happens if parent post is deleted?**
   - Proposal: Prompt user to either delete variants or promote one to parent

## Next Steps

1. **Review this document with team**
2. **User feedback**: Do we need full variant system or is Phase 1+2 enough?
3. **Create database migrations** for Phase 1
4. **Implement Phase 1** (display config)
5. **Get user feedback** before proceeding to Phase 2

## References

- Original quality system implementation: `backend/app/core/quality.py`
- Generation pipeline: `backend/app/tasks/generation.py`
- Post model: `backend/app/models/post.py`
- Post API: `backend/app/api/posts.py`
