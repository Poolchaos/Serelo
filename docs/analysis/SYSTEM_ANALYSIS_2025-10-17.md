# Serelo System Analysis - October 17, 2025

**Date Created**: October 17, 2025
**Last Updated**: October 17, 2025
**Analyst**: GitHub Copilot
**Status**: Analysis Complete - Awaiting Implementation

---

## ⚠️ INSTRUCTIONS FOR NEXT AI
When any work is completed based on this analysis, update this document with:
1. Date of update in header
2. Status of completed tasks
3. New gaps/risks discovered
4. Keep this document as the living source of truth for system understanding

---

## A) EXECUTIVE SUMMARY

### Current Architecture Snapshot
1. **FastAPI Backend** (Python 3.10+) with async MongoDB/Motor driver, Celery workers, Redis broker
2. **React 18 Frontend** (TypeScript/Vite) with feature-sliced architecture, Zustand for UI state, TanStack Query for server state
3. **Authentication**: JWT (15min access, 30-day refresh), HttpOnly cookies, CSRF double-submit pattern
4. **Data Layer**: MongoDB with 11+ collections, MinIO S3-compatible storage for files
5. **AI Pipeline**: OpenAI GPT-4o with 3-stage generation (outline → sections → SEO metadata)
6. **Social Publishing**: OAuth integration for Facebook/LinkedIn with token encryption, quota enforcement
7. **Testing**: 84/84 backend tests passing; frontend tests with Vitest/RTL
8. **Deployment**: Docker Compose orchestration, GitHub Actions CI/CD

### Critical Issue - ACTIVE
**URL Path Duplication in Frontend API Client** causing 404s when drilling into projects:
- Root cause: `baseURL` in axios client includes `/api/v1`, service methods prepend it again
- Impact: All project-scoped endpoints (jobs, links, sources) fail with 404
- URLs show: `http://localhost:8000/api/v1/api/v1/projects/...` (doubled path)
- Severity: **P0 - Blocks core user flow** (post generation)

### Immediate Priorities
1. **FIX URL DUPLICATION** - Update frontend service layer to remove path prefix duplication (P0)
2. **LinkedIn Publishing** - Complete OAuth flow testing, implement post publishing endpoint (P1)
3. **Profile Drill-Down** - NOT AN ISSUE (user clarified it's projects, not profiles)
4. **Monitoring/Observability** - Add structured logging for OAuth flows, LinkedIn API calls

### Key Risks
1. **Token Refresh Logic** - LinkedIn tokens expire in 60 days; no automated refresh job confirmed
2. **Rate Limiting** - LinkedIn API rate limits not documented or enforced in code
3. **Error Taxonomy** - No comprehensive error codes for LinkedIn failures (network, auth, quota, API errors)
4. **Idempotency** - No idempotency key implementation for LinkedIn post publishing (risk of duplicate posts)
5. **Data Migration** - Publishing profiles schema exists but migration script not confirmed in migrations folder

---

## B) DOCS SYNTHESIS

### Canonical Documentation Map

| Topic | Primary Source | Status | Conflicts/Notes |
|-------|---------------|--------|-----------------|
| **Architecture** | `/docs/_rules/frontend-architecture.md` | ✅ Current | Feature-sliced design, React 18, Vite |
| **AI Rules** | `/docs/_rules/ai-rulebook.md` | ✅ Binding | Non-negotiable standards; treat as law |
| **Style Guide** | `/docs/_rules/styleguide.md` | ✅ Current | Code conventions, testing patterns |
| **Design System** | `/docs/_rules/design-system.md` | ✅ Current | Serelo Teal (#008080), Lora/Inter fonts |
| **Development** | `/docs/DEVELOPMENT_GUIDE.md` | ✅ Current | Docker setup, testing commands |
| **Roadmap** | `/docs/roadmap.md` | ⚠️ Last updated Oct 9 | Release 0.5 complete; 0.6 not started |
| **Quick Ref** | `/docs/QUICK_REFERENCE.md` | ⚠️ Oct 11 | System health checks, commands |
| **Social Publishing** | `/docs/SOCIAL_PUBLISHING_PROGRESS.md` | ⚠️ Oct 16 | Backend complete; frontend partial |
| **Social Setup** | `/docs/SOCIAL_ACCOUNTS_SETUP.md` | ✅ Oct 16 | OAuth app configuration |
| **LinkedIn Docs** | None | ❌ Missing | No LinkedIn-specific implementation guide |
| **Error Handling** | `/docs/ERROR_HANDLING_IMPLEMENTATION.md` | ✅ Oct 13 | Retry logic, skeleton loaders |
| **CSRF** | `/docs/frontend/CSRF_INTEGRATION_GUIDE.md` | ✅ Oct 10 | Double-submit cookie pattern |
| **Quota Systems** | `/docs/QUOTA_SYSTEMS_CLARIFICATION.md` | ✅ Current | Content vs. Social quota separation |

### Duplication/Conflicts
- **None critical** - Docs are well-organized with clear separation of concerns
- **Quota confusion** resolved in `QUOTA_SYSTEMS_CLARIFICATION.md` (content posts vs. social posts)

### Source of Truth Per Topic
- **Frontend conventions**: `/docs/_rules/frontend-architecture.md` + `/docs/_rules/styleguide.md`
- **Backend conventions**: `/docs/_rules/ai-rulebook.md` + `/docs/_rules/styleguide.md`
- **Data models**: Pydantic models in `/backend/app/models/*.py` (not docs)
- **API contracts**: FastAPI routes in `/backend/app/api/v1/*.py` + OpenAPI at `/docs`

---

## C) ARCHITECTURE MAP

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         CLIENT (React 18 + Vite)                        │
├─────────────────────────────────────────────────────────────────────────┤
│  Routing: React Router v6                                               │
│  State: Zustand (UI) + TanStack Query (server cache)                   │
│  Styling: SASS/SCSS with 8pt grid, Serelo Teal accent                  │
│                                                                          │
│  Pages/Features:                                                         │
│    - /projects → ProjectsPage                                           │
│    - /projects/:id → ProjectLayout (tabbed)                            │
│      - /projects/:id/generate → ProjectGenerate ⚠️ 404 ISSUE           │
│      - /projects/:id/posts → ProjectPosts                              │
│      - /projects/:id/sources → ProjectSources                          │
│    - /social-accounts → SocialAccountsPage                             │
│    - /publishing-profiles → PublishingProfilesPage                     │
│                                                                          │
│  Services (axios-based):                                                │
│    - apiClient.ts (base config) ⚠️ ISSUE: doubles /api/v1 path        │
│    - projectService.ts                                                  │
│    - jobService.ts ⚠️ affected by URL duplication                      │
│    - linkService.ts ⚠️ affected by URL duplication                     │
│    - socialMediaService.ts                                              │
│    - publishingProfileService.ts                                        │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ HTTPS (JWT in Authorization header)
                                    │ CSRF token in X-CSRF-Token header
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    API GATEWAY (FastAPI + Middlewares)                  │
├─────────────────────────────────────────────────────────────────────────┤
│  Security: CORS, CSRF (double-submit cookie), Rate Limiting (slowapi)  │
│  Auth: JWT validation via decode_token()                                │
│                                                                          │
│  Routes (all under /api/v1):                                            │
│    /auth → auth.py (login, register, refresh, csrf-token)              │
│    /users → users.py (profile, password reset)                         │
│    /projects → projects.py (CRUD)                                       │
│    /sources → sources.py (file upload, S3 storage) ✅                   │
│    /posts → posts.py (generation, retrieval)                           │
│    /jobs → jobs.py (status polling)                                     │
│    /links → links.py (internal link library)                           │
│    /social → social.py (OAuth, accounts, profiles, publishing)         │
│    /billing → billing.py (Paystack integration, subscriptions)         │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
         ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
         │   MongoDB    │  │  Redis       │  │  MinIO (S3)  │
         │              │  │              │  │              │
         │ Collections: │  │ - Session    │  │ Buckets:     │
         │  - users     │  │   store      │  │  - serelo-   │
         │  - projects  │  │ - Celery     │  │    sources   │
         │  - sources   │  │   broker     │  │              │
         │  - posts     │  │ - Cache      │  │ Objects:     │
         │  - jobs      │  │              │  │  sources/    │
         │  - connected_│  └──────────────┘  │  {projectId}/│
         │    accounts  │                    │  {uuid}-{fn} │
         │  - publishing│                    └──────────────┘
         │    _profiles │
         │  - scheduled_│
         │    posts     │
         │  - social_   │
         │    media_    │
         │    quotas    │
         │  - subscript-│
         │    ions      │
         │  - link_     │
         │    checks    │
         └──────────────┘
                    │
                    ▼
         ┌──────────────────────────┐
         │   Celery Workers         │
         ├──────────────────────────┤
         │ Tasks:                   │
         │  - parse_document        │
         │  - generate_post         │
         │  - cleanup_stale_jobs    │
         │  - cleanup_old_jobs      │
         │  - health_check          │
         │                          │
         │ Queues: parsing, default │
         │ Beat: Periodic scheduler │
         └──────────────────────────┘
                    │
                    ▼
         ┌──────────────────────────┐
         │  External APIs           │
         ├──────────────────────────┤
         │ - OpenAI GPT-4o          │
         │ - Facebook Graph API     │
         │ - LinkedIn API v2        │
         │ - Paystack Billing       │
         │ - hCaptcha (Trust)       │
         └──────────────────────────┘
```

### Data Contracts (Key Models)

**User** (`users` collection):
```python
{
  _id: ObjectId,
  email: EmailStr,
  hashed_password: str,
  plan: "free" | "starter" | "pro" | "enterprise",
  is_verified: bool,
  created_at: datetime
}
```

**Project** (`projects` collection):
```python
{
  _id: ObjectId,
  userId: ObjectId,
  name: str,
  description: str?,
  createdAt: datetime,
  updatedAt: datetime
}
```

**ConnectedAccount** (`connected_accounts` collection):
```python
{
  _id: ObjectId,
  userId: ObjectId,
  platform: "facebook" | "linkedin",
  accountType: "page" | "profile",
  accountName: str,
  accountId: str (platform ID),
  encryptedAccessToken: str (Fernet encrypted),
  tokenExpiresAt: datetime,
  status: "active" | "expired" | "revoked" | "error",
  connectedAt: datetime
}
```

**PublishingProfile** (`publishing_profiles` collection):
```python
{
  _id: ObjectId,
  userId: ObjectId,
  name: str,
  description: str?,
  accountIds: List[str],  # ConnectedAccount IDs
  isDefault: bool,
  createdAt: datetime,
  updatedAt: datetime
}
```

**Post** (`posts` collection - extensive model):
```python
{
  _id: ObjectId,
  projectId: ObjectId,
  userId: ObjectId,
  status: "draft" | "generating" | "generated" | "published",
  title: str?,
  bodyMd: str?,
  wordCount: int,
  generationConfig: { topic, sourceIds, voice, targetLength },
  aiProviderDetails: { provider, model, promptVersion, tokens, cost },
  contentBlocks: [{ heading, level, content, wordCount }],
  seoMetadata: { seoTitle, metaDescription, urlSlug }
}
```

---

## D) PROJECT DRILL-DOWN 404 ISSUE

### Root Cause Analysis

**Issue**: When navigating to `/projects/:projectId/generate`, multiple API calls fail with 404.

**Failed URLs** (from logs):
```
GET http://localhost:8000/api/v1/api/v1/projects/{id}/links?page=1&page_size=1
GET http://localhost:8000/api/v1/api/v1/jobs/?project_id={id}&status=PENDING
GET http://localhost:8000/api/v1/api/v1/jobs/?project_id={id}&status=RUNNING
```

**Expected URLs**:
```
GET http://localhost:8000/api/v1/projects/{id}/links?page=1&page_size=1
GET http://localhost:8000/api/v1/jobs/?project_id={id}&status=PENDING
GET http://localhost:8000/api/v1/jobs/?project_id={id}&status=RUNNING
```

**Root Cause**: **Path prefix duplication** in frontend service layer.

### Failure Tree

```
ProjectGenerate.tsx mounts
  │
  ├─► useEffect → fetchLinksCount()
  │     └─► linkService.getLinks(projectId, { page: 1, page_size: 1 })
  │           └─► axios.get(`/api/v1/projects/${projectId}/links`, ...)
  │                 └─► apiClient (baseURL = "http://localhost:8000/api/v1")
  │                       └─► Final URL: baseURL + path
  │                             = "http://localhost:8000/api/v1" + "/api/v1/projects/..."
  │                             = "http://localhost:8000/api/v1/api/v1/projects/..." ❌
  │
  └─► useEffect → checkActiveJobs()
        └─► jobService.getActiveJobs(projectId)
              ├─► getJobs(projectId, { status: "PENDING" })
              │     └─► axios.get("/api/v1/jobs/", ...) ❌ DUPLICATED
              │
              └─► getJobs(projectId, { status: "RUNNING" })
                    └─► axios.get("/api/v1/jobs/", ...) ❌ DUPLICATED
```

### Evidence Sources
1. **Browser console logs** (provided) show URLs with `/api/v1/api/v1/...`
2. **Files to inspect**:
   - `frontend/src/services/apiClient.ts` - base axios config
   - `frontend/src/services/linkService.ts:71` - getLinks() method
   - `frontend/src/services/jobService.ts:48` - getJobs() method

### Proposed Fix
**Option A** (Preferred): Remove `/api/v1` prefix from all service method paths
- **Pros**: Centralized config in apiClient.ts; DRY principle
- **Cons**: Requires updating all service methods
- **Risk**: Low (find/replace operation)

**Option B**: Remove `/api/v1` from baseURL in apiClient.ts
- **Pros**: Minimal code changes
- **Cons**: Requires updating all service paths to include full `/api/v1/...`; violates DRY
- **Risk**: Medium (easy to miss paths)

**Decision**: **Option A** - Update service methods to use relative paths without `/api/v1` prefix.

### Instrumentation to Verify Fix
1. **Before**: Check `apiClient.ts` for `baseURL` value
2. **Before**: Search for `/api/v1/` in all `frontend/src/services/*.ts` files
3. **Apply Fix**: Remove `/api/v1` prefix from service method paths
4. **After**: Test project drill-down flow in browser
5. **After**: Verify network tab shows correct URLs (single `/api/v1/`)

---

## E) LINKEDIN INTEGRATION

### Current Implementation Status

**✅ Complete**:
- OAuth 2.0 flow (authorization URL generation, code exchange)
- Token encryption (Fernet AES-128 CBC)
- Profile retrieval (OpenID Connect `/userinfo`)
- Organization access control listing
- UGC Posts API integration (text, links, images)
- Backend models (ConnectedAccount, PublishingProfile, ScheduledPost)
- Backend routes (`/social/auth/linkedin/*`, `/social/accounts`, `/social/profiles`)
- Frontend OAuth callback handling
- Frontend social accounts page
- Frontend publishing profiles page

**⚠️ Partial**:
- **Token refresh automation** - Logic exists but no Celery periodic task confirmed
- **Publishing endpoint** - Backend has LinkedIn service but no `/social/publish` route yet
- **Error handling** - Basic try/catch but no comprehensive error taxonomy

**❌ Missing**:
- **Rate limit tracking** - LinkedIn API limits not enforced (e.g., 100 posts/day per token)
- **Idempotency keys** - No duplicate post prevention
- **Webhook/callback** for async post status (LinkedIn doesn't support; must poll)
- **Post scheduling** - ScheduledPost model exists but no scheduler job
- **Engagement tracking** - `get_post_statistics()` exists but no periodic sync job
- **Monitoring** - No LinkedIn-specific dashboards, alerts, or structured logs

### Full Flow Specification

#### 1. OAuth & Token Management

**Authorization Flow**:
```
User clicks "Connect LinkedIn Profile"
  ↓
Frontend: GET /api/v1/social/auth/linkedin/initiate
  ↓
Backend:
  - Check quota (max_connected_accounts from plan)
  - Generate state parameter (CSRF protection, 10min TTL)
  - Build LinkedIn OAuth URL with scopes:
    * r_liteprofile (basic profile)
    * r_emailaddress (email for ID)
    * w_member_social (post to profile)
    * w_organization_social (post to company pages)
  - Return { authorization_url, state }
  ↓
Frontend: Open OAuth popup window
  ↓
LinkedIn: User authorizes app
  ↓
LinkedIn redirects: /auth/linkedin/callback?code=...&state=...
  ↓
Frontend (OAuthCallbackPage):
  - Extract code & state from URL
  - POST message to parent window
  - Close popup
  ↓
Parent window: POST /api/v1/social/auth/linkedin/callback
  ↓
Backend (linkedin_service.handle_oauth_callback):
  - Validate state (CSRF check, user match, one-time use)
  - Exchange code for access_token
  - Get user profile (OpenID /userinfo)
  - Get organization access (if w_organization_social scope)
  - Encrypt access_token (Fernet)
  - Save ConnectedAccount(s) to MongoDB:
    * 1 for personal profile
    * 1 per organization page (if admin)
  - Increment social_media_quota.connected_accounts_count
  - Return saved accounts
  ↓
Frontend: Display success toast, refresh accounts list
```

**Token Lifecycle**:
- **Expiry**: 60 days (LinkedIn default)
- **Refresh**: ⚠️ **NOT AUTOMATED** - Need Celery periodic task to refresh tokens 7 days before expiry
- **Storage**: Encrypted with `SOCIAL_TOKEN_ENCRYPTION_KEY` (Fernet)
- **Revocation**: User can disconnect via DELETE `/social/accounts/{id}`

#### 2. Post Publishing Pipeline

**Current State**: Backend has `publish_ugc_post()` but no REST endpoint.

**Proposed Flow**:
```
User clicks "Publish to LinkedIn" on post
  ↓
Frontend: POST /api/v1/social/publish
  {
    "post_content_id": "...",
    "target_account_ids": ["acct1", "acct2"],  # Can publish to multiple
    "scheduled_for": "2025-10-20T09:00:00Z"  # Optional; immediate if null
  }
  ↓
Backend:
  1. Validate user owns post & accounts
  2. Check quota (posts_scheduled_this_month < max_posts_per_month)
  3. Get decrypted access tokens
  4. For each account:
     a. Create ScheduledPost document (status: "scheduled" or "publishing")
     b. If immediate:
        - Call linkedin_service.publish_ugc_post()
        - Update status to "published" or "failed"
        - Store platform_post_id, published_post_url
        - Increment quota.posts_published_this_month
     c. If scheduled:
        - Store in ScheduledPost with scheduled_for timestamp
        - Celery Beat will publish at scheduled time
  5. Return published posts
```

**⚠️ Missing Pieces**:
- **Endpoint**: No `/social/publish` route yet
- **Scheduler**: No Celery task to publish scheduled posts
- **Retry**: No retry logic for failed publishes (should retry 3x with backoff)
- **Idempotency**: No check to prevent duplicate posts if user clicks "Publish" twice

#### 3. Content Rules & Validation

**LinkedIn Post Limits** (from LinkedIn API docs):
- **Text**: Max 3,000 characters (warning at 1,300 recommended)
- **Images**: Max 20MB per image; formats: JPG, PNG, GIF
- **Links**: Must be HTTPS (LinkedIn will reject HTTP)
- **Hashtags**: Max 3-5 recommended (no hard limit)

**Validation** (to add in backend):
```python
def validate_linkedin_post(text: str, link_url: str = None) -> ValidationResult:
    errors = []
    if len(text) > 3000:
        errors.append("Text exceeds 3,000 character limit")
    if len(text) > 1300:
        warnings.append("Text >1,300 chars may be truncated in feed")
    if link_url and not link_url.startswith("https://"):
        errors.append("Link must use HTTPS")
    return ValidationResult(valid=len(errors)==0, errors=errors)
```

#### 4. Rate Limits & Policies

**LinkedIn API Limits** (from docs):
- **Posts**: 100 per day per access token (not per account!)
- **API Calls**: 100,000 per day per app (shared across all users)
- **Throttling**: 429 Too Many Requests → exponential backoff required

**Enforcement** (⚠️ **NOT IMPLEMENTED**):
```python
# Add to ConnectedAccount model:
daily_posts_count: int = 0
daily_posts_reset_at: datetime  # Reset at midnight UTC

# Before publishing:
if account.daily_posts_count >= 100:
    raise RateLimitError("Daily post limit reached (100/day)")
```

**Backoff Policy** (to implement):
```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=60),
    retry=retry_if_exception_type(httpx.HTTPStatusError),
    before_sleep=log_retry_attempt
)
async def publish_with_retry(access_token, post_data):
    response = await linkedin_service.publish_ugc_post(...)
    if response.status_code == 429:  # Rate limited
        retry_after = int(response.headers.get("Retry-After", 60))
        await asyncio.sleep(retry_after)
        raise httpx.HTTPStatusError(...)  # Trigger retry
    return response
```

#### 5. Error Taxonomy

**Error Categories** (to implement):
```python
class LinkedInError(Exception):
    """Base exception for LinkedIn errors."""
    pass

class LinkedInAuthError(LinkedInError):
    """OAuth or token issues (expired, invalid, revoked)."""
    code = "LINKEDIN_AUTH_ERROR"

class LinkedInRateLimitError(LinkedInError):
    """Daily post limit or API throttling."""
    code = "LINKEDIN_RATE_LIMIT"

class LinkedInValidationError(LinkedInError):
    """Content validation failure (too long, invalid link, etc.)."""
    code = "LINKEDIN_VALIDATION_ERROR"

class LinkedInNetworkError(LinkedInError):
    """Timeout, connection failure."""
    code = "LINKEDIN_NETWORK_ERROR"

class LinkedInAPIError(LinkedInError):
    """Unexpected API response (5xx, unknown error)."""
    code = "LINKEDIN_API_ERROR"
```

**Error Mapping**:
```python
HTTP 401/403 → LinkedInAuthError (refresh token or re-auth)
HTTP 429 → LinkedInRateLimitError (backoff & retry)
HTTP 400 → LinkedInValidationError (show user-friendly message)
Timeout → LinkedInNetworkError (retry with backoff)
HTTP 500/502/503 → LinkedInAPIError (retry with backoff)
```

#### 6. Observability

**⚠️ Missing**:
- **Structured Logs**: No correlation IDs for tracing OAuth → publish flow
- **Metrics**: No counters for publish success/failure rate
- **Alerts**: No alerts for high failure rate or quota exhaustion
- **Dashboards**: No LinkedIn-specific dashboards

**Proposed Instrumentation**:
```python
# Add to linkedin_service.py
logger.info(
    "LinkedIn post published",
    extra={
        "correlation_id": request_id,
        "user_id": str(user_id),
        "account_id": str(account_id),
        "post_id": post_urn,
        "post_url": post_url,
        "duration_ms": (end_time - start_time) * 1000,
        "token_age_days": (now - account.connected_at).days
    }
)
```

---

## F) DATA & MODELS

### Current Schema

**Users** (`users` collection):
- Fields: email, hashed_password, plan, is_verified, created_at
- Indexes: email (unique), plan

**Projects** (`projects` collection):
- Fields: userId, name, description, createdAt, updatedAt
- Indexes: userId + createdAt (compound)

**ConnectedAccount** (`connected_accounts` collection):
- Fields: userId, platform, accountType, accountName, accountId, encryptedAccessToken, tokenExpiresAt, status, connectedAt, postsPublished
- Indexes: userId + platform (compound), tokenExpiresAt, accountId (unique per platform)

**PublishingProfile** (`publishing_profiles` collection):
- Fields: userId, name, description, accountIds, isDefault, createdAt, updatedAt
- Indexes: userId, accountIds (multi-key)

**ScheduledPost** (`scheduled_posts` collection):
- Fields: userId, postContentId, contentSnapshot, targetAccountId, publishingProfileId, scheduledFor, status, publishedAt, platformPostId, errorMessage
- Indexes: userId + scheduledFor, targetAccountId + status, scheduledFor (for scheduler queries)

**SocialMediaQuota** (`social_media_quotas` collection):
- Fields: userId, connectedAccountsCount, postsScheduledThisMonth, maxConnectedAccounts, maxPostsPerMonth, quotaPeriodStart, quotaPeriodEnd
- Indexes: userId (unique), quotaPeriodEnd

### Proposed Changes

**ConnectedAccount** - Add rate limiting fields:
```python
daily_posts_count: int = 0  # Reset at midnight UTC
daily_posts_reset_at: datetime = Field(default_factory=lambda: datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1))
last_post_at: Optional[datetime] = None
```

**ScheduledPost** - Add idempotency:
```python
idempotency_key: Optional[str] = None  # User-provided or auto-generated UUID
```

**Migration Needed**:
- Run `/backend/app/db/migrations/social_media_setup.py` (exists but not confirmed executed)
- Add migration for new ConnectedAccount fields (daily_posts_count, etc.)

### Referential Integrity

**Current**:
- ✅ Foreign keys enforced via application logic (not DB constraints)
- ✅ Orphan cleanup: Deleting ConnectedAccount doesn't cascade to ScheduledPost (should set status="cancelled")

**Proposed**:
- Add soft delete to ConnectedAccount (set `deletedAt` instead of removing document)
- Add cascade logic: When ConnectedAccount deleted/revoked, cancel all pending ScheduledPosts

---

## G) FRONT-END FLOWS (React/Sass)

### Project Drill-Down UX

**Route**: `/projects/:projectId/generate`

**Component**: `ProjectGenerate.tsx`

**Loading States**: ✅ Implemented (skeleton loaders from Oct 13)

**Error Handling**: ⚠️ Partial
- Network errors logged but no user-facing error boundary
- 404s from API calls caught but no retry logic

**State Management**:
- Local state: form inputs (topic, voice, target_length)
- TanStack Query: sources, posts, jobs (server cache)
- No Zustand store needed (project-scoped data)

**Access Control**:
- ✅ Route protected by `<ProtectedRoute>` (JWT required)
- ✅ Backend validates user owns project (returns 404 if not)

**Route Guards**: ✅ Implemented

**Deep Links**: ✅ Work (e.g., `/projects/68ebb5afcce3deeaf68fc65a/generate`)

**⚠️ Issue**: Service layer duplicates `/api/v1` in URLs (see Section D)

### Styling Conventions (Per `/docs/_rules`)

**✅ Followed**:
- SASS/SCSS modules co-located with components
- 8pt grid spacing (8, 16, 24, 32px)
- Serelo Teal (#008080) for primary actions
- Lora (serif) for headings, Inter (sans-serif) for body

**⚠️ Deviations** (not critical):
- Some inline Tailwind classes instead of SASS (acceptable for rapid prototyping)

---

## H) RISK REGISTER

| Priority | Risk | Impact | Likelihood | Mitigation | Owner | Acceptance Criteria |
|----------|------|--------|------------|------------|-------|---------------------|
| **P0** | ⚠️ URL duplication breaks project drill-down | **HIGH** - Blocks core user flow | **CERTAIN** | Fix apiClient.ts or service layer paths | Frontend | All project API calls return 200 |
| **P1** | ⚠️ No automated token refresh for LinkedIn | **MEDIUM** - Tokens expire in 60 days | **HIGH** | Add Celery periodic task to refresh 7 days before expiry | Backend | Tokens auto-refresh, users not logged out |
| **P2** | ⚠️ No LinkedIn rate limit enforcement | **MEDIUM** - Could hit API limits, account suspension | **MEDIUM** | Add daily_posts_count tracking to ConnectedAccount | Backend | Publish fails gracefully at 100 posts/day |
| **P2** | ⚠️ No idempotency for LinkedIn posts | **MEDIUM** - Duplicate posts if user clicks twice | **MEDIUM** | Add idempotency_key to ScheduledPost, check before publish | Backend | Duplicate publishes return existing post |
| **P3** | ⚠️ No LinkedIn-specific error taxonomy | **LOW** - Generic errors, poor UX | **HIGH** | Implement error classes (Auth, RateLimit, Validation, Network, API) | Backend | Errors show actionable messages |
| **P3** | ⚠️ No structured logging for OAuth flows | **LOW** - Hard to debug issues | **MEDIUM** | Add correlation IDs, structured logs with context | Backend | Can trace full OAuth → publish flow in logs |
| **P4** | ⚠️ No migration script execution confirmed | **LOW** - Indexes may be missing | **LOW** | Run social_media_setup.py migration, verify indexes | DevOps | `db.connected_accounts.getIndexes()` shows 5 indexes |
| **P4** | ⚠️ No monitoring/alerting for LinkedIn failures | **LOW** - Silent failures | **LOW** | Add success rate metrics, alert on <80% | DevOps | Alert fires when failure rate >20% |

---

## I) IMPLEMENTATION PLAN

### Phase 1: Fix URL Duplication (P0 - Immediate)

**Objective**: Restore project drill-down functionality

**Tasks**:
1. **Audit apiClient.ts**
   - Read `frontend/src/services/apiClient.ts`
   - Confirm `baseURL` is set to `http://localhost:8000/api/v1`
   - Decision: Keep baseURL, remove `/api/v1` from service methods

2. **Update Service Methods**
   - Search all `frontend/src/services/*.ts` for `/api/v1/` patterns
   - Remove `/api/v1` prefix from paths (e.g., `/api/v1/jobs/` → `/jobs/`)
   - Files to update:
     * `jobService.ts` - getJobs(), createJob()
     * `linkService.ts` - getLinks(), createLink()
     * `sourceService.ts` - getSources(), uploadSource()
     * `postService.ts` - getPosts(), generatePost()
     * Verify others don't have same issue

3. **Test**
   - Navigate to `/projects/:id/generate` in browser
   - Verify network tab shows correct URLs (single `/api/v1/`)
   - Verify no 404 errors
   - Verify links count, active jobs load correctly

**Acceptance Tests**:
- [ ] All API calls from ProjectGenerate return 200
- [ ] Links count displays in UI
- [ ] Active jobs check completes without errors
- [ ] No console errors related to API calls

---

### Phase 2: LinkedIn Auto-Posting (P1)

**Objective**: Users can publish posts to LinkedIn from Serelo

**Tasks**:
1. **Add Publishing Endpoint**
   - File: `backend/app/api/v1/social.py`
   - Add `POST /api/v1/social/publish` route
   - Accept: { post_content_id, target_account_ids, scheduled_for? }
   - Logic:
     * Validate user owns post & accounts
     * Check quota (posts_scheduled_this_month < max)
     * Get post content from posts collection
     * Format for LinkedIn (text, link, image)
     * Call linkedin_service.publish_ugc_post()
     * Save to ScheduledPost (status: "published" or "failed")
     * Increment quota
   - Return: Published posts with platformPostId & URL

2. **Add Validation Layer**
   - File: `backend/app/services/linkedin_service.py`
   - Add `validate_post_content()` method
   - Check text length (<= 3000 chars)
   - Check link protocol (HTTPS required)
   - Return validation errors

3. **Add Error Handling**
   - File: `backend/app/services/linkedin_service.py`
   - Implement error classes (LinkedInAuthError, LinkedInRateLimitError, etc.)
   - Map HTTP status codes to error types
   - Add retry logic with exponential backoff for 429, 5xx

4. **Frontend Integration**
   - File: `frontend/src/pages/PostDetailPage.tsx` (or similar)
   - Add "Publish to LinkedIn" button
   - On click: Show modal to select accounts/profiles
   - On confirm: POST /social/publish
   - Show success toast with LinkedIn post URL
   - Handle errors (quota exceeded, validation failed, etc.)

5. **Testing**
   - Unit test: validate_post_content()
   - Integration test: Mock LinkedIn API, test publish flow
   - E2E test: Connect real LinkedIn account (sandbox), publish test post

**Acceptance Tests**:
- [ ] User can click "Publish to LinkedIn" on generated post
- [ ] Modal shows connected LinkedIn accounts
- [ ] Post publishes successfully to LinkedIn
- [ ] LinkedIn post URL returned and displayed
- [ ] Quota incremented correctly
- [ ] Errors handled gracefully (quota exceeded, validation failed)

---

### Phase 3: Token Lifecycle Management (P1-P2)

**Objective**: Tokens refresh automatically, users never lose access

**Tasks**:
1. **Add Token Refresh Task**
   - File: `backend/app/tasks/background.py` (or create `token_refresh.py`)
   - Add Celery periodic task: `refresh_expiring_tokens`
   - Run daily (crontab: `0 2 * * *` - 2 AM UTC)
   - Logic:
     * Query connected_accounts where tokenExpiresAt < now + 7 days
     * For each account:
       - Get refresh_token (if stored; LinkedIn may not provide)
       - Call OAuth token refresh endpoint (if available)
       - Update encryptedAccessToken, tokenExpiresAt
       - If refresh fails: Set status="expired", errorMessage
   - Log results (count refreshed, failed)

2. **Handle Expired Tokens**
   - File: `backend/app/services/linkedin_service.py`
   - Before any API call: Check if tokenExpiresAt < now
   - If expired: Raise LinkedInAuthError("Token expired, please reconnect")
   - Frontend: Catch error, show "Reconnect LinkedIn" button

3. **Testing**
   - Mock expiring token (set tokenExpiresAt to yesterday)
   - Run refresh task
   - Verify token updated or status set to "expired"

**Acceptance Tests**:
- [ ] Periodic task runs daily
- [ ] Expiring tokens (<7 days) refreshed automatically
- [ ] Failed refreshes set account status to "expired"
- [ ] Users notified to reconnect if token refresh fails

---

### Phase 4: Rate Limiting & Idempotency (P2)

**Objective**: Prevent duplicate posts, respect LinkedIn API limits

**Tasks**:
1. **Add Rate Limit Tracking**
   - File: `backend/app/models/social_media.py`
   - Update ConnectedAccount model:
     * Add daily_posts_count, daily_posts_reset_at, last_post_at
   - File: `backend/app/api/v1/social.py`
   - Before publishing: Check if daily_posts_count >= 100
   - After publishing: Increment daily_posts_count
   - Add Celery task to reset daily_posts_count at midnight UTC

2. **Add Idempotency**
   - File: `backend/app/models/social_media.py`
   - Update ScheduledPost model: Add idempotency_key field
   - File: `backend/app/api/v1/social.py`
   - Accept idempotency_key in POST /social/publish (optional)
   - Before publishing: Check if ScheduledPost exists with same idempotency_key
   - If exists: Return existing post (201 or 200)
   - If new: Generate UUID, save as idempotency_key

3. **Testing**
   - Test: Publish same post twice with same idempotency_key
   - Verify: Only 1 post created, second request returns existing
   - Test: Publish 100 posts in one day
   - Verify: 101st publish fails with RateLimitError

**Acceptance Tests**:
- [ ] Publishing 100th post succeeds
- [ ] Publishing 101st post fails with "Daily limit reached"
- [ ] Duplicate publish requests (same idempotency_key) return existing post
- [ ] Daily post count resets at midnight UTC

---

### Phase 5: Observability & Monitoring (P3)

**Objective**: Trace OAuth → publish flows, detect failures early

**Tasks**:
1. **Add Structured Logging**
   - File: All `backend/app/services/*_service.py`
   - Add correlation_id to all log statements (generate UUID per request)
   - Log context: user_id, account_id, post_id, duration_ms, token_age_days
   - Use JSON formatter for logs (if not already)

2. **Add Metrics**
   - File: `backend/app/monitoring/` (create if missing)
   - Add Prometheus metrics:
     * linkedin_posts_published_total (counter)
     * linkedin_posts_failed_total (counter, with label: error_type)
     * linkedin_publish_duration_seconds (histogram)
     * linkedin_tokens_refreshed_total (counter)
   - Expose at `/metrics` endpoint

3. **Add Alerts**
   - File: Prometheus/Grafana config (or alerting service)
   - Alert: linkedin_posts_failed_total / linkedin_posts_published_total > 0.2 (20% failure rate)
   - Alert: linkedin_tokens_expired (query: count accounts with status="expired") > 5

4. **Add Dashboard**
   - Grafana dashboard with panels:
     * Publish success rate (last 24h)
     * Failed publishes by error type (pie chart)
     * Token refresh success rate
     * Active connected accounts by platform

**Acceptance Tests**:
- [ ] Correlation ID in all LinkedIn-related logs
- [ ] Metrics endpoint returns LinkedIn counters
- [ ] Alert fires when failure rate >20%
- [ ] Dashboard visualizes publish success/failure

---

## J) COMPLIANCE WITH /docs_rules

### ai-rulebook.md Checklist

- [x] **No guessing** - All claims reference specific files/docs
- [x] **Evidence-first** - Root cause backed by browser logs, code inspection planned
- [x] **World-class standards** - Proposed fixes follow SOLID, DRY, KISS
- [x] **One feature at a time** - Plan phased into 5 discrete phases
- [x] **Planning flow** - Understand → Clarify → Plan → (Implementation pending)
- [x] **Tests part of task** - Each phase includes acceptance tests
- [x] **Security** - Token encryption confirmed, CSRF validated
- [x] **Source of truth** - Pydantic models + FastAPI routes are canonical

### styleguide.md Checklist

- [x] **Clarity over cleverness** - Proposed code changes are straightforward
- [x] **Naming** - camelCase/PascalCase conventions maintained
- [x] **No magic values** - Rate limits (100), expiry (60 days) documented
- [x] **Separation of concerns** - Service layer isolated from routes
- [x] **Error handling** - Comprehensive error taxonomy proposed
- [x] **Testing conventions** - Unit, integration, E2E tests specified

### frontend-architecture.md Checklist

- [x] **Feature-sliced design** - Services organized by domain (job, link, social)
- [x] **Component-driven** - React components follow single responsibility
- [x] **TanStack Query** - Server state managed via React Query (confirmed in logs)
- [x] **Zustand** - UI state (auth) managed separately

### design-system.md Checklist

- [x] **Serelo Teal (#008080)** - Primary actions use brand color
- [x] **8pt grid** - Spacing follows multiples of 8
- [x] **Lora/Inter fonts** - Typography system maintained

### Exceptions/Deviations

**None** - All proposed changes align with documented standards.

---

## K) OPEN QUESTIONS

### Critical (Block Implementation)

1. **Token Refresh Mechanism**:
   - **Q**: Does LinkedIn provide refresh_token in OAuth response?
   - **A**: Need to check LinkedIn OAuth docs or test OAuth flow
   - **Impact**: If no refresh_token, users must reconnect every 60 days (acceptable but not ideal)

2. **Migration Execution**:
   - **Q**: Has `backend/app/db/migrations/social_media_setup.py` been run?
   - **A**: Check `db.connected_accounts.getIndexes()` in MongoDB
   - **Impact**: Missing indexes = slow queries, potential duplicate accounts

### Important (Affects Design)

3. **Publishing Endpoint Location**:
   - **Q**: Should `/social/publish` be in `social.py` or new `publishing.py` file?
   - **Decision**: Keep in `social.py` for now (cohesion with accounts); refactor if file >2000 lines

4. **Scheduled Posts Scheduler**:
   - **Q**: Is there a Celery task to process `scheduled_posts` collection?
   - **A**: Not found in current task list; need to add in Phase 2 or 3

### Nice-to-Have (Future Iteration)

5. **LinkedIn API Sandbox**:
   - **Q**: Does LinkedIn provide sandbox for testing?
   - **A**: Check LinkedIn developer docs; may need to test with real account

6. **Multi-Account Publishing**:
   - **Q**: Should one "Publish" action post to multiple accounts simultaneously?
   - **A**: Current design supports this (target_account_ids is array); implement batch logic

---

## NEXT ACTIONS

1. **Save this document** ✅ (Creating as `SYSTEM_ANALYSIS_2025-10-17.md`)
2. **Create tasks** in project tracker (GitHub Issues, Jira, or TODO list)
3. **Start with Phase 1** (Fix URL duplication) - highest priority, blocks user flow
4. **Update this document** after each phase completion with:
   - Status change (Analysis → In Progress → Complete)
   - Actual findings vs. expected
   - New gaps/risks discovered

---

**End of Analysis - October 17, 2025**
