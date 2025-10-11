import { Page, Request } from '@playwright/test';

/**
 * API mocking utilities for E2E tests
 *
 * Provides tools to mock backend API responses for testing various scenarios
 */
export class ApiMockUtils {
  constructor(private page: Page) {}

  /**
   * Mock successful login response
   */
  async mockSuccessfulLogin() {
    await this.page.route('**/api/v1/auth/login', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          message: 'Login successful',
          user: {
            id: 'test-user-123',
            email: 'test@example.com',
            name: 'Test User',
            role: 'user'
          }
        })
      });
    });
  }

  /**
   * Mock failed login response
   */
  async mockFailedLogin(errorMessage = 'Invalid credentials') {
    await this.page.route('**/api/v1/auth/login', async (route) => {
      await route.fulfill({
        status: 401,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: {
            code: 'INVALID_CREDENTIALS',
            message: errorMessage
          }
        })
      });
    });
  }

  /**
   * Mock successful registration response
   */
  async mockSuccessfulRegistration() {
    await this.page.route('**/api/v1/auth/register', async (route) => {
      await route.fulfill({
        status: 201,
        contentType: 'application/json',
        body: JSON.stringify({
          message: 'Registration successful',
          user: {
            id: 'new-user-123',
            email: 'newuser@example.com',
            name: 'New User'
          }
        })
      });
    });
  }

  /**
   * Mock failed registration response
   */
  async mockFailedRegistration(errorMessage = 'Email already exists') {
    await this.page.route('**/api/v1/auth/register', async (route) => {
      await route.fulfill({
        status: 400,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: {
            code: 'EMAIL_ALREADY_EXISTS',
            message: errorMessage
          }
        })
      });
    });
  }

  /**
   * Mock token refresh response
   */
  async mockTokenRefresh(success = true) {
    await this.page.route('**/api/v1/auth/refresh', async (route) => {
      if (success) {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            message: 'Token refreshed successfully'
          })
        });
      } else {
        await route.fulfill({
          status: 401,
          contentType: 'application/json',
          body: JSON.stringify({
            detail: {
              code: 'INVALID_REFRESH_TOKEN',
              message: 'Refresh token expired'
            }
          })
        });
      }
    });
  }

  /**
   * Mock password reset request
   */
  async mockPasswordResetRequest() {
    await this.page.route('**/api/v1/auth/password-reset-request', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          message: 'Password reset email sent'
        })
      });
    });
  }

  /**
   * Mock password reset confirmation
   */
  async mockPasswordResetConfirm(success = true) {
    await this.page.route('**/api/v1/auth/password-reset-confirm', async (route) => {
      if (success) {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            message: 'Password reset successful'
          })
        });
      } else {
        await route.fulfill({
          status: 400,
          contentType: 'application/json',
          body: JSON.stringify({
            detail: {
              code: 'INVALID_RESET_TOKEN',
              message: 'Reset token expired or invalid'
            }
          })
        });
      }
    });
  }

  /**
   * Mock user profile data
   */
  async mockUserProfile() {
    await this.page.route('**/api/v1/users/me', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: 'test-user-123',
          email: 'test@example.com',
          name: 'Test User',
          role: 'user',
          plan: 'free',
          createdAt: '2024-01-01T00:00:00Z',
          lastLoginAt: '2024-01-15T10:30:00Z'
        })
      });
    });
  }

  /**
   * Mock CSRF token endpoint
   */
  async mockCSRFToken() {
    await this.page.route('**/api/v1/auth/csrf-token', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          csrf_token: 'mock-csrf-token-123'
        })
      });
    });
  }

  /**
   * Mock network errors (500, timeout, etc.)
   */
  async mockNetworkError(pattern: string, errorType: 'timeout' | 'server_error' | 'network_error' = 'server_error') {
    await this.page.route(pattern, async (route) => {
      if (errorType === 'timeout') {
        // Simulate timeout by delaying response
        await new Promise(resolve => setTimeout(resolve, 30000));
      } else if (errorType === 'server_error') {
        await route.fulfill({
          status: 500,
          contentType: 'application/json',
          body: JSON.stringify({
            detail: {
              code: 'INTERNAL_SERVER_ERROR',
              message: 'Internal server error'
            }
          })
        });
      } else {
        await route.abort('failed');
      }
    });
  }

  /**
   * Capture API requests for verification
   */
  async captureApiRequests(pattern: string): Promise<Request[]> {
    const requests: Request[] = [];

    await this.page.route(pattern, async (route, request) => {
      requests.push(request);
      await route.continue();
    });

    return requests;
  }

  /**
   * Clear all mocked routes
   */
  async clearAllMocks() {
    await this.page.unrouteAll();
  }
}