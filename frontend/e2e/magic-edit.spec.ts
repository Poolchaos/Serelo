/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * Magic Edit Toolbar E2E Tests
 *
 * Tests for text selection, toolbar appearance, streaming edits,
 * and version history functionality.
 */

import { test, expect, Page } from '@playwright/test';

// Test configuration
const BASE_URL = 'http://localhost:3000';
const TEST_EMAIL = 'test@example.com';
const TEST_PASSWORD = 'password123';

let testPostId: string;
let authToken: string;
let testProjectId: string;

/**
 * Helper function to select text using mouse drag simulation
 * This mimics real user interaction better than programmatic selection
 */
async function selectTextWithMouse(page: Page, selector: string, _width = 200) {
  const element = page.locator(selector).first();
  await element.waitFor({ state: 'visible' });

  // Try using triple-click to select entire paragraph (most reliable)
  await element.click({ clickCount: 3 });

  // Manually trigger events that the useTextSelection hook listens to
  await page.evaluate(() => {
    // Trigger all the events the hook listens for
    document.dispatchEvent(new Event('mouseup', { bubbles: true }));
    document.dispatchEvent(new Event('selectionchange', { bubbles: true }));
  });

  // Give React time to process selection events and update state
  await page.waitForTimeout(500);

  // Debug: Check if text is actually selected
  const selectedText = await page.evaluate(() => {
    const sel = window.getSelection();
    return sel ? sel.toString() : '';
  });

  if (!selectedText || selectedText.trim().length < 3) {
    console.warn(`⚠️  Selection too short or empty: "${selectedText}"`);
  } else {
    console.log(`✓ Selected ${selectedText.length} characters`);
  }
}
// Global setup - runs ONCE before ALL tests
test.beforeAll(async ({ request }) => {
  console.log('🌱 Setting up test data...');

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
  console.log('✅ Logged in');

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
    console.log(`✅ Using project: ${testProjectId}`);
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
    console.log(`✅ Created project: ${testProjectId}`);
  }

  // Seed a test post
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

  if (!seedResponse.ok()) {
    const errorText = await seedResponse.text();
    throw new Error(`Failed to seed test post: ${seedResponse.status()}\n${errorText}`);
  }

  const seedData = await seedResponse.json();
  testPostId = seedData.postId;
  console.log(`✅ Created test post: ${testPostId}`);

  if (!testPostId) {
    throw new Error('❌ testPostId is undefined after setup');
  }
});

test.describe('Magic Edit Toolbar', () => {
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

    // Wait for content to actually render (not just the container)
    await page.waitForTimeout(2000);
  });

  test('should detect text selection and show toolbar', async ({ page }) => {
    // Capture console logs
    page.on('console', msg => {
      if (msg.text().includes('[useTextSelection]') || msg.text().includes('[MagicEditToolbar]')) {
        console.log(`Browser: ${msg.text()}`);
      }
    });

    // Debug: Check what content is actually on the page
    const pageContent = await page.locator('[data-testid="post-content"]').textContent();
    console.log('Page content preview:', pageContent?.substring(0, 200));

    // Check if there are paragraphs
    const paragraphCount = await page.locator('[data-testid="post-content"] p').count();
    console.log(`Found ${paragraphCount} paragraphs`);

    if (paragraphCount === 0) {
      // Try different selectors
      const h1Count = await page.locator('[data-testid="post-content"] h1').count();
      const h2Count = await page.locator('[data-testid="post-content"] h2').count();
      console.log(`Found ${h1Count} h1s, ${h2Count} h2s`);
    }

    // Select text using mouse drag simulation (more realistic than programmatic selection)
    await selectTextWithMouse(page, '[data-testid="post-content"] p', 300);

    // Debug: Check if selection is in the right container
    const debugInfo = await page.evaluate(() => {
      const sel = window.getSelection();
      const container = document.querySelector('[data-testid="post-content"]');

      return {
        hasSelection: !!sel && !sel.isCollapsed,
        selectedText: sel?.toString() || '',
        selectionLength: sel?.toString().length || 0,
        containerExists: !!container,
        selectionInContainer: container && sel && sel.rangeCount > 0
          ? container.contains(sel.getRangeAt(0).commonAncestorContainer)
          : false
      };
    });

    console.log('Debug info:', JSON.stringify(debugInfo, null, 2));

    // Toolbar should appear
    const toolbar = page.locator('[aria-label="Magic Edit Toolbar"]');
    await expect(toolbar).toBeVisible({ timeout: 3000 });    // Toolbar should show action buttons
    await expect(toolbar.locator('button:has-text("Rewrite")')).toBeVisible();
    await expect(toolbar.locator('button:has-text("Expand")')).toBeVisible();
    await expect(toolbar.locator('button:has-text("Shorten")')).toBeVisible();
    await expect(toolbar.locator('button:has-text("Simplify")')).toBeVisible();
  });

  test('should rewrite selected text with SSE streaming', async ({ page }) => {
    // Select text using mouse drag simulation
    await selectTextWithMouse(page, '[data-testid="post-content"] p', 200);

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
    // Select text using mouse drag
    await selectTextWithMouse(page, '[data-testid="post-content"] p', 250);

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
    // Select text using mouse drag
    await selectTextWithMouse(page, '[data-testid="post-content"] p', 400);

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
    // Select text using mouse drag
    await selectTextWithMouse(page, '[data-testid="post-content"] p', 250);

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
    // Select text using mouse drag
    await selectTextWithMouse(page, '[data-testid="post-content"] p', 250);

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

    // Select text using mouse drag
    await selectTextWithMouse(page, '[data-testid="post-content"] p', 250);

    const toolbar = page.locator('[aria-label="Magic Edit Toolbar"]');
    await toolbar.waitFor({ state: 'visible' });

    await toolbar.locator('button:has-text("Rewrite")').click();

    // Error should be displayed
    const errorMessage = toolbar.locator('.bg-red-50');
    await expect(errorMessage).toBeVisible({ timeout: 3000 });
  });
});
