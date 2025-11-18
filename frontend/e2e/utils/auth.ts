/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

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
    await this.page.waitForLoadState('networkidle');

    // Wait for form to be rendered and visible (React hydration complete)
    await expect(this.page.locator('form')).toBeVisible({ timeout: 5000 });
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

    // Dismiss cookie banner if present (it can block form submission)
    try {
      const cookieBanner = this.page.locator('[data-testid="cookie-banner"]');
      if (await cookieBanner.isVisible({ timeout: 2000 })) {
        // Click "Accept All" or "Reject All" button to dismiss banner
        const acceptButton = cookieBanner.locator('button:has-text("Accept All"), button:has-text("Accept all")');
        const rejectButton = cookieBanner.locator('button:has-text("Reject All"), button:has-text("Reject all")');

        if (await acceptButton.isVisible({ timeout: 1000 })) {
          await acceptButton.click();
        } else if (await rejectButton.isVisible({ timeout: 1000 })) {
          await rejectButton.click();
        }

        // Wait for banner to disappear
        await cookieBanner.waitFor({ state: 'hidden', timeout: 3000 });
        console.log('[AUTH] Cookie banner dismissed');
      }
    } catch (error) {
      // Cookie banner might not be present or already dismissed, continue
      console.log('[AUTH] Cookie banner not found or already dismissed');
    }

    // Fill login form
    await this.page.fill('input[type="email"]', email);
    await this.page.fill('input[type="password"]', password);

    // Wait for the login API request to be initiated and completed
    const responsePromise = this.page.waitForResponse(
      response => {
        const url = response.url();
        const status = response.status();
        const isMatch = url.includes('/api/v1/auth/login') && status !== 0;

        // Debug logging
        if (url.includes('/auth/login')) {
          console.log('[AUTH] Login API response:', { url, status, isMatch });
        }

        return isMatch;
      },
      { timeout: 20000 }
    );

    // Submit form
    console.log('[AUTH] Clicking submit button...');
    const submitButton = this.page.locator('button[type="submit"]');
    await submitButton.click();

    // Wait for API response
    let apiSucceeded = false;
    let responseStatus = 0;
    try {
      const response = await responsePromise;
      responseStatus = response.status();
      apiSucceeded = responseStatus >= 200 && responseStatus < 300;
      const body = await response.text().catch(() => 'Unable to read body');
      console.log('[AUTH] API Response received:', { status: responseStatus, apiSucceeded, bodyPreview: body.substring(0, 200) });

      // FAIL FAST: If API returns error status, throw immediately
      if (!apiSucceeded) {
        throw new Error(`Login API failed with status ${responseStatus}: ${body.substring(0, 200)}`);
      }
    } catch (error) {
      console.log('[AUTH] Login failed:', error instanceof Error ? error.message : error);
      throw error; // Re-throw to fail test immediately
    }

    // Wait for React to finish state update by observing DOM/URL changes
    console.log('[AUTH] Waiting for React state update (navigation or error)...');
    try {
      // If API succeeded, wait for either navigation OR for login button to disappear
      if (apiSucceeded) {
        await Promise.race([
          this.page.waitForURL(/\/(?!login)/, { timeout: 5000 }), // Wait for URL to change from /login
          this.page.waitForSelector('button[type="submit"]', { state: 'hidden', timeout: 5000 }), // Or wait for button to disappear
          this.page.waitForSelector('[data-testid="error-message"], .error, .alert-error', { timeout: 5000 })
        ]);
      } else {
        // If API failed or unknown, wait for error message or URL change
        await this.page.waitForFunction(
          () => {
            const url = window.location.href;
            const errorVisible = document.querySelector('[data-testid="error-message"], .error, .alert-error');
            return !url.includes('/login') || errorVisible !== null;
          },
          { timeout: 5000 }
        );
      }
    } catch (error) {
      // Timeout is OK - tests will navigate manually after login
      console.log('[AUTH] Login wait timed out (this is OK if test navigates manually):', error instanceof Error ? error.message : error);
    }

    // CRITICAL: Wait for localStorage to have access token before returning
    // This ensures auth state is persisted before test continues
    // Note: refresh token is in HTTP-only cookie, not localStorage
    try {
      await this.page.waitForFunction(
        () => {
          const accessToken = localStorage.getItem('access_token');
          return accessToken !== null && accessToken !== '';
        },
        { timeout: 10000 }
      );
      console.log('[AUTH] Access token confirmed in localStorage');
    } catch (error) {
      console.log('[AUTH] ERROR: Access token not found in localStorage after login');
      throw new Error('Login failed: Access token not stored in localStorage');
    }

    // CRITICAL: Wait for navigation to dashboard to complete
    // This ensures React state has propagated and user is authenticated
    // before test navigates to protected routes
    try {
      console.log('[AUTH] Waiting for dashboard navigation...');
      await this.page.waitForURL('**/dashboard', { timeout: 10000 });
      console.log('[AUTH] Dashboard navigation complete');
    } catch (error) {
      const currentURL = this.page.url();
      console.log('[AUTH] ERROR: Dashboard navigation did not complete, current URL:', currentURL);

      // If we're redirected back to login with sessionExpired, authentication failed
      if (currentURL.includes('/login?sessionExpired')) {
        throw new Error('Login failed: Redirected back to login with sessionExpired parameter');
      }

      // If we're still on login page, authentication failed
      if (currentURL.includes('/login')) {
        throw new Error('Login failed: Still on login page after authentication attempt');
      }

      throw new Error(`Login failed: Expected dashboard, got ${currentURL}`);
    }

    // Verify token validity by making a test API call
    console.log('[AUTH] Verifying token validity with API call...');
    try {
      const testResponse = await this.page.evaluate(async () => {
        const token = localStorage.getItem('access_token');
        const response = await fetch('/api/v1/users/me', {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        });
        return {
          status: response.status,
          ok: response.ok
        };
      });

      if (!testResponse.ok) {
        throw new Error(`Token validation failed: /api/v1/users/me returned ${testResponse.status}`);
      }

      console.log('[AUTH] Token validity confirmed');
    } catch (error) {
      console.log('[AUTH] ERROR: Token validation failed:', error instanceof Error ? error.message : error);
      throw new Error('Login failed: Token is not valid for API calls');
    }

    // Check current URL after wait
    const currentURL = this.page.url();
    console.log('[AUTH] Authentication complete. Current URL:', currentURL);
  }

  /**
   * Navigate to a protected route while preserving authentication
   * Uses client-side navigation instead of full page reload to avoid auth state loss
   */
  async navigateAuthenticated(path: string) {
    console.log(`[AUTH] Navigating to ${path} using client-side routing`);
    
    // Use React Router's client-side navigation instead of page.goto()
    // This avoids full page reload and auth state loss
    await this.page.evaluate((targetPath) => {
      window.history.pushState({}, '', targetPath);
      // Trigger React Router to handle the route change
      window.dispatchEvent(new PopStateEvent('popstate'));
    }, path);
    
    // Wait for React to process the route change
    await this.page.waitForLoadState('networkidle');
    await this.page.waitForTimeout(500);
    
    const finalUrl = this.page.url();
    console.log(`[AUTH] Navigation complete. Final URL: ${finalUrl}`);
  }

  /**
   * Perform registration with given credentials
   */
  async register(email: string, password: string, confirmPassword?: string) {
    await this.navigateToRegister();

    // Dismiss cookie banner if present (it can block form submission)
    try {
      const cookieBanner = this.page.locator('[data-testid="cookie-banner"]');
      if (await cookieBanner.isVisible({ timeout: 2000 })) {
        // Click "Accept All" or "Reject All" button to dismiss banner
        const acceptButton = cookieBanner.locator('button:has-text("Accept All"), button:has-text("Accept all")');
        const rejectButton = cookieBanner.locator('button:has-text("Reject All"), button:has-text("Reject all")');

        if (await acceptButton.isVisible({ timeout: 1000 })) {
          await acceptButton.click();
        } else if (await rejectButton.isVisible({ timeout: 1000 })) {
          await rejectButton.click();
        }

        // Wait for banner to disappear
        await cookieBanner.waitFor({ state: 'hidden', timeout: 3000 });
        console.log('[AUTH] Cookie banner dismissed');
      }
    } catch (error) {
      // Cookie banner might not be present or already dismissed, continue
      console.log('[AUTH] Cookie banner not found or already dismissed');
    }

    // Fill registration form
    await this.page.fill('input[name="firstName"]', 'Test');
    await this.page.fill('input[name="lastName"]', 'User');
    await this.page.fill('input[name="email"]', email);
    await this.page.fill('input[name="password"]', password);
    await this.page.fill('input[name="confirmPassword"]', confirmPassword || password);

    // Check Terms of Service checkbox (required for registration)
    const tosCheckbox = this.page.locator('input#accept-terms, input[name="accept-terms"]');
    await tosCheckbox.check();
    console.log('[AUTH] Terms of Service checkbox checked');

    // Wait for the registration API request to be initiated and completed
    const responsePromise = this.page.waitForResponse(
      response => response.url().includes('/api/v1/auth/register') && response.status() !== 0,
      { timeout: 20000 }
    );

    // Submit form
    await this.page.click('button[type="submit"]');

    // Wait for API response
    let apiSucceeded = false;
    try {
      const response = await responsePromise;
      apiSucceeded = response.status() >= 200 && response.status() < 300;
      console.log('[AUTH] Registration API response:', { status: response.status(), succeeded: apiSucceeded });
    } catch (error) {
      console.log('[AUTH] Registration API response wait failed:', error instanceof Error ? error.message : error);
    }

    // Wait for navigation or error message with better strategy
    try {
      // If API succeeded, wait for navigation to dashboard/welcome
      if (apiSucceeded) {
        await Promise.race([
          this.page.waitForURL(/\/(dashboard|welcome|onboarding)/, { timeout: 20000 }),
          this.page.waitForSelector('[data-testid="error-message"], .error, .alert-error', { timeout: 20000 })
        ]);
      } else {
        // If API failed or unknown, just wait for error message or URL change
        await this.page.waitForFunction(
          () => {
            const url = window.location.href;
            const errorVisible = document.querySelector('[data-testid="error-message"], .error, .alert-error');
            return !url.includes('/register') || errorVisible !== null;
          },
          { timeout: 20000 }
        );
      }
      console.log('[AUTH] Registration state update complete. Current URL:', this.page.url());
    } catch (error) {
      console.log('[AUTH] Registration wait timed out. Current URL:', this.page.url());
      // Let the test assertions handle the failure
    }
  }

  /**
   * Logout user
   */
  async logout() {
    // Click user menu to reveal dropdown
    const userMenu = this.page.locator('[data-testid="user-menu"]');
    await userMenu.waitFor({ state: 'visible', timeout: 5000 });
    await userMenu.click();

    // Wait for logout button to appear in dropdown (deterministic wait)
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