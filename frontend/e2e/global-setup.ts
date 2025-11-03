/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { chromium, FullConfig, request } from '@playwright/test';

const TEST_USER_EMAIL = 'test@example.com';
const TEST_USER_PASSWORD = 'password123';

/**
 * Global setup for Playwright tests
 *
 * Prepares test environment:
 * 1. Waits for dev server
 * 2. Creates test user if needed
 * 3. Ensures test user has adequate quota
 */
async function globalSetup(config: FullConfig) {
  console.log('🚀 Starting Playwright global setup...');

  // Always use chromium for global setup (fastest/lightest)
  console.log('📦 Using chromium for dev server health check');

  const browser = await chromium.launch();
  const page = await browser.newPage();

  try {
    // Wait for dev server to be ready
    console.log('⏳ Waiting for dev server...');
    const baseURL = config.projects[0].use.baseURL || 'http://localhost:3000';

    // Retry logic for dev server readiness
    let retries = 10;
    let lastError;

    while (retries > 0) {
      try {
        await page.goto(baseURL, { timeout: 5000 });
        await page.waitForLoadState('domcontentloaded');
        break;
      } catch (error) {
        lastError = error;
        retries--;
        if (retries > 0) {
          console.log(`⏳ Dev server not ready yet, retrying... (${retries} attempts left)`);
          await page.waitForTimeout(2000);
        }
      }
    }

    if (retries === 0) {
      throw lastError;
    }

    console.log('✅ Dev server is ready');

    // Setup test user and ensure quota
    await setupTestUser();

  } catch (error) {
    console.error('❌ Global setup failed:', error);
    throw error;
  } finally {
    await browser.close();
  }

  console.log('✅ Global setup completed');
}

/**
 * Create test user and ensure they have adequate quota for testing
 */
async function setupTestUser() {
  console.log('👤 Setting up test user...');

  const BASE_URL = 'http://localhost:8000';  // Backend runs in Docker on port 8000
  const apiContext = await request.newContext({
    baseURL: BASE_URL,
  });

  try {
    // Try to login first to see if user exists
    const loginResponse = await apiContext.post('/api/v1/auth/login', {
      data: {
        email: TEST_USER_EMAIL,
        password: TEST_USER_PASSWORD,
      },
      failOnStatusCode: false,
    });

    if (loginResponse.ok()) {
      console.log('✅ Test user exists, checking quota...');
      const loginData = await loginResponse.json();
      await ensureAdequateQuota(apiContext, loginData.access_token);
      return;
    }

    // User doesn't exist, create via registration
    console.log('📝 Test user not found, creating...');
    const registerResponse = await apiContext.post('/api/v1/auth/register', {
      data: {
        email: TEST_USER_EMAIL,
        password: TEST_USER_PASSWORD,
        first_name: 'Test',
        last_name: 'User',
      },
      failOnStatusCode: false,
    });

    if (!registerResponse.ok()) {
      const error = await registerResponse.text();
      console.error('❌ Failed to create test user:', error);
      throw new Error(`Failed to create test user: ${registerResponse.status()}`);
    }

    console.log('✅ Test user created successfully');

    // Login with new user
    const newLoginResponse = await apiContext.post('/api/v1/auth/login', {
      data: {
        email: TEST_USER_EMAIL,
        password: TEST_USER_PASSWORD,
      },
    });

    const loginData = await newLoginResponse.json();
    await ensureAdequateQuota(apiContext, loginData.access_token);

  } finally {
    await apiContext.dispose();
  }
}

/**
 * Ensure test user has adequate quota for testing
 * For E2E testing, we'll accept running with low quota and document it
 */
async function ensureAdequateQuota(apiContext: Awaited<ReturnType<typeof request.newContext>>, authToken: string) {
  try {
    // Get current usage
    const usageResponse = await apiContext.get('/api/v1/billing/usage', {
      headers: {
        Authorization: `Bearer ${authToken}`,
      },
    });

    if (!usageResponse.ok()) {
      console.warn('⚠️  Could not check usage, skipping quota check');
      return;
    }

    const usage = await usageResponse.json();
    const remaining = usage.posts_remaining;
    const used = usage.posts_used || 0;
    const limit = usage.posts_limit || 10;

    console.log(`📊 Current quota: ${used}/${limit} posts used, ${remaining} remaining`);

    if (remaining !== -1 && remaining < 5) {
      console.warn('⚠️  Low quota detected (< 5 posts remaining)');
      console.warn('💡 If tests fail due to quota, reset manually with:');
      console.warn('   docker exec serelo_mongodb mongosh serelo_db --eval "db.subscriptions.updateOne({user_id: db.users.findOne({email: \'test@example.com\'})._id}, {\\$set: {posts_used: 0}})"');
    } else {
      console.log('✅ Adequate quota available');
    }

  } catch (error) {
    console.warn('⚠️  Could not verify quota:', error);
  }
}

export default globalSetup;