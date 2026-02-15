/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Authentication Service
 *
 * Manages user authentication with HttpOnly cookies for refresh tokens
 * Implements Story 4 requirements
 */

import { csrfService } from './csrfService';
import { auditLogger } from './auditLogger';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'AuthService' });

export interface LoginCredentials {
  email: string;
  password: string;
  captcha_token?: string;
}

export interface RegisterData {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
  captcha_token?: string;
  accepted_terms: boolean;
}

export interface User {
  id: string;
  email: string;
  first_name?: string;
  last_name?: string;
  is_verified?: boolean;
  role?: 'USER' | 'MODERATOR' | 'ADMIN';
  created_at?: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in?: number;
  user?: User;
}

class AuthService {
  private readonly apiBaseUrl: string;
  private refreshInterval: number | null = null;

  constructor() {
    // In development, use empty string to utilize Vite's proxy
    // In production, use the full API URL
    this.apiBaseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';
  }

  /**
   * Login user with credentials
   * Refresh token automatically stored in HttpOnly cookie by browser
   */
  async login(credentials: LoginCredentials): Promise<TokenResponse> {
    try {
      auditLogger.logAuthEvent(
        'login',
        `Login attempt for user: ${credentials.email}`,
        {
          email: credentials.email,
          loginMethod: 'password',
        }
      );

      const response = await fetch(`${this.apiBaseUrl}/auth/login`, {
        method: 'POST',
        credentials: 'include', // CRITICAL: Required for cookies
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(credentials),
      });

      if (!response.ok) {
        const error = await response.json();

        auditLogger.logAuthEvent(
          'failed_login',
          `Login failed for user: ${credentials.email}`,
          {
            email: credentials.email,
            failureReason: error.detail || 'Login failed',
          },
          'warn'
        );

        throw new Error(error.detail || 'Login failed');
      }

      const data: TokenResponse = await response.json();

      // Store only access token (refresh token in cookie)
      localStorage.setItem('access_token', data.access_token);

      // Store token expiration time for monitoring (default 15 min if not provided)
      const expiresIn = data.expires_in || 900; // 900 seconds = 15 minutes
      const expiresAt = Date.now() + (expiresIn * 1000);
      localStorage.setItem('access_token_expires_at', expiresAt.toString());

      log.info('Access token stored', {
        expiresIn: `${expiresIn}s`,
        expiresAt: new Date(expiresAt).toISOString(),
        willExpireIn: `${Math.floor(expiresIn / 60)} minutes`
      });

      // Fetch new CSRF token after login (don't block on failure)
      try {
        await csrfService.fetchToken();
      } catch (csrfError) {
        log.warn('CSRF token fetch failed after login', { error: csrfError });
        // Continue anyway - CSRF token is not critical for initial login success
      }

      // Start automatic token refresh
      this.startTokenRefresh();

      auditLogger.logAuthEvent(
        'login',
        `Login successful for user: ${credentials.email}`,
        {
          email: credentials.email,
          loginMethod: 'password',
          tokenType: data.token_type,
        }
      );

      log.info('Login successful', { email: credentials.email });
      return data;
    } catch (error) {
      if (error instanceof Error && !error.message.includes('Login failed')) {
        auditLogger.logAuthEvent(
          'failed_login',
          `Login error for user: ${credentials.email}`,
          {
            email: credentials.email,
            failureReason: error.message,
          },
          'error'
        );
      }
      throw error;
    }
  }

  /**
   * Register new user
   */
  async register(data: RegisterData): Promise<void> {
    log.debug('Register called', {
      email: data.email,
      hasCaptcha: !!data.captcha_token
    });
    try {
      auditLogger.logAuthEvent(
        'register',
        `Registration attempt for user: ${data.email}`,
        {
          email: data.email,
        }
      );

      log.debug('Making fetch request to /auth/register');
      const response = await fetch(`${this.apiBaseUrl}/auth/register`, {
        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(data),
      });
      log.debug('Response received', {
        status: response.status,
        ok: response.ok
      });

      if (!response.ok) {
        const error = await response.json();
        log.debug('Registration failed with error', { error });

        // Extract error message - handle both string and object detail
        let errorMessage = 'Registration failed';
        if (typeof error.detail === 'string') {
          errorMessage = error.detail;
        } else if (typeof error.detail === 'object' && error.detail !== null) {
          // Handle structured error detail (e.g., password validation errors)
          errorMessage = error.detail.message || JSON.stringify(error.detail);
        }

        auditLogger.logAuthEvent(
          'register',
          `Registration failed for user: ${data.email}`,
          {
            email: data.email,
            failureReason: errorMessage,
          },
          'warn'
        );

        throw new Error(errorMessage);
      }

      auditLogger.logAuthEvent(
        'register',
        `Registration successful for user: ${data.email}`,
        {
          email: data.email,
        }
      );

      log.info('Registration successful', { email: data.email });
    } catch (error) {
      log.error('Registration error', {
        email: data.email,
        error
      });
      if (error instanceof Error && !error.message.includes('Registration failed')) {
        auditLogger.logAuthEvent(
          'register',
          `Registration error for user: ${data.email}`,
          {
            email: data.email,
            failureReason: error.message,
          },
          'error'
        );
      }
      throw error;
    }
  }

  /**
   * Logout user and clear tokens
   * Backend clears HttpOnly cookie
   */
  async logout(): Promise<void> {
    const timestamp = new Date().toISOString();
    const stackTrace = new Error().stack;

    log.info('Logout initiated', {
      timestamp,
      caller: stackTrace?.split('\n')[2]?.trim() || 'unknown',
      hasAccessToken: !!localStorage.getItem('access_token'),
      hasRefreshCookie: document.cookie.includes('refresh_token')
    });

    auditLogger.logAuthEvent(
      'logout',
      'User logout initiated',
      {}
    );

    try {
      // Call logout endpoint to clear cookie
      await fetch(`${this.apiBaseUrl}/auth/logout`, {
        method: 'POST',
        credentials: 'include',
      });

      log.info('Backend logout successful');

      auditLogger.logAuthEvent(
        'logout',
        'User logout successful',
        {}
      );
    } catch (error) {
      log.error('Backend logout failed', { error });

      auditLogger.logAuthEvent(
        'logout',
        'Logout request failed, but clearing local state',
        {},
        'warn'
      );
    } finally {
      // Always clear local storage and state
      localStorage.removeItem('access_token');
      csrfService.clearToken();
      this.stopTokenRefresh();
      log.info('Logout complete - all tokens cleared');
    }
  }

  /**
   * Refresh access token using HttpOnly cookie
   * No request body needed - cookie sent automatically
   */
  async refreshAccessToken(): Promise<boolean> {
    const startTime = new Date().toISOString();
    log.debug('Starting token refresh', { startTime });

    try {
      auditLogger.logAuthEvent(
        'token_refresh',
        'Token refresh attempt',
        {
          tokenType: 'access_token'
        }
      );

      const response = await fetch(`${this.apiBaseUrl}/auth/refresh`, {
        method: 'POST',
        credentials: 'include', // Browser sends cookie automatically
      });

      const endTime = new Date().toISOString();
      log.debug('Refresh response received', {
        endTime,
        status: response.status,
        ok: response.ok,
        statusText: response.statusText
      });

      if (!response.ok) {
        // Try to get error details from response body
        let errorDetail = 'Unknown error';
        try {
          const errorData = await response.json();
          errorDetail = errorData.detail || errorData.message || JSON.stringify(errorData);
        } catch (e) {
          errorDetail = `HTTP ${response.status} ${response.statusText}`;
        }

        log.error('Token refresh failed', {
          endTime,
          status: response.status,
          statusText: response.statusText,
          errorDetail,
          hasCookies: document.cookie.includes('refresh_token')
        });

        auditLogger.logAuthEvent(
          'token_refresh',
          'Token refresh failed - invalid refresh token',
          {
            tokenType: 'access_token',
            failureReason: `HTTP ${response.status}: ${errorDetail}`
          },
          'warn'
        );

        return false;
      }

      const data: TokenResponse = await response.json();

      // Update access token
      localStorage.setItem('access_token', data.access_token);

      // Update token expiration time
      const expiresIn = data.expires_in || 900; // 900 seconds = 15 minutes
      const expiresAt = Date.now() + (expiresIn * 1000);
      localStorage.setItem('access_token_expires_at', expiresAt.toString());

      log.info('Token refresh successful', {
        endTime,
        expiresIn: `${expiresIn}s`,
        expiresAt: new Date(expiresAt).toISOString(),
        willExpireIn: `${Math.floor(expiresIn / 60)} minutes`,
        tokenType: data.token_type
      });

      auditLogger.logAuthEvent(
        'token_refresh',
        'Token refresh successful',
        {
          tokenType: data.token_type
        }
      );

      return true;
    } catch (error) {
      const errorTime = new Date().toISOString();
      log.error('Token refresh exception', {
        errorTime,
        errorType: error instanceof Error ? error.constructor.name : typeof error,
        message: error instanceof Error ? error.message : String(error),
        stack: error instanceof Error ? error.stack : undefined
      });

      auditLogger.logAuthEvent(
        'token_refresh',
        'Token refresh error',
        {
          tokenType: 'access_token',
          failureReason: error instanceof Error ? error.message : 'Unknown error'
        },
        'error'
      );

      return false;
    }
  }

  /**
   * Start automatic token refresh
   * Refresh 5 minutes before expiration based on stored token lifetime
   */
  startTokenRefresh(): void {
    this.stopTokenRefresh();

    // Calculate refresh interval based on stored token expiration
    const expiresAtStr = localStorage.getItem('access_token_expires_at');
    let refreshIntervalMs = 50 * 60 * 1000; // Default: 50 minutes (for 60-min tokens)

    if (expiresAtStr) {
      const expiresAt = parseInt(expiresAtStr, 10);
      const now = Date.now();
      const remainingMs = expiresAt - now;

      // Refresh 5 minutes before expiration, but at least every 1 minute
      const refreshBeforeMs = 5 * 60 * 1000; // 5 minutes
      refreshIntervalMs = Math.max(60 * 1000, remainingMs - refreshBeforeMs);
    }

    this.refreshInterval = window.setInterval(async () => {
      const success = await this.refreshAccessToken();
      if (!success) {
        // Stop interval if refresh fails
        this.stopTokenRefresh();
      }
    }, refreshIntervalMs);

    log.info('Token refresh started', {
      intervalMinutes: Math.floor(refreshIntervalMs / 60000)
    });
  }

  /**
   * Stop automatic token refresh
   */
  stopTokenRefresh(): void {
    if (this.refreshInterval) {
      clearInterval(this.refreshInterval);
      this.refreshInterval = null;
      log.debug('Token refresh stopped');
    }
  }

  /**
   * Get access token from localStorage
   */
  getAccessToken(): string | null {
    return localStorage.getItem('access_token');
  }

  /**
   * Check if user is authenticated
   */
  isAuthenticated(): boolean {
    return !!this.getAccessToken();
  }

  /**
   * Request password reset email
   * Always returns success to prevent email enumeration
   */
  async requestPasswordReset(email: string): Promise<{ message: string }> {
    try {
      auditLogger.logAuthEvent(
        'password_reset',
        `Password reset requested for: ${email}`,
        { email }
      );

      const response = await fetch(`${this.apiBaseUrl}/auth/password-reset/request`, {
        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email }),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to request password reset');
      }

      const data = await response.json();
      return data;
    } catch (error) {
      log.error('Password reset request error', { error });
      throw error;
    }
  }

  /**
   * Confirm password reset with token and new password
   */
  async confirmPasswordReset(token: string, newPassword: string): Promise<{ message: string }> {
    try {
      auditLogger.logAuthEvent(
        'password_reset',
        'Password reset confirmation attempt',
        {}
      );

      const response = await fetch(`${this.apiBaseUrl}/auth/password-reset/confirm`, {
        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ token, new_password: newPassword }),
      });

      if (!response.ok) {
        const error = await response.json();

        auditLogger.logAuthEvent(
          'failed_login',
          'Password reset confirmation failed',
          { failureReason: error.detail || 'Token validation failed' },
          'warn'
        );

        throw new Error(error.detail || 'Failed to reset password');
      }

      const data = await response.json();

      auditLogger.logAuthEvent(
        'password_reset',
        'Password reset completed successfully',
        {}
      );

      return data;
    } catch (error) {
      log.error('Password reset confirmation error', { error });
      throw error;
    }
  }

  /**
   * Check if access token is expired or will expire soon
   */
  isTokenExpired(bufferSeconds: number = 60): boolean {
    const expiresAt = localStorage.getItem('access_token_expires_at');
    if (!expiresAt) {
      log.warn('No token expiration time found in localStorage');
      return true;
    }

    const expirationTime = parseInt(expiresAt, 10);
    const now = Date.now();
    const timeUntilExpiration = expirationTime - now;
    const isExpired = timeUntilExpiration <= (bufferSeconds * 1000);

    if (isExpired) {
      log.warn('Access token expired or expiring soon', {
        expiresAt: new Date(expirationTime).toISOString(),
        now: new Date(now).toISOString(),
        timeUntilExpirationSeconds: Math.floor(timeUntilExpiration / 1000),
        bufferSeconds
      });
    }

    return isExpired;
  }

  /**
   * Get time until token expiration
   */
  getTimeUntilExpiration(): number | null {
    const expiresAt = localStorage.getItem('access_token_expires_at');
    if (!expiresAt) {
      return null;
    }

    const expirationTime = parseInt(expiresAt, 10);
    const now = Date.now();
    const timeUntilExpiration = expirationTime - now;

    return Math.floor(timeUntilExpiration / 1000); // Return seconds
  }

  /**
   * Log current token status
   */
  logTokenStatus(): void {
    const hasAccessToken = !!localStorage.getItem('access_token');
    const expiresAt = localStorage.getItem('access_token_expires_at');
    const timeUntilExpiration = this.getTimeUntilExpiration();
    const hasRefreshCookie = document.cookie.includes('refresh_token');

    log.info('Token status check', {
      hasAccessToken,
      hasRefreshCookie,
      expiresAt: expiresAt ? new Date(parseInt(expiresAt, 10)).toISOString() : 'unknown',
      timeUntilExpirationSeconds: timeUntilExpiration,
      timeUntilExpirationMinutes: timeUntilExpiration ? Math.floor(timeUntilExpiration / 60) : null,
      isExpired: this.isTokenExpired(0),
      isExpiringSoon: this.isTokenExpired(300) // 5 minutes
    });
  }
}

// Export singleton instance
export const authService = new AuthService();
