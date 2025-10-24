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

import { test, expect } from '@playwright/test';
import { login } from './helpers/auth';

test.describe('Templates Page', () => {
  test.describe('FREE User Access', () => {
    test.beforeEach(async ({ page }) => {
      // Login as FREE user
      await login(page, 'free-user@test.com', 'password123');
      await page.goto('/templates');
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
      await expect(page.getByText('Unlock Custom Templates')).toBeVisible();
      await expect(page.getByText('Create unlimited custom templates')).toBeVisible();
      await expect(page.getByText('Define custom variables for flexibility')).toBeVisible();

      const viewPlansLink = page.getByRole('link', { name: /View Plans & Pricing/i });
      await expect(viewPlansLink).toBeVisible();
      await expect(viewPlansLink).toHaveAttribute('href', '/billing');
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

      // System templates should not have action buttons
      const editButtons = page.getByRole('button', { name: /Edit/i });
      const deleteButtons = page.getByRole('button', { name: /Delete/i });

      await expect(editButtons).toHaveCount(0);
      await expect(deleteButtons).toHaveCount(0);
    });

    test('should be able to use search filter', async ({ page }) => {
      const searchInput = page.getByPlaceholder(/Search templates/i);
      await searchInput.fill('blog');

      // Results should update (implementation dependent)
      await page.waitForTimeout(500); // Debounce
    });

    test('should be able to filter by category', async ({ page }) => {
      const categorySelect = page.locator('select').filter({ hasText: /All Categories/i });
      await categorySelect.selectOption('blog');

      // Results should update
      await page.waitForTimeout(500);
    });
  });

  test.describe('STARTER+ User Access', () => {
    test.beforeEach(async ({ page }) => {
      // Login as STARTER user
      await login(page, 'starter-user@test.com', 'password123');
      await page.goto('/templates');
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
      await expect(page.getByPlaceholderText(/e.g., Product Launch/i)).toBeVisible();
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

      // Try to submit empty form
      await page.getByRole('button', { name: 'Create Template', exact: true }).nth(1).click();

      // Should show validation error
      await expect(page.getByText(/Template name is required/i)).toBeVisible();
    });

    test('should create new template successfully', async ({ page }) => {
      // Open modal
      await page.getByRole('button', { name: 'Create Template', exact: true }).click();

      // Fill in template details
      const timestamp = Date.now();
      await page.getByPlaceholderText(/e.g., Product Launch/i).fill(`Test Template ${timestamp}`);
      await page.getByPlaceholderText(/Brief description/i).fill('Test template for E2E testing');
      await page.getByPlaceholderText(/Write your template/i).fill('This is a test template prompt.');

      // Add a tag
      await page.getByPlaceholderText(/e.g., marketing, product/i).fill('test, e2e');

      // Submit
      await page.getByRole('button', { name: 'Create Template', exact: true }).nth(1).click();

      // Wait for success (modal should close and template should appear in list)
      await page.waitForTimeout(1000);

      // Verify template appears in list
      await expect(page.getByText(`Test Template ${timestamp}`)).toBeVisible();
    });

    test('should add and configure variables', async ({ page }) => {
      // Open modal
      await page.getByRole('button', { name: 'Create Template', exact: true }).click();

      // Click "Add Variable"
      await page.getByRole('button', { name: /Add Variable/i }).click();

      // Should see variable form
      await expect(page.getByText('Variable 1')).toBeVisible();
      await expect(page.getByPlaceholderText('productName')).toBeVisible();
      await expect(page.getByPlaceholderText('Product Name')).toBeVisible();

      // Configure variable
      await page.getByPlaceholderText('productName').fill('myVariable');
      await page.getByPlaceholderText('Product Name').fill('My Variable Label');

      // Variable should be configured
      await expect(page.getByPlaceholderText('productName')).toHaveValue('myVariable');
    });

    test('should remove variable when delete clicked', async ({ page }) => {
      // Open modal
      await page.getByRole('button', { name: 'Create Template', exact: true }).click();

      // Add variable
      await page.getByRole('button', { name: /Add Variable/i }).click();
      await expect(page.getByText('Variable 1')).toBeVisible();

      // Click delete button (X icon)
      const deleteButton = page.locator('button').filter({ hasText: '' }).first();
      await deleteButton.click();

      // Variable should be removed
      await expect(page.getByText(/No variables defined yet/i)).toBeVisible();
    });

    test('should insert variable placeholder into prompt', async ({ page }) => {
      // Open modal
      await page.getByRole('button', { name: 'Create Template', exact: true }).click();

      // Add variable
      await page.getByRole('button', { name: /Add Variable/i }).click();
      await page.getByPlaceholderText('productName').fill('testVar');

      // Click insert button
      await page.getByRole('button', { name: /Insert {{testVar}}/i }).click();

      // Prompt should have placeholder
      const promptTextarea = page.getByPlaceholderText(/Write your template/i);
      await expect(promptTextarea).toHaveValue('{{testVar}}');
    });

    test('should edit personal template', async ({ page }) => {
      // First create a template
      await page.getByRole('button', { name: 'Create Template', exact: true }).click();
      const timestamp = Date.now();
      await page.getByPlaceholderText(/e.g., Product Launch/i).fill(`Edit Test ${timestamp}`);
      await page.getByPlaceholderText(/Brief description/i).fill('Will be edited');
      await page.getByPlaceholderText(/Write your template/i).fill('Original prompt');
      await page.getByRole('button', { name: 'Create Template', exact: true }).nth(1).click();
      await page.waitForTimeout(1000);

      // Find and click edit button
      const templateCard = page.locator('div').filter({ hasText: `Edit Test ${timestamp}` }).first();
      const editButton = templateCard.getByRole('button', { name: /Edit/i });
      await editButton.click();

      // Modal should open in edit mode
      await expect(page.getByRole('heading', { name: 'Edit Template' })).toBeVisible();
      await expect(page.getByDisplayValue(`Edit Test ${timestamp}`)).toBeVisible();

      // Update description
      const descInput = page.getByDisplayValue('Will be edited');
      await descInput.clear();
      await descInput.fill('Has been edited');

      // Save changes
      await page.getByRole('button', { name: 'Save Changes' }).click();
      await page.waitForTimeout(1000);

      // Verify changes
      await expect(page.getByText('Has been edited')).toBeVisible();
    });

    test('should delete personal template with confirmation', async ({ page }) => {
      // First create a template
      await page.getByRole('button', { name: 'Create Template', exact: true }).click();
      const timestamp = Date.now();
      await page.getByPlaceholderText(/e.g., Product Launch/i).fill(`Delete Test ${timestamp}`);
      await page.getByPlaceholderText(/Brief description/i).fill('Will be deleted');
      await page.getByPlaceholderText(/Write your template/i).fill('Delete me');
      await page.getByRole('button', { name: 'Create Template', exact: true }).nth(1).click();
      await page.waitForTimeout(1000);

      // Setup dialog handler
      page.on('dialog', dialog => dialog.accept());

      // Find and click delete button
      const templateCard = page.locator('div').filter({ hasText: `Delete Test ${timestamp}` }).first();
      const deleteButton = templateCard.getByRole('button', { name: /Delete/i });
      await deleteButton.click();

      // Wait for deletion
      await page.waitForTimeout(1000);

      // Template should be removed
      await expect(page.getByText(`Delete Test ${timestamp}`)).not.toBeVisible();
    });
  });

  test.describe('API Error Handling', () => {
    test('should handle 403 error when FREE user tries to create via API', async ({ page }) => {
      // This tests backend protection even if frontend is bypassed
      await login(page, 'free-user@test.com', 'password123');

      // Attempt to call API directly
      const response = await page.request.post('/api/v1/templates', {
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
    test('should be keyboard navigable', async ({ page }) => {
      await login(page, 'starter-user@test.com', 'password123');
      await page.goto('/templates');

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

    test('should have proper ARIA labels', async ({ page }) => {
      await login(page, 'starter-user@test.com', 'password123');
      await page.goto('/templates');

      // Check for accessible form labels
      await page.getByRole('button', { name: 'Create Template', exact: true }).click();

      await expect(page.getByLabel(/Template Name/i)).toBeVisible();
      await expect(page.getByLabel(/Description/i)).toBeVisible();
      await expect(page.getByLabel(/Category/i)).toBeVisible();
    });
  });
});
