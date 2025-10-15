# Feature Gating Quick Reference

**Last Updated**: 2025-10-14
**For**: Developers adding new gated features

---

## How to Gate a New Feature

### 1. Define the Feature (Backend)

**File**: `backend/app/core/plan_gating.py`

```python
# Add to Feature enum
class Feature(str, Enum):
    # ... existing features
    MY_NEW_FEATURE = "my_new_feature"
```

```python
# Add to FEATURE_PLANS mapping
FEATURE_PLANS = {
    # ... existing mappings
    Feature.MY_NEW_FEATURE: [PlanType.PRO],  # Professional only
}
```

### 2. Enforce in Backend Endpoint

**File**: `backend/app/api/v1/your_endpoint.py`

```python
from app.core.plan_gating import Feature, has_feature_access
from app.core.feature_utils import get_user_plan

@router.post("/your-endpoint")
async def your_endpoint(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database)
):
    # Get user's plan
    user_plan = await get_user_plan(current_user, db)

    # Check access
    if not has_feature_access(user_plan, Feature.MY_NEW_FEATURE):
        raise HTTPException(
            status_code=403,
            detail="This feature requires Professional plan. Please upgrade."
        )

    # Proceed with feature logic
    return {"message": "Success"}
```

**Alternative: Use Decorator** (not yet implemented, but planned):

```python
from app.core.plan_gating import require_feature

@router.post("/your-endpoint")
@require_feature(Feature.MY_NEW_FEATURE)
async def your_endpoint(current_user: dict = Depends(get_current_user)):
    return {"message": "Success"}
```

### 3. Add Frontend Hook Support

**File**: `frontend/src/hooks/useFeatureAccess.ts`

```typescript
// Add to Feature enum
export enum Feature {
  // ... existing features
  MY_NEW_FEATURE = 'my_new_feature',
}

// Add to FEATURE_PLANS mapping
export const FEATURE_PLANS: Record<Feature, string[]> = {
  // ... existing mappings
  [Feature.MY_NEW_FEATURE]: ['pro'],
};
```

### 4. Use in Frontend Components

**File**: `frontend/src/components/YourComponent.tsx`

```typescript
import { useFeatureAccess, Feature } from '../hooks/useFeatureAccess';
import { toast } from 'react-hot-toast';
import { useNavigate } from 'react-router-dom';

export function YourComponent() {
  const hasAccess = useFeatureAccess(Feature.MY_NEW_FEATURE);
  const navigate = useNavigate();

  const handleFeatureClick = () => {
    if (!hasAccess) {
      toast.error('This feature requires Professional plan');
      navigate('/billing');
      return;
    }

    // Proceed with feature
    console.log('Feature accessed!');
  };

  return (
    <button
      onClick={handleFeatureClick}
      className={hasAccess ? '' : 'opacity-50 cursor-not-allowed'}
    >
      {hasAccess ? 'Use Feature' : '🔒 Upgrade to Use'}
    </button>
  );
}
```

---

## Common Patterns

### Pattern 1: Conditional Rendering

```typescript
const hasAdvancedFeatures = useFeatureAccess(Feature.ADVANCED_ANALYTICS);

return (
  <div>
    <BasicDashboard />
    {hasAdvancedFeatures && <AdvancedDashboard />}
  </div>
);
```

### Pattern 2: Upgrade Prompt

```typescript
const hasBulkGeneration = useFeatureAccess(Feature.BULK_GENERATION);
const navigate = useNavigate();

if (!hasBulkGeneration) {
  return (
    <div className="bg-blue-50 border border-blue-200 rounded-lg p-6">
      <h3 className="font-semibold text-blue-900">
        🔒 Bulk Generation Requires Starter Plan
      </h3>
      <p className="text-blue-700 mt-2">
        Generate up to 100 posts from a CSV file with Starter plan.
      </p>
      <button
        onClick={() => navigate('/billing')}
        className="mt-4 bg-blue-600 text-white px-4 py-2 rounded"
      >
        View Plans
      </button>
    </div>
  );
}

return <BulkGenerationForm />;
```

### Pattern 3: Feature Badge

```typescript
const isProFeature = !useFeatureAccess(Feature.WHITE_LABEL_EXPORTS);

return (
  <button className="relative">
    Export HTML
    {isProFeature && (
      <span className="absolute -top-2 -right-2 bg-yellow-400 text-xs px-2 py-1 rounded-full">
        PRO
      </span>
    )}
  </button>
);
```

### Pattern 4: Limit Display

```typescript
const bulkLimit = useBulkGenerationLimit();

return (
  <div>
    <p>Max posts per bulk request: <strong>{bulkLimit}</strong></p>
    {bulkLimit < 500 && (
      <a href="/billing" className="text-blue-600 hover:underline">
        Upgrade for higher limits →
      </a>
    )}
  </div>
);
```

---

## Feature Tiers Reference

### Free Tier Features

```python
Feature.SINGLE_POST_GENERATION
Feature.CORE_SEO_METADATA
Feature.BASIC_EXPORT
Feature.VOICE_PRESETS
Feature.CUSTOM_INSTRUCTIONS
Feature.BASIC_PROJECT_MANAGEMENT
Feature.BASIC_SEARCH
```

### Starter Tier Features (includes Free)

```python
Feature.BULK_GENERATION
Feature.WORDPRESS_PUBLISHING
Feature.CUSTOM_TEMPLATES
Feature.POST_REGENERATION
Feature.ADVANCED_SEO_ANALYSIS
Feature.HTML_EXPORT
Feature.MARKDOWN_EXPORT
Feature.ZIP_EXPORT
```

### Professional Tier Features (includes Starter)

```python
Feature.TEAM_COLLABORATION
Feature.ADVANCED_ANALYTICS
Feature.WHITE_LABEL_EXPORTS
Feature.INCREASED_RATE_LIMITS
Feature.API_KEY_ACCESS
Feature.PRIORITY_SUPPORT
```

---

## Limit Checks

### Bulk Generation Limits

**Backend**:
```python
from app.core.plan_gating import check_bulk_generation_limit

# Raises HTTPException if over limit
check_bulk_generation_limit(user_plan, num_posts)
```

**Frontend**:
```typescript
const maxPosts = useBulkGenerationLimit(); // 0, 100, or 500

if (csvPosts.length > maxPosts) {
  toast.error(`Your plan allows up to ${maxPosts} posts per bulk request`);
  return;
}
```

### Rate Limits (not yet enforced)

**Backend** (future):
```python
from app.core.plan_gating import get_rate_limit

rate_limit = get_rate_limit(user_plan)  # 5, 20, or 50 per hour
# Apply via rate limiting middleware
```

---

## Testing Your Gated Feature

### 1. Unit Test (Backend)

```python
# tests/test_plan_gating.py
from app.core.plan_gating import has_feature_access, Feature
from app.schemas.subscription import PlanType

def test_my_new_feature_access():
    # Free user: No access
    assert not has_feature_access(PlanType.FREE, Feature.MY_NEW_FEATURE)

    # Starter user: No access
    assert not has_feature_access(PlanType.STARTER, Feature.MY_NEW_FEATURE)

    # Pro user: Access
    assert has_feature_access(PlanType.PRO, Feature.MY_NEW_FEATURE)
```

### 2. Integration Test (Backend)

```python
# tests/test_your_endpoint.py
def test_endpoint_requires_pro_plan(client, free_user_token):
    response = client.post(
        "/api/v1/your-endpoint",
        headers={"Authorization": f"Bearer {free_user_token}"}
    )
    assert response.status_code == 403
    assert "Professional plan" in response.json()["detail"]

def test_endpoint_allows_pro_user(client, pro_user_token):
    response = client.post(
        "/api/v1/your-endpoint",
        headers={"Authorization": f"Bearer {pro_user_token}"}
    )
    assert response.status_code == 200
```

### 3. Frontend Test

```typescript
// YourComponent.test.tsx
import { render, screen } from '@testing-library/react';
import { YourComponent } from './YourComponent';
import { useFeatureAccess } from '../hooks/useFeatureAccess';

jest.mock('../hooks/useFeatureAccess');

test('shows upgrade prompt for free users', () => {
  (useFeatureAccess as jest.Mock).mockReturnValue(false);

  render(<YourComponent />);

  expect(screen.getByText(/upgrade/i)).toBeInTheDocument();
});

test('shows feature for pro users', () => {
  (useFeatureAccess as jest.Mock).mockReturnValue(true);

  render(<YourComponent />);

  expect(screen.getByText(/use feature/i)).toBeInTheDocument();
});
```

---

## Troubleshooting

### "User shows wrong plan after upgrade"

**Cause**: JWT token not refreshed
**Fix**: Force logout/login or refresh token on subscription change

```python
# After successful checkout, invalidate old tokens
# Or: Store plan in JWT claims for immediate access
```

### "Frontend allows access but backend rejects"

**Cause**: Frontend and backend enums don't match
**Fix**: Ensure `Feature` enum names are identical

```bash
# Check both files
grep "BULK_GENERATION" backend/app/core/plan_gating.py
grep "BULK_GENERATION" frontend/src/hooks/useFeatureAccess.ts
```

### "get_user_plan() returns None"

**Cause**: Subscriptions collection query failed or no subscription exists
**Fix**: Default to FREE tier

```python
user_plan = await get_user_plan(current_user, db) or PlanType.FREE
```

### "Feature access check is slow"

**Cause**: Database query on every request
**Fix**: Cache plan in JWT token or Redis

```python
# Option 1: JWT claims
jwt_payload = {
    "sub": user_id,
    "plan_type": "pro"  # Add plan to token
}

# Option 2: Redis cache
redis_client.setex(f"user_plan:{user_id}", 3600, "pro")
```

---

## Migration Guide

### Adding New Feature to Existing Endpoint

**Before**:
```python
@router.post("/endpoint")
async def endpoint(current_user: dict = Depends(get_current_user)):
    return {"data": "available to all"}
```

**After**:
```python
@router.post("/endpoint")
async def endpoint(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_database)  # Add db dependency
):
    user_plan = await get_user_plan(current_user, db)

    if not has_feature_access(user_plan, Feature.MY_FEATURE):
        raise HTTPException(403, detail="Upgrade required")

    return {"data": "available to Starter+"}
```

### Grandfathering Existing Users

**Strategy**: Add `grandfathered` field to subscriptions

```python
# Check if user has grandfathered access
async def has_grandfathered_access(user_id: str, feature: Feature, db) -> bool:
    subscription = await db.subscriptions.find_one({"user_id": user_id})
    if not subscription:
        return False

    grandfathered_features = subscription.get("grandfathered_features", [])
    return feature.value in grandfathered_features

# Use in access check
if has_feature_access(user_plan, feature) or await has_grandfathered_access(user_id, feature, db):
    # Allow access
```

---

## Best Practices

1. **Always gate on backend**: Frontend checks are UX, not security
2. **Use specific error messages**: "Requires Starter plan (R450/month)" > "Upgrade required"
3. **Show upgrade path**: Link to `/billing` in error responses and UI
4. **Test all three tiers**: Free, Starter, Professional access scenarios
5. **Document new features**: Add to `FEATURE_PLANS` mapping immediately
6. **Consider grandfathering**: Decide upfront if existing users keep access
7. **Monitor usage**: Track feature usage by plan to validate pricing
8. **Cache when possible**: Plan lookups add latency on every request

---

## Related Documentation

- **Full implementation**: `docs/bugfixes/2025-10-14-feature-gating-implementation.md`
- **Planning document**: `docs/plans/FEATURE_GATING_PLAN.md`
- **Release notes**: `docs/releases/RELEASE_0.6_FEATURE_GATING.md`
- **Backend module**: `backend/app/core/plan_gating.py`
- **Frontend hook**: `frontend/src/hooks/useFeatureAccess.ts`

---

## Questions?

Contact the development team or check existing implementations:
- **Bulk Generation**: `backend/app/api/v1/posts.py` (lines 1027-1068)
- **White-Label Exports**: `backend/app/core/export/formatters.py` (line 75)
- **Frontend Usage**: `frontend/src/hooks/useFeatureAccess.ts`
