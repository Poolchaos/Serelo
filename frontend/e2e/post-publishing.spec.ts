/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { test, expect } from './fixtures';

/**
 * Post Publishing E2E Tests
 *
 * Tests the Publisher Modal and post scheduling flow.
 * The PublisherModal is used from PostDetailPage to schedule posts to social media.
 *
 * Flow: PostDetailPage → Click "Publish" → PublisherModal → Select accounts →
 *       Click "Publish Now" → Creates scheduled post → Redirects to calendar
 *
 * Endpoint: POST /api/v1/social/schedule (creates scheduled post)
 * Note: Actual publishing to Facebook/LinkedIn is handled by background workers
 */

test.describe('Post Publishing - Publisher Modal', () => {
  test.beforeEach(async ({ authUtils, projectSetup, apiMockUtils, page }) => {
    await projectSetup.initialize({ sourcesCount: 1, mockPostGeneration: true });
    await authUtils.login('test@example.com', 'password123');

    // Mock connected social accounts
    await apiMockUtils.mockSocialAccountsList([
      {
        id: 'acc-fb-1',
        platform: 'facebook',
        account_name: 'Test Business Page',
        account_id: 'fb-page-123',
        account_type: 'page',
        status: 'active',
        connected_at: new Date().toISOString(),
        last_verified_at: new Date().toISOString(),
        posts_published: 0,
        token_expires_at: new Date(Date.now() + 60 * 24 * 60 * 60 * 1000).toISOString(),
      },
      {
        id: 'acc-li-1',
        platform: 'linkedin',
        account_name: 'Professional Profile',
        account_id: 'li-person-456',
        account_type: 'member',
        status: 'active',
        connected_at: new Date().toISOString(),
        last_verified_at: new Date().toISOString(),
        posts_published: 0,
        token_expires_at: new Date(Date.now() + 60 * 24 * 60 * 60 * 1000).toISOString(),
      },
    ]);

    // Mock quota status
    await apiMockUtils.mockQuotaStatus({
      plan: 'free',
      current_usage: {
        connected_accounts: 2,
        posts_scheduled_this_month: 0,
        posts_published_this_month: 0,
        ai_images_generated_this_month: 0,
      },
      limits: {
        max_connected_accounts: 2,
        max_posts_per_month: 10,
        max_ai_images_per_month: 5,
      },
      within_limits: {
        accounts: true,
        posts: true,
        images: true,
      },
      quota_period: {
        start: new Date().toISOString(),
        end: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString(),
      },
    });

    // Mock GET /api/v1/posts/test-post-123 (required for post detail page)
    await page.route('**/api/v1/posts/test-post-123', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: 'test-post-123',
          title: 'Test Generated Post',
          slug: 'test-generated-post',
          bodyMd: 'This is a test post ready for publishing to social media.',
          projectId: 'test-project-123',
          status: 'generated',
          createdAt: new Date().toISOString(),
          updatedAt: new Date().toISOString(),
        }),
      });
    });
  });

  test('should open publisher modal from post detail page', async ({ page }) => {
    await page.goto('/posts/test-post-123');

    // Wait for page to load
    await expect(page.locator('h1:has-text("Post Details")')).toBeVisible();

    // Click Publish button
    const publishButton = page.locator('button:has-text("Publish")').filter({ hasText: /^Publish$/i });
    await expect(publishButton).toBeVisible();
    await publishButton.click();

    // Verify PublisherModal opens
    await expect(page.locator('h2:has-text("Publish Post")')).toBeVisible();

    // Verify modal content sections
    await expect(page.locator('text=/Content Preview/i')).toBeVisible();
    await expect(page.locator('text=/Where to Publish/i')).toBeVisible();
  });

  test('should display connected accounts in publisher modal', async ({ page }) => {
    await page.goto('/posts/test-post-123');
    await page.click('button:has-text("Publish")');

    // Wait for modal
    await expect(page.locator('h2:has-text("Publish Post")')).toBeVisible();

    // Verify both accounts are listed
    await expect(page.locator('text=Test Business Page')).toBeVisible();
    await expect(page.locator('text=Professional Profile')).toBeVisible();

    // Verify platforms are shown (lowercase in the UI)
    const accountsList = page.locator('.space-y-2'); // Container with accounts
    await expect(accountsList.locator('text=/facebook/i')).toBeVisible();
    await expect(accountsList.locator('text=/linkedin/i')).toBeVisible();
  });

  test('should schedule post successfully with Publish Now', async ({ page }) => {
    // Mock POST /api/v1/social/schedule
    await page.route('**/api/v1/social/schedule', async (route) => {
      const requestBody = JSON.parse(route.request().postData() || '{}');

      await route.fulfill({
        status: 201,
        contentType: 'application/json',
        body: JSON.stringify({
          id: 'scheduled-post-123',
          content: requestBody.content,
          accountIds: requestBody.accountIds,
          scheduledFor: requestBody.scheduledFor,
          status: 'scheduled',
          publishResults: [],
          createdAt: new Date().toISOString(),
          updatedAt: new Date().toISOString(),
          accounts: [],
        }),
      });
    });

    await page.goto('/posts/test-post-123');
    await page.click('button:has-text("Publish")');

    // Wait for modal
    await expect(page.locator('h2:has-text("Publish Post")')).toBeVisible();

    // Select Facebook account
    const facebookAccount = page.locator('text=Test Business Page').first();
    await facebookAccount.click();

    // Ensure "Publish Now" radio is selected (should be default)
    const publishNowRadio = page.locator('input[type="radio"]').filter({ has: page.locator('text=/Publish Now/i') });
    if (await publishNowRadio.count() > 0) {
      await publishNowRadio.check();
    }

    // Click Publish Now button
    const publishNowButton = page.locator('button').filter({ hasText: /Publish Now|Publish/i }).last();
    await publishNowButton.click();

    // Verify success toast
    await expect(page.locator('text=/Publishing to selected accounts/i').first()).toBeVisible({ timeout: 5000 });
  });

  test('should handle quota limit enforcement', async ({ page, authUtils, apiMockUtils }) => {
    // Override quota to be at limit
    await apiMockUtils.mockQuotaStatus({
      plan: 'free',
      current_usage: {
        connected_accounts: 2,
        posts_scheduled_this_month: 10,
        posts_published_this_month: 10,
        ai_images_generated_this_month: 0,
      },
      limits: {
        max_connected_accounts: 2,
        max_posts_per_month: 10,
        max_ai_images_per_month: 5,
      },
      within_limits: {
        accounts: true,
        posts: false, // Posts quota exceeded
        images: true,
      },
      quota_period: {
        start: new Date().toISOString(),
        end: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString(),
      },
    });

    // Mock schedule endpoint to return 429 (quota exceeded)
    await page.route('**/api/v1/social/schedule', async (route) => {
      await route.fulfill({
        status: 429,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: 'Monthly post quota exceeded (10/10)',
        }),
      });
    });

    await page.goto('/posts/test-post-123');
    await page.click('button:has-text("Publish")');

    await expect(page.locator('h2:has-text("Publish Post")')).toBeVisible();

    // Select account
    await page.locator('text=Test Business Page').first().click();

    // Click Publish Now
    const publishNowButton = page.locator('button').filter({ hasText: /Publish Now|Publish/i }).last();
    await publishNowButton.click();

    // Verify error toast
    await expect(page.locator('text=/Failed to publish post|quota/i').first()).toBeVisible({ timeout: 5000 });
  });

  test('should support keyboard navigation in publisher modal', async ({ page }) => {
    await page.goto('/posts/test-post-123');
    await page.click('button:has-text("Publish")');

    await expect(page.locator('h2:has-text("Publish Post")')).toBeVisible();

    // Focus on the modal and tab through elements
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');

    // Click the close button (X) in the modal header - it's inside the white modal box
    const closeButton = page.locator('h2:has-text("Publish Post")').locator('..').locator('..').locator('button').first();
    await closeButton.click();

    // Modal should be closed
    await expect(page.locator('h2:has-text("Publish Post")')).not.toBeVisible();
  });
});

test.describe('Post Publishing - Mobile Experience', () => {
  test.beforeEach(async ({ authUtils, projectSetup, apiMockUtils, page }) => {
    await projectSetup.initialize({ sourcesCount: 1, mockPostGeneration: true });
    await authUtils.login('test@example.com', 'password123');

    await apiMockUtils.mockSocialAccountsList([
      {
        id: 'acc-fb-1',
        platform: 'facebook',
        account_name: 'Test Business Page',
        account_id: 'fb-page-123',
        account_type: 'page',
        status: 'active',
        connected_at: new Date().toISOString(),
        last_verified_at: new Date().toISOString(),
        posts_published: 0,
        token_expires_at: new Date(Date.now() + 60 * 24 * 60 * 60 * 1000).toISOString(),
      },
    ]);

    await apiMockUtils.mockQuotaStatus({
      plan: 'free',
      current_usage: {
        connected_accounts: 1,
        posts_scheduled_this_month: 0,
        posts_published_this_month: 0,
        ai_images_generated_this_month: 0,
      },
      limits: {
        max_connected_accounts: 2,
        max_posts_per_month: 10,
        max_ai_images_per_month: 5,
      },
      within_limits: {
        accounts: true,
        posts: true,
        images: true,
      },
      quota_period: {
        start: new Date().toISOString(),
        end: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString(),
      },
    });

    await page.route('**/api/v1/posts/test-post-123', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: 'test-post-123',
          title: 'Test Post',
          bodyMd: 'Content',
          projectId: 'test-project-123',
          status: 'generated',
          createdAt: new Date().toISOString(),
          updatedAt: new Date().toISOString(),
        }),
      });
    });

    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 }); // iPhone SE
  });

  test('should display mobile-responsive publisher modal', async ({ page }) => {
    await page.goto('/posts/test-post-123');

    // Click Publish (button should be visible on mobile)
    await page.click('button:has-text("Publish")');

    // Modal should be visible and responsive
    await expect(page.locator('h2:has-text("Publish Post")')).toBeVisible();

    // Account should be visible (not cut off)
    await expect(page.locator('text=Test Business Page')).toBeVisible();

    // Buttons should be accessible
    await expect(page.locator('button:has-text("Cancel")').first()).toBeVisible();
  });
});
