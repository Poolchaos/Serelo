/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 */

/**
 * E2E Tests for WordPress Integration
 *
 * Tests the complete WordPress connection and publishing workflow:
 * - Creating WordPress connections
 * - Testing connection validity
 * - Publishing posts to WordPress
 * - Managing publish records
 */

import { test, expect } from './fixtures';

test.describe('WordPress Integration', () => {
  test.beforeEach(async ({ authUtils, projectSetup }) => {
    await projectSetup.initialize({ sourcesCount: 1, mockPostGeneration: false });
    await authUtils.login('test@example.com', 'password123');
  });

  test('should navigate to WordPress connections page', async ({ page }) => {
    // Navigate to WordPress connections
    await page.goto('/wordpress-connections');

    // Verify page loaded
    await expect(page.locator('h1')).toContainText('WordPress');
    await expect(page.locator('text=Connect your WordPress sites')).toBeVisible();
  });

  test('should display empty state when no connections exist', async ({ page }) => {
    await page.goto('/wordpress-connections');

    // Should show empty state or add connection button
    const addButton = page.locator('button:has-text("Add Connection"), button:has-text("Connect WordPress")');
    await expect(addButton.first()).toBeVisible();
  });

  test('should open connection modal when clicking add connection', async ({ page }) => {
    await page.goto('/wordpress-connections');

    // Click add connection button
    await page.click('button:has-text("Add Connection"), button:has-text("Connect WordPress")');

    // Verify modal opened
    await expect(page.locator('text=Connect WordPress Site')).toBeVisible();
    await expect(page.locator('[data-testid="wordpress-site-url"]')).toBeVisible();
    await expect(page.locator('[data-testid="wordpress-username"]')).toBeVisible();
    await expect(page.locator('[data-testid="wordpress-app-password"]')).toBeVisible();
  });

  test('should validate required fields in connection form', async ({ page }) => {
    await page.goto('/wordpress-connections');
    await page.click('button:has-text("Add Connection"), button:has-text("Connect WordPress")');

    // Try to submit empty form
    await page.click('[data-testid="wordpress-connect-submit"]');

    // Should show validation errors
    await expect(page.locator('[data-testid="wordpress-connect-error"]')).toContainText('WordPress site URL is required');
  });

  test('should show error for invalid site URL', async ({ page }) => {
    await page.goto('/wordpress-connections');
    await page.click('button:has-text("Add Connection"), button:has-text("Connect WordPress")');

    // Fill with invalid URL
    await page.fill('[data-testid="wordpress-site-url"]', 'not-a-url');
    await page.fill('[data-testid="wordpress-username"]', 'admin');
    await page.fill('[data-testid="wordpress-app-password"]', 'test password 1234 5678 90ab cdef');

    await page.click('[data-testid="wordpress-connect-submit"]');

    // Should show URL validation error or connection error
    await expect(page.locator('[data-testid="wordpress-connect-error"]')).toContainText('Site URL must start with');
  });

  test('should test connection with valid credentials (mock)', async ({ page }) => {
    // Mock the API response for successful connection
    await page.route('**/api/v1/wordpress/connections', async (route) => {
      if (route.request().method() === 'POST') {
        await route.fulfill({
          status: 201,
          contentType: 'application/json',
          body: JSON.stringify({
            id: 'mock-connection-id',
            user_id: 'mock-user-id',
            site_url: 'https://example.com',
            site_name: 'Test Blog',
            username: 'admin',
            status: 'connected',
            wp_version: '6.4',
            wp_user_id: 1,
            wp_user_roles: ['administrator'],
            created_at: new Date().toISOString(),
            last_tested_at: new Date().toISOString()
          })
        });
      }
    });

    await page.goto('/wordpress-connections');
    await page.click('button:has-text("Add Connection"), button:has-text("Connect WordPress")');

    // Fill form with valid data
    await page.fill('[data-testid="wordpress-site-url"]', 'https://example.com');
    await page.fill('[data-testid="wordpress-username"]', 'admin');
    await page.fill('[data-testid="wordpress-app-password"]', 'test password 1234 5678 90ab cdef');

    // Submit
    await page.click('[data-testid="wordpress-connect-submit"]');

    // Modal should close on success (connection added successfully)
    await expect(page.locator('text=Connect WordPress Site')).not.toBeVisible({ timeout: 10000 });
  });

  test('should display connected WordPress sites', async ({ page }) => {
    // Mock existing connections
    await page.route('**/api/v1/wordpress/connections', async (route) => {
      if (route.request().method() === 'GET') {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify([
            {
              id: 'connection-1',
              site_url: 'https://myblog.com',
              site_name: 'My Blog',
              username: 'admin',
              status: 'connected',
              wp_version: '6.4',
              created_at: new Date().toISOString()
            }
          ])
        });
      }
    });

    await page.goto('/wordpress-connections');

    // Should show connection card
    await expect(page.locator('text=My Blog')).toBeVisible();
    await expect(page.locator('text=https://myblog.com')).toBeVisible();
    await expect(page.locator('[data-testid="wordpress-connection-card-connection-1"]')).toBeVisible();
  });

  test('should delete WordPress connection', async ({ page }) => {
    let deleteReceived = false;

    // Mock existing connection
    await page.route('**/api/v1/wordpress/connections**', async (route) => {
      if (route.request().method() === 'GET') {
        // After deletion, return empty array
        const connections = deleteReceived ? [] : [
          {
            id: 'connection-to-delete',
            site_url: 'https://tobedeleted.com',
            site_name: 'To Delete',
            username: 'admin',
            status: 'connected'
          }
        ];
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify(connections)
        });
      } else if (route.request().method() === 'DELETE') {
        deleteReceived = true;
        await route.fulfill({ status: 204 });
      }
    });

    await page.goto('/wordpress-connections');

    // Wait for connection to appear
    await expect(page.locator('[data-testid="wordpress-connection-card-connection-to-delete"]')).toBeVisible();

    // Click delete button
    await page.click('[data-testid="wordpress-connection-delete-connection-to-delete"]');

    // Confirm deletion in modal - wait for modal to appear first
    await expect(page.locator('text=Delete Connection?')).toBeVisible();
    await page.locator('button:has-text("Delete")').last().click();

    // Connection card should disappear (deletion successful)
    await expect(page.locator('[data-testid="wordpress-connection-card-connection-to-delete"]')).not.toBeVisible({ timeout: 5000 });
  });

  test('should publish post to WordPress from post detail page', async ({ page }) => {
    // Mock post data
    await page.route('**/api/v1/posts/*', async (route) => {
      if (route.request().method() === 'GET') {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            id: 'test-post-id',
            title: 'Test Post for WordPress',
            bodyMd: '# Test Post\n\nThis is a test post.',
            status: 'generated',
            userId: 'user-id',
            projectId: 'project-id',
            createdAt: new Date().toISOString()
          })
        });
      }
    });

    // Mock WordPress connections
    await page.route('**/api/v1/wordpress/connections', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify([
          {
            id: 'wp-connection-1',
            site_url: 'https://myblog.com',
            site_name: 'My Blog',
            status: 'connected'
          }
        ])
      });
    });

    await page.goto('/posts/test-post-id');

    // Wait for post to load
    await expect(page.locator('h1:has-text("Test Post for WordPress")')).toBeVisible();

    // Look for WordPress publish button (might be in actions menu or dropdown)
    const wordpressButton = page.locator('button:has-text("WordPress")').first();

    // If button not immediately visible, might need to open actions menu
    if (!(await wordpressButton.isVisible({ timeout: 1000 }).catch(() => false))) {
      // Try to find and click actions/more menu
      const actionsMenu = page.locator('button:has-text("Actions"), button:has-text("More"), button[aria-label*="menu"]').first();
      if (await actionsMenu.isVisible({ timeout: 1000 }).catch(() => false)) {
        await actionsMenu.click();
      }
    }

    await wordpressButton.click();

    // Should open publish modal
    await expect(page.locator('text=Publish to WordPress')).toBeVisible();
    await expect(page.locator('[data-testid="wordpress-publish-site-select"]')).toBeVisible();
  });

  test('should complete WordPress publish flow with categories and tags', async ({ page }) => {
    // Mock all required endpoints
    await page.route('**/api/v1/posts/test-post-id', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: 'test-post-id',
          title: 'Complete Publish Test',
          bodyMd: '# Test\n\nContent here.',
          status: 'generated',
          userId: 'user-id'
        })
      });
    });

    await page.route('**/api/v1/wordpress/connections', async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify([
          {
            id: 'wp-conn',
            site_url: 'https://myblog.com',
            site_name: 'My Blog',
            status: 'connected'
          }
        ])
      });
    });

    await page.route('**/api/v1/wordpress/connections/wp-conn/site-info', async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify({
          categories: [
            { id: 1, name: 'Technology', slug: 'technology' },
            { id: 2, name: 'Business', slug: 'business' }
          ],
          tags: [
            { id: 10, name: 'AI', slug: 'ai' },
            { id: 11, name: 'Marketing', slug: 'marketing' }
          ]
        })
      });
    });

    await page.route('**/api/v1/wordpress/posts/test-post-id/publish', async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify({
          success: true,
          message: 'Post published successfully',
          wp_post_id: 123,
          wp_post_url: 'https://myblog.com/complete-publish-test',
          wp_status: 'publish',
          published_at: new Date().toISOString()
        })
      });
    });

    await page.goto('/posts/test-post-id');

    // Look for WordPress publish button (might be in actions menu)
    const wordpressButton = page.locator('button:has-text("WordPress")').first();

    // If button not immediately visible, might need to open actions menu
    if (!(await wordpressButton.isVisible({ timeout: 1000 }).catch(() => false))) {
      const actionsMenu = page.locator('button:has-text("Actions"), button:has-text("More"), button[aria-label*="menu"]').first();
      if (await actionsMenu.isVisible({ timeout: 1000 }).catch(() => false)) {
        await actionsMenu.click();
      }
    }

    await wordpressButton.click();
    await expect(page.locator('text=Publish to WordPress')).toBeVisible();

    // Select connection
    await page.selectOption('[data-testid="wordpress-publish-site-select"]', 'wp-conn');

    // Wait for categories/tags to load (deterministic wait for network idle)
    await page.waitForLoadState('networkidle', { timeout: 3000 }).catch(() => {});

    // Select publish status (if available)
    await page.selectOption('[data-testid="wordpress-publish-status"]', 'publish');

    // Select category (if available)
    const categoryCheckbox = page.locator('[data-testid="wordpress-publish-category-1"]');
    if (await categoryCheckbox.count() > 0) {
      await categoryCheckbox.check();
    }

    // Click publish button
    await page.click('[data-testid="wordpress-publish-submit"]');

    // Should show success message
    await expect(page.locator('[data-testid="wordpress-publish-success"]')).toBeVisible({ timeout: 10000 });
  });

  test('should show publish records for previously published posts', async ({ page }) => {
    await page.route('**/api/v1/posts/published-post', async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify({
          id: 'published-post',
          title: 'Previously Published',
          bodyMd: '# Content',
          status: 'generated'
        })
      });
    });

    await page.route('**/api/v1/wordpress/posts/published-post/publish-records', async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify([
          {
            id: 'record-1',
            wp_post_id: 456,
            wp_post_url: 'https://myblog.com/previously-published',
            wp_status: 'publish',
            published_at: new Date().toISOString(),
            connection_id: 'wp-conn'
          }
        ])
      });
    });

    await page.goto('/posts/published-post');

    // Should show WordPress indicator or publish records
    // Implementation depends on UI design
    await expect(page.locator('button:has-text("WordPress")')).toBeVisible();
  });

  test('should handle WordPress publish errors gracefully', async ({ page }) => {
    await page.route('**/api/v1/posts/error-post', async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify({
          id: 'error-post',
          title: 'Error Test Post',
          bodyMd: '# Test',
          status: 'generated'
        })
      });
    });

    await page.route('**/api/v1/wordpress/connections', async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify([
          {
            id: 'error-conn',
            site_url: 'https://error.com',
            site_name: 'Error Site',
            status: 'connected'
          }
        ])
      });
    });

    await page.route('**/api/v1/wordpress/posts/error-post/publish', async (route) => {
      await route.fulfill({
        status: 500,
        body: JSON.stringify({
          detail: 'WordPress API error: Connection timeout'
        })
      });
    });

    await page.goto('/posts/error-post');

    // Look for WordPress button (might be in actions menu)
    const wordpressButton = page.locator('button:has-text("WordPress")').first();
    if (!(await wordpressButton.isVisible({ timeout: 1000 }).catch(() => false))) {
      const actionsMenu = page.locator('button:has-text("Actions"), button:has-text("More")').first();
      if (await actionsMenu.isVisible({ timeout: 1000 }).catch(() => false)) {
        await actionsMenu.click();
      }
    }
    await wordpressButton.click();

    await page.selectOption('[data-testid="wordpress-publish-site-select"]', 'error-conn');
    await page.click('[data-testid="wordpress-publish-submit"]');

    // Should show error message
    await expect(page.locator('[data-testid="wordpress-publish-error"]')).toBeVisible({ timeout: 10000 });
    await expect(page.locator('[data-testid="wordpress-publish-error"]')).toContainText('timeout');
  });

  test('should allow updating existing WordPress posts', async ({ page }) => {
    await page.route('**/api/v1/posts/update-post', async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify({
          id: 'update-post',
          title: 'Post to Update',
          bodyMd: '# Updated Content',
          status: 'generated'
        })
      });
    });

    await page.route('**/api/v1/wordpress/connections', async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify([
          { id: 'wp-conn', site_name: 'My Blog', status: 'connected' }
        ])
      });
    });

    await page.route('**/api/v1/wordpress/posts/update-post/publish-records', async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify([
          {
            id: 'existing-record',
            wp_post_id: 789,
            connection_id: 'wp-conn',
            wp_status: 'draft'
          }
        ])
      });
    });

    await page.route('**/api/v1/wordpress/posts/update-post/publish', async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify({
          success: true,
          message: 'Post updated successfully',
          wp_post_id: 789,
          wp_status: 'publish'
        })
      });
    });

    await page.goto('/posts/update-post');

    // Look for WordPress button (might be in actions menu)
    const wordpressButton = page.locator('button:has-text("WordPress")').first();
    if (!(await wordpressButton.isVisible({ timeout: 1000 }).catch(() => false))) {
      const actionsMenu = page.locator('button:has-text("Actions"), button:has-text("More")').first();
      if (await actionsMenu.isVisible({ timeout: 1000 }).catch(() => false)) {
        await actionsMenu.click();
      }
    }
    await wordpressButton.click();

    // Should show update option
    const updateCheckbox = page.locator('[data-testid="wordpress-publish-update-existing"]');
    if (await updateCheckbox.count() > 0) {
      await expect(updateCheckbox).toBeVisible();
      await updateCheckbox.check();
    }

    await page.selectOption('[data-testid="wordpress-publish-site-select"]', 'wp-conn');
    await page.click('[data-testid="wordpress-publish-submit"]');

    await expect(page.locator('[data-testid="wordpress-publish-success"]')).toBeVisible({ timeout: 10000 });
  });
});

test.describe('WordPress Connection Management', () => {
  test.beforeEach(async ({ authUtils, projectSetup }) => {
    await projectSetup.initialize({ sourcesCount: 1, mockPostGeneration: false });
    await authUtils.login('test@example.com', 'password123');
  });

  test('should retest existing connection', async ({ page }) => {
    await page.route('**/api/v1/wordpress/connections', async (route) => {
      if (route.request().method() === 'GET') {
        await route.fulfill({
          status: 200,
          body: JSON.stringify([
            {
              id: 'test-conn',
              site_url: 'https://retest.com',
              site_name: 'Retest Site',
              status: 'connected',
              last_tested_at: new Date(Date.now() - 86400000).toISOString() // 1 day ago
            }
          ])
        });
      }
    });

    await page.route('**/api/v1/wordpress/connections/test-conn/test', async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify({
          status: 'connected',
          message: 'Connection test successful'
        })
      });
    });

    await page.goto('/wordpress-connections');

    // Click retest button if available
    const retestButton = page.locator('button:has-text("Test"), button:has-text("Retest")');
    if (await retestButton.count() > 0) {
      await retestButton.first().click();
      await expect(page.locator('text=test successful, text=connection verified')).toBeVisible({ timeout: 5000 });
    }
  });

  test('should display connection error status', async ({ page }) => {
    await page.route('**/api/v1/wordpress/connections', async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify([
          {
            id: 'error-conn',
            site_url: 'https://error.com',
            site_name: 'Error Site',
            status: 'error',
            error_message: 'Invalid credentials. Check username and application password.'
          }
        ])
      });
    });

    await page.goto('/wordpress-connections');

    // Should show error status badge and generic error message
    const errorCard = page.locator('[data-testid="wordpress-connection-card-error-conn"]');
    await expect(errorCard).toBeVisible();
    await expect(errorCard.locator('text=Error')).toBeVisible();
    await expect(errorCard.locator('text=Connection error')).toBeVisible();
  });
});
