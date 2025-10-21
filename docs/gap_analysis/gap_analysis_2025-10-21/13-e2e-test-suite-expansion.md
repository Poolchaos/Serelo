# Implementation Plan: E2E Test Suite Expansion

**Gap ID:** GAP-T03
**Priority:** MEDIUM
**Category:** Testing & Quality Assurance
**Estimated Effort:** 4 weeks
**Dependencies:** GAP-T01 (Frontend Unit Tests)

---

## Overview

**Problem:** The current End-to-End (E2E) test suite, built with Playwright, is minimal. It only covers the authentication flow (`auth.spec.ts`) and does not test any of the core application features like post generation, scheduling, or project management.

**Risk Level:** MEDIUM
- **Critical Path Regressions:** A deployment could easily break a core user journey without anyone knowing until users complain.
- **Manual QA Bottleneck:** The QA team (or developers) must manually test all critical paths before every release, which is slow and error-prone.
- **Lack of Confidence:** Deployments are stressful because of the uncertainty around what might be broken.

**Current State:**
- **Framework:** Playwright is set up.
- **Existing Tests:** Only `e2e/auth.spec.ts` exists.
- **Coverage:** Less than 5% of user flows are covered.

**Target State:**
- **Expanded Test Suite:** E2E tests covering all critical user journeys.
- **Page Object Model:** Tests are refactored to use the Page Object Model (POM) for better maintainability.
- **CI/CD Integration:** E2E tests run on a schedule (e.g., nightly) and can be triggered manually for pre-release validation.

---

## Implementation Plan

### Phase 1: Refactor to Page Object Model (Day 1-3)

**Goal:** Create a reusable and maintainable structure for E2E tests.

**Step 1.1: Create a LoginPage Object**

Create `frontend/e2e/pages/LoginPage.ts`.

```typescript
import { type Page, type Locator } from '@playwright/test';

export class LoginPage {
  readonly page: Page;
  readonly emailInput: Locator;
  readonly passwordInput: Locator;
  readonly signInButton: Locator;

  constructor(page: Page) {
    this.page = page;
    this.emailInput = page.getByLabel('Email');
    this.passwordInput = page.getByLabel('Password');
    this.signInButton = page.getByRole('button', { name: 'Sign In' });
  }

  async goto() {
    await this.page.goto('/login');
  }

  async login(email: string, password: string) {
    await this.emailInput.fill(email);
    await this.passwordInput.fill(password);
    await this.signInButton.click();
  }
}
```

**Step 1.2: Create a DashboardPage Object**

Create `frontend/e2e/pages/DashboardPage.ts`.

```typescript
import { type Page, type Locator } from '@playwright/test';

export class DashboardPage {
  readonly page: Page;
  readonly welcomeHeader: Locator;

  constructor(page: Page) {
    this.page = page;
    this.welcomeHeader = page.getByRole('heading', { name: /Welcome/ });
  }

  async expectToBeVisible() {
    await expect(this.welcomeHeader).toBeVisible();
  }
}
```

**Step 1.3: Refactor `auth.spec.ts`**

Update `frontend/e2e/auth.spec.ts` to use the new page objects.

```typescript
import { test, expect } from '@playwright/test';
import { LoginPage } from './pages/LoginPage';
import { DashboardPage } from './pages/DashboardPage';

test.describe('Authentication', () => {
  test('should allow a user to sign in and sign out', async ({ page }) => {
    const loginPage = new LoginPage(page);
    const dashboardPage = new DashboardPage(page);

    await loginPage.goto();
    await loginPage.login('testuser@example.com', 'password123');

    // Should be on the dashboard
    await dashboardPage.expectToBeVisible();

    // Add sign out logic here later
    // ...
  });
});
```

---

### Phase 2: Create New E2E Tests for Core Features (Weeks 1-3)

**Goal:** Cover the most critical user journeys.

**Step 2.1: Project Creation and Management Flow**

Create `frontend/e2e/project.spec.ts`.

**Test Cases:**
1.  User can create a new project.
2.  User can view the list of projects.
3.  User can edit a project's details (name, brand voice).
4.  User can delete a project.

```typescript
// frontend/e2e/project.spec.ts
import { test, expect } from '@playwright/test';
import { LoginPage } from './pages/LoginPage';
// ... import other page objects

test.describe('Project Management', () => {
  test.beforeEach(async ({ page }) => {
    // Login before each test
    const loginPage = new LoginPage(page);
    await loginPage.goto();
    await loginPage.login('testuser@example.com', 'password123');
  });

  test('should allow user to create a new project', async ({ page }) => {
    // const projectsPage = new ProjectsPage(page);
    // await projectsPage.goto();
    // await projectsPage.clickCreateNew();

    // const createProjectModal = new CreateProjectModal(page);
    // await createProjectModal.fillAndSubmit('My New Project', 'A test project');

    // expect(page.getByText('My New Project')).toBeVisible();

    // Placeholder for full implementation
    expect(true).toBe(true);
  });

  // ... other tests
});
```

**Step 2.2: Post Generation Flow**

Create `frontend/e2e/generation.spec.ts`.

**Test Cases:**
1.  User can upload a source document.
2.  User can trigger post generation from the source.
3.  User can see the generated posts appear in the project.
4.  User can edit a generated post.

**Step 2.3: Post Scheduling and Publishing Flow**

Create `frontend/e2e/scheduling.spec.ts`.

**Test Cases:**
1.  User can connect a new social media account (mock the OAuth flow).
2.  User can schedule a post for a future date.
3.  User can view the scheduled post on the calendar.
4.  User can edit the time of a scheduled post.
5.  User can unschedule a post.

---

### Phase 3: CI/CD Integration (Week 4)

**Goal:** Run E2E tests in a CI environment to catch regressions before they hit production.

**Step 3.1: Update GitHub Actions Workflow**

Create a new workflow file `.github/workflows/e2e-tests.yml`.

```yaml
name: E2E Tests

on:
  workflow_dispatch: # Allow manual runs
  schedule:
    - cron: '0 2 * * *' # Run every night at 2 AM UTC

jobs:
  e2e:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: ./frontend

    steps:
    - uses: actions/checkout@v3

    - name: Set up Node.js
      uses: actions/setup-node@v3
      with:
        node-version: '18'
        cache: 'npm'
        cache-dependency-path: frontend/package-lock.json

    - name: Install dependencies
      run: npm ci

    - name: Install Playwright Browsers
      run: npx playwright install --with-deps

    - name: Start Backend Server
      # This step is crucial. You need to run the backend application
      # so the frontend has an API to talk to. This might involve
      # Docker Compose or running the Python app directly.
      run: |
        cd ../backend
        poetry install
        poetry run uvicorn app.main:app --host 0.0.0.0 --port 8000 &
        cd ../frontend

    - name: Run Playwright tests
      run: npx playwright test
      env:
        # Set environment variables needed for tests
        VITE_API_BASE_URL: http://localhost:8000

    - name: Upload test report
      if: always() # Run this step even if tests fail
      uses: actions/upload-artifact@v3
      with:
        name: playwright-report
        path: frontend/playwright-report/
        retention-days: 30
```

**Step 3.2: Test Data Strategy**
- E2E tests need a consistent state.
- Create a script `backend/seed_test_data.py` that populates the database with a known test user and data.
- This script should be run before the E2E test job begins.

---

## Verification Checklist

- [ ] `LoginPage` and `DashboardPage` page objects are created and used.
- [ ] `auth.spec.ts` is refactored to use POM.
- [ ] `project.spec.ts` is created with tests for project CRUD.
- [ ] `generation.spec.ts` is created with tests for post generation.
- [ ] `scheduling.spec.ts` is created with tests for scheduling posts.
- [ ] A test data seeding script exists.
- [ ] A new GitHub Actions workflow (`e2e-tests.yml`) is created.
- [ ] The E2E test suite runs successfully in the CI environment.

---

## Success Criteria

1. ✅ At least 4 critical user flows are covered by E2E tests.
2. ✅ The test suite is structured using the Page Object Model.
3. ✅ E2E tests run on a nightly schedule.
4. ✅ Test reports are uploaded as artifacts for debugging.
5. ✅ The team can confidently deploy, knowing that critical paths are tested.

---

**Status:** � In Progress
**Assigned To:** QA Team, Frontend Team
**Started:** 2025-10-21
**Completed:** [DATE]
**Verified By:** [TBD]
