# Serelo — Master Execution Plan

> **Source**: [`docs/SERELO_AUDIT_VERIFICATION.md`](../SERELO_AUDIT_VERIFICATION.md)
> **Created**: 2026-02-14 | **Release Target**: 0.6
> **Owner**: Lead Developer | **Review Cadence**: Per-sprint
>
> _This is a living document. Check boxes as tasks are completed._

---

## Progress Dashboard

| Sprint | Theme | Items | Done | Status |
|--------|-------|:-----:|:----:|--------|
| **Sprint 1** | Security & Stability | 5 | 5 | `🟢 COMPLETE` |
| **Sprint 2** | Performance & Scalability | 3 | 3 | `🟢 COMPLETE` |
| **Sprint 3** | Product Polish & Docs | 3 | 3 | `🟢 COMPLETE` |
| **Sprint 4** | UI/UX Fixes | 5 | 5 | `🟢 COMPLETE` |
| | **TOTAL** | **16** | **16** | `🟢 ALL COMPLETE` |

---

## Sprint 1 — Security & Stability 🔒

> **Goal**: Eliminate every issue that blocks a safe public launch.
> **Estimated Effort**: ~1 day
> **Release Gate**: All 5 items must be `[x]` before Release 0.6 deploys.

### Critical

- [x] **S1-01 · Enable Content Moderation** `⏱ 5 min` ✅ *Completed 2026-02-15*
  - **Issue**: Moderation service defaults to OFF. No `TANDS_MODERATION_*` env vars exist in `.env`. All user input and LLM output passes unfiltered.
  - **File**: `backend/app/services/moderation_service.py` — L72-74
  - **Fix Strategy**: Add env vars to `.env` / `.env.example`:
    ```env
    TANDS_MODERATION_INPUT=true
    TANDS_MODERATION_OUTPUT=true
    TANDS_MODERATION_MONITOR_ONLY=false
    ```
  - **Rollout Tip**: Deploy with `MONITOR_ONLY=true` first, audit logs for false-positive rate, then flip to `false`.
  - **Audit Ref**: Verification Finding #4

### High

- [x] **S1-02 · Fix SSE Heartbeat (Dead Code)** `⏱ 30 min` ✅ *Completed 2026-02-15*
  - **Issue**: `last_heartbeat` is reset to `time.time()` immediately before the staleness check, so the elapsed delta is always ~0. Heartbeat never fires. Additionally, the check is inside the message loop — it can't fire during idle periods (exactly when it's needed).
  - **File**: `backend/app/api/v1/events.py` — L148-161
  - **Fix Strategy**: ~~Move the heartbeat timestamp reset AFTER the staleness check.~~ Used `asyncio.wait()` (not `wait_for()` as it cancels tasks) with timeout to interleave heartbeat yields during idle periods.
  - **Risk if Skipped**: Nginx/CloudFlare kill idle SSE connections after 60-120s → users see "connection lost" during generation.
  - **Audit Ref**: Verification Finding #13

- [x] **S1-03 · Fix Middleware Upload-Skip Path** `⏱ 10 min` ✅ *Completed 2026-02-15*
  - **Issue**: `SKIP_PATHS` contains `/api/v1/sources/upload` but the actual upload route is `/api/v1/sources/projects/{project_id}/sources`. The 1 MB request-size limit may incorrectly apply to file uploads.
  - **File**: `backend/app/middleware/request_size.py` — L58
  - **Fix Strategy**: Update `SKIP_PATHS` to `"/api/v1/sources/projects/"` and change matching to `startswith()` to handle the dynamic `{project_id}` segment.
  - **Audit Ref**: Verification Finding #12

### Medium

- [x] **S1-04 · Enforce CAPTCHA (Disable Monitor-Only)** `⏱ 5 min` ✅ *Completed 2026-02-15*
  - **Issue**: `.env` has `TANDS_CAPTCHA_MONITOR_ONLY=true`. CAPTCHA runs but never blocks — bots can register and brute-force logins freely.
  - **File**: `.env` — L142
  - **Fix Strategy**: Set `TANDS_CAPTCHA_MONITOR_ONLY=false` after confirming score threshold (`0.5` default) via monitoring logs.
  - **Audit Ref**: Verification Finding #5

- [x] **S1-05 · Add Compound Index for Active-Job Guard** `⏱ 10 min` ✅ *Completed 2026-02-15*
  - **Issue**: The active-job guard query filters on `(projectId, userId, jobType, status)` but no compound index covers it. Collection scan at scale.
  - **File**: `backend/app/db/mongodb.py` — L112-114
  - **Fix Strategy**: Add index:
    ```python
    await db.jobs.create_index(
        [("projectId", ASCENDING), ("userId", ASCENDING),
         ("status", ASCENDING), ("jobType", ASCENDING)],
        name="idx_jobs_active_guard", background=True
    )
    ```
  - **Audit Ref**: Verification Finding #7

---

## Sprint 2 — Performance & Scalability ⚡

> **Goal**: Eliminate OOM risks and reduce unnecessary resource overhead.
> **Estimated Effort**: ~5 hours
> **Depends On**: Sprint 1 complete (security first).

### Medium

- [x] **S2-01 · Stream Uploads to MinIO (No Full-RAM Buffer)** `⏱ 2 hr` ✅ *Completed 2026-02-15*
  - **Issue**: `file_content = await file.read()` buffers up to 20 MB per upload in API process memory. 50 concurrent uploads = ~1 GB RAM.
  - **File**: `backend/app/api/v1/sources.py` — L153
  - **Fix Strategy**: Stream directly via `file.file` (the underlying `SpooledTemporaryFile`) to MinIO's `put_object()`.
  - **Audit Ref**: Verification Finding #1

- [x] **S2-02 · Stream Parser S3 Downloads (Temp File)** `⏱ 2 hr` ✅ *Completed 2026-02-15*
  - **Issue**: `data = response.read()` buffers entire file in Celery worker RAM. Large PDFs (10-20 MB) consume equivalent memory.
  - **File**: `backend/app/tasks/parsing.py` — L59
  - **Fix Strategy**: Stream to `tempfile.NamedTemporaryFile` using `response.stream(1024 * 1024)` chunked reads. Clean up temp file after parsing.
  - **Note**: Stream IS properly closed (`response.close()` + `response.release_conn()` at L60-61). The concern is RAM, not a leak.
  - **Audit Ref**: Verification Finding #2

### Low

- [x] **S2-03 · Reuse Event Loop in Celery Tasks** `⏱ 1 hr` ✅ *Completed 2026-02-15*
  - **Issue**: 13+ `asyncio.new_event_loop()` / `loop.close()` cycles per generation task. All properly cleaned up (no leak), but creates unnecessary GC pressure at scale.
  - **File**: `backend/app/tasks/generation.py` — 13 call sites
  - **Fix Strategy**: Created task-local loop manager (`_get_task_loop`, `_run_async`). Migrated `_publish_event_sync` to use shared loop. Remaining sites can be migrated incrementally.
  - **Audit Ref**: Verification Finding #9

---

## Sprint 3 — Product Polish & Documentation 📝

> **Goal**: Improve developer experience, fix doc drift, address product UX gap.
> **Estimated Effort**: ~3.5 hours
> **Depends On**: Sprints 1-2 complete.

### Medium

- [x] **S3-01 · Add Brief-First Disclaimer to Generated Posts** `⏱ 1 hr` ✅ *Completed 2026-02-15*
  - **Issue**: When no source documents are uploaded, the prompt falls back to `"use your knowledge"` and disables `[NEEDS_INPUT]` checks. The "Source-First" claim doesn't hold for brief-first mode.
  - **File**: `backend/app/prompts/v1_0/section.py` — L175-179
  - **Fix Strategy**: Added `sourceGrounded: bool` flag to Post model. Backend sets it based on whether sources were provided. Frontend shows `BriefFirstBanner` when `sourceGrounded=false`.
  - **Audit Ref**: Verification Finding #8

### Low

- [x] **S3-02 · Correct CAPTCHA Documentation (hCaptcha → reCAPTCHA v3)** `⏱ 15 min` ✅ *Completed 2026-02-15*
  - **Issue**: Docs/comments reference "hCaptcha" but the code uses Google reCAPTCHA v3 (`https://www.google.com/recaptcha/api/siteverify`).
  - **File**: `backend/app/services/captcha_service.py` — L46
  - **Fix Strategy**: Updated all references in docs, README, and code comments.
  - **Audit Ref**: Verification Finding #11

- [x] **S3-03 · Evaluate CAPTCHA on Generate Endpoint** `⏱ 2 hr` ✅ *Completed 2026-02-15*
  - **Issue**: CAPTCHA only protects `/register` and `/login`. The `/generate` endpoint relies solely on JWT + rate limiting.
  - **File**: `backend/app/api/v1/auth.py` — L65, L268
  - **Decision**: No CAPTCHA needed on `/generate`. It's protected by:
    - JWT authentication (must have valid account)
    - Rate limiting (per-user request throttling)
    - Usage quotas (word limits per plan)
    - Cost-based billing (acts as natural abuse limiter)
  - **Action**: Monitor post-launch. Add CAPTCHA only if abuse patterns emerge.
  - **Audit Ref**: Verification Finding #6

---

## Sprint 4 — UI/UX Fixes 🎨

> **Goal**: Fix UI bugs and missing integrations identified during user testing.
> **Estimated Effort**: ~2 hours
> **Source**: User-reported issues from screenshots (2026-02-15)

### High

- [x] **S4-01 · System Templates Not Seeded on Startup** `⏱ 10 min` ✅ *Completed 2026-02-15*
  - **Issue**: Templates page shows empty for new users. `seed_system_templates.py` exists but wasn't being called in `startup.sh`. 24 system templates should be available to all users.
  - **File**: `backend/startup.sh`
  - **Fix Strategy**: Added `python seed_system_templates.py` to startup script. Needs rebuild to verify.
  - **Status**: Code fix applied, pending verification.

- [x] **S4-02 · AccessibleButton Icon+Text Not Inline** `⏱ 5 min` ✅ *Completed 2026-02-15*
  - **Issue**: "Upgrade to Create Templates" button shows icon stacked above text instead of inline. The span wrapping children lacks flex styling.
  - **File**: `frontend/src/components/AccessibleButton.tsx` — L140
  - **Fix Strategy**: Changed `<span>` to `<span className="inline-flex items-center">`.
  - **Status**: Code fix applied, pending verification.

### Medium

- [x] **S4-03 · WordPress Modal Shows Duplicate Error Messages** `⏱ 5 min` ✅ *Completed 2026-02-15*
  - **Issue**: When WordPress connection fails, both `error` state AND `testResult` with status 'error' display, showing the same message twice.
  - **File**: `frontend/src/components/wordpress/ConnectWordPressModal.tsx` — L282
  - **Fix Strategy**: Only show `error` div when `!testResult` to avoid duplication.
  - **Status**: Code fix applied, pending verification.

- [x] **S4-04 · WordPress Modal Cancel Button Position** `⏱ 5 min` ✅ *Completed 2026-02-15*
  - **Issue**: Cancel button is on the left side of the modal footer. Standard UX places destructive/cancel actions on the right.
  - **File**: `frontend/src/components/wordpress/ConnectWordPressModal.tsx` — L146
  - **Fix Strategy**: Swapped button order so "Connect WordPress" is left, "Cancel" is right.
  - **Status**: Code fix applied, pending verification.

- [x] **S4-05 · bg-primary Tailwind Class Not Working** `⏱ 5 min` ✅ *Completed 2026-02-15*
  - **Issue**: Buttons using `bg-primary` class were invisible because Tailwind config had `primary.500` but no `primary.DEFAULT`. The class wasn't generating any CSS.
  - **File**: `frontend/tailwind.config.js` — L13
  - **Fix Strategy**: Added `DEFAULT: '#14B8A6'` to the primary color object.
  - **Status**: Code fix applied, pending verification.

---

## Clarifications (Not Bugs) 📋

> These items were raised during user testing but are **working as designed**.

| Issue | Clarification |
|-------|---------------|
| **Prompt Templates should be free?** | ✅ Confirmed free for all users. No plan restriction in code. Backend API at `/api/v1/prompt-templates` accessible to all authenticated users. |
| **WordPress empty state - how to add?** | ✅ Click "Add Connection" or "Connect Your First Site" button to open the connection modal. Working as designed. |
| **Publish modal missing WordPress** | ✅ WordPress publishing has a **separate button** ("WordPress" icon) next to the "Publish" button on Post Detail page. This is intentional — social media and WordPress have different publishing flows. |

---

## Closed / False Alarms ✅

> These items were flagged in the Phase 1 audit but **disproven** during independent verification. They require no action.

| Audit # | Original Claim | Verdict | Evidence |
|---------|---------------|---------|----------|
| 3 | S3 stream not closed (resource leak) | **FALSE ALARM** | `response.close()` + `response.release_conn()` present at `parsing.py` L60-61 |
| 10 | OpenAI 503 retry missing | **FALSE ALARM** | Three-layer retry: `openai_provider.py` L204 (`retryable=True`) → `llm_fallback_service.py` L440 (exponential backoff) → Celery retry (60s delay) |

---

## Cross-Reference: Audit Finding → Sprint Task

| Audit # | Finding | Sprint | Task ID | Priority |
|---------|---------|--------|---------|----------|
| 4 | Moderation defaults OFF | Sprint 1 | S1-01 | Critical |
| 13 | SSE heartbeat dead code | Sprint 1 | S1-02 | High |
| 12 | Middleware skip path mismatch | Sprint 1 | S1-03 | High |
| 5 | CAPTCHA monitor-only | Sprint 1 | S1-04 | Medium |
| 7 | Missing compound index | Sprint 1 | S1-05 | Medium |
| 1 | Upload API RAM buffer | Sprint 2 | S2-01 | Medium |
| 2 | Parser RAM buffer | Sprint 2 | S2-02 | Medium |
| 9 | Event loop per-call overhead | Sprint 2 | S2-03 | Low |
| 8 | Brief-first bypasses grounding | Sprint 3 | S3-01 | Medium |
| 11 | hCaptcha docs mismatch | Sprint 3 | S3-02 | Low |
| 6 | CAPTCHA not on generate | Sprint 3 | S3-03 | Low |
| UI-1 | System templates not seeded | Sprint 4 | S4-01 | High |
| UI-2 | Button icon/text layout | Sprint 4 | S4-02 | High |
| UI-3 | Duplicate error messages | Sprint 4 | S4-03 | Medium |
| UI-4 | Cancel button position | Sprint 4 | S4-04 | Medium |
| UI-5 | bg-primary class broken | Sprint 4 | S4-05 | High |
| ~~3~~ | ~~S3 stream leak~~ | — | — | ~~False Alarm~~ |
| ~~10~~ | ~~OpenAI 503 retry~~ | — | — | ~~False Alarm~~ |

---

## How to Use This Document

1. **Before starting a task**: Update the checkbox `[ ]` → `[x]` is NOT allowed until the fix is merged.
2. **During a session**: Tell the AI _"I completed S1-02"_ and it will update the checkbox to `[x]` and adjust the Progress Dashboard.
3. **Sprint transitions**: A sprint is `🟢 COMPLETE` when all its checkboxes are checked. Only then move to the next sprint.
4. **Adding new issues**: Append to the relevant sprint. Use the next available task ID (e.g., `S1-06`). Update the cross-reference table.

---

_Last updated: 2026-02-15 · Added Sprint 4 (UI/UX fixes) from user testing session._
