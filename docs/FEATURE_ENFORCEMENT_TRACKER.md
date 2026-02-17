# Feature Enforcement & Implementation Tracker

**Created**: 2026-02-17
**Architect**: GitHub Copilot
**Status**: In Progress

---

## Priority Legend
- **P0** — Revenue leakage / legal risk. Fix immediately.
- **P1** — Advertised feature with broken enforcement. Fix this sprint.
- **P2** — Feature gap impacting plan value. Schedule for next sprint.
- **P3** — Nice-to-have improvement. Backlog.

---

## Enforcement Fixes (Quick Wins)

### 1. WordPress Site Limit Not Enforced — P0
- **Status**: [x] Complete
- **Risk**: Any paid user can connect unlimited WordPress sites regardless of plan limit (Free=0, Starter=5, Pro=20, Business=10, Agency/Enterprise=unlimited).
- **Root Cause**: `get_max_wordpress_sites_for_plan()` exists in `billing.py` but is never called in the `create_wordpress_connection` endpoint.
- **Fix**: Add limit check at the top of `POST /wordpress/connections` in `backend/app/api/v1/wordpress.py`. Count existing connections for user, compare against plan limit.
- **Files**: `backend/app/api/v1/wordpress.py`
- **Test**: 29/29 tests passing (`test_plan_enforcement_p0.py`)
- **Completed**: `c1f3a3f` — 2026-02-17

### 2. Team Member Limit Not Enforced — P0
- **Status**: [x] Complete
- **Risk**: Organizations can invite unlimited members regardless of plan (Free=1, Starter=1, Pro=5, Business=10, Agency=20, Enterprise=unlimited).
- **Root Cause**: `get_max_users_for_plan()` exists in `billing.py` but `create_invitation` in `organization_service.py` never checks it.
- **Fix**: Added limit check in `invitations.py` `create_invitation()` endpoint — counts members + pending invitations against `get_max_users_for_plan()`. Also fixed `OrganizationService.__init__()` to accept optional `db` parameter.
- **Files**: `backend/app/api/v1/invitations.py`, `backend/app/services/organization_service.py`
- **Test**: 29/29 tests passing (`test_plan_enforcement_p0.py`)
- **Completed**: `c1f3a3f` — 2026-02-17

### 3. White-Label Export Access Too Narrow — P0
- **Status**: [x] Complete
- **Risk**: `has_white_label_access()` only returns `True` for PRO but Business/Agency/Enterprise also advertise and pay for white-label exports.
- **Root Cause**: Hardcoded `user_plan == PlanType.PRO` in `feature_utils.py`.
- **Fix**: Changed to `user_plan in (PlanType.PRO, PlanType.BUSINESS, PlanType.AGENCY, PlanType.ENTERPRISE)`.
- **Files**: `backend/app/core/feature_utils.py`
- **Test**: 6 white-label tests covering all 6 plan tiers (`test_plan_enforcement_p0.py`)
- **Completed**: `c1f3a3f` — 2026-02-17

---

## Feature Wording Fixes

### 4. Brand Voice Presets Mislabeled — P1
- **Status**: [x] Complete
- **Risk**: Plans advertise "1 / 3 / unlimited brand voice presets" implying user-created saved voices. Reality: 11 system presets (4 free, 7 advanced). No user-created brand voice feature exists.
- **What Exists**: `VoicePreset` enum in `backend/app/core/voices.py` with 11 presets. Plan gating controls which presets are accessible (FREE=4 basic, STARTER+=all 11).
- **Fix**: Reworded plan features: FREE → "4 voice styles", STARTER+ → "All 11 voice styles". 16 replacements across 3 files. Added 3 wording validation tests.
- **Files**: `backend/app/models/billing.py`, `backend/setup_pricing.py`, `backend/seed_plans.py`, `backend/tests/test_plan_enforcement_p0.py`
- **Test**: 32/32 tests passing (`test_plan_enforcement_p0.py` — 29 P0 + 3 wording)
- **Completed**: `97bd378` — 2026-02-17

---

## Frontend Gaps

### 5. Analytics Dashboard Disconnected — P2
- **Status**: [x] Complete
- **Risk**: Backend `/analytics/usage` returns real quota/usage data (30-day history, projections, fair-use status). Frontend shows client-side audit logs instead — completely disconnected.
- **What Exists**: Backend: `backend/app/api/v1/analytics.py` (3 endpoints). Frontend: `AnalyticsDashboard.tsx` shows in-app event logs, not API data.
- **Fix**: Complete rewrite of `AnalyticsDashboard.tsx` — now calls `GET /api/v1/analytics/usage` and renders 3 tabs: Overview (quota gauges, projections), 30-Day History (bar chart), Fair Use (status, percentile, multiplier). New typed API client `usageAnalyticsService.ts`. Loading skeleton, error state with retry, refresh button.
- **Files**: `frontend/src/components/AnalyticsDashboard.tsx`, `frontend/src/services/usageAnalyticsService.ts`, `frontend/src/pages/AnalyticsPage.tsx`
- **Completed**: `97bd378` — 2026-02-17

---

## Scaffolded / Phase 2 Work (Not blocking go-live)

### 6. Client Management Frontend — P3
- **Status**: [ ] Not Started
- **What Exists**: Full CRUD API in `backend/app/api/v1/white_label.py` (create, list, update, delete clients). No frontend UI.
- **Scope**: Build Agency-tier client management page.

### 7. Workspace Isolation — P3
- **Status**: [ ] Not Started
- **What Exists**: `isolated_workspace` flag stored on Client model. No query filtering enforces it.
- **Scope**: Add client_id scoping to post/project queries when workspace isolation is enabled.

### 8. White-Label Branding Frontend — P3
- **Status**: [ ] Not Started
- **What Exists**: API stores logo, colors, custom CSS, favicon. No frontend for configuration or rendering.
- **Scope**: Build branding configuration page + apply branding CSS.

### 9. Custom Domain Routing — P3
- **Status**: [ ] Not Started
- **What Exists**: API stores domain string in DB. No reverse proxy / SSL / domain middleware.
- **Scope**: Requires infrastructure (nginx conf, SSL certs). Major effort.

### 10. Support Ticket System — P3
- **Status**: [ ] Not Started
- **What Exists**: `mailto:` link only. No ticket system, no priority routing.
- **Scope**: Integrate Intercom/Zendesk or build simple ticket form.

---

## Completed

| # | Item | Commit | Date |
|---|------|--------|------|
| — | Ghost features removed from billing plans | `180bbc3` | 2026-02-17 |
| — | Template limits enforced per plan | `180bbc3` | 2026-02-17 |
| — | Template persistence bug fixed (isDeleted query) | `f9226ab` (prior) | 2026-02-17 |
| 1 | WordPress site limit enforced | `c1f3a3f` | 2026-02-17 |
| 2 | Team member limit enforced | `c1f3a3f` | 2026-02-17 |
| 3 | White-label access fixed for PRO+ | `c1f3a3f` | 2026-02-17 |
| 4 | Brand voice presets reworded to voice styles | `97bd378` | 2026-02-17 |
| 5 | Analytics dashboard wired to backend API | `97bd378` | 2026-02-17 |
