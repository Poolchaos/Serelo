/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * CSRF Protection Service
 *
 * Manages CSRF token lifecycle for protecting state-changing requests
 * Implements double-submit cookie pattern as per Story 3
 */

import { logger } from '../utils/logger';

const log = logger.child({ component: 'CsrfService' });

class CsrfService {
  private csrfToken: string | null = null;
  private readonly apiBaseUrl: string;

  constructor() {
    this.apiBaseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';
  }

  /**
   * Fetch CSRF token from backend
   * Call this once on app initialization or when token expires
   */
  async fetchToken(): Promise<string> {
    try {
      const response = await fetch(`${this.apiBaseUrl}/auth/csrf-token`, {
        method: 'GET',
        credentials: 'include', // Required to receive cookie
      });

      if (!response.ok) {
        throw new Error('Failed to fetch CSRF token');
      }

      const data = await response.json();
      this.csrfToken = data.csrf_token;

      log.info('CSRF token fetched successfully');
      return this.csrfToken!; // Non-null assertion: we just set it above
    } catch (error) {
      log.error('Error fetching CSRF token', { error });
      throw error;
    }
  }

  /**
   * Get current CSRF token
   * Fetches new token if not available
   */
  async getToken(): Promise<string> {
    if (!this.csrfToken) {
      await this.fetchToken();
    }
    return this.csrfToken!;
  }

  /**
   * Clear stored token
   * Call this when token expires or on logout
   */
  clearToken(): void {
    this.csrfToken = null;
    log.debug('CSRF token cleared');
  }

  /**
   * Check if HTTP method requires CSRF token
   * Protected: POST, PUT, PATCH, DELETE
   * Exempt: GET, HEAD, OPTIONS
   */
  requiresToken(method: string): boolean {
    const protectedMethods = ['POST', 'PUT', 'PATCH', 'DELETE'];
    return protectedMethods.includes(method.toUpperCase());
  }
}

// Export singleton instance
export const csrfService = new CsrfService();
