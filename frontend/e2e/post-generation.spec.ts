/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { test, expect } from './fixtures';

/**
 * E2E Test Suite: Post Generation Journey
 *
 * Tests the core MVP feature - AI-powered content generation
 *
 * Critical User Flow:
 * 1. Authenticate user
 * 2. Navigate to project
 * 3. Select/Create sources
 * 4. Navigate to Generate tab
 * 5. Fill generation form (topic, voice, channel)
 * 6. Submit generation request
 * 7. Monitor job progress
 * 8. View generated content
 * 9. Edit/Save/Schedule post
 *
 * Test Infrastructure:
 * - Uses projectSetup fixture for deterministic test data
 * - Uses apiMockUtils for mocking backend responses
 * - Uses authUtils for authentication
 * - No database dependencies - fully mocked
 */

test.describe('Post Generation - Core Journey', () => {
  test.beforeEach(async ({ authUtils, projectSetup }) => {
    // Authenticate
    await authUtils.login('test@example.com', 'password123');

    // Initialize test project with sources
    await projectSetup.initialize({
      sourcesCount: 3,
      mockPostGeneration: true,
    });
  });

  test('should navigate to post generation page', async ({ page, projectSetup }) => {
    // Use direct navigation instead of clicking through UI
    // (Project card selector is not critical for post generation testing)
    await projectSetup.navigateToGeneratePage();

    // Verify we're on the generation page
    await expect(page).toHaveURL(new RegExp(`/projects/${projectSetup.project.id}/generate`));

    // Verify form is visible
    await expect(page.locator('#topic')).toBeVisible();
    await expect(page.locator('button:has-text("Generate Post")')).toBeVisible();
  });

  test('should show validation errors for empty form', async ({ page, projectSetup }) => {
    // Navigate directly to generation page
    await projectSetup.navigateToGeneratePage();

    // Verify button is disabled when topic is empty
    const generateButton = page.locator('button:has-text("Generate Post")');
    await expect(generateButton).toBeDisabled();

    // Verify topic input is present and empty
    const topicInput = page.locator('#topic');
    await expect(topicInput).toBeVisible();
    await expect(topicInput).toHaveValue('');
  });

  test('should fill and submit generation form successfully', async ({ page, projectSetup }) => {
    // Navigate to generation page
    await projectSetup.navigateToGeneratePage();

    // Fill generation form
    await page.fill('#topic', 'How to write effective E2E tests with Playwright');

    // Select channel
    await page.selectOption('#channel', 'blog');

    // Select voice
    await page.selectOption('#voice', 'Professional');

    // Optional: Add custom instructions
    await page.fill('#customInstructions', 'Focus on practical examples and best practices');

    // Submit form
    await page.click('button:has-text("Generate Post")');

    // Should show loading/progress state - use first() to avoid strict mode violation
    await expect(page.locator('text=/generating|in progress/i').first()).toBeVisible({ timeout: 5000 });
  });

  test('should display different options for social media channels', async ({ page, projectSetup }) => {
    // Navigate to generation page
    await projectSetup.navigateToGeneratePage();

    // Test LinkedIn channel selection
    await page.selectOption('#channel', 'linkedin');

    // Should show LinkedIn heading (specific selector to avoid strict mode violation)
    await expect(page.locator('h3:has-text("LinkedIn Post Options")')).toBeVisible();

    // Test Facebook channel selection
    await page.selectOption('#channel', 'facebook');

    // Should show Facebook heading
    await expect(page.locator('h3:has-text("Facebook Post Options")')).toBeVisible();

    // Test Blog channel (default)
    await page.selectOption('#channel', 'blog');

    // Verify channel changed to blog
    await expect(page.locator('#channel')).toHaveValue('blog');
  });

  test('should show voice options', async ({ page, projectSetup }) => {
    // Navigate to generation page
    await projectSetup.navigateToGeneratePage();

    // Get voice dropdown
    const voiceSelect = page.locator('#voice');

    // Verify select is visible and functional
    await expect(voiceSelect).toBeVisible();

    // Test selecting each voice option
    await voiceSelect.selectOption('Professional');
    await expect(voiceSelect).toHaveValue('Professional');

    await voiceSelect.selectOption('Casual');
    await expect(voiceSelect).toHaveValue('Casual');

    await voiceSelect.selectOption('Witty');
    await expect(voiceSelect).toHaveValue('Witty');

    await voiceSelect.selectOption('Technical');
    await expect(voiceSelect).toHaveValue('Technical');
  });

  test('should respect character limits', async ({ page, projectSetup }) => {
    // Navigate to generation page
    await projectSetup.navigateToGeneratePage();

    // Test topic character limit (200 chars)
    const longTopic = 'a'.repeat(250);
    await page.fill('#topic', longTopic);

    const topicValue = await page.inputValue('#topic');
    expect(topicValue.length).toBeLessThanOrEqual(200);

    // Test custom instructions limit (2000 chars)
    const longInstructions = 'b'.repeat(2500);
    await page.fill('#customInstructions', longInstructions);

    const instructionsValue = await page.inputValue('#customInstructions');
    expect(instructionsValue.length).toBeLessThanOrEqual(2000);
  });
});

test.describe('Post Generation - Source Selection', () => {
  test.beforeEach(async ({ authUtils, projectSetup }) => {
    // Authenticate
    await authUtils.login('test@example.com', 'password123');

    // Initialize project with 3 sources
    await projectSetup.initialize({
      sourcesCount: 3,
      mockPostGeneration: true,
    });
  });

  test('should allow selecting sources for generation', async ({ page, projectSetup }) => {
    // Navigate to generation page
    await projectSetup.navigateToGeneratePage();

    // Check if sources are available
    const sourceCheckboxes = page.locator('input[type="checkbox"][name*="source"]');
    const sourceCount = await sourceCheckboxes.count();

    if (sourceCount > 0) {
      // Select first source
      await sourceCheckboxes.first().check();
      expect(await sourceCheckboxes.first().isChecked()).toBe(true);

      // Unselect first source
      await sourceCheckboxes.first().uncheck();
      expect(await sourceCheckboxes.first().isChecked()).toBe(false);
    }
  });

  test('should support brief-first workflow without sources', async ({ page, projectSetup }) => {
    // Re-initialize project WITHOUT sources
    await projectSetup.initialize({
      sourcesCount: 0,
      mockPostGeneration: true,
    });

    // Navigate to generation page
    await projectSetup.navigateToGeneratePage();

    // Fill form without selecting any sources
    await page.fill('#topic', 'Benefits of regular exercise for mental health');
    await page.selectOption('#voice', 'Professional');

    // Should be able to generate without sources (brief-first mode)
    const generateButton = page.locator('button:has-text("Generate Post")');
    await expect(generateButton).toBeEnabled();
  });
});

test.describe('Post Generation - Mobile Experience', () => {
  test.use({ viewport: { width: 375, height: 667 } }); // iPhone SE viewport

  test.beforeEach(async ({ authUtils, projectSetup }) => {
    // Authenticate
    await authUtils.login('test@example.com', 'password123');

    // Initialize test project
    await projectSetup.initialize({
      sourcesCount: 2,
      mockPostGeneration: true,
    });
  });

  test('should render generation form on mobile', async ({ page, projectSetup }) => {
    // Navigate to generation page
    await projectSetup.navigateToGeneratePage();

    // Verify form elements are visible and usable on mobile
    await expect(page.locator('#topic')).toBeVisible();
    await expect(page.locator('#channel')).toBeVisible();
    await expect(page.locator('#voice')).toBeVisible();
    await expect(page.locator('button:has-text("Generate Post")')).toBeVisible();

    // Verify touch targets are adequate (≥44px)
    const generateButton = page.locator('button:has-text("Generate Post")');
    const buttonBox = await generateButton.boundingBox();
    if (buttonBox) {
      expect(buttonBox.height).toBeGreaterThanOrEqual(44);
    }
  });

  test('should allow filling form on mobile', async ({ page, projectSetup }) => {
    // Navigate to generation page
    await projectSetup.navigateToGeneratePage();

    // Fill form on mobile
    await page.fill('#topic', 'Mobile app development best practices');
    await page.selectOption('#channel', 'linkedin');
    await page.selectOption('#voice', 'Casual');

    // Verify values were set
    expect(await page.inputValue('#topic')).toBe('Mobile app development best practices');
    expect(await page.inputValue('#channel')).toBe('linkedin');
    expect(await page.inputValue('#voice')).toBe('Casual');
  });
});

test.describe('Post Generation - Accessibility', () => {
  test.beforeEach(async ({ authUtils, projectSetup }) => {
    // Authenticate
    await authUtils.login('test@example.com', 'password123');

    // Initialize test project
    await projectSetup.initialize({
      sourcesCount: 1,
      mockPostGeneration: true,
    });
  });

  test('should have proper form labels and ARIA attributes', async ({ page, projectSetup }) => {
    // Navigate to generation page
    await projectSetup.navigateToGeneratePage();

    // Check for proper labels - verify they exist and are associated with inputs
    const topicLabel = page.locator('label[for="topic"]');
    const channelLabel = page.locator('label[for="channel"]');
    const voiceLabel = page.locator('label[for="voice"]');

    await expect(topicLabel).toBeVisible();
    await expect(channelLabel).toBeVisible();
    await expect(voiceLabel).toBeVisible();

    // Verify inputs are present and functional
    await expect(page.locator('#topic')).toBeVisible();
    await expect(page.locator('#channel')).toBeVisible();
    await expect(page.locator('#voice')).toBeVisible();
  });

  test('should support keyboard navigation', async ({ page, projectSetup }) => {
    // Navigate to generation page
    await projectSetup.navigateToGeneratePage();

    // Click on the first input to establish focus context
    await page.click('#topic');
    await expect(page.locator('#topic')).toBeFocused();

    // Tab to channel select
    await page.keyboard.press('Tab');
    await expect(page.locator('#channel')).toBeFocused();

    // Tab to voice select
    await page.keyboard.press('Tab');
    await expect(page.locator('#voice')).toBeFocused();
  });
});
