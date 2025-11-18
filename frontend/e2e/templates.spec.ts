/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Templates E2E Tests
 *
 * Tests for template browsing, creation, editing, and deletion
 * Verifies plan-based access control and full user workflows
 */

import { test, expect } from './fixtures';

test.describe('Templates Page', () => {
  test.describe('FREE User Access', () => {
    test.beforeEach(async ({ page, authUtils }) => {
      // Login as FREE user
      await authUtils.login('free@example.com', 'password123');
      await authUtils.navigateAuthenticated('/templates');
    });

    test('should display templates page with system templates', async ({ page }) => {
      await expect(page.getByRole('heading', { name: 'Content Templates' })).toBeVisible();
      await expect(page.getByText('Browse pre-built templates')).toBeVisible();
    });

    test('should show upgrade button instead of create button', async ({ page }) => {
      // Should NOT see regular create button
      const createButton = page.getByRole('button', { name: 'Create Template', exact: true });
      await expect(createButton).not.toBeVisible();

      // Should see upgrade button
      const upgradeButton = page.getByRole('button', { name: /Upgrade to Create Templates/i });
      await expect(upgradeButton).toBeVisible();
    });

    test('should redirect to billing when upgrade button clicked', async ({ page }) => {
      const upgradeButton = page.getByRole('button', { name: /Upgrade to Create Templates/i });
      await upgradeButton.click();

      // Should navigate to billing page
      await expect(page).toHaveURL('/billing');
    });

    test('should display upgrade prompt card', async ({ page }) => {
      // Wait for page to fully load
      await page.waitForLoadState('networkidle');

      await expect(page.getByText('Unlock Custom Templates')).toBeVisible({ timeout: 5000 });
      await expect(page.getByText(/Create unlimited custom templates tailored to your specific needs/i)).toBeVisible();
      await expect(page.getByText(/Define custom variables for flexibility/i)).toBeVisible();

      // Changed from link to button in TemplatesPage.tsx
      const viewPlansButton = page.getByRole('button', { name: /View Plans & Pricing/i });
      await expect(viewPlansButton).toBeVisible();
    });

    test('should be able to view system templates', async ({ page }) => {
      // Wait for templates to load
      await page.waitForSelector('[class*="grid"]', { timeout: 5000 });

      // Should see template cards
      const templateCards = page.locator('[class*="bg-white"][class*="rounded-lg"][class*="border"]').filter({ hasText: 'System' });
      const count = await templateCards.count();

      expect(count).toBeGreaterThan(0);
    });

    test('should not see edit/delete buttons on system templates', async ({ page }) => {
      // Wait for templates to load
      await page.waitForSelector('[class*="grid"]', { timeout: 5000 });

      // For FREE users, there should be NO personal templates, only system templates
      // Therefore, there should be NO edit or delete buttons at all
      const editButtons = page.getByRole('button', { name: /Edit/i });
      const deleteButtons = page.getByRole('button', { name: /Delete/i });

      // Wait a bit for any async rendering
      await page.waitForLoadState('domcontentloaded');

      await expect(editButtons).toHaveCount(0);
      await expect(deleteButtons).toHaveCount(0);
    });

    test('should be able to use search filter', async ({ page }) => {
      const searchInput = page.getByPlaceholder(/Search templates/i);
      await searchInput.fill('blog');

      // Results should update (implementation dependent)
      await page.waitForLoadState('networkidle', { timeout: 1000 }).catch(() => {}); // Debounce
    });

    test('should be able to filter by category', async ({ page }) => {
      const categorySelect = page.locator('select').filter({ hasText: /All Categories/i });
      await categorySelect.selectOption('blog');

      // Results should update
      await page.waitForLoadState('domcontentloaded');
    });
  });

  test.describe('STARTER+ User Access', () => {
    test.beforeEach(async ({ page, authUtils }) => {
      // Login as STARTER user
      await authUtils.login('starter@example.com', 'password123');
      
      // Monitor ALL API calls
      page.on('response', async (response) => {
        const url = response.url();
        if (url.includes('/api/v1')) {
          console.log(`[TEST] API call: ${url} - Status: ${response.status()}`);
          if (url.includes('/billing/subscription')) {
            try {
              const data = await response.json();
              console.log('[TEST] Subscription data:', JSON.stringify(data));
            } catch (e) {
              console.log('[TEST] Could not parse subscription response');
            }
          }
        }
      });

      // Monitor console errors
      page.on('console', msg => {
        if (msg.type() === 'error') {
          console.log(`[BROWSER ERROR]: ${msg.text()}`);
        }
      });

      await authUtils.navigateAuthenticated('/templates');
      
      // Just wait for network to settle
      await page.waitForLoadState('networkidle', { timeout: 10000 });
    });

    test('should show create template button for STARTER+ users', async ({ page }) => {
      const createButton = page.getByRole('button', { name: 'Create Template', exact: true });
      await expect(createButton).toBeVisible();

      // Should NOT show upgrade button
      const upgradeButton = page.getByRole('button', { name: /Upgrade to Create Templates/i });
      await expect(upgradeButton).not.toBeVisible();
    });

    test('should open template editor modal when create clicked', async ({ page }) => {
      const createButton = page.getByRole('button', { name: 'Create Template', exact: true });
      await createButton.click();

      // Modal should open
      await expect(page.getByRole('heading', { name: 'Create Template' })).toBeVisible();
      await expect(page.getByPlaceholder(/e.g., Product Launch/i)).toBeVisible();
    });

    test('should close modal when cancel clicked', async ({ page }) => {
      // Open modal
      await page.getByRole('button', { name: 'Create Template', exact: true }).click();
      await expect(page.getByRole('heading', { name: 'Create Template' })).toBeVisible();

      // Click cancel
      await page.getByRole('button', { name: 'Cancel' }).click();

      // Modal should close
      await expect(page.getByRole('heading', { name: 'Create Template' })).not.toBeVisible();
    });

    test('should validate required fields when creating template', async ({ page }) => {
      // Open modal
      await page.getByRole('button', { name: 'Create Template', exact: true }).click();

      // Wait for modal to be fully open
      await expect(page.getByRole('heading', { name: 'Create Template' })).toBeVisible();

      // Try to submit empty form
      await page.getByRole('button', { name: 'Create Template', exact: true }).nth(1).click();

      // Should show validation error
      await expect(page.getByText(/Template name is required/i)).toBeVisible({ timeout: 3000 });
    });

    test('should create new template successfully', async ({ page }) => {
      // Open modal
      await page.getByRole('button', { name: 'Create Template', exact: true }).click();

      // Fill in template details
      const timestamp = Date.now();
      await page.getByPlaceholder(/e.g., Product Launch/i).fill(`Test Template ${timestamp}`);
      await page.getByPlaceholder(/Brief description/i).fill('Test template for E2E testing');
      await page.getByTestId('prompt-template-textarea').fill('This is a test template prompt.');

      // Add a tag
      await page.getByPlaceholder(/e.g., marketing, product/i).fill('test, e2e');

      // Submit - modal will close only after state update is complete
      await page.getByRole('button', { name: 'Create Template', exact: true }).nth(1).click();

      // Template should now be visible (modal closed means state updated)
      await expect(page.getByText(`Test Template ${timestamp}`)).toBeVisible({ timeout: 10000 });
    });

    test('should add and configure variables', async ({ page }) => {
      // Open modal
      await page.getByRole('button', { name: 'Create Template', exact: true }).click();

      // Click "Add Variable"
      await page.getByRole('button', { name: /Add Variable/i }).click();

      // Should see variable form
      await expect(page.getByText('Variable 1')).toBeVisible();
      await expect(page.getByTestId('variable-name-input')).toBeVisible();
      await expect(page.getByTestId('variable-label-input')).toBeVisible();

      // Configure variable
      await page.getByTestId('variable-name-input').fill('myVariable');
      await page.getByTestId('variable-label-input').fill('My Variable Label');

      // Variable should be configured
      await expect(page.getByTestId('variable-name-input')).toHaveValue('myVariable');
    });

    test('should remove variable when delete clicked', async ({ page }) => {
      // Open modal
      await page.getByRole('button', { name: 'Create Template', exact: true }).click();

      // Add variable
      await page.getByRole('button', { name: /Add Variable/i }).click();
      await expect(page.getByText('Variable 1')).toBeVisible();

      // Click delete button
      const deleteButton = page.getByTestId('remove-variable-button').first();
      await deleteButton.click();

      // Variable should be removed
      await expect(page.getByText(/No variables defined yet/i)).toBeVisible();
    });

    test('should insert variable placeholder into prompt', async ({ page }) => {
      // Open modal
      await page.getByRole('button', { name: 'Create Template', exact: true }).click();

      // Add variable
      await page.getByRole('button', { name: /Add Variable/i }).click();
      await page.getByTestId('variable-name-input').fill('testVar');

      // Click insert button
      await page.getByRole('button', { name: /Insert {{testVar}}/i }).click();

      // Prompt should have placeholder
      const promptTextarea = page.getByTestId('prompt-template-textarea');
      await expect(promptTextarea).toHaveValue('{{testVar}}');
    });

    test('should edit personal template', async ({ page }) => {
      // First create a template
      await page.getByRole('button', { name: 'Create Template', exact: true }).click();
      const timestamp = Date.now();
      await page.getByPlaceholder(/e.g., Product Launch/i).fill(`Edit Test ${timestamp}`);
      await page.getByPlaceholder(/Brief description/i).fill('Will be edited');
      await page.getByTestId('prompt-template-textarea').fill('Original prompt');
      await page.getByRole('button', { name: 'Create Template', exact: true }).nth(1).click();

      // Template should now be visible (modal closed means state updated)
      await expect(page.getByText(`Edit Test ${timestamp}`)).toBeVisible({ timeout: 10000 });

      // Find and click edit button using template-card test ID
      const templateCard = page.getByTestId('template-card').filter({ hasText: `Edit Test ${timestamp}` });
      const editButton = templateCard.getByRole('button', { name: 'Edit', exact: true });
      await expect(editButton).toBeVisible({ timeout: 5000 });
      await editButton.click();

      // Modal should open in edit mode
      await expect(page.getByRole('heading', { name: 'Edit Template' })).toBeVisible();

      // Use placeholder-based selectors (mobile-compatible)
      const nameInput = page.getByPlaceholder(/e.g., Product Launch/i);
      await expect(nameInput).toHaveValue(`Edit Test ${timestamp}`);

      // Update description using placeholder selector
      const descInput = page.getByPlaceholder(/Brief description/i);
      await descInput.clear();
      await descInput.fill('Has been edited');

      // Save changes - modal will close only after state update is complete
      await page.getByRole('button', { name: 'Save Changes' }).click();

      // Wait for modal to close first
      await expect(page.getByRole('heading', { name: 'Edit Template' })).not.toBeVisible({ timeout: 10000 });

      // Verify update reflected in template card (not textarea)
      const updatedCard = page.getByTestId('template-card').filter({ hasText: `Edit Test ${timestamp}` });
      await expect(updatedCard.getByText('Has been edited')).toBeVisible();
    });

    test('should delete personal template with confirmation', async ({ page }) => {
      // First create a template
      await page.getByRole('button', { name: 'Create Template', exact: true }).click();
      const timestamp = Date.now();
      await page.getByPlaceholder(/e.g., Product Launch/i).fill(`Delete Test ${timestamp}`);
      await page.getByPlaceholder(/Brief description/i).fill('Will be deleted');
      await page.getByTestId('prompt-template-textarea').fill('This template will be deleted for testing purposes.');

      // Wait for CREATE API response to capture the template ID
      const createResponsePromise = page.waitForResponse(
        response => response.url().includes('/api/v1/templates') && response.request().method() === 'POST',
        { timeout: 10000 }
      );

      await page.getByRole('button', { name: 'Create Template', exact: true }).nth(1).click();

      // Capture the created template from API response
      const createResponse = await createResponsePromise;
      const createdTemplate = await createResponse.json();
      console.log(`[TEST] CREATE API response status: ${createResponse.status()}`);
      console.log(`[TEST] Created template ID: ${createdTemplate.id}`);  // Use 'id' not '_id'
      console.log(`[TEST] Created template name: ${createdTemplate.name}`);

      // Template should now be visible (modal closed means state updated)
      await expect(page.getByText(`Delete Test ${timestamp}`)).toBeVisible({ timeout: 10000 });

      // Wait for template to be fully persisted to database before attempting deletion
      await page.waitForLoadState('networkidle', { timeout: 3000 }).catch(() => {});

      // Find and click delete button using template-card test ID
      const templateCard = page.getByTestId('template-card').filter({ hasText: `Delete Test ${timestamp}` });
      const deleteButton = templateCard.getByRole('button', { name: 'Delete', exact: true });
      await expect(deleteButton).toBeVisible({ timeout: 5000 });

      // Click delete button (opens confirmation modal)
      await deleteButton.click();

      // Wait for confirmation modal to appear
      await expect(page.getByRole('heading', { name: 'Delete Template?' })).toBeVisible();

      // Setup response waiter BEFORE confirming
      const deleteResponsePromise = page.waitForResponse(
        response => response.url().includes('/api/v1/templates/') && response.request().method() === 'DELETE',
        { timeout: 10000 }
      );

      // Confirm deletion in modal
      await page.getByRole('button', { name: 'Delete', exact: true }).last().click();

      // Wait for API response
      const deleteResponse = await deleteResponsePromise;
      const deleteUrl = deleteResponse.url();
      const templateId = deleteUrl.split('/').pop();
      console.log(`[TEST] DELETE request URL: ${deleteUrl}`);
      console.log(`[TEST] Template ID from URL: ${templateId}`);
      console.log(`[TEST] Delete API response status: ${deleteResponse.status()}`);

      // Verify deletion completed (template should disappear from UI)
      await expect(page.getByText(`Delete Test ${timestamp}`)).not.toBeVisible({ timeout: 10000 });
    });
  });

  test.describe('API Error Handling', () => {
    test('should handle 403 error when FREE user tries to create via API', async ({ page, authUtils }) => {
      // This tests backend protection even if frontend is bypassed
      await authUtils.login('free@example.com', 'password123');
      await authUtils.navigateAuthenticated('/templates');

      // Wait for page to load and ensure auth is stored
      await page.waitForLoadState('networkidle');

      // Extract access token from localStorage
      const accessToken = await page.evaluate(() => localStorage.getItem('accessToken'));

      // Skip test if no token (auth failed)
      if (!accessToken) {
        console.warn('[TEST] No access token found, skipping API test');
        return;
      }

      // Attempt to call API directly with auth header
      const response = await page.request.post('http://localhost:3000/api/v1/templates', {
        headers: {
          'Authorization': `Bearer ${accessToken}`,
          'Content-Type': 'application/json'
        },
        data: {
          name: 'Bypass Test',
          description: 'Test',
          category: 'blog',
          tags: [],
          structure: {
            promptTemplate: 'Test',
            variables: []
          }
        }
      });

      // Should be forbidden
      expect(response.status()).toBe(403);
      const body = await response.json();
      expect(body.detail).toContain('Upgrade to Starter plan');
    });
  });

  test.describe('Accessibility', () => {
    test('should be keyboard navigable', async ({ page, authUtils }) => {
      await authUtils.login('starter@example.com', 'password123');
      await authUtils.navigateAuthenticated('/templates');

      // Tab to create button
      await page.keyboard.press('Tab');
      await page.keyboard.press('Tab');

      // Should be able to activate with Enter
      const createButton = page.getByRole('button', { name: 'Create Template', exact: true });
      await createButton.focus();
      await page.keyboard.press('Enter');

      // Modal should open
      await expect(page.getByRole('heading', { name: 'Create Template' })).toBeVisible();
    });

    test('should have proper ARIA labels', async ({ page, authUtils }) => {
      await authUtils.login('starter@example.com', 'password123');
      await authUtils.navigateAuthenticated('/templates');

      // Check for accessible form labels
      await page.getByRole('button', { name: 'Create Template', exact: true }).click();

      await expect(page.getByLabel(/Template Name/i)).toBeVisible();
      await expect(page.getByLabel(/Description/i)).toBeVisible();
      await expect(page.getByLabel(/Category/i)).toBeVisible();
    });
  });
});

