/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { FullConfig } from '@playwright/test';

/**
 * Global teardown for Playwright tests
 *
 * Cleans up test environment and data
 */
async function globalTeardown(_config: FullConfig) {
  console.log('🧹 Starting Playwright global teardown...');

  try {
    // Clean up test data
    // This will include cleanup of test users, sessions, etc.

    console.log('✅ Global teardown completed');
  } catch (error) {
    console.error('❌ Global teardown failed:', error);
    // Don't throw - teardown failures shouldn't fail the test run
  }
}

export default globalTeardown;