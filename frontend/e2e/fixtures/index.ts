/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { test as base } from '@playwright/test';
import { AuthUtils } from '../utils/auth';
import { AccessibilityUtils } from '../utils/accessibility';
import { ApiMockUtils } from '../utils/api-mock';
import { ProjectSetup } from './project-setup';

/**
 * Extended Playwright test fixtures for Serelo E2E testing
 *
 * Provides pre-configured utilities for authentication, accessibility, API mocking, and project setup
 */

// Define the types for our fixtures
type TestFixtures = {
  authUtils: AuthUtils;
  accessibilityUtils: AccessibilityUtils;
  apiMockUtils: ApiMockUtils;
  projectSetup: ProjectSetup;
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

  // Project setup fixture
  projectSetup: async ({ page }, use) => {
    const projectSetup = new ProjectSetup(page);
    await use(projectSetup);

    // Cleanup: Clear all mocks after test
    await projectSetup.cleanup();
  },
});

export { expect } from '@playwright/test';