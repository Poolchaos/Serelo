# Implementation Plan: E2E Test Flakiness Reduction

**Gap ID:** GAP-T04
**Priority:** LOW
**Category:** Testing & Quality Assurance
**Estimated Effort:** Ongoing
**Dependencies:** GAP-T03 (E2E Test Suite Expansion)

---

## Overview

**Problem:** As the E2E test suite grows, tests will inevitably become "flaky" - sometimes they pass, and sometimes they fail without any code changes. This erodes trust in the test suite and can cause developers to ignore legitimate failures.

**Risk Level:** LOW (but grows as the test suite expands)
- **Wasted Developer Time:** Developers spend time re-running failed CI jobs instead of merging code.
- **Eroded Trust:** If the test suite is known to be flaky, real failures might be dismissed as "just another flaky test."
- **CI/CD Noise:** Flaky tests create noise in CI/CD pipelines, making it hard to spot real issues.

**Current State:**
- The E2E suite is too small to be flaky. This is a proactive plan to address the issue as the suite grows.

**Target State:**
- **Reliable Test Suite:** The E2E test suite has a pass rate of >99% on the main branch.
- **Automatic Retries:** The CI configuration automatically retries failed tests to overcome transient issues.
- **Flakiness Tracking:** A system is in place to identify and track flaky tests.

---

## Implementation Plan

### Phase 1: Configure Playwright for Robustness (Immediate)

**Goal:** Use Playwright's built-in features to write more stable tests from the start.

**Step 1.1: Configure Retries in CI**

Update `frontend/playwright.config.ts` to enable retries, but only in the CI environment.

```typescript
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  // ... other configs

  /* Opt out of parallel tests on CI. */
  workers: process.env.CI ? 1 : undefined,

  /* Configure projects for major browsers */
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],

  /* Reporter to use. See https://playwright.dev/docs/test-reporters */
  reporter: 'html',

  use: {
    /* Base URL to use in actions like `await page.goto('/')`. */
    baseURL: 'http://localhost:5173', // Your dev server URL

    /* Collect trace when retrying the failed test. See https://playwright.dev/docs/trace-viewer */
    trace: 'on-first-retry',
  },

  // Add retries for CI
  retries: process.env.CI ? 2 : 0,
});
```
This will retry a failed test up to 2 times in the CI environment before marking it as failed.

**Step 1.2: Use Web-First Assertions**

Enforce the use of Playwright's auto-waiting assertions in all new tests. This is the single most important thing for avoiding flakiness.

**DO THIS:**
```typescript
// Good: Playwright waits automatically for the element to be visible.
await expect(page.getByText('Success!')).toBeVisible({ timeout: 10000 });
```

**AVOID THIS:**
```typescript
// Bad: Manual, racy waiting.
await page.waitForTimeout(5000); // Arbitrary wait
const element = await page.$('.success-message');
expect(element).not.toBeNull();
```

This will be enforced through code reviews and the testing guide.

---

### Phase 2: Flaky Test Detection and Management (As suite grows)

**Goal:** Systematically identify, quarantine, and fix flaky tests.

**Step 2.1: Create a Flaky Test Tag**

Use Playwright's tagging feature to mark known flaky tests.

```typescript
// in a test file
test('this test is sometimes flaky', { tag: '@flaky' }, async ({ page }) => {
  // ... test logic
});
```

**Step 2.2: Configure CI to Handle Flaky Tests**

Modify the GitHub Actions workflow (`.github/workflows/e2e-tests.yml`) to run flaky tests separately or ignore their failures.

**Option A: Run them but don't fail the build.**

```yaml
    - name: Run non-flaky tests
      run: npx playwright test --grep-invert "@flaky"

    - name: Run flaky tests
      run: npx playwright test --grep "@flaky"
      continue-on-error: true # Don't fail the job if flaky tests fail
```

**Option B: Skip them entirely.**

```yaml
    - name: Run E2E tests (skip flaky)
      run: npx playwright test --grep-invert "@flaky"
```

**Step 2.3: Create a Flaky Test Dashboard/Report**
- Use a tool like [Currents.dev](https://currents.dev) (paid) or build a simple script to parse test results over time.
- The goal is to track which tests fail most often.
- Create a recurring task (e.g., once a sprint) to review the top 3 most flaky tests and assign them for fixing.

---

### Phase 3: Best Practices Documentation (Ongoing)

**Goal:** Educate the team on how to write stable E2E tests.

**Step 3.1: Update the E2E Testing Guide**

Add a "Writing Stable Tests" section to `docs/guides/E2E_TESTING_GUIDE.md`.

```markdown
# Writing Stable E2E Tests

Flaky tests are a major problem. Follow these best practices to write reliable tests.

### 1. Use Web-First Assertions
Always use `expect(locator).to...` assertions. They automatically wait for the condition to be met.

```typescript
// ✅ Good: Auto-waits for up to 5 seconds
await expect(page.getByText('Loading...')).toBeVisible();

// ❌ Bad: Manual, racy wait
await page.waitForTimeout(1000);
```

### 2. Avoid Chaining `locator` Calls
Locate elements from the top level (`page`) whenever possible.

```typescript
// ✅ Good: More resilient to DOM changes
const row = page.getByRole('listitem').filter({ hasText: 'My Item' });
await expect(row.getByRole('button', { name: 'Delete' })).toBeVisible();

// ❌ Bad: Brittle. If the inner structure changes, this breaks.
const deleteButton = page.locator('div > ul > li:nth-child(3) > button');
```

### 3. Isolate Tests
Each `test()` should be able to run independently. Use `test.beforeEach` to log in or set up state. Do not rely on the state from a previous test.

### 4. Control Network Requests
Use `page.route()` to mock API responses. This makes tests faster and independent of the backend.

```typescript
await page.route('/api/v1/users/me', async route => {
  await route.fulfill({ json: { id: '123', name: 'Test User' } });
});
```

### 5. Dealing with Flakiness
If you find a flaky test:
1.  **Try to fix it:** Can you use a better locator or assertion?
2.  **Quarantine it:** If you can't fix it immediately, tag it with `@flaky`.
    ```typescript
    test('this is a flaky test', { tag: '@flaky' }, async () => { /* ... */ });
    ```
3.  **Create a ticket:** Open a ticket to investigate and fix the flaky test.
```

---

## Verification Checklist

- [ ] `playwright.config.ts` is configured with retries for CI.
- [ ] The E2E testing guide includes a section on writing stable tests.
- [ ] The CI pipeline is configured to handle tests tagged as `@flaky`.
- [ ] A process is established for regularly reviewing and fixing flaky tests.

---

## Success Criteria

1. ✅ The main branch has a >99% E2E test pass rate.
2. ✅ A single flaky test does not block unrelated pull requests from being merged.
3. ✅ The team has a clear process for identifying and fixing flaky tests.

---

**Status:** � In Progress
**Assigned To:** QA Team, Frontend Team
**Started:** 2025-10-21
**Completed:** [DATE]
**Verified By:** [TBD]
