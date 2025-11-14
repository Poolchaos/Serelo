# Test Failures to Fix

**Priority:** P2 - Fix after completing all missing features
**Date Identified:** November 14, 2025
**Test Run:** 1055 passed, 71 failed, 84 skipped, 276 errors

---

## Critical Test Failures

### Registration Tests (276 errors + 71 failures)
**Root Cause:** Missing `accepted_terms` field in registration requests

**Affected Test Files:**
- `test_projects.py` - All project creation tests failing (422 instead of 201)
- `test_export.py` - All export tests failing
- `test_generation.py` - All generation tests failing
- `test_link_library.py` - All link library tests failing
- `test_magic_edit.py` - All magic edit tests failing
- `test_parsing.py` - Document parsing tests failing
- `test_post_management.py` - Post management tests failing
- `test_scheduled_*.py` - All scheduled post tests failing
- `test_seo_analysis.py` - SEO analysis tests failing
- `test_session_integration.py` - Session tests failing
- `test_social_oauth.py` - OAuth tests failing
- `test_sources.py` - Source upload tests failing
- `test_subscription_*.py` - Subscription tests failing
- `test_user_profile.py` - Profile tests failing

**Error Pattern:**
```
Exception: Registration failed: 422 - {"detail":[{"type":"missing","loc":["body","accepted_terms"]...
```

**Fix Required:**
1. Update test registration helper to include `accepted_terms` field
2. Re-run all affected tests to verify fixes
3. Ensure no other registration-related fields are missing

---

## Test Infrastructure Issues

### Playwright E2E Tests
**Issue:** `ModuleNotFoundError: No module named 'playwright'`
**File:** `tests/test_e2e_magic_edit_billing.py`
**Fix:** Install Playwright in Docker container or skip E2E tests in unit test runs

---

## Action Plan (Post-Feature Development)

1. **Fix registration helper function** - Add `accepted_terms: true` to all test user registrations
2. **Run full test suite** - Verify all tests pass after fix
3. **Add missing test coverage** for new features:
   - Image placeholder for blogs (channel validation removed)
   - Generation config storage (all fields present)
4. **Document test conventions** - Ensure future features include tests from start

---

## Test Coverage Goals

**Current:** 1055 passing tests (before registration fix)
**Target:** 100% pass rate for all non-E2E tests
**Critical Coverage:** ≥85% for MVP-critical paths (per project rules)

---

## Notes

- Most failures are test infrastructure issues, not production code bugs
- Registration field issue affects test setup, not actual endpoints
- Real test failures (if any) will be visible after fixing registration helper
- No regressions detected in passing tests from recent changes
