// Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
// All Rights Reserved

/**
 * Authentication E2E Tests
 *
 * Tests token refresh logic, session expiration, and silent refresh behavior.
 * Validates that users stay logged in for the expected duration.
 */

import { test, expect, Page } from '@playwright/test';

// Helper to mock time passing
async function fastForward(page: Page, seconds: number) {
  await page.evaluate((seconds) => {
    const now = Date.now();
    const futureTime = now + (seconds * 1000);

    // Override Date.now()
    Date.now = () => futureTime;

    // Override performance.now()
    const originalPerformanceNow = performance.now.bind(performance);
    performance.now = () => originalPerformanceNow() + (seconds * 1000);
  }, seconds);
}

test.describe('Token Refresh and Session Management', () => {
  test.beforeEach(async ({ page }) => {
    // Start from login page
    await page.goto('/login');
  });

  test('user stays logged in after access token expires (14 minutes)', async ({ page }) => {
    // Login
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPassword123!');
    await page.click('button[type="submit"]');

    // Wait for successful login
    await expect(page).toHaveURL(/\/dashboard/);
    await expect(page.locator('text=Dashboard')).toBeVisible();

    // Fast forward 14 minutes (just before automatic refresh)
    await fastForward(page, 14 * 60);

    // Trigger a request that would use the token
    await page.goto('/dashboard');

    // Should still be logged in (automatic refresh should have happened)
    await expect(page).toHaveURL(/\/dashboard/);
    await expect(page.locator('text=Dashboard')).toBeVisible();

    // Check that no login prompt appeared
    await expect(page.locator('text=Login')).not.toBeVisible();
  });

  test('silent refresh works on 401 response', async ({ page, context }) => {
    // Login
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPassword123!');
    await page.click('button[type="submit"]');

    await expect(page).toHaveURL(/\/dashboard/);

    // Intercept API call and return 401 to trigger refresh
    await page.route('**/api/v1/users/me', async (route, request) => {
      const attemptCount = parseInt(request.headers()['x-retry-count'] || '0', 10);

      if (attemptCount === 0) {
        // First attempt - return 401 to trigger refresh
        await route.fulfill({
          status: 401,
          body: JSON.stringify({ detail: 'Token expired' })
        });
      } else {
        // Second attempt (after refresh) - succeed
        await route.continue();
      }
    });

    // Trigger request that will get 401
    await page.reload();

    // Should still be logged in after automatic refresh
    await expect(page).toHaveURL(/\/dashboard/);
    await expect(page.locator('text=Dashboard')).toBeVisible();
  });

  test('session warning modal appears 60 seconds before expiration', async ({ page }) => {
    // Login
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPassword123!');
    await page.click('button[type="submit"]');

    await expect(page).toHaveURL(/\/dashboard/);

    // Mock that automatic refresh is failing
    await page.route('**/auth/refresh', (route) => {
      route.fulfill({
        status: 401,
        body: JSON.stringify({ detail: 'Refresh token expired' })
      });
    });

    // Fast forward to 65 seconds before expiration
    // (automatic refresh at 14 minutes should have failed)
    await fastForward(page, 14 * 60);

    // Wait a bit for the check interval to run
    await page.waitForTimeout(1000);

    // Session warning modal should appear
    await expect(page.locator('text=Session Expiring Soon')).toBeVisible();
    await expect(page.locator('text=Continue Session')).toBeVisible();
  });

  test('clicking "Continue Session" extends the session', async ({ page }) => {
    // Login
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPassword123!');
    await page.click('button[type="submit"]');

    await expect(page).toHaveURL(/\/dashboard/);

    // Mock the token is about to expire
    await page.evaluate(() => {
      const nearExpiry = Date.now() + (50 * 1000); // 50 seconds from now
      localStorage.setItem('access_token_expires_at', nearExpiry.toString());
    });

    // Wait for warning modal
    await page.waitForTimeout(2000);
    await expect(page.locator('text=Session Expiring Soon')).toBeVisible();

    // Mock successful refresh
    await page.route('**/auth/refresh', (route) => {
      route.fulfill({
        status: 200,
        body: JSON.stringify({
          access_token: 'new_token_here',
          token_type: 'bearer',
          expires_in: 900 // 15 minutes
        })
      });
    });

    // Click "Continue Session"
    await page.click('text=Continue Session');

    // Modal should close
    await expect(page.locator('text=Session Expiring Soon')).not.toBeVisible();

    // Should still be on dashboard
    await expect(page).toHaveURL(/\/dashboard/);
  });

  test('user gets logged out when refresh token expires', async ({ page }) => {
    // Login
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPassword123!');
    await page.click('button[type="submit"]');

    await expect(page).toHaveURL(/\/dashboard/);

    // Mock refresh token expired
    await page.route('**/auth/refresh', (route) => {
      route.fulfill({
        status: 401,
        body: JSON.stringify({
          detail: {
            code: 'INVALID_REFRESH_TOKEN',
            message: 'Refresh token not found in cookie. Please login again.'
          }
        })
      });
    });

    // Fast forward to trigger automatic refresh
    await fastForward(page, 14 * 60);

    // Trigger a request
    await page.reload();

    // Should be redirected to login
    await expect(page).toHaveURL(/\/login/);
    await expect(page.locator('text=Login')).toBeVisible();
  });

  test('cookie is set correctly in development (not secure)', async ({ page, context }) => {
    // Login
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPassword123!');
    await page.click('button[type="submit"]');

    await expect(page).toHaveURL(/\/dashboard/);

    // Check that refresh_token cookie exists
    const cookies = await context.cookies();
    const refreshCookie = cookies.find(c => c.name === 'refresh_token');

    expect(refreshCookie).toBeDefined();
    expect(refreshCookie?.httpOnly).toBe(true);
    expect(refreshCookie?.sameSite).toBe('Lax');

    // In development, secure should be false to work with HTTP
    // In production, it should be true
    const isProduction = process.env.NODE_ENV === 'production';
    expect(refreshCookie?.secure).toBe(isProduction);
  });

  test('JWT tokens have correct expiration times', async ({ page }) => {
    // Login
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPassword123!');
    await page.click('button[type="submit"]');

    await expect(page).toHaveURL(/\/dashboard/);

    // Check access token expiration
    const expiresAt = await page.evaluate(() => {
      return localStorage.getItem('access_token_expires_at');
    });

    expect(expiresAt).not.toBeNull();

    const expirationTime = parseInt(expiresAt!, 10);
    const now = Date.now();
    const timeUntilExpiration = (expirationTime - now) / 1000; // seconds

    // Should be approximately 15 minutes (900 seconds) ± 10 seconds
    expect(timeUntilExpiration).toBeGreaterThan(890);
    expect(timeUntilExpiration).toBeLessThan(910);
  });

  test('automatic refresh happens every 14 minutes', async ({ page }) => {
    // Login
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPassword123!');
    await page.click('button[type="submit"]');

    await expect(page).toHaveURL(/\/dashboard/);

    // Track refresh calls
    let refreshCallCount = 0;
    await page.route('**/auth/refresh', (route) => {
      refreshCallCount++;
      route.continue();
    });

    // Fast forward 14 minutes
    await fastForward(page, 14 * 60);
    await page.waitForTimeout(2000);

    // Should have made at least one refresh call
    expect(refreshCallCount).toBeGreaterThan(0);
  });
});
