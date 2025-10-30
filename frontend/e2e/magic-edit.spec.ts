/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * Magic Edit Toolbar E2E Tests
 *
 * Tests for text selection, toolbar appearance, streaming edits,
 * and version history functionality.
 */

import { test, expect } from '@playwright/test';

// Test configuration
const BASE_URL = 'http://localhost:3000';
const TEST_EMAIL = 'test@example.com';
const TEST_PASSWORD = 'password123';

let testPostId: string;
let authToken: string;
let testProjectId: string;

test.describe('Magic Edit Toolbar', () => {
  test.beforeAll(async ({ request }) => {
    // Login and get auth token
    const loginResponse = await request.post(`${BASE_URL}/api/v1/auth/login`, {
      data: {
        email: TEST_EMAIL,
        password: TEST_PASSWORD,
      },
    });

    if (!loginResponse.ok()) {
      const errorText = await loginResponse.text();
      throw new Error(`Login failed: ${loginResponse.status()}\nError: ${errorText}`);
    }

    const loginData = await loginResponse.json();
    authToken = loginData.access_token;

    // Get or create a test project
    const projectsResponse = await request.get(`${BASE_URL}/api/v1/projects`, {
      headers: {
        Authorization: `Bearer ${authToken}`,
      },
    });

    if (!projectsResponse.ok()) {
      throw new Error(`Failed to fetch projects: ${projectsResponse.status()}`);
    }

    const projectsData = await projectsResponse.json();

    if (projectsData.projects && projectsData.projects.length > 0) {
      testProjectId = projectsData.projects[0].id;
    } else {
      // Create a test project
      const createProjectResponse = await request.post(`${BASE_URL}/api/v1/projects`, {
        headers: {
          Authorization: `Bearer ${authToken}`,
        },
        data: {
          name: 'E2E Test Project',
          description: 'Project for E2E testing',
        },
      });

      if (!createProjectResponse.ok()) {
        throw new Error(`Failed to create project: ${createProjectResponse.status()}`);
      }

      const newProject = await createProjectResponse.json();
      testProjectId = newProject.id;
    }

    // Seed a test post directly via MongoDB seed script
    const seedResponse = await request.post(`${BASE_URL}/api/v1/test/seed-post`, {
      headers: {
        Authorization: `Bearer ${authToken}`,
      },
      data: {
        projectId: testProjectId,
        content: `# Test Post for Magic Edit

This is a comprehensive test post with multiple paragraphs of content. The Magic Edit toolbar should appear when text is selected from this content.

## Section 1

This paragraph contains detailed information that can be edited, expanded, shortened, or rewritten using the Magic Edit feature. It's important to have enough content to test various selection scenarios.

## Section 2

Another paragraph with different content to ensure we have variety for testing. This allows us to test selecting different parts of the document and applying various transformations.`,
      },
    });

    if (seedResponse.ok()) {
      const seedData = await seedResponse.json();
      testPostId = seedData.postId;
      console.log(`Created test post: ${testPostId}`);
    } else {
      // Fallback: try to get existing posts
      const postsResponse = await request.get(`${BASE_URL}/api/v1/posts/projects/${testProjectId}/posts?page=1&page_size=1`, {
        headers: {
          Authorization: `Bearer ${authToken}`,
        },
      });

      if (postsResponse.ok()) {
        const postsData = await postsResponse.json();
        if (postsData.posts && postsData.posts.length > 0) {
          testPostId = postsData.posts[0].id;
          console.log(`Using existing test post: ${testPostId}`);
        } else {
          throw new Error('No test endpoint available and no posts found. Please ensure test setup is complete.');
        }
      } else {
        throw new Error('Failed to seed or find test posts');
      }
    }
  });

  test.beforeEach(async ({ page }) => {
    // Login before each test
    await page.goto(`${BASE_URL}/login`);
    await page.fill('input[type="email"]', TEST_EMAIL);
    await page.fill('input[type="password"]', TEST_PASSWORD);
    await page.click('button[type="submit"]');
    await page.waitForURL('**/dashboard');

    // Navigate to test post
    await page.goto(`${BASE_URL}/posts/${testPostId}`);
    await page.waitForSelector('[data-testid="post-content"]', { timeout: 10000 });
  });

  test('should detect text selection and show toolbar', async ({ page }) => {
    // Select text
    const contentElement = page.locator('[data-testid="post-content"] p').first();
    await contentElement.waitFor({ state: 'visible' });

    // Select first paragraph using JavaScript and trigger selection event
    await page.evaluate(() => {
      const paragraph = document.querySelector('[data-testid="post-content"] p');
      if (!paragraph) return;

      const range = document.createRange();
      range.selectNodeContents(paragraph);

      const selection = window.getSelection();
      if (selection) {
        selection.removeAllRanges();
        selection.addRange(range);
        
        // Trigger mouseup event to simulate user selection
        paragraph.dispatchEvent(new MouseEvent('mouseup', { bubbles: true }));
        document.dispatchEvent(new Event('selectionchange', { bubbles: true }));
      }
    });

    // Wait a bit for toolbar to appear
    await page.waitForTimeout(500);

    // Toolbar should appear
    const toolbar = page.locator('[aria-label="Magic Edit Toolbar"]');
    await expect(toolbar).toBeVisible({ timeout: 2000 });

    // Toolbar should show action buttons
    await expect(toolbar.locator('button:has-text("Rewrite")')).toBeVisible();
    await expect(toolbar.locator('button:has-text("Expand")')).toBeVisible();
    await expect(toolbar.locator('button:has-text("Shorten")')).toBeVisible();
    await expect(toolbar.locator('button:has-text("Simplify")')).toBeVisible();
  });

  test('should rewrite selected text with SSE streaming', async ({ page }) => {
    // Select a specific sentence
    await page.evaluate(() => {
      const paragraph = document.querySelector('[data-testid="post-content"] p');
      if (!paragraph) return;

      const text = paragraph.textContent || '';
      const startIndex = 0;
      const endIndex = Math.min(100, text.length);

      const range = document.createRange();
      const textNode = paragraph.firstChild;
      if (textNode) {
        range.setStart(textNode, startIndex);
        range.setEnd(textNode, endIndex);

        const selection = window.getSelection();
        if (selection) {
          selection.removeAllRanges();
          selection.addRange(range);
        }
      }
    });

    // Wait for toolbar
    const toolbar = page.locator('[aria-label="Magic Edit Toolbar"]');
    await toolbar.waitFor({ state: 'visible' });

    // Click Rewrite button
    await toolbar.locator('button:has-text("Rewrite")').click();

    // Should show streaming indicator
    const streamingDisplay = toolbar.locator('.bg-blue-50');
    await expect(streamingDisplay).toBeVisible({ timeout: 2000 });

    // Wait for streaming to complete (max 10 seconds)
    await expect(streamingDisplay).not.toBeVisible({ timeout: 10000 });

    // Content should be updated
    const updatedContent = page.locator('[data-testid="post-content"]');
    await expect(updatedContent).not.toBeEmpty();

    // Toast notification should appear
    const toast = page.locator('text=Content updated!');
    await expect(toast).toBeVisible({ timeout: 2000 });
  });

  test('should expand selected text', async ({ page }) => {
    // Select short text
    await page.evaluate(() => {
      const paragraph = document.querySelector('[data-testid="post-content"] p');
      if (!paragraph) return;

      const range = document.createRange();
      range.selectNodeContents(paragraph);

      const selection = window.getSelection();
      if (selection) {
        selection.removeAllRanges();
        selection.addRange(range);
      }
    });

    const toolbar = page.locator('[aria-label="Magic Edit Toolbar"]');
    await toolbar.waitFor({ state: 'visible' });

    // Get original text length
    const originalLength = await page.evaluate(() => {
      const paragraph = document.querySelector('[data-testid="post-content"] p');
      return paragraph?.textContent?.length || 0;
    });

    // Click Expand button
    await toolbar.locator('button:has-text("Expand")').click();

    // Wait for completion
    await page.waitForTimeout(8000);

    // New text should be longer
    const newLength = await page.evaluate(() => {
      const paragraph = document.querySelector('[data-testid="post-content"] p');
      return paragraph?.textContent?.length || 0;
    });

    expect(newLength).toBeGreaterThan(originalLength);
  });

  test('should shorten selected text', async ({ page }) => {
    // Select long paragraph
    await page.evaluate(() => {
      const paragraphs = Array.from(document.querySelectorAll('[data-testid="post-content"] p'));
      const longParagraph = paragraphs.find(p => (p.textContent?.length || 0) > 200);

      if (longParagraph) {
        const range = document.createRange();
        range.selectNodeContents(longParagraph);

        const selection = window.getSelection();
        if (selection) {
          selection.removeAllRanges();
          selection.addRange(range);
        }
      }
    });

    const toolbar = page.locator('[aria-label="Magic Edit Toolbar"]');
    await toolbar.waitFor({ state: 'visible' });

    // Click Shorten button
    await toolbar.locator('button:has-text("Shorten")').click();

    // Wait for completion
    await page.waitForTimeout(8000);

    // Verify content was shortened
    const toast = page.locator('text=Content updated!');
    await expect(toast).toBeVisible({ timeout: 2000 });
  });

  test('should execute custom command', async ({ page }) => {
    // Select text
    await page.evaluate(() => {
      const paragraph = document.querySelector('[data-testid="post-content"] p');
      if (!paragraph) return;

      const range = document.createRange();
      range.selectNodeContents(paragraph);

      const selection = window.getSelection();
      if (selection) {
        selection.removeAllRanges();
        selection.addRange(range);
      }
    });

    const toolbar = page.locator('[aria-label="Magic Edit Toolbar"]');
    await toolbar.waitFor({ state: 'visible' });

    // Click Custom Command button
    await toolbar.locator('button:has-text("Custom Command")').click();

    // Input custom instruction
    const customInput = toolbar.locator('input[placeholder*="Add more examples"]');
    await expect(customInput).toBeVisible();
    await customInput.fill('Add 3 bullet points summarizing this');

    // Submit
    await toolbar.locator('button:has-text("Apply")').click();

    // Wait for streaming
    await page.waitForTimeout(8000);

    // Verify update
    const toast = page.locator('text=Content updated!');
    await expect(toast).toBeVisible({ timeout: 2000 });
  });

  test('should change tone via dropdown', async ({ page }) => {
    // Select text
    await page.evaluate(() => {
      const paragraph = document.querySelector('[data-testid="post-content"] p');
      if (!paragraph) return;

      const range = document.createRange();
      range.selectNodeContents(paragraph);

      const selection = window.getSelection();
      if (selection) {
        selection.removeAllRanges();
        selection.addRange(range);
      }
    });

    const toolbar = page.locator('[aria-label="Magic Edit Toolbar"]');
    await toolbar.waitFor({ state: 'visible' });

    // Open tone dropdown
    await toolbar.locator('button:has-text("Professional")').click();

    // Select "Casual" tone
    await toolbar.locator('button:has-text("Casual")').click();

    // Tone should be updated
    await expect(toolbar.locator('button:has-text("Casual")')).toBeVisible();

    // Click Rewrite with new tone
    await toolbar.locator('button:has-text("Rewrite")').click();

    // Wait for completion
    await page.waitForTimeout(8000);
  });

  test('should dismiss toolbar on X button click', async ({ page }) => {
    // Select text
    await page.evaluate(() => {
      const paragraph = document.querySelector('[data-testid="post-content"] p');
      if (!paragraph) return;

      const range = document.createRange();
      range.selectNodeContents(paragraph);

      const selection = window.getSelection();
      if (selection) {
        selection.removeAllRanges();
        selection.addRange(range);
      }
    });

    const toolbar = page.locator('[aria-label="Magic Edit Toolbar"]');
    await toolbar.waitFor({ state: 'visible' });

    // Click dismiss button
    await toolbar.locator('button[aria-label="Close"]').click();

    // Toolbar should disappear
    await expect(toolbar).not.toBeVisible({ timeout: 1000 });
  });
});

test.describe('Version History', () => {
  test.beforeEach(async ({ page }) => {
    // Login and navigate
    await page.goto(`${BASE_URL}/login`);
    await page.fill('input[type="email"]', TEST_EMAIL);
    await page.fill('input[type="password"]', TEST_PASSWORD);
    await page.click('button[type="submit"]');
    await page.waitForURL('**/dashboard');

    await page.goto(`${BASE_URL}/posts/${testPostId}`);
    await page.waitForSelector('[data-testid="post-content"]');
  });

  test('should open version history panel', async ({ page }) => {
    // Click Versions button
    await page.locator('button:has-text("Versions")').click();

    // Panel should open
    const panel = page.locator('text=Version History');
    await expect(panel).toBeVisible({ timeout: 2000 });
  });

  test('should display version list', async ({ page }) => {
    // Open panel
    await page.locator('button:has-text("Versions")').click();

    // Wait for versions to load
    await page.waitForTimeout(2000);

    // Should show version cards
    const versionCards = page.locator('[aria-label*="Version"]');
    const count = await versionCards.count();

    expect(count).toBeGreaterThan(0);
  });

  test('should restore previous version', async ({ page }) => {
    // Open panel
    await page.locator('button:has-text("Versions")').click();
    await page.waitForTimeout(2000);

    // Find restore button for first version
    const restoreButton = page.locator('button[title="Restore this version"]').first();

    if (await restoreButton.count() > 0) {
      await restoreButton.click();

      // Confirm dialog
      page.on('dialog', dialog => dialog.accept());

      // Wait for restore
      await page.waitForTimeout(2000);

      // Success toast
      const toast = page.locator('text=Restored to version');
      await expect(toast).toBeVisible({ timeout: 2000 });

      // Panel should close
      const panel = page.locator('text=Version History');
      await expect(panel).not.toBeVisible({ timeout: 2000 });
    }
  });

  test('should show version preview on click', async ({ page }) => {
    // Open panel
    await page.locator('button:has-text("Versions")').click();
    await page.waitForTimeout(2000);

    // Click a version card
    const versionCard = page.locator('[aria-label*="Version"]').first();
    await versionCard.click();

    // Preview should expand
    const preview = page.locator('text=Preview:');
    await expect(preview).toBeVisible({ timeout: 1000 });
  });

  test('should close version history panel', async ({ page }) => {
    // Open panel
    await page.locator('button:has-text("Versions")').click();

    const panel = page.locator('text=Version History');
    await expect(panel).toBeVisible();

    // Click close button
    await page.locator('button[aria-label="Close"]').first().click();

    // Panel should close
    await expect(panel).not.toBeVisible({ timeout: 1000 });
  });
});

test.describe('Error Handling', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto(`${BASE_URL}/login`);
    await page.fill('input[type="email"]', TEST_EMAIL);
    await page.fill('input[type="password"]', TEST_PASSWORD);
    await page.click('button[type="submit"]');
    await page.waitForURL('**/dashboard');

    await page.goto(`${BASE_URL}/posts/${testPostId}`);
    await page.waitForSelector('[data-testid="post-content"]');
  });

  test('should handle empty custom instruction', async ({ page }) => {
    // Select text
    await page.evaluate(() => {
      const paragraph = document.querySelector('[data-testid="post-content"] p');
      if (!paragraph) return;

      const range = document.createRange();
      range.selectNodeContents(paragraph);

      const selection = window.getSelection();
      if (selection) {
        selection.removeAllRanges();
        selection.addRange(range);
      }
    });

    const toolbar = page.locator('[aria-label="Magic Edit Toolbar"]');
    await toolbar.waitFor({ state: 'visible' });

    // Click Custom Command
    await toolbar.locator('button:has-text("Custom Command")').click();

    // Try to submit without input
    const applyButton = toolbar.locator('button:has-text("Apply")');
    await expect(applyButton).toBeDisabled();
  });

  test('should handle API errors gracefully', async ({ page }) => {
    // Intercept API and force error
    await page.route('**/api/v1/posts/*/edit-selection', route => {
      route.fulfill({ status: 500, body: 'Internal Server Error' });
    });

    // Select and try to edit
    await page.evaluate(() => {
      const paragraph = document.querySelector('[data-testid="post-content"] p');
      if (!paragraph) return;

      const range = document.createRange();
      range.selectNodeContents(paragraph);

      const selection = window.getSelection();
      if (selection) {
        selection.removeAllRanges();
        selection.addRange(range);
      }
    });

    const toolbar = page.locator('[aria-label="Magic Edit Toolbar"]');
    await toolbar.waitFor({ state: 'visible' });

    await toolbar.locator('button:has-text("Rewrite")').click();

    // Error should be displayed
    const errorMessage = toolbar.locator('.bg-red-50');
    await expect(errorMessage).toBeVisible({ timeout: 3000 });
  });
});
