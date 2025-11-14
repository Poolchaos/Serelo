/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * API Client Configuration
 *
 * Axios instance with automatic:
 * - CSRF token injection
 * - Access token injection
 * - Token refresh on 401
 * - CSRF token refresh on 403
 * - Retry logic with exponential backoff
 * - Credentials (cookies) included
 */

import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import { authService } from './authService';
import { csrfService } from './csrfService';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'ApiClient' });

// Extend Axios config to support silent auth failures
declare module 'axios' {
  export interface AxiosRequestConfig {
    silentAuthFailure?: boolean; // If true, don't logout on 401, just throw error
  }
}

// Retry configuration
const MAX_RETRIES = 3;
const INITIAL_RETRY_DELAY = 1000; // 1 second
const MAX_RETRY_DELAY = 10000; // 10 seconds
const RETRY_BACKOFF_MULTIPLIER = 2;
const RETRYABLE_STATUS_CODES = [408, 429, 500, 502, 503, 504];

/**
 * Calculate exponential backoff delay
 */
function calculateRetryDelay(attempt: number): number {
  const delay = INITIAL_RETRY_DELAY * Math.pow(RETRY_BACKOFF_MULTIPLIER, attempt - 1);
  return Math.min(delay, MAX_RETRY_DELAY);
}

/**
 * Sleep for specified milliseconds
 */
function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Check if error is retryable
 */
function isRetryableError(error: AxiosError): boolean {
  // Network errors (no response)
  if (!error.response && error.request) {
    return true;
  }

  // HTTP errors with retryable status codes
  if (error.response && RETRYABLE_STATUS_CODES.includes(error.response.status)) {
    return true;
  }

  // Connection timeout errors
  if (error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT') {
    return true;
  }

  return false;
}

// Create axios instance
const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1',
  withCredentials: true, // CRITICAL: Required for cookies (HttpOnly + CSRF)
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000, // 30 second timeout
});

// Request interceptor - Add tokens
apiClient.interceptors.request.use(
  async (config: InternalAxiosRequestConfig) => {
    // Log token status before request
    const timeUntilExpiration = authService.getTimeUntilExpiration();
    if (timeUntilExpiration !== null && timeUntilExpiration < 300) { // Less than 5 minutes
      log.warn('Access token expiring soon', {
        endpoint: config.url,
        method: config.method,
        timeUntilExpirationSeconds: timeUntilExpiration,
        timeUntilExpirationMinutes: Math.floor(timeUntilExpiration / 60)
      });
    }

    // Add access token from localStorage
    const accessToken = authService.getAccessToken();
    if (accessToken) {
      config.headers.Authorization = `Bearer ${accessToken}`;
    } else {
      log.warn('No access token available for request', {
        endpoint: config.url,
        method: config.method
      });
    }

    // Add CSRF token for protected methods
    const method = config.method?.toUpperCase() || 'GET';
    if (csrfService.requiresToken(method)) {
      try {
        const csrfToken = await csrfService.getToken();
        config.headers['X-CSRF-Token'] = csrfToken;
      } catch (error) {
        log.error('Failed to get CSRF token', { error });
      }
    }

    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor - Handle errors and retries
apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & {
      _retry?: boolean;
      _csrfRetry?: boolean;
      _retryCount?: number;
    };

    if (!originalRequest) {
      return Promise.reject(error);
    }

    // Initialize retry count
    if (typeof originalRequest._retryCount === 'undefined') {
      originalRequest._retryCount = 0;
    }

    // Handle CSRF token expiration (403 with CSRF_TOKEN_INVALID)
    if (
      error.response?.status === 403 &&
      (error.response?.data as { detail?: string })?.detail === 'CSRF_TOKEN_INVALID' &&
      !originalRequest._csrfRetry
    ) {
      originalRequest._csrfRetry = true;

      log.info('CSRF token expired, fetching new token');

      try {
        // Fetch new CSRF token
        const newToken = await csrfService.fetchToken();
        originalRequest.headers['X-CSRF-Token'] = newToken;

        // Retry original request
        return apiClient(originalRequest);
      } catch (csrfError) {
        log.error('Failed to refresh CSRF token', { error: csrfError });
        return Promise.reject(csrfError);
      }
    }

    // Handle auth token expiration (401)
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      const timestamp = new Date().toISOString();
      const endpoint = originalRequest.url || 'unknown';
      const timeUntilExpiration = authService.getTimeUntilExpiration();
      const isExpired = authService.isTokenExpired(0);

      log.warn('401 Unauthorized received', {
        timestamp,
        endpoint,
        method: originalRequest.method,
        silentMode: originalRequest.silentAuthFailure || false,
        hasAuthHeader: !!originalRequest.headers?.Authorization,
        tokenExpired: isExpired,
        timeUntilExpirationSeconds: timeUntilExpiration,
        hasRefreshCookie: document.cookie.includes('refresh_token')
      });

      // Log full token status for debugging
      authService.logTokenStatus();

      try {
        // Try to refresh token
        log.debug('Attempting token refresh');
        const success = await authService.refreshAccessToken();

        if (success) {
          log.info('Token refresh successful, retrying request');
          // Update Authorization header with new token
          const accessToken = authService.getAccessToken();
          if (accessToken) {
            originalRequest.headers.Authorization = `Bearer ${accessToken}`;
          }

          // Retry original request
          return apiClient(originalRequest);
        } else {
          // Refresh failed
          log.error('Token refresh failed', {
            endpoint,
            silentMode: originalRequest.silentAuthFailure || false,
            timestamp: new Date().toISOString()
          });

          // If silentAuthFailure flag is set, just throw error without logout
          if (originalRequest.silentAuthFailure) {
            log.debug('Silent mode: NOT triggering logout');
            return Promise.reject(new Error('Authentication failed'));
          }

          // Otherwise, redirect to login
          log.error('Triggering auto-logout', {
            reason: 'Token refresh returned false',
            endpoint,
            userInitiated: false,
            timestamp: new Date().toISOString()
          });
          authService.logout();
          window.location.href = '/login';
          return Promise.reject(error);
        }
      } catch (authError) {
        log.error('Token refresh exception', {
          error: authError,
          endpoint,
          silentMode: originalRequest.silentAuthFailure || false,
          timestamp: new Date().toISOString()
        });

        // If silentAuthFailure flag is set, just throw error without logout
        if (originalRequest.silentAuthFailure) {
          log.debug('Silent mode: NOT triggering logout');
          return Promise.reject(authError);
        }

        // Otherwise, redirect to login
        log.error('Triggering auto-logout after exception', {
          reason: 'Token refresh threw exception',
          error: authError instanceof Error ? authError.message : String(authError),
          endpoint,
          userInitiated: false,
          timestamp: new Date().toISOString()
        });
        authService.logout();
        window.location.href = '/login';
        return Promise.reject(authError);
      }
    }

    // Handle retryable errors with exponential backoff
    if (
      isRetryableError(error) &&
      originalRequest._retryCount < MAX_RETRIES &&
      // Don't retry POST/PUT/DELETE by default (unless explicitly configured)
      (originalRequest.method?.toUpperCase() === 'GET' || originalRequest.method?.toUpperCase() === 'HEAD')
    ) {
      originalRequest._retryCount++;
      const delay = calculateRetryDelay(originalRequest._retryCount);

      log.debug('Retrying request', {
        attempt: originalRequest._retryCount,
        maxRetries: MAX_RETRIES,
        delayMs: delay,
        url: originalRequest.url
      });

      // Wait before retrying
      await sleep(delay);

      // Retry the request
      return apiClient(originalRequest);
    }

    return Promise.reject(error);
  }
);

export default apiClient;
