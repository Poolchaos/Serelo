import { test as base } from '@playwright/test';
import { AuthUtils } from '../utils/auth';
import { AccessibilityUtils } from '../utils/accessibility';
import { ApiMockUtils } from '../utils/api-mock';

/**
 * Extended Playwright test fixtures for Serelo E2E testing
 *
 * Provides pre-configured utilities for authentication, accessibility, and API mocking
 */

// Define the types for our fixtures
type TestFixtures = {
  authUtils: AuthUtils;
  accessibilityUtils: AccessibilityUtils;
  apiMockUtils: ApiMockUtils;
};

// Extend the base test with our custom fixtures
export const test = base.extend<TestFixtures>({
  // Auth utilities fixture
  authUtils: async ({ page }, use) => {
    const authUtils = new AuthUtils(page);
    await use(authUtils);
  },

  // Accessibility utilities fixture
  accessibilityUtils: async ({ page }, use) => {
    const accessibilityUtils = new AccessibilityUtils(page);
    await use(accessibilityUtils);
  },

  // API mocking utilities fixture
  apiMockUtils: async ({ page }, use) => {
    const apiMockUtils = new ApiMockUtils(page);
    await use(apiMockUtils);

    // Cleanup: Clear all mocks after test
    await apiMockUtils.clearAllMocks();
  },
});

export { expect } from '@playwright/test';