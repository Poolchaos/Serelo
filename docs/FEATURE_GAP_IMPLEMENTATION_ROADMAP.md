# Feature Gap Implementation Roadmap
**Date**: October 27, 2025
**Status**: ACTIVE ROADMAP
**Purpose**: Close the gap between advertised features and implementation

---

## 🎯 Executive Summary

This document provides the definitive implementation plan for all features advertised in our pricing plans but not yet built. **We will NOT remove features from marketing.** Instead, we will build them in priority order to fulfill our promises to customers.

**Current Status**:
- ✅ **Social Media Scheduling** - COMPLETE (just finished!)
- 🔴 **8 Major Features** - Need implementation
- 📊 **Test Coverage**: 927 tests passing (702 backend, 225 E2E)

---

## 📅 Implementation Timeline

### **Sprint 1-2: High-Priority Starter/Pro Features** (4-6 weeks)
1. Content Templates Library (STARTER) - 2 weeks
2. API Key Management (PRO) - 1 week
3. Advanced Analytics Dashboard Phase 1 (PRO) - 2 weeks

### **Sprint 3-5: Enterprise Foundation** (6-8 weeks)
4. Team Collaboration Foundation (BUSINESS) - 4 weeks
5. Approval Workflows (BUSINESS) - 2 weeks

### **Sprint 6+: Advanced Features** (8-12 weeks)
6. Chrome Extension (PRO) - 3 weeks
7. SSO/SAML Integration (ENTERPRISE) - 3 weeks
8. Custom AI Model Training (ENTERPRISE) - Service-led, ongoing
9. Custom Integrations Service (ENTERPRISE) - Service-led, ongoing

---

## 🚀 PRIORITY 1: Content Templates Library (STARTER Plan)

**Status**: ❌ NOT IMPLEMENTED
**Advertised As**: "20+ content templates"
**Timeline**: 2 weeks (Sprint 1)
**Assigned To**: AI Developer (PRIMARY FOCUS)

### Business Requirements

**Free Plan**:
- Read-only access to 5 system templates
- Cannot create custom templates
- Upgrade prompt on template page

**Starter+ Plans**:
- Full CRUD on unlimited custom templates
- Access to all system templates
- Template variables/placeholders support
- Template categories

### Technical Specification

#### Database Schema

```typescript
// Collection: templates
interface Template {
  _id: ObjectId;
  user_id: ObjectId | null; // null = system template
  name: string;
  description: string;
  prompt: string; // The actual template content
  variables: TemplateVariable[];
  category: 'blog' | 'social' | 'email' | 'landing_page' | 'ad_copy';
  is_system: boolean;
  is_active: boolean;
  created_at: Date;
  updated_at: Date;
  usage_count: number;
}

interface TemplateVariable {
  name: string; // e.g., "productName"
  label: string; // e.g., "Product Name"
  type: 'text' | 'number' | 'select';
  required: boolean;
  default_value?: string;
  options?: string[]; // For select type
}
```

#### Backend Endpoints

```python
# app/api/v1/templates.py

@router.get("/templates", response_model=List[TemplateResponse])
async def list_templates(
    category: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    List available templates.
    FREE: Only system templates (is_system=true, limit 5)
    STARTER+: System + user's custom templates
    """
    pass

@router.get("/templates/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: str,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Get template details. Check ownership for custom templates."""
    pass

@router.post("/templates", response_model=TemplateResponse)
@requires_feature(Feature.CUSTOM_TEMPLATES)  # STARTER+
async def create_template(
    template: CreateTemplateRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Create custom template (STARTER+ only)."""
    pass

@router.put("/templates/{template_id}", response_model=TemplateResponse)
@requires_feature(Feature.CUSTOM_TEMPLATES)
async def update_template(
    template_id: str,
    template: UpdateTemplateRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Update custom template. Cannot modify system templates."""
    pass

@router.delete("/templates/{template_id}")
@requires_feature(Feature.CUSTOM_TEMPLATES)
async def delete_template(
    template_id: str,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Delete custom template. Cannot delete system templates."""
    pass
```

#### Frontend Components

```
frontend/src/
├── pages/
│   └── templates/
│       ├── TemplatesPage.tsx          # Main list view
│       ├── TemplateCreatePage.tsx     # Create new template
│       └── TemplateEditPage.tsx       # Edit existing template
├── components/
│   └── templates/
│       ├── TemplateCard.tsx           # Template preview card
│       ├── TemplateEditor.tsx         # Template form with variables
│       ├── TemplateVariableInput.tsx  # Variable configuration
│       └── TemplateSelector.tsx       # Used in generation flows
└── services/
    └── templateService.ts             # API client
```

#### Integration Points

1. **Single Post Generation**: Add "Use Template" button
2. **Bulk Generation**: Add template selection dropdown
3. **Template Variables**: When using template, prompt user to fill variables before generation

#### System Templates (Initial Set)

Create 20 pre-built templates:

**Blog Templates** (5):
1. Product Launch Announcement
2. How-To Guide
3. Listicle (Top 10 Style)
4. Case Study
5. Company News Update

**Social Media Templates** (5):
6. LinkedIn Thought Leadership Post
7. Twitter Thread Starter
8. Instagram Caption with Hashtags
9. Facebook Product Showcase
10. LinkedIn Poll Question

**Email Templates** (5):
11. Newsletter Introduction
12. Product Update Email
13. Event Invitation
14. Customer Success Story
15. Re-engagement Campaign

**Landing Page Templates** (3):
16. Product Feature Page
17. Pricing Page Copy
18. About Us Page

**Ad Copy Templates** (2):
19. Google Ads Template
20. Facebook Ad Template

### Testing Requirements

- [ ] Unit tests for template CRUD operations
- [ ] Plan gating tests (Free vs Starter)
- [ ] Template variable substitution tests
- [ ] E2E tests for template workflow
- [ ] System template seed script

### Success Criteria

- ✅ 20+ system templates available
- ✅ Free users see 5 system templates (read-only)
- ✅ Starter+ users can create unlimited custom templates
- ✅ Templates integrate with post generation flows
- ✅ E2E tests pass for template CRUD

---

## 🚀 PRIORITY 2: API Key Management (PRO Plan)

**Status**: ❌ NOT IMPLEMENTED
**Advertised As**: "API access"
**Timeline**: 1 week (Sprint 2)
**Assigned To**: Backend Developer

### Business Requirements

**PRO+ Plans Only**:
- Generate multiple API keys
- Name/label each key for organization
- View key once (security best practice)
- Revoke keys at any time
- API-specific rate limits (higher than web UI)

### Technical Specification

#### Database Schema

```typescript
// Collection: api_keys
interface APIKey {
  _id: ObjectId;
  user_id: ObjectId;
  key_hash: string; // bcrypt hash of the actual key
  key_prefix: string; // First 8 chars for display (e.g., "sk_live_")
  key_last4: string; // Last 4 chars for identification
  name: string; // User-friendly label
  created_at: Date;
  last_used_at: Date | null;
  expires_at: Date | null; // Optional expiration
  is_active: boolean;
  permissions: string[]; // Future: scope API access
}
```

#### Key Format

```
sk_live_[32_random_chars]_[4_random_chars]
Example: sk_live_a7b3c9d2e4f6g8h1i3j5k7l9m1n3o5p7_x2y4
```

#### Backend Implementation

```python
# app/api/v1/api_keys.py

@router.post("/api-keys", response_model=CreateAPIKeyResponse)
@requires_feature(Feature.API_KEY_ACCESS)  # PRO+
async def create_api_key(
    request: CreateAPIKeyRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Generate new API key.
    Returns the key ONLY ONCE - user must save it.
    """
    # Generate key: sk_live_[32_chars]_[4_chars]
    # Hash with bcrypt
    # Store hash, prefix, last4
    # Return full key only in response
    pass

@router.get("/api-keys", response_model=List[APIKeyResponse])
@requires_feature(Feature.API_KEY_ACCESS)
async def list_api_keys(
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """List user's API keys (shows prefix and last4 only)."""
    pass

@router.delete("/api-keys/{key_id}")
@requires_feature(Feature.API_KEY_ACCESS)
async def revoke_api_key(
    key_id: str,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Revoke (soft delete) an API key."""
    pass

# app/core/api_key_auth.py
async def get_current_user_from_api_key(
    authorization: str = Header(None),
    db = Depends(get_database)
) -> dict:
    """
    Alternative to JWT auth.
    Header: Authorization: Bearer sk_live_...

    1. Extract key from header
    2. Get key_prefix from first 8 chars
    3. Find key in DB by prefix (indexed)
    4. Verify full key against hash
    5. Update last_used_at
    6. Return user
    """
    pass
```

#### Authentication Flow

```python
# Update existing endpoints to support API key auth
# Option 1: JWT token (web UI)
# Option 2: API key (programmatic access)

@router.post("/posts/generate")
async def generate_post(
    request: GenerateRequest,
    current_user: dict = Depends(get_current_user_or_api_key),  # NEW
    db = Depends(get_database)
):
    pass
```

#### Rate Limiting

```python
# Different limits for API vs web
RATE_LIMITS = {
    "free": {"web": "20/hour", "api": None},  # No API access
    "starter": {"web": "20/hour", "api": None},  # No API access
    "pro": {"web": "50/hour", "api": "100/hour"},  # Higher API limit
    "business": {"web": "100/hour", "api": "250/hour"},
    "enterprise": {"web": "unlimited", "api": "unlimited"}
}
```

#### Frontend Components

```tsx
// frontend/src/pages/profile/APIKeysSection.tsx

export function APIKeysSection() {
  // Plan gating: Show upgrade prompt for Free/Starter
  // For Pro+: Show key management UI

  return (
    <div>
      <h2>API Keys</h2>
      <p>Generate API keys for programmatic access</p>

      {/* List of existing keys */}
      <APIKeyList keys={keys} onRevoke={handleRevoke} />

      {/* Create new key button */}
      <CreateAPIKeyModal />

      {/* One-time key display modal */}
      <APIKeyRevealModal key={newKey} />
    </div>
  );
}
```

#### API Documentation Portal

```markdown
# Options for API docs:

**Option A: Enhance existing Swagger UI**
- Already at /docs endpoint
- Add authentication section
- Add code examples
- Customize styling

**Option B: Build custom docs portal**
- New page: /api-documentation
- Interactive request builder
- Code snippets in multiple languages (Python, JavaScript, cURL)
- Prettier UI than Swagger

Recommendation: Start with Option A (quick), upgrade to B later
```

### Testing Requirements

- [ ] API key generation tests
- [ ] Key hashing/verification tests
- [ ] Authentication middleware tests
- [ ] Rate limiting tests (API vs web)
- [ ] Key revocation tests
- [ ] Plan gating tests

### Success Criteria

- ✅ Pro+ users can generate multiple API keys
- ✅ Keys are securely hashed (bcrypt)
- ✅ API key authentication works on all endpoints
- ✅ Higher rate limits for API access
- ✅ API documentation is accessible
- ✅ E2E tests pass for API key workflow

---

## 🚀 PRIORITY 3: Advanced Analytics Dashboard Phase 1 (PRO Plan)

**Status**: ❌ NOT IMPLEMENTED
**Advertised As**: "Advanced analytics dashboard"
**Timeline**: 2 weeks (Sprint 2)
**Assigned To**: Full-stack Developer

### Business Requirements

**Phase 1 Scope: Post-Level Analytics**
- Track engagement metrics for published posts
- Display metrics on individual post review page
- Show trends over time (7/30 days)
- Plan gating: Pro+ only

**Out of Scope for Phase 1**:
- Account-wide analytics dashboard
- Competitor analysis
- A/B testing analytics
- Audience demographics

### Technical Specification

#### Data Collection

```python
# app/tasks/analytics_collector.py

from celery import shared_task
from datetime import datetime, timedelta

@shared_task
def collect_post_analytics():
    """
    Celery Beat job that runs daily.
    Fetches engagement metrics from social platforms.
    """
    db = get_database()

    # Find all published posts from last 7 days
    week_ago = datetime.utcnow() - timedelta(days=7)
    posts = await db.posts.find({
        "status": "published",
        "publish_status": "published",
        "published_at": {"$gte": week_ago}
    }).to_list(length=None)

    for post in posts:
        # Fetch metrics from LinkedIn API
        if post.platform == "linkedin":
            metrics = await fetch_linkedin_metrics(post.platform_post_id)

        # Fetch metrics from Facebook API
        elif post.platform == "facebook":
            metrics = await fetch_facebook_metrics(post.platform_post_id)

        # Store in analytics collection
        await db.post_analytics.insert_one({
            "post_id": post["_id"],
            "collected_at": datetime.utcnow(),
            "platform": post.platform,
            "metrics": {
                "likes": metrics.get("likes", 0),
                "comments": metrics.get("comments", 0),
                "shares": metrics.get("shares", 0),
                "views": metrics.get("views", 0),
                "clicks": metrics.get("clicks", 0)
            }
        })
```

#### Social Platform APIs

```python
# app/services/linkedin_analytics_service.py

async def fetch_linkedin_metrics(post_urn: str) -> dict:
    """
    Fetch engagement metrics from LinkedIn API.
    Requires LinkedIn Marketing API access.
    """
    # Use existing OAuth token
    # Call LinkedIn Analytics API
    # Return metrics dict
    pass

# app/services/facebook_analytics_service.py

async def fetch_facebook_metrics(post_id: str) -> dict:
    """
    Fetch engagement metrics from Facebook Graph API.
    Requires pages_read_engagement permission.
    """
    # Use existing OAuth token
    # Call Facebook Graph API /v18.0/{post-id}?fields=insights
    # Return metrics dict
    pass
```

#### Database Schema

```typescript
// Collection: post_analytics
interface PostAnalytics {
  _id: ObjectId;
  post_id: ObjectId;
  platform: 'linkedin' | 'facebook' | 'instagram';
  collected_at: Date;
  metrics: {
    likes: number;
    comments: number;
    shares: number;
    views: number;
    clicks: number;
  };
}

// Add index for fast queries
db.post_analytics.createIndex({ post_id: 1, collected_at: -1 });
```

#### Backend Endpoints

```python
# app/api/v1/analytics.py

@router.get("/analytics/post/{post_id}", response_model=PostAnalyticsResponse)
@requires_feature(Feature.ADVANCED_ANALYTICS)  # PRO+
async def get_post_analytics(
    post_id: str,
    timeframe: str = Query("7d", regex="^(7d|30d)$"),
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Get analytics for a specific post.
    Returns time-series data for the requested timeframe.
    """
    # Verify user owns the post
    # Query post_analytics collection
    # Return data points for charting
    pass
```

#### Frontend Components

```tsx
// frontend/src/pages/posts/PostReviewPage.tsx

export function PostReviewPage() {
  const { subscription } = useUserPlan();
  const hasAnalytics = subscription?.plan_type === 'pro' ||
                       subscription?.plan_type === 'business';

  return (
    <div>
      {/* Existing post content */}

      {/* NEW: Analytics Tab */}
      <Tabs>
        <Tab label="Content">
          {/* Existing content view */}
        </Tab>

        <Tab label="Analytics" disabled={!hasAnalytics}>
          {hasAnalytics ? (
            <PostAnalyticsTab postId={postId} />
          ) : (
            <UpgradePrompt feature="Advanced Analytics" plan="Pro" />
          )}
        </Tab>
      </Tabs>
    </div>
  );
}

// frontend/src/components/analytics/PostAnalyticsTab.tsx

export function PostAnalyticsTab({ postId }) {
  const [timeframe, setTimeframe] = useState('7d');
  const { data, isLoading } = usePostAnalytics(postId, timeframe);

  return (
    <div>
      <TimeframeSelector value={timeframe} onChange={setTimeframe} />

      {isLoading ? <Skeleton /> : (
        <>
          {/* Key metrics cards */}
          <MetricCard label="Likes" value={data.total_likes} trend={data.likes_trend} />
          <MetricCard label="Comments" value={data.total_comments} trend={data.comments_trend} />
          <MetricCard label="Shares" value={data.total_shares} trend={data.shares_trend} />
          <MetricCard label="Views" value={data.total_views} trend={data.views_trend} />

          {/* Engagement chart */}
          <LineChart
            data={data.time_series}
            xAxis="date"
            yAxis="engagement"
            title="Engagement Over Time"
          />
        </>
      )}
    </div>
  );
}
```

### OAuth Permissions

```python
# Update social OAuth scopes to include analytics

LINKEDIN_SCOPES = [
    "openid",
    "profile",
    "email",
    "w_member_social",
    "r_organization_social",  # NEW: Read organization analytics
]

FACEBOOK_SCOPES = [
    "email",
    "public_profile",
    "pages_show_list",
    "pages_manage_posts",
    "pages_read_engagement",  # NEW: Read engagement metrics
]
```

### Celery Beat Configuration

```python
# app/core/celery_config.py

CELERYBEAT_SCHEDULE = {
    # ... existing tasks ...

    'collect-post-analytics': {
        'task': 'app.tasks.analytics_collector.collect_post_analytics',
        'schedule': crontab(hour=2, minute=0),  # Run daily at 2 AM
    },
}
```

### Testing Requirements

- [ ] Analytics collection job tests
- [ ] Social API integration tests (mocked)
- [ ] Analytics endpoint tests
- [ ] Plan gating tests (Pro+ only)
- [ ] Frontend analytics tab tests
- [ ] E2E test for viewing analytics

### Success Criteria

- ✅ Daily Celery job collects metrics
- ✅ Analytics stored in time-series format
- ✅ Pro+ users see analytics tab on post review page
- ✅ Charts display engagement trends
- ✅ Plan gating enforced (upgrade prompt for Free/Starter)
- ✅ E2E tests pass for analytics workflow

---

## 📊 Implementation Progress Tracking

### Weekly Standups

- **Monday**: Review last week's progress, set this week's goals
- **Friday**: Demo completed work, update roadmap

### Definition of Done

Each feature must meet these criteria before marking complete:
- ✅ Backend implementation with tests (>80% coverage)
- ✅ Frontend implementation with tests
- ✅ E2E tests passing
- ✅ Plan gating enforced
- ✅ Documentation updated
- ✅ QA testing complete
- ✅ Product owner sign-off

### Metrics to Track

- **Features Completed**: Track against 10 total features
- **Test Coverage**: Maintain >80% backend, >70% frontend
- **Customer Complaints**: Monitor support tickets for "missing feature" issues
- **Feature Adoption**: Track usage of newly released features

---

## 🎯 Success Metrics

### Business Metrics
- **Churn Reduction**: <5% monthly churn on paid plans
- **Upgrade Rate**: >15% Free → Starter conversions
- **Customer Satisfaction**: NPS >40

### Technical Metrics
- **Test Coverage**: >80% backend, >70% frontend
- **Feature Completeness**: 100% of advertised features implemented
- **Documentation**: 100% of features documented

---

## 📚 Related Documents

- `docs/FEATURE_PROMISES_VS_IMPLEMENTATION_AUDIT.md` - Original gap analysis
- `docs/MVP_COMPLETION_AUDIT.md` - Current feature status
- `docs/FEATURE_GATING_QUICK_REFERENCE.md` - Plan gating reference
- `backend/app/models/billing.py` - Plan definitions (DO NOT remove features)

---

**Status**: Ready for engineering execution
**Next Action**: Engineering team to begin Sprint 1 (Content Templates)
**Review Date**: Weekly progress reviews every Friday
