# Gap Analysis - Missing Features & Tests Only

**Date:** November 10, 2025
**Scope:** Backend unit tests, E2E tests
**Focus:** Gaps only - no documentation of working features

---

## 🔴 CRITICAL GAPS

### 1. OAuth Authentication - No Backend Tests
**Impact:** OAuth providers (Google/GitHub/Microsoft) have zero backend test coverage
**Risk:** OAuth vulnerabilities, PKCE failures, account linking bugs could go undetected

**Missing Tests:**
- OAuth callback handling (code exchange)
- State parameter validation
- PKCE verification
- Account linking scenarios (new user, existing user, conflict)
- Token encryption/decryption
- Provider-specific error handling
- OAuth session expiry

**Affected Files:**
- `backend/app/services/auth_oauth_service.py` - 0 tests
- `backend/app/api/v1/oauth.py` - 0 tests

---

### 2. Email Verification - No Backend Tests
**Impact:** Email verification flow (registration requirement) has zero backend test coverage
**Risk:** Users could bypass verification, expired tokens accepted, resend abuse

**Missing Tests:**
- Token generation uniqueness
- Token expiration (1-hour limit)
- Verification endpoint success/failure cases
- Already-verified user handling
- Resend rate limiting
- Invalid/expired token rejection
- Email sending failure handling

**Files Without Tests:**
- Verification endpoints in `backend/app/api/v1/auth.py` (lines 613-736)
- Token generation in `backend/app/services/email_service.py`

---

### 3. Account Lockout - No Backend Tests
**Impact:** Account lockout after 5 failed logins has zero backend test coverage
**Risk:** Lockout bypass, incorrect duration, Redis failures, incorrect attempt counting

**Missing Tests:**
- 5 failed attempts → 15-minute lockout
- Exponential backoff (15min → 30min → 60min → 4hr)
- Correct password blocked during lockout
- Lockout expiration and reset
- Redis failure fallback (fail-open)
- Attempt counter reset after successful login
- IP-based tracking

**File Without Tests:**
- `backend/app/services/account_lockout_service.py` - 0 tests

---

## 🟠 HIGH PRIORITY GAPS

### 4. Social Publishing OAuth - No Backend Tests
**Impact:** Facebook/LinkedIn OAuth for social accounts has zero backend test coverage
**Risk:** Token encryption failures, expired token handling, account verification bugs

**Missing Tests:**
- Facebook/LinkedIn OAuth flows
- Token encryption (Fernet) success/failure
- Token decryption for publishing
- Token expiration detection
- Account unlinking
- Multi-account handling

**File Without Tests:**
- Social account OAuth in `backend/app/api/v1/social_accounts.py`

---

### 5. Password Validation - Incomplete Tests
**Impact:** NIST 800-63B compliance not fully tested
**Risk:** Weak passwords accepted, blocklist bypass

**Missing Tests:**
- All 10,000 common passwords blocked
- Sequential character detection (1234, abcd)
- Repeated character detection (aaaa)
- Email substring blocking
- Strength scoring accuracy (0-100)
- Minimum 12 characters enforcement (not 8)

**Existing:** Basic password hashing test only

---

### 6. Content Generation Pipeline - Incomplete E2E Tests
**Impact:** 3-stage pipeline (Outline → Draft → Metadata) has basic E2E only
**Risk:** [NEEDS_INPUT] detection failures, source grounding issues, quality gate bypass

**Missing E2E Tests:**
- Generation with [NEEDS_INPUT] placeholders
- Source grounding validation
- Quality gate enforcement
- Concurrent generation limits
- Celery task failure handling
- SSE progress updates
- Generation cancellation

**Existing:** Basic happy path in `frontend/e2e/post-generation.spec.ts`

---

### 7. Scheduled Publishing - Missing Update Tests
**Impact:** Post scheduling updates not fully tested (time changes, account changes)
**Risk:** Schedule conflicts, timezone bugs, past-date acceptance

**Missing Tests:**
- Rescheduling to past time (should fail)
- Changing accounts on scheduled post
- Timezone handling
- Schedule conflicts (same account, same time)
- Bulk schedule updates

**Existing:** Basic create/list/cancel tests only

---

## 🟡 MEDIUM PRIORITY GAPS

### 8. File Upload - Missing Edge Cases
**Impact:** Source file upload edge cases not tested
**Risk:** Malformed files crash parser, concurrent uploads conflict, quota bypass

**Missing Tests:**
- Malformed PDF/DOCX parsing
- Concurrent uploads to same project
- File size exactly at limit (5MB)
- Filename with special characters
- Duplicate filename handling
- Storage (MinIO) failure handling

---

### 9. Subscription Webhooks - Incomplete Coverage
**Impact:** Paystack webhook edge cases not fully tested
**Risk:** Double-processing, missing events, signature validation bypass

**Missing Tests:**
- Invalid signature rejection
- Duplicate webhook delivery
- Out-of-order webhook events
- Unknown event types
- Webhook retry logic
- Subscription.disabled event handling

---

### 10. CAPTCHA - Missing Fail-Open Tests
**Impact:** CAPTCHA fail-open policy not thoroughly tested
**Risk:** Users blocked incorrectly during outages

**Missing Tests:**
- hCaptcha API timeout (should allow)
- hCaptcha DNS failure (should allow)
- Invalid hCaptcha response format (should allow)
- Monitor-only mode logging

**Existing:** Basic verification tests only

---

### 11. Quota Management - Missing Refund Edge Cases
**Impact:** Quota refund edge cases not tested
**Risk:** Incorrect refunds, double-refunds, negative quotas

**Missing Tests:**
- Refund amount > original deduction
- Refund without prior deduction
- Multiple refunds for same post
- Refund after subscription change
- Refund to expired subscription

---

### 12. Audit Logging - Missing Query Tests
**Impact:** Audit log queries not tested
**Risk:** Compliance violations, missing events, incorrect TTL

**Missing Tests:**
- Query by date range
- Query by action type filtering
- Query pagination correctness
- TTL enforcement (90-day deletion)
- Index performance
- High-volume logging (stress test)

---

## 🟢 LOW PRIORITY GAPS

### 13. Rate Limiting - Test Mode Only
**Impact:** Rate limits disabled in tests (TESTING=1 flag)
**Risk:** Rate limit logic never tested in backend

**Missing Tests:**
- Actual rate limit enforcement (10 req/min login)
- Redis storage correctness
- Rate limit header presence (X-RateLimit-Remaining)
- Multiple IPs same account

**Existing:** Configuration tests only (6 tests)

---

### 14. Magic Edit - Basic E2E Only
**Impact:** Magic Edit workflow has minimal E2E coverage
**Risk:** Selection edge cases, regeneration bugs, billing issues

**Missing E2E Tests:**
- Empty text selection
- Multi-paragraph selection
- Regeneration without accepting
- Magic Edit quota enforcement
- Concurrent edit requests

**Existing:** 2 basic E2E tests in `backend/tests/test_e2e_magic_edit_billing.py`

---

### 15. Content Templates - Missing E2E Tests
**Impact:** Custom template creation/usage has no E2E coverage
**Risk:** Template CRUD bugs, variable substitution failures

**Missing E2E Tests:**
- Create custom template
- Use template in generation
- Template variable substitution
- System template usage
- Template quota limits (STARTER: 3 custom)

**Existing:** Backend unit tests exist, no E2E

---

## Summary Statistics

| Category | Total Gaps | Critical | High | Medium | Low |
|----------|-----------|----------|------|--------|-----|
| **Backend Unit Tests** | 8 | 3 | 2 | 2 | 1 |
| **E2E Tests** | 4 | 0 | 1 | 2 | 1 |
| **Integration Tests** | 3 | 0 | 2 | 1 | 0 |
| **TOTAL** | **15** | **3** | **5** | **5** | **2** |

---

## Recommended Next Steps

1. **Immediate (Week 1):** Close critical gaps
   - Add OAuth backend tests (30 tests)
   - Add email verification tests (15 tests)
   - Add account lockout tests (12 tests)

2. **Short-term (Week 2-3):** Close high-priority gaps
   - Add social publishing OAuth tests (20 tests)
   - Add password validation tests (15 tests)
   - Add generation pipeline E2E tests (10 tests)
   - Add scheduling update tests (8 tests)

3. **Medium-term (Month 2):** Close medium-priority gaps
   - Add file upload edge case tests
   - Add webhook edge case tests
   - Add CAPTCHA fail-open tests
   - Add quota refund edge case tests
   - Add audit logging query tests

4. **Long-term (Month 3):** Close low-priority gaps
   - Add rate limiting enforcement tests
   - Add Magic Edit E2E tests
   - Add content templates E2E tests

---

**Total Estimated Effort:** ~120 hours (3 weeks full-time)
**Highest Risk Areas:** OAuth (no tests), Email Verification (no tests), Account Lockout (no tests)

---

## How to run locally & run tests (short)

Note: in this workspace we run the frontend locally with the dev server and the backend inside local Docker. Tests that exercise the backend must run against the dockerized backend or inside the API container.

- Start frontend (dev):

```powershell
cd frontend
npm install   # once, if dependencies not installed
npm run dev
```

- Start backend (docker):

```powershell
# Start the full local stack (recommended)
docker-compose up -d

# Or start only the API container if you prefer
docker-compose up -d serelo_api
```

- Run backend tests (execute pytest inside the API container):

```powershell
# Run the whole backend test suite inside the running API container
docker-compose exec serelo_api pytest -q

# Run a focused test file (example: OAuth tests)
docker-compose exec serelo_api pytest -q backend/tests/test_oauth.py
```

- Run frontend E2E tests (Playwright):

```powershell
# Ensure frontend dev server is running (npm run dev)
# Then run Playwright tests from the frontend folder
cd frontend
npx playwright test
```

Notes:
- Many backend tests assume services (MongoDB, Redis, MinIO) are available via docker-compose and that the `serelo_api` service is the container name - adjust if your compose defines a different service name.
- CI/automation should run backend tests inside a container or use a test harness that brings up the dependent services; do not rely on running the backend directly on the host.

