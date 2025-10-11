/**
 * Authentication Service
 *
 * Manages user authentication with HttpOnly cookies for refresh tokens
 * Implements Story 4 requirements
 */

import { csrfService } from './csrfService';

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface RegisterData {
  email: string;
  password: string;
  full_name?: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

class AuthService {
  private readonly apiBaseUrl: string;
  private refreshInterval: number | null = null;

  constructor() {
    this.apiBaseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
  }

  /**
   * Login user with credentials
   * Refresh token automatically stored in HttpOnly cookie by browser
   */
  async login(credentials: LoginCredentials): Promise<TokenResponse> {
    const response = await fetch(`${this.apiBaseUrl}/api/v1/auth/login`, {
      method: 'POST',
      credentials: 'include', // CRITICAL: Required for cookies
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(credentials),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || 'Login failed');
    }

    const data: TokenResponse = await response.json();

    // Store only access token (refresh token in cookie)
    localStorage.setItem('access_token', data.access_token);

    // Fetch new CSRF token after login
    await csrfService.fetchToken();

    // Start automatic token refresh
    this.startTokenRefresh();

    console.log('[Auth] Login successful');
    return data;
  }

  /**
   * Register new user
   */
  async register(data: RegisterData): Promise<void> {
    const response = await fetch(`${this.apiBaseUrl}/api/v1/auth/register`, {
      method: 'POST',
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || 'Registration failed');
    }

    console.log('[Auth] Registration successful');
  }

  /**
   * Logout user and clear tokens
   * Backend clears HttpOnly cookie
   */
  async logout(): Promise<void> {
    try {
      // Call logout endpoint to clear cookie
      await fetch(`${this.apiBaseUrl}/api/v1/auth/logout`, {
        method: 'POST',
        credentials: 'include',
      });
    } catch (error) {
      console.error('[Auth] Logout request failed:', error);
    } finally {
      // Always clear local storage and state
      localStorage.removeItem('access_token');
      csrfService.clearToken();
      this.stopTokenRefresh();
      console.log('[Auth] Logout complete');
    }
  }

  /**
   * Refresh access token using HttpOnly cookie
   * No request body needed - cookie sent automatically
   */
  async refreshAccessToken(): Promise<boolean> {
    try {
      const response = await fetch(`${this.apiBaseUrl}/api/v1/auth/refresh`, {
        method: 'POST',
        credentials: 'include', // Browser sends cookie automatically
      });

      if (!response.ok) {
        console.error('[Auth] Token refresh failed');
        return false;
      }

      const data: TokenResponse = await response.json();

      // Update access token
      localStorage.setItem('access_token', data.access_token);

      console.log('[Auth] Token refreshed successfully');
      return true;
    } catch (error) {
      console.error('[Auth] Token refresh error:', error);
      this.stopTokenRefresh();
      return false;
    }
  }

  /**
   * Start automatic token refresh
   * Refresh every 14 minutes (access token valid for 15 minutes)
   */
  startTokenRefresh(): void {
    this.stopTokenRefresh();

    // Refresh every 14 minutes (840,000 ms)
    this.refreshInterval = window.setInterval(async () => {
      const success = await this.refreshAccessToken();
      if (!success) {
        // Stop interval if refresh fails
        this.stopTokenRefresh();
      }
    }, 14 * 60 * 1000);

    console.log('[Auth] Token refresh started (14 minute interval)');
  }

  /**
   * Stop automatic token refresh
   */
  stopTokenRefresh(): void {
    if (this.refreshInterval) {
      clearInterval(this.refreshInterval);
      this.refreshInterval = null;
      console.log('[Auth] Token refresh stopped');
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
}

// Export singleton instance
export const authService = new AuthService();
