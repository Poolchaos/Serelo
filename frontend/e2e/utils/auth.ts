import { Page, expect } from '@playwright/test';

/**
 * Authentication utilities for E2E tests
 *
 * Provides reusable functions for login, registration, and auth state management
 */
export class AuthUtils {
  constructor(private page: Page) {}

  /**
   * Navigate to login page and verify it loads correctly
   */
  async navigateToLogin() {
    await this.page.goto('/login');
    await this.page.waitForLoadState('domcontentloaded');

    // Wait a moment for React to render
    await this.page.waitForTimeout(1000);

    // Verify login page elements are present using actual structure
    await expect(this.page.locator('form')).toBeVisible();
    await expect(this.page.locator('input[type="email"]')).toBeVisible();
    await expect(this.page.locator('input[type="password"]')).toBeVisible();
    await expect(this.page.locator('button[type="submit"]')).toBeVisible();
  }

  /**
   * Navigate to registration page and verify it loads correctly
   */
  async navigateToRegister() {
    await this.page.goto('/register');
    await this.page.waitForLoadState('networkidle');

    // Verify registration page elements are present
    await expect(this.page.locator('[data-testid="register-form"]')).toBeVisible();
    await expect(this.page.locator('input[name="email"]')).toBeVisible();
    await expect(this.page.locator('input[name="password"]')).toBeVisible();
    await expect(this.page.locator('input[name="confirmPassword"]')).toBeVisible();
    await expect(this.page.locator('button[type="submit"]')).toBeVisible();
  }

  /**
   * Perform login with given credentials
   */
  async login(email: string, password: string) {
    await this.navigateToLogin();

    // Fill login form
    await this.page.fill('input[type="email"]', email);
    await this.page.fill('input[type="password"]', password);

    // Submit form and wait for EITHER successful navigation OR error message
    // Don't include networkidle in the race as it completes too early
    const submitButton = this.page.locator('button[type="submit"]');
    await submitButton.click();

    // Wait a bit for the request to be sent
    await this.page.waitForTimeout(100);

    // Now wait for either navigation away from login OR error to appear
    await Promise.race([
      this.page.waitForURL(url => !url.pathname.includes('/login'), { timeout: 15000 }),
      this.page.locator('[data-testid="error-message"], .error, .alert-error').first().waitFor({ state: 'visible', timeout: 15000 }),
    ]).catch(() => {
      // If both fail, just continue - the test will fail with better error message
    });
  }

  /**
   * Perform registration with given credentials
   */
  async register(email: string, password: string, confirmPassword?: string) {
    await this.navigateToRegister();

    // Fill registration form
    await this.page.fill('input[name="firstName"]', 'Test');
    await this.page.fill('input[name="lastName"]', 'User');
    await this.page.fill('input[name="email"]', email);
    await this.page.fill('input[name="password"]', password);
    await this.page.fill('input[name="confirmPassword"]', confirmPassword || password);

    // Submit form
    await this.page.click('button[type="submit"]');

    // Wait for either navigation away from register page OR error message to appear
    await Promise.race([
      this.page.waitForURL(url => !url.pathname.includes('/register'), { timeout: 10000 }).catch(() => {}),
      this.page.locator('[data-testid="error-message"], .error, .alert-error').first().waitFor({ state: 'visible', timeout: 10000 }).catch(() => {}),
    ]);

    // Wait for network to settle
    await this.page.waitForLoadState('networkidle');
  }

  /**
   * Logout user
   */
  async logout() {
    // Click user menu to reveal dropdown
    const userMenu = this.page.locator('[data-testid="user-menu"]');
    await userMenu.waitFor({ state: 'visible', timeout: 5000 });
    await userMenu.click();

    // Wait for dropdown animation
    await this.page.waitForTimeout(1000);

    // Click logout button
    const logoutButton = this.page.locator('[data-testid="logout-button"]');
    await logoutButton.waitFor({ state: 'visible', timeout: 5000 });

    // Wait for navigation after clicking logout
    await Promise.all([
      this.page.waitForURL(/\/login/, { timeout: 15000 }),
      logoutButton.click()
    ]);
  }

  /**
   * Check if user is authenticated
   */
  async isAuthenticated(): Promise<boolean> {
    // Check localStorage for tokens
    const hasToken = await this.page.evaluate(() => {
      return !!localStorage.getItem('access_token');
    });

    return hasToken;
  }

  /**
   * Wait for authentication state change
   */
  async waitForAuthStateChange(expectedState: 'authenticated' | 'unauthenticated', timeoutMs = 5000) {
    const startTime = Date.now();

    while (Date.now() - startTime < timeoutMs) {
      const isAuth = await this.isAuthenticated();

      if (expectedState === 'authenticated' && isAuth) {
        return true;
      }

      if (expectedState === 'unauthenticated' && !isAuth) {
        return true;
      }

      await this.page.waitForTimeout(100);
    }

    return false;
  }

  /**
   * Clear all authentication data
   */
  async clearAuthData() {
    await this.page.evaluate(() => {
      try {
        localStorage.clear();
      } catch (e) {
        // Ignore localStorage access errors (can happen in certain browser contexts)
      }
      try {
        sessionStorage.clear();
      } catch (e) {
        // Ignore sessionStorage access errors
      }
    });

    // Clear cookies
    await this.page.context().clearCookies();
  }
}