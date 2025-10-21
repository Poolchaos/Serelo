# Implementation Plan: Frontend Unit Test Coverage

**Gap ID:** GAP-T01
**Priority:** HIGH
**Category:** Testing & Quality Assurance
**Estimated Effort:** 2 weeks
**Dependencies:** None

---

## Overview

**Problem:** The frontend codebase (`frontend/`) has zero unit test coverage. The current test strategy relies solely on E2E tests (`playwright`), which are slow, brittle, and do not cover individual component logic effectively.

**Risk Level:** HIGH
- **Bugs:** High risk of regressions and new bugs in UI components.
- **Maintenance:** Difficult to refactor components without breaking them.
- **Developer Velocity:** Slows down development as manual testing is the only way to verify changes.
- **Code Quality:** Lack of tests leads to less robust and poorly architected components.

**Current State:**
- **Testing Framework:** None (`vitest`, `jest` not present in `package.json`).
- **Test Coverage:** 0%.
- **E2E Tests:** Playwright tests exist but are for high-level flows only.

**Target State:**
- **Testing Framework:** `Vitest` integrated into the Vite build process.
- **Test Coverage:** >80% for all new components and critical existing components.
- **CI/CD:** Unit tests run automatically on every pull request.

---

## Implementation Plan

### Phase 1: Setup Vitest & React Testing Library (Day 1, 4 hours)

**Step 1.1: Install Dependencies**

```powershell
cd d:\Workspace\Artemis-Innovations\serelo\frontend
npm install --save-dev vitest @vitest/ui jsdom @testing-library/react @testing-library/jest-dom @testing-library/user-event
```

**Step 1.2: Configure Vitest**

Update `frontend/vite.config.ts` to include a `test` property.

```typescript
/// <reference types="vitest" />
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: './src/test/setup.ts',
    // you might want to disable it, if you don't have tests that rely on CSS
    // since parsing CSS is slow
    css: true,
  },
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
});
```

**Step 1.3: Create Setup File**

Create `frontend/src/test/setup.ts` to import jest-dom matchers.

```typescript
// src/test/setup.ts
import '@testing-library/jest-dom';
```

**Step 1.4: Add NPM Scripts**

Update `frontend/package.json` with test scripts.

```json
{
  "name": "frontend",
  "private": true,
  "version": "0.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "lint": "eslint . --ext ts,tsx --report-unused-disable-directives --max-warnings 0",
    "preview": "vite preview",
    "test": "vitest",
    "test:ui": "vitest --ui",
    "coverage": "vitest run --coverage"
  },
  // ... rest of package.json
}
```

---

### Phase 2: Write Initial Unit Tests (Day 2-5, 16 hours)

**Goal:** Target critical UI components and utility functions first to get immediate value.

**Step 2.1: Test a Utility Function**

Create `frontend/src/lib/utils.test.ts` to test a utility function.

```typescript
// Example: testing the existing cn utility
import { expect, test } from 'vitest';
import { cn } from './utils'; // Assuming you have this utility

test('cn utility combines class names', () => {
  expect(cn('bg-red-500', 'text-white')).toBe('bg-red-500 text-white');
  expect(cn('bg-red-500', false && 'text-white')).toBe('bg-red-500');
  expect(cn({ 'bg-red-500': true, 'text-white': false })).toBe('bg-red-500');
});
```

**Step 2.2: Test a Simple Component**

Create `frontend/src/components/ui/Button.test.tsx` for the UI button component.

```tsx
import { render, screen } from '@testing-library/react';
import { userEvent } from '@testing-library/user-event';
import { Button } from './Button'; // Assuming path to your button
import { test, expect, vi } from 'vitest';

test('Button renders with correct text', () => {
  render(<Button>Click Me</Button>);
  const buttonElement = screen.getByText(/Click Me/i);
  expect(buttonElement).toBeInTheDocument();
});

test('Button click handler is called', async () => {
  const handleClick = vi.fn();
  render(<Button onClick={handleClick}>Click Me</Button>);
  const buttonElement = screen.getByText(/Click Me/i);
  await userEvent.click(buttonElement);
  expect(handleClick).toHaveBeenCalledTimes(1);
});

test('Button is disabled', () => {
  render(<Button disabled>Click Me</Button>);
  const buttonElement = screen.getByText(/Click Me/i);
  expect(buttonElement).toBeDisabled();
});
```

**Step 2.3: Test a More Complex Component (e.g., Login Form)**

Create `frontend/src/pages/auth/components/LoginForm.test.tsx`.

```tsx
import { render, screen } from '@testing-library/react';
import { userEvent } from '@testing-library/user-event';
import { LoginForm } from './LoginForm';
import { test, expect, vi } from 'vitest';
import { BrowserRouter } from 'react-router-dom';

// Mock the API call
vi.mock('@/lib/api', () => ({
  api: {
    post: vi.fn(),
  },
}));

const renderWithRouter = (ui: React.ReactElement) => {
  return render(ui, { wrapper: BrowserRouter });
};

test('LoginForm allows user to type and submit', async () => {
  const mockOnSuccess = vi.fn();
  renderWithRouter(<LoginForm onSuccess={mockOnSuccess} />);

  const emailInput = screen.getByLabelText(/Email/i);
  const passwordInput = screen.getByLabelText(/Password/i);
  const submitButton = screen.getByRole('button', { name: /Sign In/i });

  // Initially button is disabled
  expect(submitButton).toBeDisabled();

  // Fill out the form
  await userEvent.type(emailInput, 'test@example.com');
  await userEvent.type(passwordInput, 'password123');

  // Button should be enabled now
  expect(submitButton).not.toBeDisabled();

  // Submit the form
  await userEvent.click(submitButton);

  // Check if the API was called
  const { api } = await import('@/lib/api');
  expect(api.post).toHaveBeenCalledWith('/auth/login', {
    email: 'test@example.com',
    password: 'password123',
  });
});
```

---

### Phase 3: CI/CD Integration (Day 6, 4 hours)

**Step 3.1: Update GitHub Actions Workflow**

Modify the existing frontend CI workflow (`.github/workflows/frontend-ci.yml`) to add a test step.

```yaml
name: Frontend CI

on:
  push:
    branches: [ main ]
    paths:
      - 'frontend/**'
  pull_request:
    branches: [ main ]
    paths:
      - 'frontend/**'

jobs:
  build-and-test:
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

    - name: Run Linter
      run: npm run lint

    - name: Run Unit Tests
      run: npm test -- --run # Use --run to prevent watch mode in CI

    - name: Build Project
      run: npm run build
```

---

### Phase 4: Team Onboarding & Documentation (Day 7-10)

**Step 4.1: Create Testing Guide**

Create `docs/guides/FRONTEND_TESTING_GUIDE.md`.

```markdown
# Frontend Testing Guide

This guide outlines how to write and run unit and integration tests for the frontend application using Vitest and React Testing Library.

## Running Tests

- **Run all tests:** `npm test`
- **Run in watch mode:** `npm test`
- **Run with UI:** `npm run test:ui`
- **Generate coverage report:** `npm run coverage`

## Writing Tests

### File Naming Convention
For a component `src/components/MyComponent.tsx`, the test file should be `src/components/MyComponent.test.tsx`.

### Basic Component Test
```tsx
import { render, screen } from '@testing-library/react';
import { MyComponent } from './MyComponent';
import { test, expect } from 'vitest';

test('MyComponent renders correctly', () => {
  render(<MyComponent />);
  expect(screen.getByText(/Hello World/i)).toBeInTheDocument();
});
```

### User Interaction
Use `@testing-library/user-event` for simulating user interactions.
```tsx
import { userEvent } from '@testing-library/user-event';

test('button click works', async () => {
  const user = userEvent.setup();
  render(<MyComponent />);
  await user.click(screen.getByRole('button'));
  // ... assertions
});
```

### Mocking
Use `vi.mock()` from Vitest to mock modules.
```ts
import { vi } from 'vitest';

vi.mock('./api', () => ({
  fetchData: vi.fn(() => Promise.resolve({ data: 'mocked data' })),
}));
```
---
```

**Step 4.2: Hold a Team Workshop**
- Schedule a 1-hour workshop with the frontend team.
- Demonstrate how to write and run tests.
- Establish a "test-first" or "test-with" mentality.
- Update the definition of "done" for a feature to include unit tests.

---

## Verification Checklist

- [ ] `vitest` and `@testing-library/react` are installed.
- [ ] `vite.config.ts` is configured for testing.
- [ ] `package.json` has `test` scripts.
- [ ] A basic utility function test exists and passes.
- [ ] A simple UI component test exists and passes.
- [ ] A complex component/form test exists and passes.
- [ ] GitHub Actions CI runs `npm test` on pull requests.
- [ ] `FRONTEND_TESTING_GUIDE.md` is created and shared.
- [ ] Team workshop completed.

---

## Success Criteria

1. ✅ `npm test` runs successfully in the `frontend` directory.
2. ✅ CI pipeline fails if frontend unit tests fail.
3. ✅ At least 3 critical components/pages have initial test files.
4. ✅ Code coverage for new contributions starts increasing.
5. ✅ Developers are actively writing tests for new features.

---

**Status:** � In Progress
**Assigned To:** Frontend Team
**Started:** 2025-10-21
**Completed:** [DATE]
**Verified By:** [TBD]
