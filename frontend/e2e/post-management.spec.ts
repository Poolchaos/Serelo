/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { test, expect } from './fixtures';

/**
 * Post Management E2E Tests
 *
 * Tests the PostsList component and post management features.
 * Covers:
 * - Viewing posts list in project
 * - Searching posts by title/content
 * - Filtering posts by status
 * - Sorting posts (date, word count, title)
 * - Bulk selection and bulk delete
 * - Individual post deletion
 * - Viewing post details
 * - Empty states
 * - Mobile experience
 *
 * Component: PostsList (used in /projects/:id route)
 * Endpoints: GET /api/v1/posts/projects/:id/posts, DELETE /api/v1/posts/:id
 */

test.describe('Post Management - Posts List', () => {
  test.beforeEach(async ({ authUtils, projectSetup, page }) => {
    await projectSetup.initialize({ sourcesCount: 1, mockPostGeneration: false });
    await authUtils.login('test@example.com', 'password123');

    // Mock GET /api/v1/posts/projects/test-project-123/posts with multiple posts
    await page.route('**/api/v1/posts/projects/test-project-123/posts**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          posts: [
            {
              id: 'post-1',
              title: 'Complete Guide to React Testing',
              slug: 'complete-guide-react-testing',
              bodyMd: 'This is a comprehensive guide about React testing best practices...',
              metaDescription: 'Learn React testing with this comprehensive guide',
              status: 'generated',
              wordCount: 2500,
              projectId: 'test-project-123',
              createdAt: new Date('2025-10-20').toISOString(),
              updatedAt: new Date('2025-10-20').toISOString(),
            },
            {
              id: 'post-2',
              title: 'Introduction to TypeScript',
              slug: 'introduction-typescript',
              bodyMd: 'TypeScript is a typed superset of JavaScript...',
              metaDescription: 'Get started with TypeScript',
              status: 'draft',
              wordCount: 1500,
              projectId: 'test-project-123',
              createdAt: new Date('2025-10-19').toISOString(),
              updatedAt: new Date('2025-10-19').toISOString(),
            },
            {
              id: 'post-3',
              title: 'Advanced CSS Techniques',
              slug: 'advanced-css-techniques',
              bodyMd: 'Modern CSS has powerful features like Grid and Flexbox...',
              metaDescription: 'Master advanced CSS features',
              status: 'published',
              wordCount: 3200,
              projectId: 'test-project-123',
              createdAt: new Date('2025-10-18').toISOString(),
              updatedAt: new Date('2025-10-18').toISOString(),
            },
            {
              id: 'post-4',
              title: 'Node.js Performance Tips',
              slug: 'nodejs-performance-tips',
              bodyMd: 'Optimize your Node.js applications with these tips...',
              metaDescription: 'Performance optimization for Node.js',
              status: 'generated',
              wordCount: 1800,
              projectId: 'test-project-123',
              createdAt: new Date('2025-10-17').toISOString(),
              updatedAt: new Date('2025-10-17').toISOString(),
            },
          ],
          total: 4,
          page: 1,
          pageSize: 20,
        }),
      });
    });
  });

  test('should display posts list in project', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/projects/test-project-123/posts');

    // Wait for posts to load
    await expect(page.locator('h2:has-text("Generated Posts")').first()).toBeVisible();

    // Verify posts are displayed
    await expect(page.locator('text=Complete Guide to React Testing')).toBeVisible();
    await expect(page.locator('text=Introduction to TypeScript')).toBeVisible();
    await expect(page.locator('text=Advanced CSS Techniques')).toBeVisible();
    await expect(page.locator('text=Node.js Performance Tips')).toBeVisible();

    // Verify post count
    await expect(page.locator('text=/4 posts/i')).toBeVisible();
  });

  test('should search posts by title', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/projects/test-project-123/posts');

    await expect(page.locator('h2:has-text("Generated Posts")').first()).toBeVisible();

    // Search for "TypeScript"
    const searchInput = page.locator('input[placeholder*="Search"]');
    await searchInput.fill('TypeScript');

    // Only TypeScript post should be visible
    await expect(page.locator('text=Introduction to TypeScript')).toBeVisible();
    await expect(page.locator('text=Complete Guide to React Testing')).not.toBeVisible();
    await expect(page.locator('text=Advanced CSS Techniques')).not.toBeVisible();

    // Clear search
    await searchInput.fill('');

    // All posts should be visible again
    await expect(page.locator('text=Complete Guide to React Testing')).toBeVisible();
    await expect(page.locator('text=Introduction to TypeScript')).toBeVisible();
  });

  test('should filter posts by status', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/projects/test-project-123/posts');

    await expect(page.locator('h2:has-text("Generated Posts")').first()).toBeVisible();

    // Filter by "draft"
    const statusFilter = page.locator('select').filter({ has: page.locator('option:has-text("Draft")') });
    await statusFilter.selectOption('draft');

    // Only draft post should be visible
    await expect(page.locator('text=Introduction to TypeScript')).toBeVisible();
    await expect(page.locator('text=Complete Guide to React Testing')).not.toBeVisible();

    // Filter by "published"
    await statusFilter.selectOption('published');

    // Only published post should be visible
    await expect(page.locator('text=Advanced CSS Techniques')).toBeVisible();
    await expect(page.locator('text=Introduction to TypeScript')).not.toBeVisible();

    // Show all
    await statusFilter.selectOption('all');
    await expect(page.locator('text=Complete Guide to React Testing')).toBeVisible();
  });

  test('should sort posts by different fields', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/projects/test-project-123/posts');

    await expect(page.locator('h2:has-text("Generated Posts")').first()).toBeVisible();

    // Default sort should be by date (most recent first)
    const postTitles = page.locator('[class*="font-semibold"]:has-text("Guide"), [class*="font-semibold"]:has-text("Introduction"), [class*="font-semibold"]:has-text("Advanced"), [class*="font-semibold"]:has-text("Node.js")');
    const firstPost = postTitles.first();
    await expect(firstPost).toContainText('Complete Guide'); // Most recent (Oct 20)

    // Sort by word count
    const sortSelect = page.locator('select').filter({ has: page.locator('option:has-text("Sort by Length")') });
    await sortSelect.selectOption('wordCount');

    // Should show longest first (desc by default)
    await expect(postTitles.first()).toContainText('Advanced CSS'); // 3200 words

    // Toggle sort direction
    const sortDirectionButton = page.locator('button[title*="Sort"]').filter({ has: page.locator('svg') });
    await sortDirectionButton.click();

    // Should show shortest first (asc)
    await expect(postTitles.first()).toContainText('Introduction'); // 1500 words
  });

  test('should select and delete multiple posts (bulk delete)', async ({ page, authUtils }) => {
    // Mock DELETE endpoints
    await page.route('**/api/v1/posts/post-1', async (route) => {
      await route.fulfill({ status: 204 });
    });
    await page.route('**/api/v1/posts/post-2', async (route) => {
      await route.fulfill({ status: 204 });
    });

    await authUtils.navigateAuthenticated('/projects/test-project-123/posts');

    await expect(page.locator('h2:has-text("Generated Posts")').first()).toBeVisible();

    // Select first two posts using checkboxes
    // Checkbox buttons contain CheckSquare or Square SVG icons
    const postCards = page.locator('[class*="border"][class*="rounded"]').filter({ hasText: /Complete Guide|Introduction/ });
    await postCards.first().locator('button', { has: page.locator('svg') }).first().click(); // First post checkbox
    await page.waitForLoadState('networkidle', { timeout: 1000 }).catch(() => {}); // Wait for state update
    await postCards.nth(1).locator('button', { has: page.locator('svg') }).first().click(); // Second post checkbox

    // Bulk action bar should appear
    await expect(page.locator('text=/2 posts? selected/i')).toBeVisible();

    // Click bulk delete button
    await page.locator('button:has-text("Delete")').filter({ hasText: /Delete/i }).first().click();

    // Confirm deletion
    await expect(page.locator('text=/Delete 2 post/i').first()).toBeVisible();
    await page.locator('button:has-text("Delete 2")').click();

    // Verify success toast
    await expect(page.locator('text=/Deleted 2 post/i')).toBeVisible({ timeout: 5000 });
  });

  test('should delete individual post', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/projects/test-project-123/posts');

    await expect(page.locator('h2:has-text("Generated Posts")').first()).toBeVisible();

    // Mock DELETE endpoint BEFORE any clicks
    await page.route('**/api/v1/posts/post-3', async (route) => {
      if (route.request().method() === 'DELETE') {
        await route.fulfill({ status: 204 });
      }
    });

    // Find and click delete button for "Advanced CSS Techniques"
    const postCard = page.locator('text=Advanced CSS Techniques').locator('..').locator('..');
    const deleteButton = postCard.locator('button:has-text("Delete")').last(); // Use last() to get the actual delete button
    await deleteButton.click();

    // Confirmation overlay should appear
    await expect(page.locator('text=/Delete "Advanced CSS Techniques"/i')).toBeVisible();

    // Click the confirm Delete button in the overlay
    const confirmOverlay = page.locator('.absolute.inset-0.bg-white.bg-opacity-95');
    await confirmOverlay.locator('button:has-text("Delete")').click();

    // Verify success toast
    await expect(page.locator('text=/Post deleted/i')).toBeVisible({ timeout: 5000 });
  });

  test('should navigate to post detail page', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/projects/test-project-123/posts');

    await expect(page.locator('h2:has-text("Generated Posts")').first()).toBeVisible();

    // Mock the post detail page GET
    await page.route('**/api/v1/posts/post-1', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: 'post-1',
          title: 'Complete Guide to React Testing',
          slug: 'complete-guide-react-testing',
          bodyMd: 'This is a comprehensive guide about React testing best practices...',
          metaDescription: 'Learn React testing',
          status: 'generated',
          wordCount: 2500,
          projectId: 'test-project-123',
          createdAt: new Date().toISOString(),
          updatedAt: new Date().toISOString(),
        }),
      });
    });

    // Click "View" button on first post
    const viewButton = page.locator('button:has-text("View")').first();
    await viewButton.click();

    // Verify navigation to post detail page
    await expect(page).toHaveURL(/\/posts\/post-1/);
    await expect(page.locator('h1:has-text("Post Details")')).toBeVisible();
  });

  test('should show empty state when no posts match filters', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/projects/test-project-123/posts');

    await expect(page.locator('h2:has-text("Generated Posts")').first()).toBeVisible();

    // Search for something that doesn't exist
    const searchInput = page.locator('input[placeholder*="Search"]');
    await searchInput.fill('ZZZ Nonexistent Post XYZ');

    // Empty state should appear
    await expect(page.locator('text=/No posts match/i')).toBeVisible();
    await expect(page.locator('text=/Clear filters/i')).toBeVisible();

    // Click clear filters
    await page.locator('button:has-text("Clear filters")').click();

    // Posts should be visible again
    await expect(page.locator('text=Complete Guide to React Testing')).toBeVisible();
  });

  test('should display status badges correctly', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/projects/test-project-123/posts');

    await expect(page.locator('h2:has-text("Generated Posts")').first()).toBeVisible();

    // Verify status badges are present (they're span elements with specific classes)
    await expect(page.locator('span.bg-gray-100.text-gray-700:has-text("Draft")').first()).toBeVisible();
    await expect(page.locator('span.bg-green-100.text-green-700:has-text("Published")').first()).toBeVisible();
  });
});

test.describe('Post Management - Empty State', () => {
  test.beforeEach(async ({ authUtils, projectSetup, page }) => {
    await projectSetup.initialize({ sourcesCount: 1, mockPostGeneration: false });
    await authUtils.login('test@example.com', 'password123');

    // Mock empty posts list
    await page.route('**/api/v1/posts/projects/test-project-123/posts**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          posts: [],
          total: 0,
          page: 1,
          pageSize: 20,
        }),
      });
    });
  });

  test('should show empty state when project has no posts', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/projects/test-project-123/posts');

    // Empty state should be visible
    await expect(page.locator('text=/No posts yet/i')).toBeVisible();
    await expect(page.locator('text=/Generate your first post/i')).toBeVisible();
  });
});

test.describe('Post Management - Mobile Experience', () => {
  test.beforeEach(async ({ authUtils, projectSetup, page }) => {
    await projectSetup.initialize({ sourcesCount: 1, mockPostGeneration: false });
    await authUtils.login('test@example.com', 'password123');

    await page.route('**/api/v1/posts/projects/test-project-123/posts**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          posts: [
            {
              id: 'post-1',
              title: 'Mobile Test Post',
              slug: 'mobile-test-post',
              bodyMd: 'Content for mobile testing',
              status: 'generated',
              wordCount: 1000,
              projectId: 'test-project-123',
              createdAt: new Date().toISOString(),
              updatedAt: new Date().toISOString(),
            },
          ],
          total: 1,
          page: 1,
          pageSize: 20,
        }),
      });
    });

    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 }); // iPhone SE
  });

  test('should display posts list on mobile', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/projects/test-project-123/posts');

    // Posts list should be visible
    await expect(page.locator('h2:has-text("Generated Posts")').first()).toBeVisible();
    await expect(page.locator('text=Mobile Test Post')).toBeVisible();

    // Search should be accessible
    const searchInput = page.locator('input[placeholder*="Search"]');
    await expect(searchInput).toBeVisible();

    // Filters should be accessible
    const statusFilter = page.locator('select').first();
    await expect(statusFilter).toBeVisible();
  });
});



