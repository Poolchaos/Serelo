import { test, expect } from './fixtures';

/**
 * Accessibility E2E Tests
 *
 * Comprehensive WCAG 2.1 AA compliance testing for authentication flows
 */

test.describe('Accessibility - Auth Pages Compliance', () => {
  test('login page should meet WCAG 2.1 AA standards', async ({ authUtils, accessibilityUtils }) => {
    await authUtils.navigateToLogin();

    // Run comprehensive accessibility scan
    const accessibilityResults = await accessibilityUtils.scanForAccessibilityViolations();

    // Should have no accessibility violations
    expect(accessibilityResults.violations).toHaveLength(0);

    // Check specific accessibility features
    const features = await accessibilityUtils.checkAccessibilityFeatures();

    // Verify proper heading structure
    expect(features.hasProperHeadings).toBe(true);

    // Verify ARIA labels on form elements
    expect(features.hasAriaLabels).toBe(true);
  });

  test('registration page should meet WCAG 2.1 AA standards', async ({ authUtils, accessibilityUtils }) => {
    await authUtils.navigateToRegister();

    // Run accessibility scan
    const accessibilityResults = await accessibilityUtils.scanForAccessibilityViolations();
    expect(accessibilityResults.violations).toHaveLength(0);

    // Test keyboard navigation
    const keyboardNavWorking = await accessibilityUtils.testKeyboardNavigation();
    expect(keyboardNavWorking).toBe(true);
  });

  test('should support screen readers with proper announcements', async ({ page, authUtils, accessibilityUtils }) => {
    await authUtils.navigateToLogin();

    // Check for ARIA live regions for dynamic content
    const hasLiveRegions = await accessibilityUtils.checkAriaLiveRegions();

    // Should have live regions for form validation and status messages
    expect(hasLiveRegions).toBe(true);

    // Verify form labels are properly associated
    const emailInput = page.locator('input[type="email"]');
    const emailLabel = await emailInput.getAttribute('aria-label') ||
                      await emailInput.getAttribute('aria-labelledby');

    expect(emailLabel).toBeTruthy();
  });

  test('should handle focus management correctly', async ({ page, authUtils }) => {
    await authUtils.navigateToLogin();

    // Test focus trap behavior when errors occur
    await page.fill('input[type="email"]', 'invalid-email');
    await page.click('button[type="submit"]');

    // Wait for validation
    await page.waitForTimeout(500);

    // Focus should move to first error field
    const focusedElement = await page.evaluate(() => document.activeElement?.tagName);
    expect(focusedElement).toBe('INPUT');
  });

  test('should provide skip links for keyboard users', async ({ page, authUtils, accessibilityUtils }) => {
    await authUtils.navigateToLogin();

    // Check for skip links
    const features = await accessibilityUtils.checkAccessibilityFeatures();
    expect(features.hasSkipLinks).toBe(true);

    // Test skip link functionality
    await page.keyboard.press('Tab');
    const skipLink = page.locator('a[href="#main-content"], a[href="#main"]').first();

    if (await skipLink.isVisible()) {
      await skipLink.click();

      // Focus should move to main content
      const focusedElement = await page.evaluate(() => document.activeElement?.id);
      expect(focusedElement).toMatch(/main|content/);
    }
  });
});

test.describe('Accessibility - Error Handling', () => {
  test('should announce form validation errors to screen readers', async ({ page, authUtils, apiMockUtils }) => {
    await authUtils.navigateToLogin();

    // Mock login failure
    await apiMockUtils.mockFailedLogin('Invalid credentials');

    // Attempt login with invalid data
    await page.fill('input[type="email"]', 'test@example.com');
    await page.fill('input[type="password"]', 'wrongpassword');
    await page.click('button[type="submit"]');

    // Wait for error message
    await page.waitForSelector('[data-testid="error-message"], .error, .alert-error');

    // Verify error message has proper ARIA attributes
    const errorMessage = page.locator('[data-testid="error-message"], .error, .alert-error').first();

    const ariaLive = await errorMessage.getAttribute('aria-live');
    const role = await errorMessage.getAttribute('role');

    // Should have aria-live for screen reader announcement
    expect(ariaLive).toBeTruthy();
    expect(['polite', 'assertive']).toContain(ariaLive);

    // May have alert role for important errors
    if (role) {
      expect(['alert', 'status']).toContain(role);
    }
  });

  test('should provide clear error descriptions', async ({ page, authUtils }) => {
    await authUtils.navigateToLogin();

    // Submit empty form to trigger validation
    await page.click('button[type="submit"]');

    // Check that validation messages are descriptive
    const validationMessages = page.locator('[data-testid*="error"], .error, .field-error');
    const count = await validationMessages.count();

    if (count > 0) {
      for (let i = 0; i < count; i++) {
        const message = await validationMessages.nth(i).textContent();

        // Error messages should be descriptive, not generic
        expect(message).toBeTruthy();
        expect(message?.length || 0).toBeGreaterThan(5);
        expect(message).not.toMatch(/^(error|invalid|required)$/i);
      }
    }
  });
});

test.describe('Accessibility - Color and Contrast', () => {
  test('should meet color contrast requirements', async ({ page, authUtils }) => {
    await authUtils.navigateToLogin();

    // Run accessibility scan focused on color contrast
    const accessibilityResults = await new (await import('@axe-core/playwright')).default({ page })
      .withTags(['wcag2aa'])
      .withRules(['color-contrast'])
      .analyze();

    // Should have no color contrast violations
    const contrastViolations = accessibilityResults.violations.filter(
      violation => violation.id === 'color-contrast'
    );

    expect(contrastViolations).toHaveLength(0);
  });

  test('should be usable without color alone', async ({ page, authUtils }) => {
    await authUtils.navigateToLogin();

    // Submit form with invalid data to trigger validation
    await page.fill('input[type="email"]', 'invalid-email');
    await page.click('button[type="submit"]');

    // Wait for validation
    await page.waitForTimeout(500);

    // Error states should not rely on color alone
    const errorFields = page.locator('input:invalid, .error input, .field-error input');
    const count = await errorFields.count();

    if (count > 0) {
      // Check first error field for non-color indicators
      const firstErrorField = errorFields.first();

      // Should have aria-invalid attribute
      const ariaInvalid = await firstErrorField.getAttribute('aria-invalid');
      expect(ariaInvalid).toBe('true');

      // May have aria-describedby pointing to error message
      const ariaDescribedBy = await firstErrorField.getAttribute('aria-describedby');
      if (ariaDescribedBy) {
        const errorElement = page.locator(`#${ariaDescribedBy}`);
        await expect(errorElement).toBeVisible();
      }
    }
  });
});

test.describe('Accessibility - Mobile and Touch', () => {
  test('should be accessible on mobile devices', async ({ page, authUtils, accessibilityUtils }) => {
    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });

    await authUtils.navigateToLogin();

    // Run accessibility scan on mobile viewport
    const accessibilityResults = await accessibilityUtils.scanForAccessibilityViolations();
    expect(accessibilityResults.violations).toHaveLength(0);

    // Verify touch targets are adequate size (minimum 44x44px)
    const buttons = page.locator('button, a, input[type="submit"], input[type="button"]');
    const buttonCount = await buttons.count();

    for (let i = 0; i < buttonCount; i++) {
      const button = buttons.nth(i);
      const boundingBox = await button.boundingBox();

      if (boundingBox) {
        // Touch targets should be at least 44x44px
        expect(boundingBox.width).toBeGreaterThanOrEqual(44);
        expect(boundingBox.height).toBeGreaterThanOrEqual(44);
      }
    }
  });

  test('should handle orientation changes gracefully', async ({ page, authUtils }) => {
    await authUtils.navigateToLogin();

    // Test portrait orientation
    await page.setViewportSize({ width: 375, height: 667 });
    await expect(page.locator('input[type="email"]')).toBeVisible();

    // Test landscape orientation
    await page.setViewportSize({ width: 667, height: 375 });
    await expect(page.locator('input[type="email"]')).toBeVisible();

    // Form should remain usable in both orientations
    await page.fill('input[type="email"]', 'test@example.com');
    await page.fill('input[type="password"]', 'password123');

    // Submit button should be reachable
    await expect(page.locator('button[type="submit"]')).toBeVisible();
  });
});