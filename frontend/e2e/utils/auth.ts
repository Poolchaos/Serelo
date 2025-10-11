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

    // Submit form
    await this.page.click('button[type="submit"]');

    // Wait for navigation or response
    await this.page.waitForLoadState('networkidle');
  }

  /**
   * Perform registration with given credentials
   */
  async register(email: string, password: string, confirmPassword?: string) {
    await this.navigateToRegister();

    // Fill registration form
    await this.page.fill('input[name="email"]', email);
    await this.page.fill('input[name="password"]', password);
    await this.page.fill('input[name="confirmPassword"]', confirmPassword || password);

    // Submit form
    await this.page.click('button[type="submit"]');

    // Wait for navigation or response
    await this.page.waitForLoadState('networkidle');
  }

  /**
   * Logout user
   */
  async logout() {
    // First click the user menu to reveal logout button
    const userMenu = this.page.locator('[data-testid="user-menu"]');
    if (await userMenu.isVisible()) {
      await userMenu.click();
      await this.page.waitForTimeout(500); // Wait for menu to open
    }

    // Look for logout button/link
    const logoutButton = this.page.locator('[data-testid="logout-button"], button:has-text("Logout"), button:has-text("Sign Out"), a:has-text("Logout")');

    if (await logoutButton.isVisible()) {
      await logoutButton.click();
      await this.page.waitForLoadState('networkidle');
    }
  }

  /**
   * Check if user is authenticated (on dashboard or protected page)
   */
  async isAuthenticated(): Promise<boolean> {
    const currentUrl = this.page.url();

    // Check if we're on a protected route
    if (currentUrl.includes('/dashboard') || currentUrl.includes('/projects')) {
      return true;
    }

    // Check for authentication indicators
    const authIndicators = await this.page.locator('[data-testid="user-menu"], .user-avatar, .logout-button').count();
    return authIndicators > 0;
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