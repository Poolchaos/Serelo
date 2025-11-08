/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * E2E Tests: Bulk Generation - Subscription Cancellation Enforcement
 *
 * Tests that cancelled subscriptions are properly blocked from accessing bulk generation,
 * and that appropriate warnings/redirects are shown.
 */

import { test, expect } from './fixtures';

test.describe('Bulk Generation - Cancellation Enforcement', () => {
  test.beforeEach(async ({ authUtils, projectSetup }) => {
    // Initialize project setup
    await projectSetup.initialize();

    // Authenticate before each test
    await authUtils.login('test@example.com', 'password123');
  });

  test.describe('Free Plan Users', () => {
    test('should show upgrade prompt for free plan users', async ({ page, apiMockUtils, projectSetup }) => {
      // Mock free plan subscription
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'free',
        status: 'active',
        posts_used: 5,
        posts_limit: 50,
      });

      await apiMockUtils.mockUsageInfo({
        posts_used: 5,
        posts_limit: 50,
        posts_remaining: 45,
        usage_percentage: 10,
      });

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      await page.waitForTimeout(1000); // Give React time to render

      // Should show upgrade prompt
      await expect(page.locator('h2:has-text("Bulk Generation - Pro Feature")')).toBeVisible({ timeout: 10000 });
      await expect(page.locator('text=Current Plan: free')).toBeVisible();
      await expect(page.locator('text=Bulk generation is available on Starter and Pro plans')).toBeVisible();

      // Should have "View Plans & Upgrade" button (not pricing)
      const upgradeButton = page.locator('a:has-text("View Plans & Upgrade")');
      await expect(upgradeButton).toBeVisible();
      await expect(upgradeButton).toHaveAttribute('href', '/billing');

      // Should NOT show pricing cards
      await expect(page.locator('text=/R\\d+/').first()).not.toBeVisible();
    });
  });

  test.describe('Active Paid Plan Users', () => {
    test('should allow bulk generation for active Starter plan', async ({ page, apiMockUtils, projectSetup }) => {
      // Mock active starter plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'starter',
        status: 'active',
        posts_used: 20,
        posts_limit: 200,
        next_billing_date: new Date(Date.now() + 20 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        posts_used: 20,
        posts_limit: 200,
        posts_remaining: 180,
        usage_percentage: 10,
      });

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      await page.waitForTimeout(1000);

      // Should show bulk generation component
      await expect(page.locator('h2:has-text("Bulk Post Generation")')).toBeVisible();
      await expect(page.locator('text=Upload CSV File')).toBeVisible();
      await expect(page.locator('button:has-text("Download Template")')).toBeVisible();

      // Should NOT show upgrade prompt
      await expect(page.locator('h2:has-text("Bulk Generation - Pro Feature")')).not.toBeVisible();
    });

    test('should allow bulk generation for active Pro plan', async ({ page, apiMockUtils, projectSetup }) => {
      // Mock active pro plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'pro',
        status: 'active',
        posts_used: 100,
        posts_limit: -1, // unlimited
        next_billing_date: new Date(Date.now() + 15 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        posts_used: 100,
        posts_limit: -1,
        posts_remaining: -1,
        usage_percentage: 0,
      });

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      await page.waitForTimeout(1000);

      // Should show bulk generation component
      await expect(page.locator('h2:has-text("Bulk Post Generation")')).toBeVisible();
      await expect(page.locator('text=Upload CSV File')).toBeVisible();
    });
  });

  test.describe('Cancelled Subscription - Warning Display', () => {
    test('should show cancellation warning for cancelled Starter plan with 10 days remaining', async ({ page, apiMockUtils, projectSetup }) => {
      const downgradeDate = new Date(Date.now() + 10 * 24 * 60 * 60 * 1000);

      // Mock cancelled starter plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'starter',
        status: 'cancelled',
        posts_used: 30,
        posts_limit: 200,
        next_billing_date: downgradeDate.toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        posts_used: 30,
        posts_limit: 200,
        posts_remaining: 170,
        usage_percentage: 15,
      });

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      await page.waitForTimeout(1000);

      // Should show cancellation warning (not bulk generator)
      await expect(page.locator('h2:has-text("Subscription Ending - Bulk Generation Closing")')).toBeVisible();
      await expect(page.locator('text=Your subscription is cancelled')).toBeVisible();

      // Should show days remaining
      await expect(page.locator('text=Access Ends in 10 Days')).toBeVisible();

      // Should show downgrade date
      const formattedDate = downgradeDate.toLocaleDateString('en-ZA', {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
      });
      await expect(page.locator(`text=${formattedDate}`)).toBeVisible();

      // Should show features being lost
      await expect(page.locator('text=After this date, you\'ll lose access to:')).toBeVisible();
      await expect(page.locator('text=Bulk generation (CSV uploads)')).toBeVisible();
      await expect(page.locator('text=Higher post limits (will revert to 50 posts/month)')).toBeVisible();

      // Should have reactivate button
      const reactivateButton = page.locator('a:has-text("Reactivate Subscription")');
      await expect(reactivateButton).toBeVisible();
      await expect(reactivateButton).toHaveAttribute('href', '/billing');

      // Should NOT show bulk generation component
      await expect(page.locator('h2:has-text("Bulk Post Generation")')).not.toBeVisible();
    });

    test('should show cancellation warning for cancelled Pro plan with 3 days remaining', async ({ page, apiMockUtils, projectSetup }) => {
      const downgradeDate = new Date(Date.now() + 3 * 24 * 60 * 60 * 1000);

      // Mock cancelled pro plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'pro',
        status: 'cancelled',
        posts_used: 150,
        posts_limit: -1,
        next_billing_date: downgradeDate.toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        posts_used: 150,
        posts_limit: -1,
        posts_remaining: -1,
        usage_percentage: 0,
      });

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      await page.waitForTimeout(1000);

      // Should show urgency in warning
      await expect(page.locator('text=Access Ends in 3 Days')).toBeVisible();

      // Should still show reactivation option
      await expect(page.locator('text=Reactivate to Keep:')).toBeVisible();
      await expect(page.locator('text=Unlimited bulk generation batches')).toBeVisible();
    });

    test('should show cancellation warning for cancelled plan on last day', async ({ page, apiMockUtils, projectSetup }) => {
      const downgradeDate = new Date(Date.now() + 1 * 60 * 60 * 1000); // 1 hour from now

      // Mock cancelled starter plan ending today
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'starter',
        status: 'cancelled',
        posts_used: 50,
        posts_limit: 200,
        next_billing_date: downgradeDate.toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        posts_used: 50,
        posts_limit: 200,
        posts_remaining: 150,
        usage_percentage: 25,
      });

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      await page.waitForTimeout(1000);

      // Should show 0 or 1 days (depending on time calculation)
      await expect(page.locator('text=/Access Ends in (0|1) Day/')).toBeVisible();
    });
  });

  test.describe('Reactivation Flow', () => {
    test('should redirect to billing when "Reactivate Subscription" clicked', async ({ page, apiMockUtils, projectSetup }) => {
      const downgradeDate = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000);

      // Mock cancelled starter plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'starter',
        status: 'cancelled',
        posts_used: 40,
        posts_limit: 200,
        next_billing_date: downgradeDate.toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        posts_used: 40,
        posts_limit: 200,
        posts_remaining: 160,
        usage_percentage: 20,
      });

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      await page.waitForTimeout(1000);

      // Click reactivate button
      await page.click('a:has-text("Reactivate Subscription")');

      // Should navigate to billing page
      await expect(page).toHaveURL('/billing');
    });

    test('should redirect to billing when "View Plans & Upgrade" clicked from free plan', async ({ page, apiMockUtils, projectSetup }) => {
      // Mock free plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'free',
        status: 'active',
        posts_used: 10,
        posts_limit: 50,
      });

      await apiMockUtils.mockUsageInfo({
        posts_used: 10,
        posts_limit: 50,
        posts_remaining: 40,
        usage_percentage: 20,
      });

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      await page.waitForTimeout(1000);

      // Click upgrade button
      await page.click('a:has-text("View Plans & Upgrade")');

      // Should navigate to billing page
      await expect(page).toHaveURL('/billing');
    });
  });

  test.describe('UI Elements & Copy', () => {
    test('should display appropriate warning icons and colors', async ({ page, apiMockUtils, projectSetup }) => {
      const downgradeDate = new Date(Date.now() + 5 * 24 * 60 * 60 * 1000);

      // Mock cancelled starter plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'starter',
        status: 'cancelled',
        posts_used: 60,
        posts_limit: 200,
        next_billing_date: downgradeDate.toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        posts_used: 60,
        posts_limit: 200,
        posts_remaining: 140,
        usage_percentage: 30,
      });

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      await page.waitForTimeout(1000);

      // Check for warning styling
      const warningCard = page.locator('.border-yellow-300');
      await expect(warningCard).toBeVisible();

      // Check for yellow/orange gradient background
      const gradientBg = page.locator('.bg-gradient-to-br.from-yellow-50.to-orange-50');
      await expect(gradientBg).toBeVisible();

      // Check for alert triangle icon
      await expect(page.locator('svg').first()).toBeVisible(); // AlertTriangle icon
    });

    test('should show benefits of reactivation in bullet points', async ({ page, apiMockUtils, projectSetup }) => {
      const downgradeDate = new Date(Date.now() + 14 * 24 * 60 * 60 * 1000);

      // Mock cancelled pro plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'pro',
        status: 'cancelled',
        posts_used: 200,
        posts_limit: -1,
        next_billing_date: downgradeDate.toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        posts_used: 200,
        posts_limit: -1,
        posts_remaining: -1,
        usage_percentage: 0,
      });

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      await page.waitForTimeout(1000);

      // Check for benefit list
      await expect(page.locator('text=Reactivate to Keep:')).toBeVisible();
      await expect(page.locator('text=Unlimited bulk generation batches')).toBeVisible();
      await expect(page.locator('text=All premium AI features')).toBeVisible();
      await expect(page.locator('text=No interruption to your workflow')).toBeVisible();
    });
  });

  test.describe('Mobile Responsiveness', () => {
    test.use({ viewport: { width: 375, height: 667 } }); // iPhone SE

    test('should display cancellation warning properly on mobile', async ({ page, apiMockUtils, projectSetup }) => {
      const downgradeDate = new Date(Date.now() + 8 * 24 * 60 * 60 * 1000);

      // Mock cancelled starter plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'starter',
        status: 'cancelled',
        posts_used: 70,
        posts_limit: 200,
        next_billing_date: downgradeDate.toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        posts_used: 70,
        posts_limit: 200,
        posts_remaining: 130,
        usage_percentage: 35,
      });

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      await page.waitForTimeout(1000);

      // Should show warning header
      await expect(page.locator('h2:has-text("Subscription Ending - Bulk Generation Closing")')).toBeVisible();

      // Buttons should be stacked on mobile
      const reactivateButton = page.locator('a:has-text("Reactivate Subscription")');
      const backButton = page.locator('a:has-text("Back to Overview")');

      await expect(reactivateButton).toBeVisible();
      await expect(backButton).toBeVisible();

      // Check they're in a flex container (should stack on mobile)
      const buttonContainer = page.locator('.flex.gap-3.justify-center');
      await expect(buttonContainer).toBeVisible();
    });
  });
});
