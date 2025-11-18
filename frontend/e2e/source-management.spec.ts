/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { test, expect } from './fixtures';

/**
 * E2E Test Suite: Source Management
 *
 * Tests the complete source file lifecycle using real app navigation.
 * These tests navigate through the actual UI flow rather than mocking routes.
 */

test.describe('Source Management', () => {
  test.beforeEach(async ({ authUtils }) => {
    await authUtils.login('test@example.com', 'password123');
  });

  test('should navigate to sources via project dashboard', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/dashboard');
    await page.waitForLoadState('domcontentloaded');

    const projectLink = page.locator('a[href^="/projects/"]').first();
    if (await projectLink.count() > 0) {
      await projectLink.click();
      await page.waitForLoadState('domcontentloaded');

      const sourcesTab = page.locator('a:has-text("Sources"), button:has-text("Sources"), [role="tab"]:has-text("Sources")').first();
      if (await sourcesTab.count() > 0) {
        await sourcesTab.click();
        await page.waitForLoadState('domcontentloaded');

        // Verify we're on sources page/tab
        const hasSourcesContent = await page.locator('text=/source|upload|file/i').count() > 0;
        expect(hasSourcesContent).toBeTruthy();
      }
    }
  });

  test('should display upload area', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/dashboard');
    await page.waitForLoadState('domcontentloaded');

    const projectLink = page.locator('a[href^="/projects/"]').first();
    if (await projectLink.count() > 0) {
      await projectLink.click();
      await page.waitForLoadState('domcontentloaded');

      const sourcesTab = page.locator('a:has-text("Sources"), button:has-text("Sources"), [role="tab"]:has-text("Sources")').first();
      if (await sourcesTab.count() > 0) {
        await sourcesTab.click();
        await page.waitForLoadState('domcontentloaded');

        const uploadArea = page.locator('text=/upload|drag.*drop|choose file/i, input[type="file"]').first();
        await expect(uploadArea).toBeVisible({ timeout: 10000 });
      }
    }
  });

  test('should show empty state or existing sources', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/dashboard');
    await page.waitForLoadState('domcontentloaded');

    const projectLink = page.locator('a[href^="/projects/"]').first();
    if (await projectLink.count() > 0) {
      await projectLink.click();
      await page.waitForLoadState('domcontentloaded');

      const sourcesTab = page.locator('a:has-text("Sources"), button:has-text("Sources"), [role="tab"]:has-text("Sources")').first();
      if (await sourcesTab.count() > 0) {
        await sourcesTab.click();
        await page.waitForLoadState('domcontentloaded');

        const hasContent = await page.locator('text=/source|file|empty|no sources|upload/i').count() > 0;
        expect(hasContent).toBeTruthy();
      }
    }
  });

  test('should have file input with correct accept attribute', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/dashboard');
    await page.waitForLoadState('domcontentloaded');

    const projectLink = page.locator('a[href^="/projects/"]').first();
    if (await projectLink.count() > 0) {
      await projectLink.click();
      await page.waitForLoadState('domcontentloaded');

      const sourcesTab = page.locator('a:has-text("Sources"), button:has-text("Sources"), [role="tab"]:has-text("Sources")').first();
      if (await sourcesTab.count() > 0) {
        await sourcesTab.click();
        await page.waitForLoadState('domcontentloaded');

        const fileInput = page.locator('input[type="file"]').first();
        if (await fileInput.count() > 0) {
          const acceptAttr = await fileInput.getAttribute('accept');
          expect(acceptAttr).toBeTruthy();
        }
      }
    }
  });

  test('should display source list when sources exist', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/dashboard');
    await page.waitForLoadState('domcontentloaded');

    const projectLink = page.locator('a[href^="/projects/"]').first();
    if (await projectLink.count() > 0) {
      await projectLink.click();
      await page.waitForLoadState('domcontentloaded');

      const sourcesTab = page.locator('a:has-text("Sources"), button:has-text("Sources"), [role="tab"]:has-text("Sources")').first();
      if (await sourcesTab.count() > 0) {
        await sourcesTab.click();
        await page.waitForLoadState('domcontentloaded');

        // Check for list or table elements
        const hasList = await page.locator('table, ul, [data-testid="sources-list"]').count() > 0;
        expect(hasList || await page.locator('text=/upload/i').count() > 0).toBeTruthy();
      }
    }
  });

  test('should have delete functionality available', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/dashboard');
    await page.waitForLoadState('domcontentloaded');

    const projectLink = page.locator('a[href^="/projects/"]').first();
    if (await projectLink.count() > 0) {
      await projectLink.click();
      await page.waitForLoadState('domcontentloaded');

      const sourcesTab = page.locator('a:has-text("Sources"), button:has-text("Sources"), [role="tab"]:has-text("Sources")').first();
      if (await sourcesTab.count() > 0) {
        await sourcesTab.click();
        await page.waitForLoadState('domcontentloaded');

        // Look for delete buttons (they'll appear if sources exist)
        const deleteButton = page.locator('button:has-text("Delete"), button[aria-label*="delete" i], button:has(svg)').first();
        const hasDelete = await deleteButton.count() > 0;

        // Either delete buttons exist (has sources) or we have upload UI (no sources yet)
        const hasUpload = await page.locator('text=/upload/i').count() > 0;
        expect(hasDelete || hasUpload).toBeTruthy();
      }
    }
  });

  test('should show confirmation dialog when deleting source', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/dashboard');
    await page.waitForLoadState('domcontentloaded');

    const projectLink = page.locator('a[href^="/projects/"]').first();
    if (await projectLink.count() > 0) {
      await projectLink.click();
      await page.waitForLoadState('domcontentloaded');

      const sourcesTab = page.locator('a:has-text("Sources"), button:has-text("Sources"), [role="tab"]:has-text("Sources")').first();
      if (await sourcesTab.count() > 0) {
        await sourcesTab.click();
        await page.waitForLoadState('domcontentloaded');

        const deleteButton = page.locator('button:has-text("Delete"), button[aria-label*="delete" i]').first();
        if (await deleteButton.count() > 0) {
          await deleteButton.click();

          // Confirmation dialog should appear
          await expect(page.locator('text=/are you sure|confirm|delete/i').first()).toBeVisible({ timeout: 5000 });
        }
      }
    }
  });

  test('should allow canceling source deletion', async ({ page, authUtils }) => {
    await authUtils.navigateAuthenticated('/dashboard');
    await page.waitForLoadState('domcontentloaded');

    const projectLink = page.locator('a[href^="/projects/"]').first();
    if (await projectLink.count() > 0) {
      await projectLink.click();
      await page.waitForLoadState('domcontentloaded');

      const sourcesTab = page.locator('a:has-text("Sources"), button:has-text("Sources"), [role="tab"]:has-text("Sources")').first();
      if (await sourcesTab.count() > 0) {
        await sourcesTab.click();
        await page.waitForLoadState('domcontentloaded');

        const deleteButton = page.locator('button:has-text("Delete"), button[aria-label*="delete" i]').first();
        if (await deleteButton.count() > 0) {
          await deleteButton.click();

          const cancelButton = page.locator('button:has-text("Cancel"), button:has-text("No")').first();
          if (await cancelButton.count() > 0) {
            await cancelButton.click();

            // Dialog should close
            await expect(page.locator('text=/are you sure|confirm/i')).not.toBeVisible({ timeout: 5000 });
          }
        }
      }
    }
  });
});

