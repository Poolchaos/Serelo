# 01: Usage Model Migration (Per-Post → Per-Word)

**Priority:** P0 - BLOCKER
**Effort:** 9 days
**Business Value:** ⭐⭐⭐⭐⭐
**Phase:** 1 (Month 1)

---

## Purpose

Migrate from per-post quota system to per-word quota system to align with industry standards, provide fair pricing, and improve competitive positioning.

---

## Problem Statement

**Current Model (Per-Post):**
- FREE: 10 posts/month
- STARTER: 50 posts/month
- PRO: 200 posts/month
- BUSINESS: 500 posts/month
- ENTERPRISE: Unlimited

**Issues:**
1. **Unfair pricing:** 100-word snippet costs same as 2,000-word article
2. **Not competitive:** All competitors (Jasper, Copy.ai, Writesonic) use word-based quotas
3. **Misaligned costs:** OpenAI charges per token, not per API call
4. **Hard to compare:** "50 posts" vs "75,000 words" (industry comparison)
5. **User confusion:** "How long is a 'post'?"

---

## Expected Outcome

**New Model (Per-Word):**
- FREE: 10,000 words/month (~10 x 1,000-word posts)
- STARTER: 75,000 words/month (~50 x 1,500-word posts)
- PRO: 300,000 words/month (~150 x 2,000-word posts)
- BUSINESS: 1,000,000 words/month (~500 x 2,000-word posts)
- ENTERPRISE: Unlimited words

**Benefits:**
- Fair pricing based on actual content generated
- Direct comparison with competitors
- Transparent cost-per-word model
- Better predictability for users
- Aligned with OpenAI token-based pricing

---

## User Value

**For Users:**
- Pay fairly based on usage (snippet users save money)
- Clear quota understanding (words remaining vs vague "posts")
- Flexibility (generate many short posts OR few long articles)

**For Business:**
- Competitive positioning (apples-to-apples comparison)
- Better unit economics (costs scale with usage)
- Easier pricing communication
- Reduced support questions about quotas

---

## Dependencies

**Technical:**
- Database schema changes (Subscription model)
- Usage tracking service updates
- Quota checking logic updates
- Plan definition changes
- Frontend quota display updates

**External:**
- Paystack plan updates (if word limits in plan names)
- Marketing materials update (pricing page)
- Documentation updates (help center)

---

## Required Tests

### Unit Tests (Backend)

**Subscription Model:**
```python
def test_subscription_has_word_fields():
    """Verify Subscription model includes words_used and words_limit."""
    subscription = Subscription(user_id=..., plan_type=PlanType.STARTER)
    assert hasattr(subscription, 'words_used')
    assert hasattr(subscription, 'words_limit')
    assert subscription.words_limit == 75000

def test_unlimited_plan_word_limit():
    """ENTERPRISE plan has -1 word limit (unlimited)."""
    subscription = Subscription(plan_type=PlanType.ENTERPRISE)
    assert subscription.words_limit == -1
```

**Usage Service:**
```python
def test_increment_usage_by_word_count():
    """Increment words_used, not posts_used."""
    await usage_service.increment_usage(user_id, word_count=1523)
    subscription = await get_subscription(user_id)
    assert subscription.words_used == 1523

def test_quota_check_blocks_insufficient_words():
    """Raise QuotaExceededError if insufficient words remaining."""
    # User has 1000 words remaining
    with pytest.raises(QuotaExceededError):
        await usage_service.check_quota(user_id, estimated_words=1500)

def test_quota_check_allows_sufficient_words():
    """Allow generation if sufficient words remaining."""
    result = await usage_service.check_quota(user_id, estimated_words=500)
    assert result is True
```

**Generation Task:**
```python
def test_generation_increments_word_quota():
    """After generation, words_used incremented by actual word count."""
    await generate_post_task(job_id, user_id, target_length='feature')
    subscription = await get_subscription(user_id)
    assert subscription.words_used > 0
    # Verify word count matches generated content

def test_generation_fails_if_quota_exceeded():
    """Generation task fails with clear error if quota exceeded."""
    # Set user at quota limit
    with pytest.raises(QuotaExceededError):
        await generate_post_task(job_id, user_id, target_length='pillar')
```

### Integration Tests

**End-to-End Quota Flow:**
```python
async def test_quota_enforcement_e2e():
    """Full user journey: signup → generate until quota exceeded."""
    # Create FREE user (10,000 words)
    user = await create_test_user(plan=PlanType.FREE)

    # Generate 8 x 1,250-word posts = 10,000 words
    for i in range(8):
        post = await generate_post(user_id, target_length='feature')
        assert post.word_count == 1250

    # 9th generation should fail
    with pytest.raises(QuotaExceededError):
        await generate_post(user_id, target_length='feature')

    # Upgrade to STARTER (75,000 words)
    await upgrade_subscription(user_id, plan=PlanType.STARTER)

    # Should now succeed
    post = await generate_post(user_id, target_length='feature')
    assert post is not None
```

### Migration Tests

**Data Migration:**
```python
def test_migration_converts_existing_subscriptions():
    """Migration script converts posts_used/limit to word equivalents."""
    # Create old-model subscription
    old_sub = Subscription(posts_used=5, posts_limit=50, plan=PlanType.STARTER)

    # Run migration
    await migrate_to_word_based_quotas()

    # Verify conversion
    new_sub = await get_subscription(old_sub.user_id)
    assert new_sub.words_used == 5 * 1500  # Estimate 1500 words/post
    assert new_sub.words_limit == 75000
    assert old_sub.posts_used is None  # Old fields removed
```

### Frontend Tests (E2E)

**Quota Display:**
```typescript
test('Dashboard displays word quota correctly', async ({ page }) => {
  await login(page, 'user@example.com');
  await page.goto('/dashboard');

  // Should show words used/limit
  const quotaCard = page.locator('[data-testid="quota-card"]');
  await expect(quotaCard).toContainText('7,523 / 75,000 words');
  await expect(quotaCard).not.toContainText('posts');
});

test('Generation form shows estimated word cost', async ({ page }) => {
  await page.goto('/projects/123/generate');

  // Select "deep-dive" length (2000 words)
  await page.selectOption('select[name="target_length"]', 'deep-dive');

  // Should show estimate
  await expect(page.locator('[data-testid="word-estimate"]'))
    .toContainText('Estimated: ~2,000 words');
});
```

---

## Completion Definition

**Done When:**
1. ✅ Database schema updated (words_used, words_limit fields)
2. ✅ Plan definitions converted to word-based limits
3. ✅ Usage tracking increments by word count (not 1)
4. ✅ Quota checks validate against word limits
5. ✅ Generation task estimates and validates word quota
6. ✅ Migration script tested on staging data
7. ✅ Frontend displays word quotas everywhere (dashboard, billing, generation form)
8. ✅ All tests passing (unit, integration, E2E)
9. ✅ Migration executed in production (zero downtime)
10. ✅ Monitoring confirms no quota bypass bugs
11. ✅ Pricing page updated with word-based plans
12. ✅ Help center articles updated
13. ✅ Announcement sent to existing users (email)

---

## Implementation Plan

### Day 1-2: Database & Models

**Backend Changes:**
```python
# backend/app/models/subscription.py
class Subscription(BaseModel):
    # New fields
    words_used: int = 0
    words_limit: int  # Set by plan

    # Deprecated (keep for migration period)
    posts_used: Optional[int] = None
    posts_limit: Optional[int] = None

    # Audit fields
    migrated_at: Optional[datetime] = None
```

**Plan Definitions:**
```python
# backend/app/models/plan.py
PLAN_WORD_LIMITS = {
    PlanType.FREE: 10_000,
    PlanType.STARTER: 75_000,
    PlanType.PRO: 300_000,
    PlanType.BUSINESS: 1_000_000,
    PlanType.ENTERPRISE: -1,  # Unlimited
}

# For user-facing display
PLAN_ESTIMATED_POSTS = {
    PlanType.FREE: "~10 posts (1,000 words each)",
    PlanType.STARTER: "~50 posts (1,500 words each)",
    PlanType.PRO: "~150 posts (2,000 words each)",
    PlanType.BUSINESS: "~500 posts (2,000 words each)",
    PlanType.ENTERPRISE: "Unlimited",
}
```

### Day 3-4: Usage Service

**Update Quota Logic:**
```python
# backend/app/services/usage_service.py
async def increment_usage(user_id: str, word_count: int):
    """Increment word usage after successful generation."""
    await subscriptions_collection.update_one(
        {"user_id": ObjectId(user_id)},
        {
            "$inc": {"words_used": word_count},
            "$set": {"updated_at": datetime.utcnow()}
        }
    )

async def check_quota(user_id: str, estimated_words: int) -> bool:
    """Check if user has sufficient word quota before generation."""
    subscription = await get_subscription(user_id)

    # Unlimited plan
    if subscription.words_limit == -1:
        return True

    # Check remaining quota
    remaining = subscription.words_limit - subscription.words_used
    if remaining < estimated_words:
        raise QuotaExceededError(
            f"Insufficient word quota. "
            f"Remaining: {remaining:,} words, "
            f"Required: {estimated_words:,} words. "
            f"Upgrade your plan to continue."
        )

    return True

def get_estimated_word_count(target_length: str) -> int:
    """Estimate word count based on target length setting."""
    estimates = {
        'snippet': 300,
        'feature': 1500,
        'deep-dive': 2500,
        'pillar': 4000,
    }
    return estimates.get(target_length, 1500)
```

### Day 5-6: Generation Task

**Update Task Logic:**
```python
# backend/app/tasks/generation.py
@shared_task
async def generate_post_task(job_id: str, user_id: str, ...):
    try:
        # Estimate word count BEFORE generation
        estimated_words = get_estimated_word_count(target_length)

        # Check quota (raises QuotaExceededError if insufficient)
        await usage_service.check_quota(user_id, estimated_words)

        # Generate post (3-stage pipeline)
        post = await llm_service.generate_post(...)

        # Count actual words in generated content
        actual_word_count = count_words(post.content)

        # Increment usage by ACTUAL word count
        await usage_service.increment_usage(user_id, actual_word_count)

        # Store word count in post metadata
        post.word_count = actual_word_count
        await posts_collection.update_one(
            {"_id": post.id},
            {"$set": {"word_count": actual_word_count}}
        )

    except QuotaExceededError as e:
        await update_job_status(job_id, "failed", error=str(e))
        raise
```

### Day 7: Migration Script

**Safe Migration Strategy:**
```python
# backend/scripts/migrate_to_word_quotas.py
async def migrate_subscriptions():
    """Convert existing subscriptions from post-based to word-based quotas."""

    # Average words per post by plan (historical data)
    WORDS_PER_POST = {
        PlanType.FREE: 800,
        PlanType.STARTER: 1500,
        PlanType.PRO: 2000,
        PlanType.BUSINESS: 2000,
        PlanType.ENTERPRISE: 0,  # N/A (unlimited)
    }

    subscriptions = subscriptions_collection.find({"migrated_at": None})

    async for sub in subscriptions:
        # Convert posts_used to estimated words_used
        avg_words = WORDS_PER_POST.get(sub.plan_type, 1500)
        estimated_words_used = sub.posts_used * avg_words

        # Set new limits from plan definitions
        words_limit = PLAN_WORD_LIMITS[sub.plan_type]

        # Update subscription
        await subscriptions_collection.update_one(
            {"_id": sub._id},
            {
                "$set": {
                    "words_used": estimated_words_used,
                    "words_limit": words_limit,
                    "migrated_at": datetime.utcnow(),
                }
            }
        )

        logger.info(f"Migrated subscription {sub._id}: {sub.posts_used} posts → {estimated_words_used} words")
```

### Day 8: Frontend Updates

**Dashboard Quota Card:**
```tsx
// frontend/src/pages/DashboardPage.tsx
const QuotaCard = ({ subscription }: { subscription: Subscription }) => {
  const { words_used, words_limit } = subscription;
  const percentage = (words_used / words_limit) * 100;
  const remaining = words_limit - words_used;

  return (
    <Card>
      <h3>Content Quota</h3>
      <ProgressBar value={percentage} />
      <p>
        {words_used.toLocaleString()} / {words_limit.toLocaleString()} words
      </p>
      <p className="text-sm text-gray-600">
        {remaining.toLocaleString()} words remaining (~{Math.floor(remaining / 1500)} posts)
      </p>
      {percentage > 80 && (
        <Alert variant="warning">
          Running low on quota. <Link to="/billing">Upgrade plan</Link>
        </Alert>
      )}
    </Card>
  );
};
```

**Generation Form Estimate:**
```tsx
// frontend/src/pages/ProjectGenerate.tsx
const WordEstimate = ({ targetLength }: { targetLength: string }) => {
  const estimates = {
    snippet: 300,
    feature: 1500,
    'deep-dive': 2500,
    pillar: 4000,
  };

  const estimatedWords = estimates[targetLength] || 1500;

  return (
    <div className="text-sm text-gray-600" data-testid="word-estimate">
      Estimated: ~{estimatedWords.toLocaleString()} words
    </div>
  );
};
```

### Day 9: Testing & Deployment

**Deployment Checklist:**
- [ ] Run migration script on staging database
- [ ] Verify quota enforcement on staging
- [ ] Deploy backend changes (API + workers)
- [ ] Deploy frontend changes
- [ ] Run migration script on production database (off-peak hours)
- [ ] Monitor error rates for 24 hours
- [ ] Send announcement email to users
- [ ] Update pricing page
- [ ] Update help center articles

---

## Monitoring & Rollback

**Key Metrics:**
- Quota exceeded errors (should not spike)
- Generation success rate (should remain >95%)
- User complaints about quotas (monitor support tickets)
- Word usage distribution (validate estimates accurate)

**Rollback Plan:**
- Keep posts_used/posts_limit fields for 30 days
- If critical issues, revert to post-based quota checks
- Migration is reversible (re-run with inverse logic)

---

## Communication Plan

**User Announcement (Email):**
```
Subject: Improved Quota System - Now Based on Word Count

Hi [Name],

We're excited to announce a fairer, more transparent quota system!

What's Changing:
- Old: 50 posts per month (regardless of length)
- New: 75,000 words per month (~50 typical posts)

Why This Is Better:
✅ Fair pricing (short snippets use less quota)
✅ More flexibility (generate many short OR few long posts)
✅ Transparent tracking (see exactly how many words remaining)

Your Current Plan:
- Words Used: 5,234 / 75,000
- Remaining: 69,766 words (~46 typical posts)

No action needed - your quota has been automatically converted.

Questions? Visit our Help Center or reply to this email.

— The Serelo Team
```

---

## Risks & Mitigation

**Risk 1: Migration calculation inaccurate**
- **Impact:** Users incorrectly migrated (too high or low quota)
- **Mitigation:** Conservative estimates (favor users), manual adjustment process

**Risk 2: Word count calculation inconsistent**
- **Impact:** Users charged differently than expected
- **Mitigation:** Use consistent word counting library (strip markdown, count spaces)

**Risk 3: Frontend displays wrong quota**
- **Impact:** User confusion, support burden
- **Mitigation:** Comprehensive E2E tests, gradual rollout with feature flag

---

**Implementation Owner:** Backend Team Lead
**Review Required:** Product Owner (pricing), CTO (architecture)
**Estimated Completion:** End of Month 1
