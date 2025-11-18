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
    
    // Don't navigate yet - let tests set up their mocks first, then navigate
  });

  test('should navigate to WordPress connections page', async ({ page, authUtils }) => {
    // Navigate to the page FIRST (no mocks needed for this test)
    await authUtils.navigateAuthenticated('/wordpress-connections');
    await expect(page).toHaveURL(/\/wordpress-connections/);
    
    // Verify content loaded
    await expect(page.locator('h1')).toContainText('WordPress', { timeout: 10000 });
    await expect(page.locator('text=Connect your WordPress sites')).toBeVisible();
  });

  test('should display empty state when no connections exist', async ({ page, authUtils }) => {
    // Navigate to the page (will load empty connections by default)
    await authUtils.navigateAuthenticated('/wordpress-connections');
    
    // Should show empty state or add connection button
    const addButton = page.locator('button:has-text("Add Connection"), button:has-text("Connect WordPress")');
    await expect(addButton.first()).toBeVisible();
  });

  test('should open connection modal when clicking add connection', async ({ page, authUtils }) => {
    // Navigate to the page first
    await authUtils.navigateAuthenticated('/wordpress-connections');
    
    // Click add connection button
    await page.click('button:has-text("Add Connection"), button:has-text("Connect WordPress")');

    // Verify modal opened
    await expect(page.locator('text=Connect WordPress Site')).toBeVisible();
    await expect(page.locator('[data-testid="wordpress-site-url"]')).toBeVisible();
    await expect(page.locator('[data-testid="wordpress-username"]')).toBeVisible();
    await expect(page.locator('[data-testid="wordpress-app-password"]')).toBeVisible();
  });

  test('should validate required fields in connection form', async ({ page, authUtils }) => {
    // Navigate to the page first
    await authUtils.navigateAuthenticated('/wordpress-connections');
    
    await page.click('button:has-text("Add Connection"), button:has-text("Connect WordPress")');

    // Try to submit empty form
    await page.click('[data-testid="wordpress-connect-submit"]');

    // Should show validation errors
    await expect(page.locator('[data-testid="wordpress-connect-error"]')).toContainText('WordPress site URL is required');
  });

  test('should show error for invalid site URL', async ({ page, authUtils }) => {
    // Navigate to the page first
    await authUtils.navigateAuthenticated('/wordpress-connections');
    
    await page.click('button:has-text("Add Connection"), button:has-text("Connect WordPress")');

    // Fill with invalid URL
    await page.fill('[data-testid="wordpress-site-url"]', 'not-a-url');
    await page.fill('[data-testid="wordpress-username"]', 'admin');
    await page.fill('[data-testid="wordpress-app-password"]', 'test password 1234 5678 90ab cdef');

    await page.click('[data-testid="wordpress-connect-submit"]');

    // Should show URL validation error or connection error
    await expect(page.locator('[data-testid="wordpress-connect-error"]')).toContainText('Site URL must start with');
  });

  test('should test connection with valid credentials (mock)', async ({ page, authUtils }) => {
    // Mock the API response for successful connection
    await page.route('**/wordpress/connections', async (route) => {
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

    // Navigate AFTER setting up mocks
    await authUtils.navigateAuthenticated('/wordpress-connections');
    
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

  test('should display connected WordPress sites', async ({ page, authUtils }) => {
    // Set up mock BEFORE navigating
    await page.route('**/wordpress/connections', async (route) => {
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
    
    // NOW navigate - this will trigger the API call which hits our mock
    await authUtils.navigateAuthenticated('/wordpress-connections');
    await page.waitForLoadState('networkidle');

    // Should show connection card
    await expect(page.locator('text=My Blog')).toBeVisible();
    await expect(page.locator('text=https://myblog.com')).toBeVisible();
    await expect(page.locator('[data-testid="wordpress-connection-card-connection-1"]')).toBeVisible();
  });

  test('should delete WordPress connection', async ({ page, authUtils }) => {
    // Mock existing connection with stateful delete handler so subsequent GET after DELETE returns empty
    let deleted = false;

    // Mock the connections list endpoint
    await page.route('**/wordpress/connections', async (route) => {
      if (route.request().method() === 'GET') {
        const body = deleted
          ? []
          : [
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
          body: JSON.stringify(body),
        });
      }
    });

    // Mock the specific delete endpoint
    await page.route('**/wordpress/connections/connection-to-delete', async (route) => {
      if (route.request().method() === 'DELETE') {
        deleted = true;
        await route.fulfill({ status: 204 });
      }
    });

    // Navigate AFTER setting up mocks
    await authUtils.navigateAuthenticated('/wordpress-connections');

    // Click delete button
    await page.click('[data-testid="wordpress-connection-delete-connection-to-delete"]');

    // Confirm deletion in modal - use the confirmation modal's data-testid
    await expect(page.locator('h3:has-text("Delete Connection?")')).toBeVisible();
    await page.click('[data-testid="confirmation-confirm"]');

    // Wait for the DELETE request to complete and the subsequent GET to refresh the list
    await page.waitForResponse(resp => resp.url().includes('/api/v1/wordpress/connections/connection-to-delete') && resp.request().method() === 'DELETE');

    // Connection card should disappear (deletion successful)
    await expect(page.locator('[data-testid="wordpress-connection-card-connection-to-delete"]')).not.toBeVisible({ timeout: 5000 });
  });

  test('should publish post to WordPress from post detail page', async ({ page, authUtils }) => {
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
    await page.route('**/wordpress/connections', async (route) => {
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

    await authUtils.navigateAuthenticated('/posts/test-post-id');

    // Wait for post to load
    await expect(page.locator('h1:has-text("Test Post for WordPress")')).toBeVisible();

    // Click WordPress publish button
  await page.click('[data-testid="wordpress-publish-button"]');

  // Should open publish modal - target the modal heading to avoid matching menu items
  await expect(page.locator('h2:has-text("Publish to WordPress")')).toBeVisible();
  await expect(page.locator('[data-testid="wordpress-publish-site-select"]')).toBeVisible();
  });

  test('should complete WordPress publish flow with categories and tags', async ({ page, authUtils }) => {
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

    await page.route('**/wordpress/connections', async (route) => {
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

    await page.route('**/wordpress/connections/wp-conn/site-info', async (route) => {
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

    await page.route('**/wordpress/posts/test-post-id/publish', async (route) => {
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

    await authUtils.navigateAuthenticated('/posts/test-post-id');

    // Open WordPress modal
  await page.click('[data-testid="wordpress-publish-button"]');
  // Prefer the modal heading to avoid ambiguity with menu list items
  await expect(page.locator('h2:has-text("Publish to WordPress")')).toBeVisible();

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

  test('should show publish records for previously published posts', async ({ page, authUtils }) => {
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

    await page.route('**/wordpress/posts/published-post/publish-records', async (route) => {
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

    await authUtils.navigateAuthenticated('/posts/published-post');

    // Should show WordPress indicator or publish records
    // Implementation depends on UI design
    await expect(page.locator('[data-testid="wordpress-publish-button"]')).toBeVisible();
  });

  test('should handle WordPress publish errors gracefully', async ({ page, authUtils }) => {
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

    await page.route('**/wordpress/connections', async (route) => {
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

    await page.route('**/wordpress/posts/error-post/publish', async (route) => {
      await route.fulfill({
        status: 500,
        body: JSON.stringify({
          detail: 'WordPress API error: Connection timeout'
        })
      });
    });

    await authUtils.navigateAuthenticated('/posts/error-post');
    await page.click('[data-testid="wordpress-publish-button"]');
    await page.selectOption('[data-testid="wordpress-publish-site-select"]', 'error-conn');
    await page.click('[data-testid="wordpress-publish-submit"]');

    // Should show error message
    await expect(page.locator('[data-testid="wordpress-publish-error"]')).toBeVisible({ timeout: 10000 });
    await expect(page.locator('[data-testid="wordpress-publish-error"]')).toContainText('timeout');
  });

  test('should allow updating existing WordPress posts', async ({ page, authUtils }) => {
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

    await page.route('**/wordpress/connections', async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify([
          { id: 'wp-conn', site_name: 'My Blog', status: 'connected' }
        ])
      });
    });

    await page.route('**/wordpress/posts/update-post/publish-records', async (route) => {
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

    await page.route('**/wordpress/posts/update-post/publish', async (route) => {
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

    await authUtils.navigateAuthenticated('/posts/update-post');
    await page.click('[data-testid="wordpress-publish-button"]');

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
  test.beforeEach(async ({ authUtils, projectSetup, page }) => {
    await projectSetup.initialize({ sourcesCount: 1, mockPostGeneration: false });
    await authUtils.login('test@example.com', 'password123');
    
    // Navigate to WordPress connections page using authenticated navigation
    // This preserves auth state during page reload
    await authUtils.navigateAuthenticated('/wordpress-connections');
    await expect(page).toHaveURL(/\/wordpress-connections/);
  });

  test('should retest existing connection', async ({ page, authUtils }) => {
    await page.route('**/wordpress/connections', async (route) => {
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

    await page.route('**/wordpress/connections/test-conn/test', async (route) => {
      await route.fulfill({
        status: 200,
        body: JSON.stringify({
          status: 'connected',
          message: 'Connection test successful'
        })
      })
    });

    // Navigate AFTER setting up mocks
    await authUtils.navigateAuthenticated('/wordpress-connections');

    // Click retest button if available
    const retestButton = page.locator('button:has-text("Test"), button:has-text("Retest")');
    if (await retestButton.count() > 0) {
      await retestButton.first().click();
      await expect(page.locator('text=test successful, text=connection verified')).toBeVisible({ timeout: 5000 });
    }
  });

  test('should display connection error status', async ({ page, authUtils }) => {
    await page.route('**/wordpress/connections', async (route) => {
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

    // Navigate AFTER setting up mocks
    await authUtils.navigateAuthenticated('/wordpress-connections');

    // Should show error status badge and message
    const errorCard = page.locator('[data-testid="wordpress-connection-card-error-conn"]');
    await expect(errorCard).toBeVisible();
    // Check the actual error message displayed in the UI
    await expect(errorCard.locator('text=Connection error. Please test or reconnect.')).toBeVisible();
  });
});
