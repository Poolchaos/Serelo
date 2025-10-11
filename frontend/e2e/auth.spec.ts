import { test, expect } from './fixtures';

/**
 * Authentication Flow E2E Tests
 *
 * Comprehensive testing of login, registration, password reset, and auth state management
 */

test.describe('Authentication - Login Flow', () => {
  test.beforeEach(async ({ authUtils }) => {
    // Navigate to login page first, then clear auth state
    await authUtils.navigateToLogin();
    await authUtils.clearAuthData();
  });

  test('should display login page correctly', async ({ page, accessibilityUtils }) => {
    // Page is already navigated to login in beforeEach

    // Verify page title (uses improved title)
    await expect(page).toHaveTitle(/Login.*Serelo/);

    // Verify login heading is present (updated for better UX)
    await expect(page.locator('h1')).toContainText(/Welcome Back/);

    // Verify form elements are present and accessible
    await expect(page.locator('input[type="email"]')).toBeVisible();
    await expect(page.locator('input[type="password"]')).toBeVisible();
    await expect(page.locator('button[type="submit"]')).toBeVisible();

    // Verify links to registration and forgot password
    await expect(page.locator('a[href*="register"]')).toBeVisible();
    await expect(page.locator('a[href*="forgot-password"]')).toBeVisible();    // Run accessibility scan
    const accessibilityResults = await accessibilityUtils.scanForAccessibilityViolations();
    expect(accessibilityResults.violations).toHaveLength(0);
  });

  test('should handle successful login', async ({ page, authUtils }) => {
    // Use real API instead of mocks - backend is running with test data
    // await apiMockUtils.mockSuccessfulLogin();
    // await apiMockUtils.mockUserProfile();

    // Perform login
    await authUtils.login('test@example.com', 'password123');

    // Verify redirect to dashboard
    await expect(page).toHaveURL(/\/dashboard/);

    // Verify authentication state
    expect(await authUtils.isAuthenticated()).toBe(true);

    // Verify user menu or avatar is visible (use .first() to avoid strict mode violation)
    await expect(page.locator('[data-testid="user-menu"], .user-avatar').first()).toBeVisible();
  });

  test('should handle failed login with invalid credentials', async ({ page, authUtils }) => {
    // Use real backend - no mocking needed

    // Attempt login with invalid credentials
    await authUtils.login('invalid@example.com', 'wrongpassword');

    // Verify error message is displayed
    await expect(page.locator('[data-testid="error-message"], .error, .alert-error').first()).toBeVisible();
    await expect(page.locator('[data-testid="error-message"], .error, .alert-error').first()).toContainText(/Invalid|credentials|password|incorrect/i);

    // Verify still on login page
    await expect(page).toHaveURL(/\/login/);

    // Verify not authenticated
    expect(await authUtils.isAuthenticated()).toBe(false);
  });

  test('should handle network errors during login', async ({ page, authUtils, apiMockUtils }) => {
    // Mock network error
    await apiMockUtils.mockNetworkError('**/api/v1/auth/login', 'server_error');

    // Attempt login
    await authUtils.login('test@example.com', 'password123');

    // Verify error handling
    await expect(page.locator('[data-testid="error-message"], .error, .alert-error')).toBeVisible();
    await expect(page.locator('[data-testid="error-message"], .error, .alert-error')).toContainText(/server|error|try again/i);
  });

  test('should validate form fields', async ({ page, authUtils }) => {
    await authUtils.navigateToLogin();

    // Try to submit empty form
    await page.click('button[type="submit"]');

    // Verify validation messages
    await expect(page.locator('input[type="email"]:invalid, [data-testid="email-error"]')).toBeVisible();

    // Enter invalid email
    await page.fill('input[type="email"]', 'invalid-email');
    await page.click('button[type="submit"]');

    // Verify email validation
    await expect(page.locator('input[type="email"]:invalid, [data-testid="email-error"]')).toBeVisible();
  });

  test('should support keyboard navigation', async ({ page, authUtils, accessibilityUtils }) => {
    await authUtils.navigateToLogin();

    // Test keyboard navigation
    const keyboardNavWorking = await accessibilityUtils.testKeyboardNavigation();
    expect(keyboardNavWorking).toBe(true);

    // Test Enter key to submit form
    await page.fill('input[type="email"]', 'test@example.com');
    await page.fill('input[type="password"]', 'password123');
    await page.keyboard.press('Enter');

    // Form should attempt to submit
    await page.waitForTimeout(100);
  });
});

test.describe('Authentication - Registration Flow', () => {
  test.beforeEach(async ({ authUtils }) => {
    await authUtils.clearAuthData();
  });

  test('should display registration page correctly', async ({ page, authUtils, accessibilityUtils }) => {
    await authUtils.navigateToRegister();

    // Verify page elements
    await expect(page).toHaveTitle(/Register|Sign Up/);
    await expect(page.locator('h1')).toContainText(/Register|Sign Up|Create Account/);

    // Verify form fields
    await expect(page.locator('input[name="email"], input[type="email"]')).toBeVisible();
    await expect(page.locator('input[name="password"], input[type="password"]')).toBeVisible();
    await expect(page.locator('input[name="confirmPassword"], input[name="password_confirm"]')).toBeVisible();
    await expect(page.locator('button[type="submit"]')).toBeVisible();

    // Verify link to login
    await expect(page.locator('a[href*="login"]')).toBeVisible();

    // Run accessibility scan
    const accessibilityResults = await accessibilityUtils.scanForAccessibilityViolations();
    expect(accessibilityResults.violations).toHaveLength(0);
  });

  test('should handle successful registration', async ({ page, authUtils, apiMockUtils }) => {
    // Mock successful registration
    await apiMockUtils.mockSuccessfulRegistration();
    await apiMockUtils.mockUserProfile();

    // Perform registration
    await authUtils.register('newuser@example.com', 'SecurePass123!');

    // Verify redirect to dashboard or welcome page
    await expect(page).toHaveURL(/\/dashboard|\/welcome/);

    // Verify authentication state
    expect(await authUtils.isAuthenticated()).toBe(true);
  });

  test('should handle registration with existing email', async ({ page, authUtils, apiMockUtils }) => {
    // Mock failed registration
    await apiMockUtils.mockFailedRegistration('Email already exists');

    // Attempt registration
    await authUtils.register('existing@example.com', 'password123');

    // Verify error message
    await expect(page.locator('[data-testid="error-message"], .error, .alert-error')).toBeVisible();
    await expect(page.locator('[data-testid="error-message"], .error, .alert-error')).toContainText(/already exists|taken/i);
  });

  test('should validate password confirmation', async ({ page, authUtils }) => {
    await authUtils.navigateToRegister();

    // Fill form with mismatched passwords
    await page.fill('input[name="email"], input[type="email"]', 'test@example.com');
    await page.fill('input[name="password"], input[type="password"]', 'password123');
    await page.fill('input[name="confirmPassword"], input[name="password_confirm"]', 'differentpassword');

    await page.click('button[type="submit"]');

    // Verify validation error
    await expect(page.locator('[data-testid="password-confirm-error"], .error')).toBeVisible();
  });
});

test.describe('Authentication - Password Reset Flow', () => {
  test('should handle password reset request', async ({ page, apiMockUtils }) => {
    // Mock password reset request
    await apiMockUtils.mockPasswordResetRequest();

    // Navigate to password reset page
    await page.goto('/forgot-password');

    // Fill email and submit
    await page.fill('input[type="email"]', 'test@example.com');
    await page.click('button[type="submit"]');

    // Verify success message
    await expect(page.locator('[data-testid="success-message"], .success, .alert-success')).toBeVisible();
    await expect(page.locator('[data-testid="success-message"], .success, .alert-success')).toContainText(/email sent|check your email/i);
  });

  test('should handle password reset confirmation', async ({ page, apiMockUtils }) => {
    // Mock password reset confirmation
    await apiMockUtils.mockPasswordResetConfirm(true);

    // Navigate to password reset confirmation page with token
    await page.goto('/reset-password?token=mock-reset-token');

    // Fill new password
    await page.fill('input[name="password"], input[type="password"]', 'NewSecurePass123!');
    await page.fill('input[name="confirmPassword"], input[name="password_confirm"]', 'NewSecurePass123!');

    await page.click('button[type="submit"]');

    // Verify success and redirect to login
    await expect(page).toHaveURL(/\/login/);
    await expect(page.locator('[data-testid="success-message"], .success, .alert-success')).toBeVisible();
  });
});

test.describe('Authentication - Session Management', () => {
  test('should handle automatic logout on token expiry', async ({ page, authUtils, apiMockUtils }) => {
    // Mock successful login
    await apiMockUtils.mockSuccessfulLogin();
    await apiMockUtils.mockUserProfile();

    // Login user
    await authUtils.login('test@example.com', 'password123');
    await expect(page).toHaveURL(/\/dashboard/);

    // Mock token refresh failure (expired session)
    await apiMockUtils.mockTokenRefresh(false);

    // Trigger a request that would cause token refresh
    await page.reload();

    // Should redirect to login
    await expect(page).toHaveURL(/\/login/);
    expect(await authUtils.isAuthenticated()).toBe(false);
  });

  test('should handle successful logout', async ({ page, authUtils, apiMockUtils }) => {
    // Mock successful login
    await apiMockUtils.mockSuccessfulLogin();
    await apiMockUtils.mockUserProfile();

    // Login user
    await authUtils.login('test@example.com', 'password123');
    await expect(page).toHaveURL(/\/dashboard/);

    // Logout
    await authUtils.logout();

    // Verify redirect to login and cleared auth state
    await expect(page).toHaveURL(/\/login/);
    expect(await authUtils.isAuthenticated()).toBe(false);
  });
});