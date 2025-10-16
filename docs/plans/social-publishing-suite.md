# Social Publishing Suite - Strategic Plan

**Version:** 1.0
**Date:** October 16, 2025
**Status:** 📋 Planning
**Owner:** Product & Engineering

---

## Executive Summary

The Social Publishing Suite transforms Serelo from a content **generator** into a content **orchestration platform**. This feature enables users to manage the entire lifecycle of social media content—from ideation to generation to multi-platform publishing—without leaving the application.

**Core Value Proposition:** Save time, ensure brand consistency, and close the loop on the content workflow by integrating creation, scheduling, and distribution into one seamless experience.

---

## Table of Contents

1. [Strategic Vision](#strategic-vision)
2. [Data Architecture](#data-architecture)
3. [Phased Implementation](#phased-implementation)
4. [Technical Specifications](#technical-specifications)
5. [Security & Compliance](#security-compliance)
6. [Plan Gating Strategy](#plan-gating-strategy)
7. [Success Metrics](#success-metrics)
8. [Risk Assessment](#risk-assessment)

---

## Strategic Vision

### Market Positioning

**Before:** Serelo generates world-class content
**After:** Serelo orchestrates your entire social media workflow

### Competitive Advantages

1. **Unified Platform:** Create → Schedule → Publish in one interface
2. **AI-Powered Visuals:** Generate images contextually aligned with content
3. **Smart Scheduling:** Per-platform timing optimization
4. **Profile Grouping:** Manage multiple accounts with one-click publishing
5. **Content Calendar:** Visual scheduling interface with drag-drop

### Target User Personas

- **Solo Creators:** Manage personal brand across LinkedIn + Facebook
- **Marketing Teams:** Coordinate multi-account campaigns
- **Agencies:** Manage client accounts from central dashboard
- **Enterprises:** Brand consistency across regional/product accounts

---

## Data Architecture

### Core Models

#### 1. `ConnectedAccount` Collection

Represents a single authenticated social media account.

```typescript
interface ConnectedAccount {
  _id: ObjectId
  user_id: ObjectId
  org_id?: ObjectId  // For team/enterprise accounts

  // Platform Details
  platform: 'facebook' | 'linkedin' | 'twitter' | 'instagram'  // Extensible
  account_type: 'page' | 'profile' | 'group'  // Platform-specific
  account_name: string  // Display name
  account_id: string  // Platform's unique ID
  profile_image_url?: string

  // OAuth Credentials (ENCRYPTED AT REST)
  encrypted_access_token: string
  refresh_token?: string
  token_expires_at: Date
  scopes: string[]  // OAuth scopes granted

  // Metadata
  connected_at: Date
  last_verified_at: Date
  status: 'active' | 'expired' | 'revoked' | 'error'
  error_message?: string

  // Usage Tracking
  posts_published: number
  last_published_at?: Date
}
```

**Indexes:**
- `{ user_id: 1, platform: 1, status: 1 }`
- `{ token_expires_at: 1 }` (for token refresh jobs)
- `{ org_id: 1, status: 1 }`

---

#### 2. `PublishingProfile` Collection

User-defined groups of connected accounts for coordinated publishing.

```typescript
interface PublishingProfile {
  _id: ObjectId
  user_id: ObjectId
  org_id?: ObjectId

  // Profile Configuration
  profile_name: string  // e.g., "My Personal Brand", "Q4 Campaign"
  description?: string
  color: string  // For calendar UI color-coding

  // Account Associations
  connected_account_ids: ObjectId[]  // References to ConnectedAccount

  // Scheduling Preferences
  default_publish_times?: {
    platform: string
    time: string  // "09:00" format
    timezone: string
  }[]

  // Metadata
  created_at: Date
  updated_at: Date
  is_active: boolean
}
```

**Indexes:**
- `{ user_id: 1, is_active: 1 }`
- `{ connected_account_ids: 1 }`

---

#### 3. `ScheduledPost` Collection

Represents content scheduled for publication.

```typescript
interface ScheduledPost {
  _id: ObjectId
  user_id: ObjectId
  org_id?: ObjectId

  // Content Reference
  post_content_id: ObjectId  // Links to generated Post
  content_snapshot: {
    title?: string
    body: string
    hashtags?: string[]
    link_url?: string
    link_preview?: {
      title: string
      description: string
      image_url: string
    }
  }

  // Media
  images?: {
    url: string
    alt_text?: string
    generated_by_ai: boolean
    generation_prompt?: string
  }[]

  // Publishing Configuration
  target_account_id: ObjectId  // ConnectedAccount reference
  publishing_profile_id?: ObjectId  // Optional grouping

  // Scheduling
  scheduled_for: Date
  timezone: string

  // Status Tracking
  status: 'draft' | 'scheduled' | 'publishing' | 'published' | 'failed' | 'cancelled'
  publish_attempts: number
  last_attempt_at?: Date

  // Results
  published_at?: Date
  published_post_url?: string
  platform_post_id?: string  // ID from social platform
  error_message?: string
  error_code?: string

  // Engagement Tracking (Future)
  engagement?: {
    likes: number
    comments: number
    shares: number
    impressions: number
    last_synced_at: Date
  }

  // Metadata
  created_at: Date
  updated_at: Date
}
```

**Indexes:**
- `{ user_id: 1, status: 1, scheduled_for: 1 }`
- `{ target_account_id: 1, status: 1 }`
- `{ scheduled_for: 1, status: 1 }` (for scheduler worker)
- `{ publishing_profile_id: 1 }`

---

#### 4. `SocialMediaQuota` Collection

Track usage limits for plan enforcement.

```typescript
interface SocialMediaQuota {
  _id: ObjectId
  user_id: ObjectId

  // Current Usage
  connected_accounts_count: number
  posts_scheduled_this_month: number
  posts_published_this_month: number
  ai_images_generated_this_month: number

  // Plan Limits (cached from billing)
  max_connected_accounts: number  // 2 for Starter, -1 for unlimited
  max_posts_per_month: number  // 10 for Starter, -1 for unlimited
  max_ai_images_per_month: number  // 0 for Starter, 50 for Pro

  // Reset Tracking
  quota_period_start: Date
  quota_period_end: Date

  updated_at: Date
}
```

---

### Data Flow Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     FRONTEND (React)                         │
├─────────────────────────────────────────────────────────────┤
│  Account Settings  │  Content Generator  │  Content Calendar │
│  - Connect Accounts│  - Generate Post    │  - View Schedule  │
│  - Manage Profiles │  - Add Image/Link   │  - Drag & Drop    │
│                    │  - Schedule Button  │  - Bulk Actions   │
└──────────┬─────────┴───────────┬─────────┴──────────┬────────┘
           │                     │                     │
           ▼                     ▼                     ▼
┌─────────────────────────────────────────────────────────────┐
│                   FASTAPI BACKEND                            │
├─────────────────────────────────────────────────────────────┤
│  /api/social/accounts          POST - Connect account       │
│  /api/social/accounts          GET  - List accounts         │
│  /api/social/profiles          POST - Create profile        │
│  /api/social/schedule          POST - Schedule post         │
│  /api/social/calendar          GET  - Get scheduled posts   │
└──────────┬──────────────────────────────────────────┬────────┘
           │                                          │
           ▼                                          ▼
┌─────────────────────────┐            ┌─────────────────────┐
│   MONGODB COLLECTIONS   │            │   CELERY WORKERS    │
├─────────────────────────┤            ├─────────────────────┤
│ - ConnectedAccount      │            │ Scheduler (Beat)    │
│ - PublishingProfile     │            │  ↓                  │
│ - ScheduledPost         │◄───────────│ Publisher Worker    │
│ - SocialMediaQuota      │            │  ↓                  │
└─────────────────────────┘            │ Platform APIs       │
                                       │ (FB, LI, etc)       │
                                       └─────────────────────┘
```

---

## Phased Implementation

### Phase 1: Foundation - Account Connection & Content Adaptation

**Timeline:** 3-4 weeks
**Goal:** Establish secure platform connections and social-native content generation

#### Backend Tasks

1. **OAuth Integration Service** (`app/services/oauth_service.py`)
   - Implement OAuth 2.0 flows for Facebook and LinkedIn
   - Handle authorization callbacks
   - Secure token storage with encryption
   - Token refresh automation

2. **Social Account Service** (`app/services/social_account_service.py`)
   - CRUD operations for `ConnectedAccount`
   - Account verification/health checks
   - Platform-specific API wrappers

3. **API Endpoints**
   - `POST /api/social/auth/facebook/initiate` - Start OAuth flow
   - `GET /api/social/auth/facebook/callback` - Handle OAuth callback
   - `POST /api/social/auth/linkedin/initiate`
   - `GET /api/social/auth/linkedin/callback`
   - `GET /api/social/accounts` - List connected accounts
   - `DELETE /api/social/accounts/{id}` - Disconnect account
   - `POST /api/social/accounts/{id}/verify` - Test connection

4. **Security Implementation**
   - Token encryption at rest (Fernet or AES-256)
   - Secure key management (environment variables)
   - OAuth state parameter validation (CSRF protection)
   - Scope validation

#### Frontend Tasks

1. **Account Management UI** (`src/pages/Settings/SocialAccounts.tsx`)
   - List connected accounts with status indicators
   - "Connect New Account" buttons for each platform
   - OAuth popup/redirect flow
   - Disconnect confirmation modal

2. **Enhanced Content Generator**
   - Add "Channel" dropdown: Blog Post, LinkedIn Post, Facebook Post, etc.
   - Conditional fields based on channel:
     - **Image Placeholder** checkbox → Inserts `[IMAGE: description]` in output
     - **Link Attachment** field → URL to attach
     - **Character Count** indicator for platform limits
   - Preview mode showing platform-specific formatting

#### Acceptance Criteria

- [ ] Users can connect Facebook Pages via OAuth
- [ ] Users can connect LinkedIn Profiles/Pages via OAuth
- [ ] Access tokens are encrypted in database
- [ ] Token refresh works automatically
- [ ] Disconnecting revokes access properly
- [ ] Generator creates LinkedIn/Facebook-formatted content
- [ ] Image placeholders appear in generated text
- [ ] Character count respects platform limits (LinkedIn: 3000, Facebook: 63,206)

---

### Phase 2: Core Workflow - Scheduling & Publishing

**Timeline:** 4-5 weeks
**Goal:** Enable end-to-end content scheduling and automated publishing

#### Backend Tasks

1. **Publishing Profile Service** (`app/services/publishing_profile_service.py`)
   - CRUD for `PublishingProfile`
   - Validate account ownership
   - Profile-to-accounts mapping

2. **Scheduling Service** (`app/services/scheduling_service.py`)
   - Create `ScheduledPost` records
   - Validate quota limits
   - Time zone conversions
   - Duplicate detection

3. **Publisher Worker** (`app/tasks/social_publisher.py`)
   - Celery task for publishing to platforms
   - Platform adapters (Facebook Graph API, LinkedIn API)
   - Retry logic with exponential backoff
   - Error handling and status updates

4. **Scheduler Task** (Celery Beat)
   - Every-minute cron to find due posts
   - Dispatch to publisher worker
   - Lock mechanism to prevent double-publishing

5. **API Endpoints**
   - `POST /api/social/profiles` - Create profile
   - `GET /api/social/profiles` - List profiles
   - `PUT /api/social/profiles/{id}` - Update profile
   - `DELETE /api/social/profiles/{id}` - Delete profile
   - `POST /api/social/schedule` - Schedule a post
   - `GET /api/social/schedule` - List scheduled posts (with filters)
   - `PUT /api/social/schedule/{id}` - Reschedule or edit
   - `DELETE /api/social/schedule/{id}` - Cancel scheduled post
   - `POST /api/social/schedule/{id}/publish-now` - Immediate publish

6. **Platform API Adapters**
   - `FacebookPublisher` class
     - Post to Pages API
     - Attach links with previews
     - Handle image uploads
   - `LinkedInPublisher` class
     - Post to Shares API (UGC)
     - Rich media posts
     - Organization pages vs personal profiles

#### Frontend Tasks

1. **Publishing Profiles UI** (`src/pages/SocialPublishing/Profiles.tsx`)
   - List all profiles with account counts
   - Create/Edit profile modal
   - Multi-select connected accounts
   - Color picker for calendar view

2. **Publisher Modal** (`src/components/PublishingModal.tsx`)
   - Opens from post generation success screen
   - Select profile or individual accounts
   - Date/time picker with timezone selection
   - Post preview by platform
   - "Schedule" vs "Publish Now" buttons

3. **Content Calendar** (`src/pages/ContentCalendar.tsx`)
   - Monthly/weekly calendar view
   - Scheduled posts as draggable events
   - Color-coded by profile or platform
   - Click event → Edit modal
   - Drag to reschedule
   - Status badges (scheduled, publishing, published, failed)
   - Filter by platform, profile, status

4. **Post Status Tracking**
   - Real-time status updates (WebSocket or polling)
   - Success notification with link to published post
   - Error notification with retry option

#### Acceptance Criteria

- [ ] Users can create publishing profiles
- [ ] Users can schedule posts to profiles or individual accounts
- [ ] Calendar shows all scheduled posts visually
- [ ] Posts publish automatically at scheduled time (within 1 minute)
- [ ] Published posts include link to original on platform
- [ ] Failed posts show error message and allow retry
- [ ] Users can reschedule via drag-drop
- [ ] Users can cancel scheduled posts
- [ ] Quota limits are enforced (Starter: 10/month, Pro: unlimited)

---

### Phase 3: Power-User Suite - AI Images & Advanced Automation

**Timeline:** 3-4 weeks
**Goal:** Add AI image generation and sophisticated scheduling features

#### Backend Tasks

1. **AI Image Generation Service** (`app/services/ai_image_service.py`)
   - Adapter pattern for image generation APIs
   - DALL-E 3 integration (primary)
   - Midjourney API integration (future)
   - Stable Diffusion integration (future)
   - Prompt engineering for social media images
   - Image compression (Pillow/imagemagick)
   - S3 storage integration

2. **Image Credit System**
   - Track usage in `SocialMediaQuota`
   - Deduct credits on generation
   - Refund on failed generations
   - Monthly reset logic

3. **Advanced Scheduling Logic**
   - Per-platform time slots in `PublishingProfile`
   - "Best time to post" suggestions (data-driven)
   - Timezone-aware scheduling
   - Bulk scheduling API

4. **API Endpoints**
   - `POST /api/social/images/generate` - Generate AI image
   - `GET /api/social/images/credits` - Check remaining credits
   - `POST /api/social/schedule/bulk` - Schedule to multiple platforms
   - `GET /api/social/analytics/best-times` - Get suggestions

#### Frontend Tasks

1. **AI Image Generator** (`src/components/ImageGenerator.tsx`)
   - Replace "Image Placeholder" checkbox with text prompt
   - "Generate Image" button
   - Image preview gallery
   - Credit counter display
   - Regenerate option
   - Edit prompt and regenerate

2. **Advanced Scheduling Options**
   - "Per-Platform Scheduling" toggle in Publisher Modal
   - Separate date/time pickers per platform
   - "Use Profile Defaults" option
   - "Best Time" suggestions with tooltips

3. **Image Management**
   - Image library for reuse
   - Crop/resize tools
   - Alt text editor (accessibility)

#### Acceptance Criteria

- [ ] Users can generate images from text prompts
- [ ] Generated images are compressed and optimized
- [ ] Images attach correctly to scheduled posts
- [ ] Pro users have 50 image credits/month
- [ ] Credits decrement on generation
- [ ] Per-platform scheduling works correctly
- [ ] Best-time suggestions appear for users with history
- [ ] Image library stores generated images for reuse

---

## Technical Specifications

### Platform API Integrations

#### Facebook Graph API v18.0

**OAuth Scopes Required:**
- `pages_manage_posts` - Publish to Pages
- `pages_read_engagement` - Read post metrics
- `public_profile` - Basic profile info

**Key Endpoints:**
```
POST /{page-id}/feed
  - message: string
  - link: string (optional)
  - published: boolean (for scheduled posts)
  - scheduled_publish_time: unix_timestamp

POST /{page-id}/photos
  - url: string (image URL)
  - message: string
```

**Rate Limits:** 200 calls/hour per user

---

#### LinkedIn API v2

**OAuth Scopes Required:**
- `w_member_social` - Post to personal profile
- `w_organization_social` - Post to organization pages

**Key Endpoints:**
```
POST /ugcPosts
  - author: urn:li:person:{id}
  - lifecycleState: PUBLISHED
  - specificContent: {
      com.linkedin.ugc.ShareContent: {
        shareCommentary: { text: string },
        shareMediaCategory: NONE | ARTICLE | IMAGE
      }
    }
```

**Rate Limits:** 500 calls/day per user

---

### Security Requirements

1. **Token Encryption**
   ```python
   from cryptography.fernet import Fernet

   # Store in environment
   ENCRYPTION_KEY = os.getenv("SOCIAL_TOKEN_ENCRYPTION_KEY")
   cipher = Fernet(ENCRYPTION_KEY)

   # Encrypt before save
   encrypted_token = cipher.encrypt(access_token.encode()).decode()

   # Decrypt when needed
   access_token = cipher.decrypt(encrypted_token.encode()).decode()
   ```

2. **OAuth State Validation**
   - Generate random state parameter
   - Store in Redis with 10-minute TTL
   - Validate on callback

3. **Token Refresh Strategy**
   - Background job checks `token_expires_at` daily
   - Refresh tokens 24 hours before expiry
   - Update status to 'expired' if refresh fails

4. **API Key Security**
   - Never expose in frontend
   - Use backend proxy for all platform calls
   - Log all API interactions

---

### Database Migrations

```python
# Migration 001: Create social_publishing collections
def upgrade():
    db.create_collection("connected_accounts")
    db.connected_accounts.create_index([("user_id", 1), ("platform", 1), ("status", 1)])
    db.connected_accounts.create_index([("token_expires_at", 1)])

    db.create_collection("publishing_profiles")
    db.publishing_profiles.create_index([("user_id", 1), ("is_active", 1)])

    db.create_collection("scheduled_posts")
    db.scheduled_posts.create_index([("scheduled_for", 1), ("status", 1)])
    db.scheduled_posts.create_index([("user_id", 1), ("status", 1)])

    db.create_collection("social_media_quotas")
    db.social_media_quotas.create_index([("user_id", 1)], unique=True)
```

---

## Security & Compliance

### Data Protection

1. **Token Storage**
   - Encrypted at rest (AES-256)
   - Access logging
   - Regular rotation reminders

2. **User Consent**
   - Clear permission explanations
   - Explicit "Connect" action required
   - Easy disconnect mechanism
   - Display active scopes

3. **Platform Compliance**
   - Respect platform rate limits
   - Honor user revocations immediately
   - Display platform branding per guidelines
   - Link to platform privacy policies

### GDPR Considerations

- Users can export scheduled post history
- Users can delete all social connections
- Cascade delete on account deletion
- Audit trail for OAuth actions

---

## Plan Gating Strategy

### Free Plan
**Access:** ❌ **No Access**
- Social Publishing Suite is Pro-only feature
- Conversion driver: "Upgrade to publish your content"

### Starter Plan ($29/month)
**Access:** ⚠️ **Limited Access**
- ✅ Connect up to **2 social accounts**
- ✅ Schedule up to **10 posts/month**
- ✅ Create **1 publishing profile**
- ✅ Content calendar view
- ❌ No AI image generation
- ❌ No per-platform scheduling
- ❌ No best-time suggestions

### Professional Plan ($99/month)
**Access:** ✅ **Full Access**
- ✅ Connect **unlimited social accounts**
- ✅ Schedule **unlimited posts**
- ✅ Create **unlimited publishing profiles**
- ✅ **50 AI image credits/month**
- ✅ Per-platform scheduling
- ✅ Best-time-to-post suggestions
- ✅ Bulk scheduling
- ✅ Advanced analytics (future)

### Enterprise Plan (Custom)
**Access:** ✅ **Full Access + Advanced**
- Everything in Professional
- ✅ **Unlimited AI image credits**
- ✅ Team collaboration features
- ✅ Approval workflows
- ✅ Custom integrations
- ✅ Dedicated support

---

## Success Metrics

### Phase 1 KPIs
- **Accounts Connected:** Target 100+ in first month
- **OAuth Success Rate:** >95%
- **Token Refresh Success:** >98%
- **Social Content Generations:** 20% of all generations

### Phase 2 KPIs
- **Posts Scheduled:** Target 500+ in first month
- **Publish Success Rate:** >95%
- **Average Time to Schedule:** <2 minutes
- **Upgrade Conversion:** 15% of Free users → Starter/Pro

### Phase 3 KPIs
- **AI Images Generated:** 1,000+ in first month
- **Image Generation Success:** >90%
- **Advanced Features Adoption:** 60% of Pro users
- **Time Saved:** User survey target >30 min/week

### Business Metrics
- **ARR Impact:** +$50k in first quarter
- **Churn Reduction:** -5% (users engaged with scheduling)
- **Feature Adoption:** 40% of paid users
- **NPS Score:** +10 points from users with social features

---

## Risk Assessment

### Technical Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Platform API changes | Medium | High | Version pinning, adapter pattern, monitoring |
| Rate limit exceeded | Medium | Medium | Queuing system, user notifications, backoff |
| Token expiration failures | Low | High | Proactive refresh, user alerts, re-auth flow |
| Image generation timeouts | Medium | Low | Async processing, progress indicators, retries |
| Database performance | Low | Medium | Proper indexing, archival strategy |

### Business Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Low adoption | Medium | High | User onboarding, tutorials, free trial period |
| Platform policy violations | Low | Critical | Legal review, compliance monitoring, ToS |
| Competitor features | High | Medium | Rapid iteration, unique AI differentiators |
| Pricing resistance | Medium | Medium | Value communication, ROI calculators |

---

## Implementation Checklist

### Phase 1: Foundation
- [ ] Design database schemas
- [ ] Implement OAuth service (Facebook)
- [ ] Implement OAuth service (LinkedIn)
- [ ] Build account management API
- [ ] Create account settings UI
- [ ] Add social channel to generator
- [ ] Implement image placeholder logic
- [ ] Add character count limits
- [ ] Security audit
- [ ] User testing

### Phase 2: Core Workflow
- [ ] Build publishing profile service
- [ ] Implement scheduling API
- [ ] Create Celery scheduler task
- [ ] Build publisher workers (Facebook)
- [ ] Build publisher workers (LinkedIn)
- [ ] Create publisher modal UI
- [ ] Build content calendar UI
- [ ] Implement drag-drop rescheduling
- [ ] Add quota enforcement
- [ ] Real-time status updates
- [ ] Error handling & retry logic
- [ ] Load testing
- [ ] Beta user testing

### Phase 3: Power Features
- [ ] Integrate DALL-E 3 API
- [ ] Build image generation service
- [ ] Implement credit system
- [ ] Add image compression pipeline
- [ ] Create image generator UI
- [ ] Build image library
- [ ] Implement per-platform scheduling
- [ ] Add best-time suggestions
- [ ] Build bulk scheduling
- [ ] Analytics foundation
- [ ] Documentation
- [ ] Launch plan

---

## Appendix

### Reference Links
- [Facebook Graph API Documentation](https://developers.facebook.com/docs/graph-api/)
- [LinkedIn API Documentation](https://docs.microsoft.com/en-us/linkedin/)
- [OAuth 2.0 Best Practices](https://datatracker.ietf.org/doc/html/draft-ietf-oauth-security-topics)
- [DALL-E 3 API](https://platform.openai.com/docs/guides/images)

### Estimated Development Time
- **Phase 1:** 3-4 weeks (1 backend, 1 frontend developer)
- **Phase 2:** 4-5 weeks (2 backend, 1 frontend developer)
- **Phase 3:** 3-4 weeks (1 backend, 1 frontend, 1 designer)
- **Total:** ~12 weeks (3 months) for full suite

### Budget Estimate
- Development: $80k-$100k (3 months, 2-3 developers)
- Infrastructure: $200/month (increased Celery workers, S3 storage)
- API Costs: $500/month (DALL-E 3 credits, platform API usage)
- **Total First Year:** ~$100k development + $8.4k operational

### Expected ROI
- Target: 200 paid users adopt feature in Year 1
- Average revenue uplift: $40/user/month (upgrades)
- Annual recurring revenue: $96k
- **Payback Period:** 12-13 months

---

**Document Owner:** Engineering & Product Team
**Last Updated:** October 16, 2025
**Next Review:** Phase 1 completion
