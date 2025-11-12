# CRITICAL: Migrate Usage Model from Per-Post to Per-Word

## Current State

**The application currently uses a per-post quota system:**
- FREE: 10 posts/month
- STARTER: 50 posts/month
- PRO: 150 posts/month
- BUSINESS: 500 posts/month
- ENTERPRISE: Unlimited posts

**Implementation:**
- `posts_used` counter incremented by 1 per generation
- `posts_limit` checked before allowing generation
- Database field: `Subscription.posts_used` and `Subscription.posts_limit`

## Required Change

**Must migrate to per-word quota system to:**
1. Align with industry standard (Copy.ai, Writesonic, Jasper use word-based quotas)
2. Provide fairer pricing (small snippets vs long articles shouldn't cost the same)
3. Better cost control (OpenAI charges per token, not per API call)
4. Competitive positioning (easier to compare: "50K words" vs "50 posts")

## Implementation Plan

### 1. Database Schema Changes

**Add to `Subscription` model:**
```python
words_used: int = 0
words_limit: int
# Keep posts_used/posts_limit for migration period
```

**Update plan definitions:**
```python
PLAN_DEFINITIONS = {
    PlanType.FREE: {
        "word_limit": 10000,  # ~10 x 1000-word posts
    },
    PlanType.STARTER: {
        "word_limit": 75000,  # ~50 x 1500-word posts
    },
    PlanType.PRO: {
        "word_limit": 300000,  # ~150 x 2000-word posts
    },
    PlanType.BUSINESS: {
        "word_limit": 1000000,  # ~500 x 2000-word posts
    },
    PlanType.ENTERPRISE: {
        "word_limit": -1,  # Unlimited
    }
}
```

### 2. Usage Tracking Service

**Update `usage_service.py`:**
```python
async def increment_usage(user_id: str, word_count: int):
    """Increment word usage instead of post count."""
    await subscriptions_collection.update_one(
        {"user_id": ObjectId(user_id)},
        {
            "$inc": {"words_used": word_count},  # Changed from posts_used: 1
            "$set": {"updated_at": datetime.utcnow()}
        }
    )
```

**Update quota check:**
```python
async def check_quota(user_id: str, estimated_words: int) -> bool:
    """Check if user has enough word quota."""
    subscription = await get_subscription(user_id)
    if subscription.words_limit == -1:  # Unlimited
        return True

    if subscription.words_used + estimated_words > subscription.words_limit:
        raise QuotaExceededError(
            f"Insufficient word quota. Used: {subscription.words_used}, "
            f"Limit: {subscription.words_limit}, Requested: {estimated_words}"
        )
    return True
```

### 3. Generation Task Changes

**Update `backend/app/tasks/generation.py`:**
```python
@shared_task
async def generate_post(job_id: str, ...):
    # Before generation: estimate word count from target_length
    estimated_words = get_estimated_word_count(target_length)

    # Check quota BEFORE generating
    await usage_service.check_quota(user_id, estimated_words)

    # Generate post...

    # After generation: count actual words
    actual_words = count_words(generated_content)

    # Increment usage with actual word count
    await usage_service.increment_usage(user_id, actual_words)
```

**Add word counting function:**
```python
def count_words(text: str) -> int:
    """Count words in markdown text (exclude code blocks, headings markers)."""
    import re
    # Remove markdown syntax
    text = re.sub(r'```[\s\S]*?```', '', text)  # Code blocks
    text = re.sub(r'`[^`]*`', '', text)  # Inline code
    text = re.sub(r'#{1,6}\s', '', text)  # Headings
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)  # Links
    text = re.sub(r'[*_~]', '', text)  # Bold/italic markers

    # Count words
    words = text.split()
    return len(words)
```

### 4. Frontend Updates

**Update all usage displays:**
```tsx
// Before:
{usage.posts_used}/{usage.posts_limit} posts

// After:
{usage.words_used.toLocaleString()}/{usage.words_limit === -1 ? '∞' : usage.words_limit.toLocaleString()} words
```

**Update billing page:**
```tsx
<PlanCard>
  <PlanFeature>75,000 words/month</PlanFeature>
  <PlanFeature>~50 average posts</PlanFeature>
</PlanCard>
```

**Add word count preview in generation form:**
```tsx
<WordCountEstimate>
  Estimated: {estimatedWords.toLocaleString()} words
  (Remaining quota: {(usage.words_limit - usage.words_used).toLocaleString()} words)
</WordCountEstimate>
```

### 5. Data Migration Script

**Create `backend/migrate_to_word_quota.py`:**
```python
async def migrate_subscriptions():
    """Migrate existing post quotas to word quotas."""

    # Conversion ratios (average post length)
    POST_TO_WORD_RATIO = {
        PlanType.FREE: 1000,      # 10 posts = 10K words
        PlanType.STARTER: 1500,   # 50 posts = 75K words
        PlanType.PRO: 2000,       # 150 posts = 300K words
        PlanType.BUSINESS: 2000,  # 500 posts = 1M words
    }

    async for subscription in subscriptions_collection.find({}):
        plan_type = subscription["plan_type"]
        posts_used = subscription["posts_used"]

        # Estimate words used (conservative estimate)
        words_used = posts_used * POST_TO_WORD_RATIO.get(plan_type, 1500)
        words_limit = PLAN_DEFINITIONS[plan_type]["word_limit"]

        await subscriptions_collection.update_one(
            {"_id": subscription["_id"]},
            {
                "$set": {
                    "words_used": words_used,
                    "words_limit": words_limit,
                    "migrated_at": datetime.utcnow()
                },
                # Keep old fields for rollback
                "$rename": {
                    "posts_used": "legacy_posts_used",
                    "posts_limit": "legacy_posts_limit"
                }
            }
        )
```

### 6. API Response Updates

**Update `/api/v1/billing/usage` endpoint:**
```python
@router.get("/usage")
async def get_usage(user: User = Depends(get_current_user)):
    subscription = await get_subscription(user.id)

    return UsageInfo(
        words_used=subscription.words_used,
        words_limit=subscription.words_limit,
        words_remaining=max(0, subscription.words_limit - subscription.words_used),
        usage_percentage=(subscription.words_used / subscription.words_limit * 100)
            if subscription.words_limit > 0 else 0,

        # Deprecated (keep for backward compatibility)
        posts_used=subscription.legacy_posts_used,
        posts_limit=subscription.legacy_posts_limit,
    )
```

### 7. Testing Requirements

**Unit tests:**
- [ ] Word counting function accuracy
- [ ] Quota checking with word limits
- [ ] Usage increment with word counts
- [ ] Migration script correctness

**Integration tests:**
- [ ] Full generation flow with word tracking
- [ ] Quota exceeded error handling
- [ ] Frontend display updates

**Migration tests:**
- [ ] Verify data integrity after migration
- [ ] Test rollback procedure
- [ ] Validate converted quotas

### 8. Communication Plan

**Notify existing users:**
```
Subject: Important: Serelo Usage Model Update

Hi [Name],

We're updating Serelo's usage model from per-post to per-word quotas to provide fairer pricing:

Your plan changes:
- OLD: 50 posts/month
- NEW: 75,000 words/month (~50 average posts)

Why this is better:
✅ Short social posts (300 words) don't count the same as long articles (3000 words)
✅ More predictable costs (you know exactly what you're paying for)
✅ Industry standard (easier to compare with other tools)

Your current usage has been converted automatically. You have the same effective capacity.

Questions? Reply to this email or chat with support.

Best,
Serelo Team
```

## Rollout Strategy

### Phase 1: Backend Implementation (Week 1)
1. Add word tracking fields to database
2. Update usage service to track words
3. Deploy with both systems running (post + word tracking)

### Phase 2: Migration (Week 2)
1. Run migration script on staging
2. Verify data accuracy
3. Run migration on production (off-peak hours)
4. Monitor for issues

### Phase 3: Frontend Updates (Week 2-3)
1. Update all displays to show words
2. Add word count estimates in generation UI
3. Update billing page with new quotas
4. Deploy frontend changes

### Phase 4: Communication (Week 3)
1. Email all users about change
2. Update help center documentation
3. Add FAQ about word counting
4. Monitor support tickets

### Phase 5: Cleanup (Week 4)
1. Remove legacy post tracking code
2. Archive old endpoints
3. Update all documentation

## Success Metrics

- [ ] Migration completes with 0% data loss
- [ ] User complaints < 5% of active users
- [ ] Support tickets < 20 related to change
- [ ] Conversion rate maintains or improves (word-based pricing clearer)
- [ ] Churn rate doesn't increase

## Risks & Mitigations

**Risk 1: Users feel they're getting less**
- Mitigation: Conservative conversion ratios (1000-2000 words per post average)
- Mitigation: Grandfather existing users (keep their effective capacity)

**Risk 2: Word counting inconsistencies**
- Mitigation: Clear documentation on what counts as a word
- Mitigation: Show word count preview before generation

**Risk 3: Migration data corruption**
- Mitigation: Full database backup before migration
- Mitigation: Rollback script tested in staging
- Mitigation: Keep legacy fields for 90 days

**Risk 4: Competitor comparison harder**
- Mitigation: Actually easier (Jasper, Copy.ai, Writesonic all use words)
- Mitigation: Update marketing materials with clear comparisons

## Estimated Effort

- Backend changes: 3 days
- Frontend changes: 2 days
- Migration script + testing: 2 days
- Documentation: 1 day
- Deployment + monitoring: 1 day

**Total: 9 days (2 weeks with buffer)**

## Priority

🔥 **HIGH PRIORITY**

**Reasons:**
1. Industry standard (all competitors use word-based)
2. Fairer pricing model (users want this)
3. Better cost control (OpenAI charges per token)
4. Marketing advantage (easier to compare: "75K words" vs "50 posts")
5. Investor appeal (clearer unit economics)

## Status

❌ **NOT STARTED**

Current codebase still uses per-post tracking exclusively.

---

**Last Updated:** 2025-11-12
**Owner:** Engineering Team
**Dependencies:** None (can start immediately)
