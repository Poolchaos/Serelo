/**
 * API Client Configuration
 *
 * Axios instance with automatic:
 * - CSRF token injection
 * - Access token injection
 * - Token refresh on 401
 * - CSRF token refresh on 403
 * - Credentials (cookies) included
 */

import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import { authService } from './authService';
import { csrfService } from './csrfService';

// Create axios instance
const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  withCredentials: true, // CRITICAL: Required for cookies (HttpOnly + CSRF)
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor - Add tokens
apiClient.interceptors.request.use(
  async (config: InternalAxiosRequestConfig) => {
    // Add access token from localStorage
    const accessToken = authService.getAccessToken();
    if (accessToken) {
      config.headers.Authorization = `Bearer ${accessToken}`;
    }

    // Add CSRF token for protected methods
    const method = config.method?.toUpperCase() || 'GET';
    if (csrfService.requiresToken(method)) {
      try {
        const csrfToken = await csrfService.getToken();
        config.headers['X-CSRF-Token'] = csrfToken;
      } catch (error) {
        console.error('[API] Failed to get CSRF token:', error);
      }
    }

    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor - Handle errors
apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean; _csrfRetry?: boolean };

    if (!originalRequest) {
      return Promise.reject(error);
    }

    // Handle CSRF token expiration (403 with CSRF_TOKEN_INVALID)
    if (
      error.response?.status === 403 &&
      (error.response?.data as { detail?: string })?.detail === 'CSRF_TOKEN_INVALID' &&
      !originalRequest._csrfRetry
    ) {
      originalRequest._csrfRetry = true;

      console.log('[API] CSRF token expired, fetching new token...');

      try {
        // Fetch new CSRF token
        const newToken = await csrfService.fetchToken();
        originalRequest.headers['X-CSRF-Token'] = newToken;

        // Retry original request
        return apiClient(originalRequest);
      } catch (csrfError) {
        console.error('[API] Failed to refresh CSRF token:', csrfError);
        return Promise.reject(csrfError);
      }
    }

    // Handle auth token expiration (401)
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      console.log('[API] Access token expired, refreshing...');

      try {
        // Try to refresh token
        const success = await authService.refreshAccessToken();

        if (success) {
          // Update Authorization header with new token
          const accessToken = authService.getAccessToken();
          if (accessToken) {
            originalRequest.headers.Authorization = `Bearer ${accessToken}`;
          }

          // Retry original request
          return apiClient(originalRequest);
        } else {
          // Refresh failed - redirect to login
          console.log('[API] Token refresh failed, redirecting to login');
          authService.logout();
          window.location.href = '/login';
          return Promise.reject(error);
        }
      } catch (authError) {
        console.error('[API] Failed to refresh auth token:', authError);
        authService.logout();
        window.location.href = '/login';
        return Promise.reject(authError);
      }
    }

    return Promise.reject(error);
  }
);

export default apiClient;
