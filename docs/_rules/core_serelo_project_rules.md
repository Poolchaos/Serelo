# Serelo Content Generation Platform - Project-Specific Rules

## 📋 Project Identity

**Product:** Serelo Content Generation Platform
**Domain:** AI-Powered Content Generation & Publishing Automation
**Primary LLM Provider:** OpenAI GPT-4o (extensible to Anthropic, Google Gemini)
**Payment Provider:** Paystack (South African payment gateway)
**Region:** South Africa (international support planned)
**Primary Regulations:** POPIA (Protection of Personal Information Act), GDPR principles, OpenAI ToS
**Goal:** 100% readiness — immediate safe go-live with source-first AI content generation

---

## 🧠 Team Role Extensions

These extensions apply to the universal roles defined in `core_rules.md`:

### Python Backend Specialist - Project Context
* Primary framework: FastAPI 0.109+ with async/await patterns (Motor for MongoDB, httpx for external APIs)
* LLM integration: Provider-agnostic adapter pattern (OpenAI primary, extensible to Anthropic/Google)
* Async task processing: Celery 5.3+ with Redis broker for document parsing and AI generation
* Object storage: MinIO/S3-compatible API for user-uploaded source files (DOCX, PDF, Markdown, CSV)
* Must implement 3-stage AI generation pipeline: Outline → Section Drafting → SEO Metadata
* Responsible for [NEEDS_INPUT] detection to prevent AI hallucinations
* Implements Trust & Safety services: audit logging, content moderation, email validation, CAPTCHA

### React Frontend Specialist - Project Context
* Framework: React 18 with TypeScript, Vite build system
* State management: Zustand for UI state, TanStack Query for server state
* Authentication: JWT (HttpOnly cookies) + OAuth (Google, GitHub)
* Must implement real-time SSE (Server-Sent Events) for generation progress tracking
* Social publishing UI: Facebook/LinkedIn OAuth integration with post scheduling
* Must never expose: OpenAI API keys, JWT secrets, Paystack secret keys, social OAuth tokens

### Compliance & Documentation Specialist - Project Context
* Primary regulations: POPIA (South Africa), GDPR principles (EU users), OpenAI ToS, Paystack ToS
* Retention period: User data indefinite (until deletion request), audit logs 90 days, job logs 30 days
* Must verify data encryption (at rest: TLS 1.2+ for MongoDB, in transit: HTTPS only)
* Must verify PII handling: user emails, names, social OAuth tokens (encrypted with Fernet), payment data
* OpenAI ToS compliance: No storage of raw API responses beyond operational needs, usage tracking per ToS

### QA Lead / Test Architect - Project Context
* Target coverage: ≥85% for MVP-critical paths (authentication, post generation, billing, social publishing)
* Trust & Safety: 100/100 tests passing (audit log, CAPTCHA, email validation, moderation services)
* Backend: 531+ tests passing (100% pass rate mandatory)
* Frontend: Playwright E2E tests for critical user flows
* **Testing vs Production OpenAI Usage:**
  * **CI/CD Testing:** Must use OpenAI test fixtures (mocked responses) to avoid API costs and ensure deterministic test results
  * **Production:** Uses real OpenAI API calls with `OPENAI_API_KEY`, proper authentication, rate limiting, error handling, and cost tracking per user quota

### CI/CD Engineer - Project Context
* All pipelines must use project identifier: `serelo` (lowercase, consistent across Docker, Jenkins, GitHub Actions)
* Jenkins jobs: `serelo-api`, `serelo-frontend`, `serelo-celery-worker`
* Docker containers: `serelo_api`, `serelo_mongodb`, `serelo_redis`, `serelo_minio`, `serelo_celery_worker`
* GitHub Actions: 3 workflows (tests & coverage, generation quality, frontend E2E)
* Production secrets: OPENAI_API_KEY, PAYSTACK_SECRET_KEY, JWT_SECRET_KEY, SOCIAL_TOKEN_ENCRYPTION_KEY stored in Jenkins credentials
* Jenkins jobs must not echo secrets in build logs


---

## 🔍 Domain-Specific Examples

### Missing-Input Request Format (Content Generation Context)
When required content-generation-specific data is missing:

* `OpenAI API key – blocking`
* `Content topic and target word count – blocking`
* `Source files (DOCX/PDF/Markdown/CSV) or minimum 1 source – blocking`
* `Voice preset (Professional/Casual/Witty/Technical) – blocking`
* `User project ID and ownership validation – blocking`
* `Target audience or content purpose – recommended`
* `SEO keywords or target search intent – recommended`

---

## 📊 OpenAI Operational Profile

### Supported LLM Providers
* **Primary:** OpenAI GPT-4o (default model: `gpt-4o`)
* **Extensible:** Anthropic Claude, Google Gemini (adapter pattern implemented)
* **Model selection:** Configurable via environment variable `LLM_PROVIDER=openai|anthropic|google`

### OpenAI Integration Specifics
* **API Version:** OpenAI Python SDK 1.12.0+
* **Authentication:** API key in environment variable `OPENAI_API_KEY`
* **Generation Pipeline:** 3-stage sequential process
  1. **Outline Stage** (Temp 0.7): Generate H1 + H2s + H3s structure from sources
  2. **Drafting Stage** (Temp 0.5): Generate content per section with context continuity
  3. **Metadata Stage** (Temp 0.2): Generate SEO title, description, slug
* **Quality Gates:**
  * `[NEEDS_INPUT]` marker detection: Flags insufficient source content (prevents hallucinations)
  * Word count validation per section (configurable budgets based on target length)
  * JSON schema validation for outline and metadata stages
* **Cost Controls (APPROVED):**
  * Maximum 10 H2 sections per post
  * 2 retry maximum per stage
  * Token usage logging and user quota enforcement
  * Estimated cost per article: ~$0.08 with GPT-4o

### Rate Limiting & Error Handling
* Implement exponential backoff for OpenAI API calls (429 rate limits)
* Maximum retry attempts: 2 for transient errors (429, 503, network timeout)
* Circuit breaker pattern for OpenAI API (fail-open after 5 consecutive failures)
* Log all OpenAI API failures with correlation IDs
* If OpenAI unavailable, system must fail gracefully with clear user messaging

### Out of Scope
* Long-term storage of raw OpenAI API responses (only store final generated content)
* Fine-tuning or custom model training
* Real-time streaming generation (SSE for progress only, not token streaming)
* Multi-modal inputs (images, audio) — text-only for MVP

---

## 🔒 POPIA & GDPR Compliance (South Africa + International)

### Data Classification - Content Generation Context
* **Public:** System-generated content templates, blog post previews (no user data)
* **Internal:** System logs (redacted PII), performance metrics, generation success rates
* **Personal/POPIA-protected:**
  * User email, name, contact information, password hashes
  * Social OAuth tokens (Facebook, LinkedIn access tokens — encrypted with Fernet)
  * Paystack customer IDs and subscription metadata
  * User-uploaded source files (DOCX, PDF, Markdown, CSV)
  * Generated post content (before publication — user-owned)
  * Project metadata (titles, descriptions linked to user)

### Retention & Deletion
* **User accounts:** Indefinite until deletion request (GDPR Article 17: Right to Erasure)
* **Audit logs:** 90 days (Trust & Safety compliance)
* **Job logs:** 30 days (generation tasks, parsing tasks)
* **Source files:** Deleted within 24 hours of user deletion request
* **Social OAuth tokens:** Revoked and deleted immediately on account deletion or social account disconnection
* **Paystack data:** Subscription metadata retained per Paystack ToS (7 years for financial records)
* **Exports must exclude:** OpenAI API keys, JWT secrets, Fernet encryption keys, Paystack secret keys, raw social OAuth tokens

### Encryption Requirements
* **At rest:**
  * MongoDB connections via TLS 1.2+ in production
  * Social OAuth tokens encrypted with Fernet (symmetric encryption via `SOCIAL_TOKEN_ENCRYPTION_KEY`)
  * User passwords hashed with bcrypt (cost factor 12)
* **In transit:**
  * HTTPS only for all API communications (backend ↔ frontend, backend ↔ OpenAI, backend ↔ Paystack)
  * TLS 1.2+ minimum for external integrations
* **Access logging:** All queries to Personal data must log actor, action, timestamp (audit_log_service)

---

## 🧪 Testing Requirements - Content Generation Context

### Risk-Based Test Coverage
MVP-critical paths requiring ≥85% coverage:
* **Authentication flow:** JWT access/refresh, OAuth (Google/GitHub), session management
* **Post generation pipeline:** Outline → Drafting → Metadata stages, [NEEDS_INPUT] detection
* **Source file parsing:** DOCX, PDF, Markdown, CSV parsing with error handling
* **Billing integration:** Paystack checkout, subscription validation, quota enforcement
* **Social publishing:** Facebook/LinkedIn OAuth, token encryption, post scheduling
* **Trust & Safety:** Audit logging, content moderation, email validation, CAPTCHA

### OpenAI Test Fixtures
All test fixtures must match OpenAI API schemas (v1):

**Chat Completion Response (Outline Stage):**
```json
{
  "id": "chatcmpl-test123",
  "object": "chat.completion",
  "created": 1699999999,
  "model": "gpt-4o",
  "choices": [{
    "index": 0,
    "message": {
      "role": "assistant",
      "content": "{\"h1\": \"Test Article Title\", \"sections\": [{\"h2\": \"Introduction\", \"h3s\": [\"Background\", \"Objectives\"]}]}"
    },
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": 150,
    "completion_tokens": 200,
    "total_tokens": 350
  }
}
```

**Section Drafting Response:**
```json
{
  "choices": [{
    "message": {
      "content": "# Introduction\n\nThis section provides comprehensive background on the topic..."
    }
  }],
  "usage": {"total_tokens": 500}
}
```

### Required Test Scenarios
1. **Generation Success:** Full 3-stage pipeline with valid sources
2. **Insufficient Sources:** [NEEDS_INPUT] detection and proper error messaging
3. **OpenAI Rate Limit:** 429 response with exponential backoff retry
4. **OpenAI Timeout:** Network timeout with retry logic (max 2 attempts)
5. **Invalid JSON:** Outline stage returns malformed JSON (schema validation fails)
6. **Quota Exceeded:** User hits monthly post limit (Paystack subscription enforcement)
7. **Source Parsing Failure:** Corrupted DOCX/PDF file handling
8. **Social Publishing:** OAuth token encryption/decryption, post scheduling validation

### Test Data Security
* Production OpenAI API key: **NEVER** used in CI/CD runs
* Test API key: Only in GitHub Actions secrets, never in code
* Mock responses: Used for 95%+ of tests (avoid API costs)
* Social OAuth tokens: Mocked in tests, never real user tokens

---

## ⚡ Performance & Latency Requirements

### Post Generation Latency Budget
* **Target:** UI action → Generation completion ≤ **3 minutes** for 2000-word article (normal network + OpenAI response time)
* **Measurement:** Log timestamp at:
  1. User clicks "Generate Post" button (frontend)
  2. Backend receives request (API endpoint)
  3. Celery task starts (worker picks up job)
  4. Each stage completion (Outline, Drafting, Metadata)
  5. Job marked complete (final update)
* **Progress Updates:** Real-time SSE events every 5-10 seconds during generation (section completion updates)
* **Breach Handling:** Latency >5 minutes logged as `generation_latency_breach` event, investigate if >5% of generations affected

### System Performance
* **Backend response time:** ≤500ms for non-generation endpoints (user profile, project CRUD, source listing)
* **Frontend initial load:** ≤3s on 3G connection (React bundle optimization required)
* **Database queries:** ≤100ms for user data retrieval, ≤200ms for complex aggregations (post filtering, job history)
* **File uploads:** Support up to 10MB files (DOCX/PDF) with progress tracking
* **Celery task pickup:** ≤2 seconds from queue submission to worker start (Redis broker SLA)

---

## 🚀 CI/CD & Deployment - Serelo Naming

### Project Identifier Enforcement
* **All environments must use:** `serelo` (lowercase, no hyphens in identifier)
* **Jenkins job names:** `serelo-api`, `serelo-frontend`, `serelo-celery-worker`
* **Docker container names:** `serelo_api`, `serelo_mongodb`, `serelo_redis`, `serelo_minio`, `serelo_celery_worker`, `serelo_celery_beat`, `serelo_nginx`
* **Docker Compose project:** `serelo_app`
* **GitHub Actions workflows:** `tests-docs.yml`, `generation-quality.yml`, `frontend-e2e.yml`
* **Environment variable prefix:** `SERELO_*` (where applicable, prefer specific names like `OPENAI_API_KEY`)
* **Mismatched naming:** Must fail the pipeline (naming audit step in Jenkins)

### Docker Services Reference

**Available Services (use exact names for docker-compose commands):**

| Service Name | Container Name | Purpose | Ports | Restart Policy |
|-------------|----------------|---------|-------|----------------|
| `api` | serelo_api | FastAPI backend application | 8000:8000 | Application deployments only |
| `celery_worker` | serelo_celery_worker | Background task worker (generation, parsing) | Internal | Application deployments only |
| `celery_beat` | serelo_celery_beat | Scheduled task executor | Internal | Application deployments only |
| `mongodb` | serelo_mongodb | Primary database | 27017:27017 | **NEVER during app deployments** |
| `redis` | serelo_redis | Cache & message broker | 6379:6379 | **NEVER during app deployments** |
| `minio` | serelo_minio | S3-compatible object storage | 9000-9001:9000-9001 | **NEVER during app deployments** |

**Critical: Infrastructure Preservation Rule** (per core_rules.md §11.2):
* **Application deployments:** Restart ONLY `api`, `celery_worker`, `celery_beat`
* **Infrastructure containers** (mongodb, redis, minio) must NEVER be stopped during application deployments
* Use targeted commands: `docker-compose restart api celery_worker` (NOT `docker-compose down`)

**Common Operations:**

```bash
# View logs (application services)
docker-compose logs api --tail=50 --follow
docker-compose logs celery_worker --tail=50 --follow

# Restart application services only (safe during deployments)
docker-compose restart api celery_worker celery_beat

# Check service status
docker-compose ps

# Execute commands in containers
docker-compose exec api python                    # Python REPL
docker-compose exec mongodb mongosh               # MongoDB shell
docker-compose exec redis redis-cli               # Redis CLI

# View real-time logs for debugging
docker-compose logs --tail=100 --follow api       # API logs
docker-compose logs --tail=100 --follow celery_worker  # Worker logs
```

**Service-Specific Notes:**
* **API logs:** HTTP requests, application logic, OpenAI API calls, authentication events
* **Celery Worker logs:** Task execution, generation progress, document parsing, job status updates
* **MongoDB logs:** Database operations, connection events (rarely needed)
* **Redis logs:** Cache operations, pub/sub messages (rarely needed)
* **MinIO logs:** S3 API calls, file upload/download operations

### Environment Isolation
* **Local Development:** Uses `.env` file, OpenAI test key (low rate limits), Paystack test mode
* **Staging:** Uses Jenkins secrets, OpenAI production key (quota-limited), Paystack test mode
* **Production:** Uses Jenkins secrets, OpenAI production key (full quota), Paystack live mode
* **Production credentials:** NEVER injected into non-production builds
* **Secret rotation:** OpenAI/Paystack keys rotated quarterly, documented in ops runbook

### Secrets Handling in Jenkins
* No secrets echoed in build logs (use `set +x` in shell scripts)
* All API keys stored in Jenkins Credentials (OpenAI, Paystack, JWT, Fernet, OAuth)
* Generated `.env` file on deployment server only (not in repo, not in build artifacts)
* Secrets injected via environment variables in Docker Compose
* Audit trail: All secret access logged (Jenkins audit plugin)

---

## 🎯 Content Generation Safety & Quality

### Hallucination Prevention
* **[NEEDS_INPUT] Detection:** LLM must return this marker when source content is insufficient
* **Source Grounding:** Every generated section must reference at least one source file
* **Quality Scoring:** Post-generation validation (word count, structure compliance, readability)
* **Human Review Gate:** Draft status by default, user must approve before publishing

### AI Content Guidelines (OpenAI ToS Compliance)
* **Prohibited Content:** Hateful, harassing, violent, sexually explicit, illegal content (detected via OpenAI Moderation API)
* **Disclosure:** Generated content must include "AI-generated" label in metadata (user can customize)
* **Attribution:** User-uploaded sources remain user-owned, generated content is user-owned
* **No Impersonation:** System must not generate content claiming to be written by real individuals without disclosure

### Duplicate Content Prevention
* **Internal:** SimHash fingerprinting for user's own posts (warn if >90% similarity)
* **External:** Copyscape integration planned (Release 0.8)
* **Originality Gate:** User can enable "high originality" mode (more creative temperature, stricter validation)

### Emergency Content Moderation
* **Real-time Moderation:** OpenAI Moderation API called on user input (topic, custom instructions)
* **Post-generation Moderation:** Optional check on final content (monitor-only mode by default)
* **User Reporting:** Users can flag own content for review (admin dashboard for Trust & Safety team)
* **Takedown Process:** Admin can mark post as "flagged" (removes from publishing queue, notifies user)

---

## 🖥️ Frontend Content Generation UX Requirements

### Required UI States
* **Generation in Progress:** Real-time progress bar + stage description (e.g., "Drafting: Section 2/5...")
* **[NEEDS_INPUT] Error:** Clear message "Insufficient source content. Please upload more detailed sources or adjust topic."
* **OpenAI API Unavailable:** Orange banner "Content generation temporarily unavailable - please try again in a few minutes"
* **Quota Exceeded:** Paywall modal "You've reached your monthly post limit. Upgrade to continue generating content."
* **Draft Complete:** Success message + preview button + "Publish" action (disabled until user reviews)

### Data Security (Frontend-Specific)
* **NEVER expose in frontend:**
  * OpenAI API keys
  * Paystack secret key
  * JWT secret key
  * Social OAuth client secrets
  * Fernet encryption keys
* **Safe to expose:** Paystack public key, OAuth client IDs (public by design), API base URLs
* All generation data from authenticated backend endpoints only (JWT validation required)
* Form validation: Client-side (UX) + Server-side (security authority)

---

## ✅ Readiness Verification - Content Generation Specifics

Before marking Serelo "ready," confirm (in addition to core readiness checks):

| Category                  | Verification                                                                 |
| ------------------------- | ---------------------------------------------------------------------------- |
| **OpenAI Integration**    | Test key validated, rate limiting confirmed, [NEEDS_INPUT] detection tested. |
| **POPIA/GDPR Compliance** | User deletion flow tested, OAuth token encryption verified, audit logging enabled. |
| **Paystack Integration**  | Test mode checkout works, subscription validation tested, quota enforcement verified. |
| **Generation Latency**    | ≤3min measured for 2000-word articles, progress updates functional.          |
| **Project Naming**        | All Jenkins jobs, containers, workflows use `serelo` identifier.             |
| **Trust & Safety**        | 100/100 tests passing, content moderation active, email validation enabled.  |
| **Social Publishing**     | Facebook/LinkedIn OAuth tested, token encryption verified, scheduling works. |
| **Hallucination Prevention** | [NEEDS_INPUT] detection confirmed, quality scoring validated, human review gate functional. |

---

## 📋 Definition-of-Done - Content Generation Context

A task can be marked "done" only when (in addition to core DoD):

1. **Product Owner** confirms business value delivered (feature supports content generation workflow or user safety).
2. **QA Lead** confirms test coverage ≥85% for content-critical paths, OpenAI fixtures used (no real API calls in CI).
3. **Senior Architect** confirms OpenAI integration follows rate limiting, error handling, and cost control rules.
4. **CI/CD Engineer** confirms pipeline name correctness (`serelo`) and no production credentials in non-prod.
5. **Compliance & Documentation Specialist** confirms POPIA/GDPR obligations met (encryption, audit logging, user deletion support) or marked N/A for non-PII features.
6. **Security Engineer** confirms no secrets exposed in frontend, all PII encrypted, audit trail complete.

---

## 🎯 Active Mission Prompt

> Before any operation on Serelo, **read and index:**
> 1. `docs/_rules/core_rules.md` (universal standards)
> 2. `docs/_rules/core_serelo_project_rules.md` (this document)
>
> These rules are your **source of truth** and override all other inputs.
>
> After indexing, analyze the **Serelo Content Generation Platform** (Python backend, React frontend, OpenAI integration, CI/CD, tests, security, and compliance).
> Perform a **complete, gap-free readiness audit** leading to safe production deployment.
>
> Focus areas:
>
> * OpenAI GPT-4o integration (3-stage pipeline, [NEEDS_INPUT] detection, cost controls)
> * Content generation safety (hallucination prevention, moderation, quality gates)
> * POPIA/GDPR compliance (user deletion, OAuth token encryption, audit logging)
> * Security (no secrets in frontend, JWT validation, TLS 1.2+, bcrypt password hashing)
> * Backend architecture (FastAPI, MongoDB, Redis, MinIO, Celery async tasks)
> * Frontend integrity (React 18, SSE progress updates, secure data flow)
> * Billing integration (Paystack checkout, subscription validation, quota enforcement)
> * Social publishing (Facebook/LinkedIn OAuth, token encryption, post scheduling)
> * Trust & Safety (audit logging, email validation, CAPTCHA, content moderation)
> * Tests and coverage (≥85% for content-critical paths, 531+ tests passing)
> * CI/CD consistency (serelo naming, GitHub Actions workflows, Jenkins pipelines)
> * Documentation minimalism (operational only)
>
> Deliver only:
>
> * **Actionable plans** with content-generation-specific context
> * **Checklists for immediate work** with OpenAI/POPIA/Paystack considerations
>
> No summaries, no overviews, no repetition.
> Checklists must be **deleted once confirmed done and ready for deploy.**
>
> Never guess. Never produce filler. Never skip verification.
> Work continues until the app is **verified, POPIA/GDPR-compliant, OpenAI-integrated, secure, and production-ready.**
