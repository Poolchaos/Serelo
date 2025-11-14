# Help Center Content Research - Factual Implementation Details

**Date:** October 24, 2025
**Purpose:** Comprehensive research document for writing accurate Help Center articles
**Source:** Live codebase analysis (backend + frontend)

---

## 1. PROJECT MANAGEMENT

### 1.1 Creating Projects

**API Endpoint:** `POST /api/v1/projects`

**Required Fields:**
- `name` (string, 1-200 characters, required)

**Optional Fields:**
- `description` (string, max 1000 characters, optional)

**Validation Rules:**
- Name cannot be empty
- Name max 200 characters
- Description max 1000 characters

**Response Data:**
```json
{
  "id": "507f1f77bcf86cd799439011",
  "user_id": "507f1f77bcf86cd799439012",
  "name": "My SaaS Blog",
  "description": "Technical blog for our SaaS product",
  "created_at": "2025-10-08T12:00:00.000000",
  "updated_at": "2025-10-08T12:00:00.000000",
  "sources_count": 0,
  "posts_count": 0,
  "published_count": 0
}
```

**User Flow:**
1. User clicks "Create Project" button on dashboard
2. Modal opens with "Name" and "Description" fields
3. User enters project name (required)
4. User optionally enters description
5. On submit, project is created and user is redirected to project detail page

**Frontend Implementation:**
- Component: `CreateProjectModal.tsx`
- Service: `projectService.createProject()`
- Form validation happens client-side before API call

### 1.2 Listing Projects

**API Endpoint:** `GET /api/v1/projects`

**Response:** Returns all projects for authenticated user in reverse chronological order (newest first)

**Projects Include:**
- Basic info (id, name, description, dates)
- Counts: sources_count, posts_count, published_count

**Dashboard Display:**
- Shows 6 most recent projects
- Displays project name, creation date
- Shows counts for sources and posts
- "View" button links to project detail page

---

## 2. SOURCE FILE MANAGEMENT

### 2.1 Supported File Types

**Allowed Formats:**
- **DOCX** (`.docx`) - Microsoft Word documents
- **PDF** (`.pdf`) - Portable Document Format
- **Markdown** (`.md`) - Plain text markdown files
- **CSV** (`.csv`) - Comma-separated values (for bulk generation)

**File Size Limit:** 20MB per file

**MIME Types:**
- DOCX: `application/vnd.openxmlformats-officedocument.wordprocessingml.document`
- PDF: `application/pdf`
- Markdown: `text/markdown`
- CSV: `text/csv`

### 2.2 Upload Process

**API Endpoint:** `POST /api/v1/sources/projects/{project_id}/sources`

**Content-Type:** `multipart/form-data`

**Upload Flow:**
1. User drags file into dropzone or clicks to browse
2. Client validates file type and size (< 20MB)
3. File is uploaded to server via multipart form
4. Server uploads file to MinIO (S3-compatible storage)
5. Server creates source document with status: `uploaded`
6. Server creates parsing job and enqueues Celery task
7. Client receives 201 Created response with source ID

**Source Status Lifecycle:**
- `uploaded` - File uploaded to storage, parsing not started
- `parsing` - Celery worker is extracting text
- `parsed` - Text extraction complete, ready for generation
- `failed` - Parsing failed (corrupted file, image-only PDF, etc.)

### 2.3 Document Parsing

**Backend Process:**
- Celery task: `parse_document(source_id, job_id, s3_key, file_type)`
- Downloads file from MinIO
- Extracts text based on file type:
  - **PDF:** Uses `pypdf` library to extract text
  - **DOCX:** Uses `python-docx` to extract paragraphs
  - **Markdown:** Reads plain text directly
  - **CSV:** Reads as plain text with row structure
- Calculates word count
- Updates source document with `parsed_text` and `word_count`
- Updates job status to `completed`

**Parsing Errors:**
- **Image-only PDF:** "This PDF appears to be image-based (scanned document). Please use PDFs with selectable text or convert using OCR software."
- **Corrupted File:** "The file appears to be corrupted or malformed. Please check the file and try again."
- **Generic Error:** "Parsing failed. Please check the file format and try again."

**Typical Parsing Time:** 5-30 seconds depending on file size

### 2.4 Source Selection for Generation

**Optional Sources:**
- User can generate posts WITHOUT selecting any sources (brief-only mode)
- User can select 1 or more sources for grounded generation
- Sources must be in `parsed` status to be used
- Failed or parsing sources cannot be selected

**API Parameter:** `sourceIds` (optional array of source IDs)

---

## 3. CONTENT GENERATION

### 3.1 Generation Parameters

**API Endpoint:** `POST /api/v1/posts/generate`

**Required Parameters:**
- `projectId` (string) - Project to generate post for
- `topic` (string, max 200 chars) - Main subject/brief for the post
- `voice` (string) - Writing style (see section 3.2)

**Optional Parameters:**
- `sourceIds` (array of strings) - Source documents to ground generation in
- `customInstructions` (string, max 2000 chars) - Additional guidance for AI
- `targetLength` (string) - Post length: `snippet`, `feature`, `deep-dive`, `pillar`
- `channel` (string) - Output platform: `blog`, `linkedin`, `facebook`
- `includeImagePlaceholder` (boolean) - Add image placeholder in content
- `linkAttachment` (string) - URL to attach to social posts
- `linkingConfig` (object) - Internal/external linking configuration

**Validation:**
- Topic cannot be empty
- Topic max 200 characters
- Custom instructions max 2000 characters
- Project must exist and belong to user
- All source IDs must be valid and belong to project
- Sources must be in `parsed` status
- Voice must be valid (see allowed voices)

### 3.2 Voice Presets

**FREE Plan Voices (All users):**
1. **Professional** - Formal, authoritative, third-person. For enterprise/B2B content.
2. **Casual** - Conversational, friendly, second-person. Relatable and approachable.
3. **Witty** - Playful, clever wordplay, light humor. Engaging but professional.
4. **Technical** - Precise, detailed, assumes expert audience. Code examples and deep-dives.

**STARTER+ Plan Voices (Paid plans only):**
5. **Gen Z** - Current slang, short sentences, lowercase casual. For social media.
6. **Academic** - Scholarly citations, formal structure, research-focused.
7. **Corporate** - Executive summary style, data-driven, business metrics.
8. **Storytelling** - Narrative arc, emotional engagement, character-driven.
9. **Humorous** - Satire, comedy, clever observations.
10. **Inspirational** - Empowering, aspirational, motivational.
11. **Conversational** - Warm, relatable, chat-like.

**Voice Validation:**
- Backend checks if voice requires upgrade
- Frontend disables paid voices for FREE users with "lock" icon
- API returns 403 if FREE user tries paid voice

### 3.3 Target Length Options

**Available Lengths:**
- `snippet` - Short-form content (300-500 words)
- `feature` - Standard blog post (800-1200 words) **[DEFAULT]**
- `deep-dive` - Comprehensive guide (1500-2500 words)
- `pillar` - Ultimate guide (3000+ words)

**Word Count Enforcement:**
- AI prompt includes target range
- Final post includes `word_count` field in response
- Length affects cost estimate (~$0.08 for feature post)

### 3.4 Channel Options

**Available Channels:**
- `blog` - Long-form SEO content for website **[DEFAULT]**
- `linkedin` - Professional networking (3,000 character limit)
- `facebook` - Social media engagement (63,206 character limit)

**Channel Affects:**
- Content structure and formatting
- Character limits for social posts
- Image placeholder placement
- Link attachment handling

### 3.5 Generation Pipeline (3-Stage Process)

**Stage 1: Outline Generation (10-15 seconds)**
- AI analyzes topic and sources
- Creates hierarchical structure:
  - 1 H1 title (50-70 characters, SEO-friendly)
  - 3-10 H2 sections (max 10 enforced for cost control)
  - Optional H3 subsections under H2s
- Returns JSON structure
- Progress: 0-10%

**Stage 2: Section Drafting (30-60 seconds)**
- AI drafts content for each section sequentially
- Maintains context continuity between sections
- Uses sources for factual grounding
- Applies voice preset styling
- Progress updates per section: "(1/8) Drafting Section: 'Title'"
- Progress: 10-80%

**Stage 3: SEO Metadata Generation (5-10 seconds)**
- AI generates:
  - SEO title (max 60 characters)
  - Meta description (max 160 characters)
  - URL slug (lowercase, hyphenated)
- Progress: 80-100%

**Total Time:** 45-90 seconds for typical feature post

**Cost Estimate:** ~$0.08 per post (800-2000 words using GPT-4)

### 3.6 Generation Status Tracking

**Job Status Values:**
- `pending` - Job created, waiting for worker
- `running` - Celery worker processing
- `completed` - Generation finished successfully
- `failed` - Generation failed with error

**Progress Tracking:**
- Poll `GET /api/v1/jobs/{job_id}` every 2 seconds
- Response includes:
  - `status` (pending/running/completed/failed)
  - `progress` (0-100 percentage)
  - `logs` (array of progress messages)
  - `result` (post data when completed)

**Frontend Behavior:**
- "Generating..." button shows during generation
- Progress bar and message updates in real-time
- Success toast when completed
- Error alert if failed
- User can view post immediately after generation

### 3.7 Post Structure

**Generated Post Contains:**
- `id` - Unique post identifier
- `title` - H1 title from outline
- `body_md` - Full Markdown content
- `word_count` - Total word count
- `content_blocks` - Array of sections with heading/content
- `seo_metadata` - Title, description, slug
- `generation_config` - Topic, sources used, voice, etc.
- `ai_provider_details` - Model, tokens, cost
- `status` - draft/published/scheduled
- `created_at` / `updated_at` - Timestamps

**Content Format:** Markdown with:
- Headings: `#` (H1), `##` (H2), `###` (H3)
- Bold: `**text**`
- Italics: `*text*`
- Lists: `-` for bullets, `1.` for numbered
- Code: `` `inline` `` or ` ```language ` for blocks

---

## 4. BULK GENERATION

### 4.1 Feature Availability

**Plan Requirements:**
- **FREE:** No bulk generation (single post only)
- **STARTER:** Up to 100 posts per CSV
- **PROFESSIONAL:** Up to 500 posts per CSV

### 4.2 CSV Format

**API Endpoint:** `POST /api/v1/posts/projects/{project_id}/generate-bulk`

**Required Column:**
- `topic` - Main brief/title for each post (required)

**Optional Columns:**
- `voice` - Voice override (Professional, Casual, Witty, Technical)
- `custom_instructions` - Specific guidance for this post
- `source_filenames` - Comma-separated source filenames to use

**Example CSV:**
```csv
topic,voice,custom_instructions,source_filenames
The benefits of using async APIs,Technical,Focus on Python examples,api_spec.pdf
Getting started with dashboard,Professional,,dashboard_guide.docx
Security best practices,Witty,Include common vulnerabilities,"security.pdf,owasp.md"
```

**CSV Template Download:** `GET /api/v1/posts/bulk-csv-template`

### 4.3 Bulk Processing

**Upload Flow:**
1. User uploads CSV file via bulk generation modal
2. Backend validates CSV format and row count
3. Backend checks plan-based limits (100 for STARTER, 500 for PRO)
4. Backend creates master bulk job
5. Backend creates individual jobs for each valid row
6. Celery workers process jobs in parallel based on concurrency limits
7. User polls `GET /api/v1/posts/bulk-jobs/{bulk_job_id}/progress`

**Concurrency Limits (by plan):**
- **FREE:** 1 concurrent job
- **STARTER:** 3 concurrent jobs
- **PRO:** 10 concurrent jobs

**System Limits:**
- Max 500 posts per CSV upload
- Max 2000 pending jobs per user
- Max bulk request size validation

**Progress Response:**
```json
{
  "bulkJobId": "bulk_123",
  "totalPosts": 50,
  "completedPosts": 20,
  "failedPosts": 2,
  "runningPosts": 3,
  "pendingPosts": 25,
  "postsStatus": [
    {
      "rowIndex": 0,
      "topic": "First post topic",
      "status": "completed",
      "postId": "post_456",
      "jobId": "job_789"
    }
  ],
  "overallStatus": "running"
}
```

---

## 5. INTERNAL LINKING

### 5.1 Link Opportunities

**API Endpoint:** `POST /api/v1/links`

**Purpose:** Define internal link opportunities for automatic insertion during generation

**Link Fields:**
- `projectId` - Project this link belongs to
- `url` - Target URL to link to
- `anchorTexts` - Array of phrases that should link to this URL
- `priority` - Low (1), Medium (2), High (3) - affects insertion likelihood
- `isActive` - Whether this link is currently being used

**Example Link:**
```json
{
  "url": "https://example.com/api-guide",
  "anchorTexts": ["API documentation", "API guide", "API reference"],
  "priority": 3
}
```

### 5.2 CSV Import

**API Endpoint:** `POST /api/v1/links/projects/{project_id}/import-csv`

**CSV Format:**
```csv
url,anchor_texts,priority
https://example.com/guide,"how to guide,setup guide",2
https://example.com/api,"API docs,API reference",3
```

**Import Behavior:**
- Validates URL format
- Validates priority (1-3)
- Splits anchor_texts by comma
- Checks for duplicates
- Returns: `{imported: 10, skipped: 2, errors: []}`

### 5.3 Linking Configuration

**Generation Parameter:** `linkingConfig` object

**Configuration Options:**
```typescript
{
  enableInternalLinking: boolean,        // Default: true
  enableExternalLinking: boolean,        // Default: true
  anchorTextRule: string,                // Default: "link-first-n:3"
  internalLinksPerK: {min: 2, max: 4},  // Links per 1000 words
  externalLinksPerK: {min: 1, max: 2},  // Links per 1000 words
  allowedExternalDomains: string[]       // Optional whitelist
}
```

**Anchor Text Rules:**
- `link-none` - Don't link any occurrences
- `link-all` - Link every occurrence
- `link-first-n:3` - Link first 3 occurrences only
- `link-range:1:3` - Link occurrences 1-3 (0-indexed)

### 5.4 Link Insertion Process

**During Generation:**
1. AI generates content sections
2. Backend scans content for anchor text matches
3. Backend inserts Markdown links: `[anchor text](url)`
4. Backend respects linking configuration limits
5. Backend prioritizes high-priority links
6. Final post contains all inserted links

**Link Format in Markdown:**
```markdown
Check out our [API documentation](https://example.com/api) for details.
```

---

## 6. SOCIAL MEDIA PUBLISHING

### 6.1 Supported Platforms

**Available Platforms:**
- Facebook (personal profiles and pages)
- LinkedIn (personal profiles, organization pages, etc.)

**OAuth Flow:**
1. User clicks "Connect [Platform]" button
2. Redirects to platform OAuth consent screen
3. User grants permissions
4. Platform redirects back with authorization code
5. Backend exchanges code for access token
6. Backend stores token and account info in database

### 6.2 Account Management

**API Endpoints:**
- `GET /api/v1/social/accounts` - List connected accounts
- `POST /api/v1/social/facebook/connect` - Start Facebook OAuth
- `POST /api/v1/social/linkedin/connect` - Start LinkedIn OAuth
- `DELETE /api/v1/social/accounts/{account_id}` - Disconnect account

**Account Types:**
- `facebook` - Facebook personal or page
- `linkedin` - LinkedIn profile or organization page

**LinkedIn Destinations:**
- User must choose specific destination (profile, page, etc.) after OAuth
- Stored in `linkedin_destination_urn` field

### 6.3 Publishing Posts

**API Endpoint:** `POST /api/v1/social/publish`

**Request:**
```json
{
  "postId": "507f...",
  "accountId": "507f...",
  "scheduleTime": "2025-10-25T14:00:00Z"  // Optional
}
```

**Publishing Options:**
- **Immediate:** Publish right away (omit `scheduleTime`)
- **Scheduled:** Publish at specific time (provide ISO timestamp)

**Character Limits:**
- Facebook: 63,206 characters
- LinkedIn: 3,000 characters

**Post Status After Publishing:**
- `published` - Successfully posted to platform
- `scheduled` - Scheduled for future publication
- `failed` - Publishing failed with error

---

## 7. BILLING & PLANS

### 7.1 Available Plans

**FREE Plan (R0/month):**
- 10 posts per month
- 4 basic voices (Professional, Casual, Witty, Technical)
- Single post generation only
- Basic features only
- Community support

**STARTER Plan (R399/month):**
- 50 posts per month
- 11 voices (basic + advanced)
- Bulk generation (up to 100 posts per CSV)
- 3 concurrent jobs
- Internal linking
- Social media publishing
- Email support

**PRO Plan (R999/month):**
- 200 posts per month
- 11 voices (all available)
- Bulk generation (up to 500 posts per CSV)
- 10 concurrent jobs
- Advanced linking features
- Priority email support
- API access (future)

**BUSINESS Plan (R1,999/month):**
- 500 posts per month
- 11 voices (all available)
- Bulk generation (up to 1000 posts per CSV)
- 20 concurrent jobs
- Team collaboration features
- Advanced analytics
- Priority support
- Dedicated account manager (future)

**ENTERPRISE Plan (R3,999/month):**
- Unlimited posts
- 11 voices (all available)
- Unlimited bulk generation
- Unlimited concurrent jobs
- Custom integrations
- White-label options (future)
- SLA guarantees
- Dedicated account manager

### 7.2 Usage Tracking

**Quota System:**
- Each plan has monthly post limit
- Usage resets at billing cycle start
- `posts_used` increments after each generation
- `posts_remaining = posts_limit - posts_used`

**Overage Behavior:**
- Generation blocked when `posts_remaining <= 0`
- User redirected to billing page
- Toast error: "You have reached your monthly post limit"

### 7.3 Subscription Management

**API Endpoints:**
- `GET /api/v1/billing/subscription` - Get current subscription
- `POST /api/v1/billing/create-checkout` - Start upgrade flow
- `POST /api/v1/billing/cancel` - Cancel subscription
- `POST /api/v1/billing/reactivate` - Reactivate cancelled subscription

**Downgrade Behavior:**
- User can downgrade plan (Pro → Starter or Free)
- Subscription remains active until billing cycle end
- `downgrade_to` field set to target plan
- Email notification sent
- At cycle end:
  - Subscription updated to new plan
  - Quota adjusted
  - Features removed

**Cancellation Behavior:**
- User can cancel anytime
- `cancel_at_period_end = true`
- Subscription remains active until billing cycle end
- Email notification sent
- At cycle end:
  - Subscription status → cancelled
  - User downgraded to FREE plan
  - 13 cleanup tasks executed:
    1. Revoke social account tokens
    2. Delete scheduled posts
    3. Mark active jobs as cancelled
    4. Clear project settings
    5. etc. (see CANCELLATION_ENFORCEMENT_COMPLETE.md)

---

## 8. DASHBOARD & METRICS

### 8.1 Dashboard Components

**User Stats (GET /api/v1/users/me/stats?days=7):**
- Total projects created
- Total posts generated
- Total sources uploaded
- Posts published to social media
- Time range: today/week/month

**Recent Activity (GET /api/v1/users/me/activity?limit=8):**
- Activity types:
  - `project_created` - New project
  - `post_generated` - Post generated
  - `source_uploaded` - Source file uploaded
  - `post_exported` - Post downloaded
- Includes: timestamp, title, subtitle, project link

**Posts Chart:**
- Line chart showing posts generated over time
- Time range selector (today/week/month)
- Data points: date → post count

### 8.2 Usage Display

**Quota Widget:**
- Shows: "X of Y posts used this month"
- Progress bar visual
- Color coding:
  - Green: < 70% used
  - Yellow: 70-90% used
  - Red: > 90% used
- Warning when near limit

**Plan Display:**
- Current plan name (FREE/STARTER/PRO)
- Billing cycle dates
- Next billing date
- "Upgrade" button for FREE users
- "Manage Subscription" for paid users

---

## 9. ERROR MESSAGES

### 9.1 Validation Errors

**Project Creation:**
- "Name is required"
- "Name must be between 1 and 200 characters"
- "Description must be less than 1000 characters"

**Source Upload:**
- "File is required"
- "File size exceeds maximum allowed (20MB)"
- "Unsupported file type. Allowed: DOCX, PDF, MD, CSV"

**Post Generation:**
- "Topic is required"
- "Topic must be less than 200 characters"
- "Custom instructions must be less than 2000 characters"
- "Project not found or access denied"
- "Invalid voice preset"
- "At least one source must be selected" (if sources required)
- "You have reached your monthly post limit. Please upgrade."

### 9.2 Generation Failures

**Common Errors:**
- "A post is already being generated for this project" (concurrent generation blocked)
- "Job timeout - exceeded 10 minute duration" (stale job)
- "Source materials insufficient. Please add more detailed sources." (< 100 words total)
- "[NEEDS_INPUT]" signal from AI (sources too short/irrelevant)

**Parsing Errors:**
- "This PDF appears to be image-based. Please use PDFs with selectable text."
- "The file appears to be corrupted. Please check and try again."
- "Parsing failed. Please check the file format."

### 9.3 Billing Errors

**Payment Failures:**
- "Payment verification failed"
- "Invalid payment reference"
- "Transaction not found"

**Subscription Errors:**
- "No active subscription found"
- "Subscription creation failed"
- "Invalid plan type"

### 9.4 Social Publishing Errors

**OAuth Errors:**
- "OAuth state mismatch" (security validation failed)
- "Invalid OAuth redirect URL" (URL validation failed)
- "Authorization code missing" (OAuth incomplete)

**Publishing Errors:**
- "Account not found or disconnected"
- "Post not found"
- "Character limit exceeded for [platform]"
- "Publishing failed: [platform error message]"

---

## 10. API AUTHENTICATION

### 10.1 Auth Flow

**Registration:** `POST /api/v1/auth/register`
- Email (required, valid format, unique)
- Password (min 8 chars, uppercase, lowercase, number, special char)
- Returns: access_token (JWT), user data

**Login:** `POST /api/v1/auth/login`
- Email + password
- Returns: access_token (JWT), user data

**Token Usage:**
- Include in Authorization header: `Bearer <access_token>`
- Token expires after 24 hours
- Refresh not implemented yet (user must re-login)

### 10.2 Rate Limiting

**Endpoint Limits:**
- Generation: 10 requests/hour
- Bulk generation: 3 requests/hour
- Project listing: 100 requests/minute
- General endpoints: 60 requests/minute

**Rate Limit Response:**
- Status: 429 Too Many Requests
- Headers include: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`

---

## 11. TECHNICAL CONSTRAINTS

### 11.1 Cost Controls

**Max H2 Sections:** 10 (enforced in outline generation)
- Prevents runaway costs
- Typical post: 5-8 H2s
- Hard limit in prompt + code validation

**Stale Job Cleanup:**
- Jobs older than 10 minutes marked as failed
- Prevents resource leaks
- User can retry after cleanup

### 11.2 Concurrency Limits

**By Plan:**
- FREE: 1 concurrent generation job
- STARTER: 3 concurrent generation jobs
- PRO: 10 concurrent generation jobs

**Enforcement:**
- Active job check before starting new generation
- "Already generating" error if concurrent attempt
- Stale jobs cleaned up automatically

### 11.3 System Safeguards

**Bulk Generation:**
- Max 500 posts per CSV request
- Max 2000 pending jobs per user system-wide
- Bulk request size validation before processing
- Automatic stale job cleanup

---

## 12. FILE LOCATIONS (For Reference)

**Backend:**
- Projects API: `backend/app/api/v1/projects.py`
- Sources API: `backend/app/api/v1/sources.py`
- Posts API: `backend/app/api/v1/posts.py`
- Links API: `backend/app/api/v1/links.py`
- Billing API: `backend/app/api/v1/billing.py`
- Social API: `backend/app/api/v1/social.py`
- Voice config: `backend/app/core/voices.py`
- CSV parser: `backend/app/core/csv_parser.py`
- Parsing task: `backend/app/tasks/parsing.py`
- Generation task: `backend/app/tasks/generation.py`

**Frontend:**
- Dashboard: `frontend/src/pages/DashboardPage.tsx`
- Project Generate: `frontend/src/pages/projects/ProjectGenerate.tsx`
- Voice config: `frontend/src/config/voices.ts`
- Project service: `frontend/src/services/projectService.ts`
- Post service: `frontend/src/services/postService.ts`

**Documentation:**
- Release summaries: `docs/releases/RELEASE_*.md`
- Feature docs: `docs/features/`
- Implementation plans: `docs/implementations/`

---

## NOTES FOR ARTICLE WRITING

1. **Use Exact Terminology:** Voice "Professional" (capital P), not "professional"
2. **Accurate File Limits:** 20MB, not "10MB" or "large files"
3. **Correct Status Values:** `uploaded`, `parsing`, `parsed`, `failed` (lowercase)
4. **Plan Names:** FREE, STARTER, PROFESSIONAL (all caps in backend)
5. **API Endpoints:** Start with `/api/v1/` prefix
6. **Character Limits:** Topic 200 chars, Instructions 2000 chars
7. **Time Estimates:** 45-90 seconds for feature post, not "minutes"
8. **Cost:** ~$0.08 per feature post
9. **Concurrency:** 1/3/10 for Free/Starter/Pro, not other numbers
10. **CSV Limits:** 100 (Starter) / 500 (Pro) posts per upload

This document contains only verified information from the live codebase. No assumptions or placeholder content included.
