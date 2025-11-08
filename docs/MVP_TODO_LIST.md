# MVP Production Readiness - TODO List

**Priority Order:** P0 (Critical) → P1 (High) → P2 (Medium)
**Execution:** Sequential within priority levels, parallel across priority levels where possible

---

## 🔴 P0: CRITICAL PATH - Test Stabilization (MUST COMPLETE FIRST)

### Backend Tests (30 minutes)
- [ ] **T1.1** Fix Magic Edit test async/await issues
  - File: `backend/tests/test_magic_edit.py`
  - Lines: 35, 65, 158, 265, 311, 354, 398, 431, 484
  - Change: Add `await` before all `authenticated_client.post()` calls
  - Validation: `docker-compose exec api pytest tests/test_magic_edit.py -v`
  - Expected: 14/14 passing

- [ ] **T1.2** Verify OpenAI mock import paths (if tests still fail)
  - Check: `backend/app/api/v1/posts.py` OpenAI import location
  - Update: Mock path in test file to match actual import
  - Validation: All mocked tests pass

### Frontend E2E Tests (4-6 hours)
- [ ] **T2.1** Fix auth utility timing issues
  - File: `frontend/e2e/utils/auth.ts`
  - Replace: `waitForTimeout()` → `waitForSelector()` / `waitForURL()`
  - Lines: ~18, ~84
  - Add: Network idle waits after navigation

- [ ] **T2.2** Fix auth spec timing issues
  - File: `frontend/e2e/auth.spec.ts`
  - Replace: `waitForTimeout()` → deterministic waits
  - Increase: Browser-specific timeouts (15s for non-Chromium)

- [ ] **T2.3** Run cross-browser validation
  - Command: `npx playwright test auth.spec.ts --project=chromium --project=firefox --project=webkit`
  - Expected: >95% pass rate on all browsers
  - Fix: Any remaining timing issues

- [ ] **T2.4** Run mobile browser validation
  - Command: `npx playwright test auth.spec.ts --project=mobile-chrome --project=mobile-safari`
  - Expected: >95% pass rate
  - Fix: Any mobile-specific issues

---

## 🟠 P0: CRITICAL - Backend Core Completeness (Parallel Track 1)

### CRUD Operations (3 hours total)
- [ ] **B1.1** Implement Project UPDATE endpoint
  - File: `backend/app/api/v1/projects.py`
  - Add: `@router.put("/{project_id}")`
  - Schema: Create `ProjectUpdateRequest` in `backend/app/schemas/project.py`
  - Logic: Validate ownership, update name/description, update timestamp
  - Return: 404 for not found/unauthorized (not 403)

- [ ] **B1.2** Write Project UPDATE tests
  - File: `backend/tests/test_projects.py`
  - Tests: update_name, update_description, update_both, unauthorized, invalid_id
  - Validation: All tests passing

- [ ] **B1.3** Implement Source UPDATE endpoint
  - File: `backend/app/api/v1/sources.py`
  - Add: `@router.put("/{source_id}")`
  - Schema: Create `SourceUpdateRequest` in `backend/app/schemas/source.py`
  - Logic: Allow updating filename/metadata (not file content)
  - Immutable: s3Key, fileType, fileSize

- [ ] **B1.4** Write Source UPDATE tests
  - File: `backend/tests/test_sources.py`
  - Tests: update_filename, update_metadata, unauthorized, immutable_fields
  - Validation: All tests passing

### Payment Gateway Configuration (2 hours)
- [ ] **B2.1** Add Paystack env vars to config
  - File: `backend/app/core/config.py`
  - Add: `PAYSTACK_PLAN_STARTER`, `PAYSTACK_PLAN_PRO`, `PAYSTACK_PLAN_BUSINESS`, `PAYSTACK_PLAN_ENTERPRISE`
  - Type: All strings, default empty

- [ ] **B2.2** Refactor billing to use env vars
  - File: `backend/app/models/billing.py`
  - Replace: Hardcoded plan codes → `settings.PAYSTACK_PLAN_*`
  - Import: `from app.core.config import settings`
  - Lines: ~178, ~200, ~222, ~244

- [ ] **B2.3** Update .env.example
  - File: `backend/.env.example`
  - Add: All Paystack plan code variables with example values
  - Document: TEST vs LIVE plan code format

- [ ] **B2.4** Validate payment configuration
  - Test: Create subscription with test plan code
  - Verify: No hardcoded credentials in code
  - Check: All plans read from environment

### Admin Role Protection (1 hour)
- [ ] **B3.1** Implement role check decorator
  - File: `backend/app/api/dependencies/auth.py` (create if not exists)
  - Function: `require_admin_role(current_user: dict)`
  - Logic: Check `current_user.get("role") == "admin"`
  - Raise: HTTPException 403 if not admin

- [ ] **B3.2** Replace TODO in admin_bulk.py
  - File: `backend/app/api/v1/admin_bulk.py`
  - Line: 31
  - Replace: `# TODO: Add actual admin role check` → `Depends(require_admin_role)`

- [ ] **B3.3** Replace TODO in incidents.py
  - File: `backend/app/api/v1/incidents.py`
  - Line: 39
  - Replace: `# TODO: Add actual admin role check` → `Depends(require_admin_role)`

- [ ] **B3.4** Write role protection tests
  - Test: Non-admin user gets 403
  - Test: Admin user can access
  - Test: Unauthenticated user gets 401

---

## 🟠 P0: CRITICAL - Frontend Core Completeness (Parallel Track 2)

### Legal Routes (30 minutes)
- [ ] **F1.1** Add legal routes to App.tsx
  - File: `frontend/src/App.tsx`
  - Verify: Imports already exist (TermsOfServicePage, PrivacyPolicyPage, CookiePolicyPage)
  - Add: Three routes in public section:
    - `<Route path="/legal/terms" element={<TermsOfServicePage />} />`
    - `<Route path="/legal/privacy" element={<PrivacyPolicyPage />} />`
    - `<Route path="/legal/cookies" element={<CookiePolicyPage />} />`

- [ ] **F1.2** Validate legal routes
  - Navigate: `/legal/terms` → page renders
  - Navigate: `/legal/privacy` → page renders
  - Navigate: `/legal/cookies` → page renders
  - Test: Footer links work correctly

### ToS Acceptance Validation (15 minutes)
- [ ] **F2.1** Verify ToS checkbox exists
  - File: `frontend/src/pages/RegisterPage.tsx`
  - Line: ~313
  - Confirm: Checkbox exists and is marked required

- [ ] **F2.2** Add form validation for ToS
  - Logic: Prevent submission if checkbox not checked
  - Error: Display "You must accept the Terms of Service"
  - UI: Disable submit button until checked (optional enhancement)

- [ ] **F2.3** Test registration flow
  - Test: Cannot register without accepting ToS
  - Test: Can register after accepting ToS
  - Test: Error message displays correctly

### Account Deletion UI (2 hours)
- [ ] **F3.1** Create AccountDeletionSection component
  - File: `frontend/src/components/profile/AccountDeletionSection.tsx` (new)
  - UI: Danger zone styling (red border/background)
  - Button: "Delete My Account" (red)
  - Modal: Confirmation with "DELETE" text input

- [ ] **F3.2** Create ConfirmDeleteModal component
  - File: `frontend/src/components/profile/ConfirmDeleteModal.tsx` (new)
  - Input: Text field requiring "DELETE" to confirm
  - Buttons: Cancel (secondary) + Confirm (danger)
  - Warning: Clear messaging about permanence

- [ ] **F3.3** Add Account tab to ProfilePage
  - File: `frontend/src/pages/ProfilePage.tsx`
  - Add: New tab with label "Account"
  - Content: `<AccountDeletionSection />`

- [ ] **F3.4** Implement delete API call
  - Service: Add `deleteAccount()` to `frontend/src/services/userService.ts`
  - Endpoint: `DELETE /api/v1/users/me`
  - Success: Logout user and redirect to home
  - Error: Display toast notification

- [ ] **F3.5** Test account deletion flow
  - Test: Modal opens on button click
  - Test: Cannot confirm without typing "DELETE"
  - Test: Successful deletion logs out user
  - Test: Cancelled deletion closes modal

---

## 🟡 P1: HIGH - Testing Coverage

### E2E Post Generation Test (2 hours)
- [ ] **E1.1** Create post-generation-journey.spec.ts
  - File: `frontend/e2e/post-generation-journey.spec.ts` (new)
  - Flow: Login → Create Project → Generate Post → View Result
  - Mock: OpenAI API responses
  - Assertions: Post appears in list, content displays

- [ ] **E1.2** Implement happy path test
  - Steps: Complete user journey with valid inputs
  - Validation: All steps complete successfully
  - Data: Use test fixtures for consistent results

- [ ] **E1.3** Implement error handling tests
  - Test: Quota exceeded error
  - Test: API timeout error
  - Test: Invalid input validation
  - Validation: Error messages display correctly

- [ ] **E1.4** Run and validate
  - Command: `npx playwright test post-generation-journey.spec.ts`
  - Expected: All tests passing
  - Browsers: Chromium, Firefox, WebKit

### Mobile Accessibility Fixes (2 hours)
- [ ] **A1.1** Audit touch target sizes
  - Run: `npx playwright test accessibility.spec.ts --project=mobile-chrome`
  - Identify: All interactive elements <44x44px
  - Document: List of components to fix

- [ ] **A1.2** Update global button styles
  - File: `frontend/src/index.css`
  - Add: `min-height: 44px; min-width: 44px;` to all interactive elements
  - Apply: Adequate padding (12px+) for internal content

- [ ] **A1.3** Fix component-specific buttons
  - File: `frontend/src/components/common/Button.tsx`
  - Update: Ensure all variants meet 44px minimum
  - Test: Icon-only buttons especially

- [ ] **A1.4** Re-run accessibility tests
  - Command: `npx playwright test accessibility.spec.ts --project=mobile-chrome --project=mobile-safari`
  - Expected: Zero WCAG violations for touch targets
  - Fix: Any remaining issues

---

## 🟡 P1: HIGH - Production Configuration

### Environment Configuration (1 hour)
- [ ] **C1.1** Document all environment variables
  - File: `backend/.env.example`
  - Include: All Paystack, OAuth, SMTP variables
  - Format: Clear comments explaining each variable

- [ ] **C1.2** Create production checklist
  - Document: Required environment variables for production
  - Include: Paystack live credentials, HTTPS URLs
  - Security: Never commit .env files

- [ ] **C1.3** Update Jenkins configuration
  - Configure: Environment variables in Jenkins credentials
  - Inject: Variables into container at build time
  - Validate: No hardcoded secrets in repository

### OAuth Token Refresh (1 hour)
- [ ] **C2.1** Implement Facebook token refresh
  - File: `backend/app/services/oauth_service.py`
  - Line: 444
  - Logic: Exchange short-lived token for long-lived (60 days)
  - Error: Handle refresh failures gracefully

- [ ] **C2.2** Implement LinkedIn token refresh
  - Logic: Request new access token before expiry
  - Validation: Test token refresh flow
  - Error: Log and notify user if refresh fails

- [ ] **C2.3** Test OAuth refresh flows
  - Test: Token refreshes automatically
  - Test: Expired tokens are detected
  - Test: Refresh failures are handled

---

## 🟢 P2: MEDIUM - Documentation & Polish

### Documentation Updates (30 minutes)
- [ ] **D1.1** Update API documentation
  - Add: Project UPDATE endpoint docs
  - Add: Source UPDATE endpoint docs
  - Format: OpenAPI/Swagger annotations

- [ ] **D1.2** Update README
  - Section: Environment variables
  - Section: Production deployment
  - Section: Testing instructions

- [ ] **D1.3** Create deployment guide
  - Steps: Production deployment checklist
  - Include: Environment setup, database migrations, testing
  - Rollback: Procedures and validation

### Final Validation (1 hour)
- [ ] **V1.1** Run complete backend test suite
  - Command: `docker-compose exec api pytest -v`
  - Expected: 100% pass rate
  - Coverage: Generate report and verify >95% for critical paths

- [ ] **V1.2** Run complete frontend E2E suite
  - Command: `npx playwright test`
  - Browsers: All configured browsers
  - Expected: >95% pass rate

- [ ] **V1.3** Manual testing checklist
  - User registration with ToS
  - Login on all browsers
  - Project CRUD operations
  - Post generation flow
  - Account deletion flow
  - Legal pages accessible
  - Mobile viewport rendering

- [ ] **V1.4** Production staging deployment
  - Deploy: To staging environment
  - Test: All critical user journeys
  - Validate: Payment gateway with test mode
  - Smoke test: Each major feature

---

## Execution Order

### Day 1: Test Stabilization (6-8 hours)
1. Complete all P0 test fixes (T1.1 - T2.4)
2. Achieve >95% test pass rate
3. Validate on all browsers

### Day 2: Backend Core (6-8 hours)
4. Complete CRUD endpoints (B1.1 - B1.4)
5. Configure payment gateway (B2.1 - B2.4)
6. Implement admin protection (B3.1 - B3.4)

### Day 3: Frontend Core (4-5 hours)
7. Add legal routes (F1.1 - F1.2)
8. Validate ToS acceptance (F2.1 - F2.3)
9. Implement account deletion UI (F3.1 - F3.5)

### Day 4: Testing & Polish (5-6 hours)
10. Create post generation E2E test (E1.1 - E1.4)
11. Fix mobile accessibility (A1.1 - A1.4)
12. Configure OAuth refresh (C2.1 - C2.3)

### Day 5: Validation & Deployment (3-4 hours)
13. Complete documentation (D1.1 - D1.3)
14. Run final validation (V1.1 - V1.4)
15. Deploy to staging
16. Production deployment (when validated)

---

## Progress Tracking

### Completion Metrics
- **Backend Tests:** 0/14 Magic Edit tests passing → Target: 14/14
- **Frontend E2E:** ~20% pass rate → Target: >95%
- **CRUD Endpoints:** 0/2 UPDATE endpoints → Target: 2/2
- **Legal Routes:** 0/3 accessible → Target: 3/3
- **Payment Config:** Hardcoded → Target: Environment-based
- **Mobile Accessibility:** Violations present → Target: WCAG 2.1 AA compliant

### Daily Standup Questions
1. What was completed yesterday?
2. What is planned for today?
3. Any blockers or dependencies?
4. Are we on track for 5-day completion?

---

## Definition of Done

### Task-Level DoD
- [ ] Code written and follows project conventions
- [ ] Tests written and passing
- [ ] No linting errors
- [ ] Documentation updated
- [ ] Code reviewed (self-review for solo development)
- [ ] Merged to dev branch

### Feature-Level DoD
- [ ] All related tasks complete
- [ ] Integration tests passing
- [ ] E2E tests passing
- [ ] Manually tested in browser
- [ ] No console errors
- [ ] Accessibility validated

### MVP-Level DoD (Launch Readiness)
- [ ] All P0 tasks complete
- [ ] All P1 tasks complete
- [ ] Backend test suite: 100% passing
- [ ] Frontend E2E suite: >95% passing
- [ ] All critical user journeys validated
- [ ] Staging deployment successful
- [ ] Production deployment checklist complete
- [ ] Rollback plan documented and tested
