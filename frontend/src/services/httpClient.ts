/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * HTTP Client with Token Management and Security
 * Implements automatic token refresh, CSRF protection, and error handling
 */
import { authService } from './authService';
import { csrfService } from './csrfService';
import { auditLogger } from './auditLogger';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'HttpClient' });

export interface HttpClientOptions {
  baseURL?: string;
  timeout?: number;
  retry?: {
    attempts: number;
    delay: number;
  };
}

export interface RequestConfig {
  url: string;
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  data?: unknown;
  params?: Record<string, string>;
  headers?: Record<string, string>;
  timeout?: number;
  skipAuth?: boolean;
  skipCSRF?: boolean;
}

export interface HttpResponse<T = unknown> {
  data: T;
  status: number;
  statusText: string;
  headers: Headers;
}

export class HttpError extends Error {
  constructor(
    message: string,
    public status: number,
    public response?: unknown
  ) {
    super(message);
    this.name = 'HttpError';
  }
}

export class TokenExpiredError extends HttpError {
  constructor() {
    super('Token expired', 401);
    this.name = 'TokenExpiredError';
  }
}

class HttpClient {
  private baseURL: string;
  private timeout: number;
  private retryConfig: { attempts: number; delay: number };
  private isRefreshing = false;
  private refreshPromise: Promise<boolean> | null = null;

  constructor(options: HttpClientOptions = {}) {
    // Use base URL - strip /api/v1 suffix if present since paths already include it
    // Handle empty string from .env.development (uses Vite proxy)
    const envApiUrl = import.meta.env.VITE_API_URL;
    let baseUrl = options.baseURL || (envApiUrl && envApiUrl.trim()) || 'http://localhost:8000';
    
    // Remove /api/v1 suffix if present (authService includes it, httpClient paths include it)
    baseUrl = baseUrl.replace(/\/api\/v1\/?$/, '');
    
    // Ensure baseURL ends with a slash for proper URL concatenation
    this.baseURL = baseUrl.endsWith('/') ? baseUrl : `${baseUrl}/`;
    this.timeout = options.timeout || 30000; // 30 seconds
    this.retryConfig = options.retry || { attempts: 3, delay: 1000 };
  }

  /**
   * Execute HTTP request with automatic token refresh and error handling
   */
  private async request<T = unknown>(config: RequestConfig): Promise<HttpResponse<T>> {
    const { url, method = 'GET', data, params, headers = {}, skipAuth = false, skipCSRF = false } = config;

    // Log API request start
    const startTime = Date.now();
    auditLogger.logAPIEvent(
      'request_started',
      `API request started: ${method} ${url}`,
      {
        endpoint: url,
        method,
        requestSize: data ? JSON.stringify(data).length : 0,
      }
    );

    // Build full URL
    // Remove leading slash from url to ensure it's treated as relative to baseURL
    const cleanUrl = url.startsWith('/') ? url.slice(1) : url;
    const fullUrl = new URL(cleanUrl, this.baseURL);
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        fullUrl.searchParams.append(key, value);
      });
    }

    // Prepare headers
    const requestHeaders = new Headers({
      'Content-Type': 'application/json',
      ...headers,
    });

    // Add authorization header
    if (!skipAuth) {
      const token = authService.getAccessToken();
      if (token) {
        requestHeaders.set('Authorization', `Bearer ${token}`);
      }
    }

    // Add CSRF token for state-changing requests
    if (!skipCSRF && ['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
      try {
        const csrfToken = await csrfService.getToken();
        if (csrfToken) {
          requestHeaders.set('X-CSRFToken', csrfToken);
        }
      } catch (error) {
        log.warn('Failed to get CSRF token', { error });
      }
    }

    // Build request config
    const requestConfig: RequestInit = {
      method,
      headers: requestHeaders,
      credentials: 'include', // Required for HttpOnly cookies
    };

    // Add body for non-GET requests
    if (data && method !== 'GET') {
      requestConfig.body = JSON.stringify(data);
    }

    // Create AbortController for timeout
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), this.timeout);
    requestConfig.signal = controller.signal;

    try {
      const response = await this.executeWithRetry(fullUrl.toString(), requestConfig);
      clearTimeout(timeoutId);

      const result = await this.handleResponse<T>(response);

      // Log successful API request
      auditLogger.logAPIEvent(
        'request_completed',
        `API request completed: ${method} ${url}`,
        {
          endpoint: url,
          method,
          statusCode: response.status,
          responseTime: Date.now() - startTime,
          requestSize: data ? JSON.stringify(data).length : 0,
          responseSize: JSON.stringify(result.data).length,
        }
      );

      return result;
    } catch (error) {
      clearTimeout(timeoutId);

      // Log failed API request
      const httpError = this.handleError(error);
      const status = httpError instanceof HttpError ? httpError.status : 500;

      auditLogger.logAPIEvent(
        'request_failed',
        `API request failed: ${method} ${url}`,
        {
          endpoint: url,
          method,
          statusCode: status,
          responseTime: Date.now() - startTime,
          requestSize: data ? JSON.stringify(data).length : 0,
          errorCode: httpError.message,
        },
        'warn'
      );

      throw httpError;
    }
  }

  /**
   * Execute request with retry logic
   */
  private async executeWithRetry(url: string, config: RequestInit): Promise<Response> {
    let lastError: Error;

    for (let attempt = 1; attempt <= this.retryConfig.attempts; attempt++) {
      try {
        const response = await fetch(url, config);

        // Handle 401 (token expired) with automatic refresh
        if (response.status === 401 && !this.isRefreshing) {
          const timestamp = new Date().toISOString();
          log.warn('401 Unauthorized - attempting token refresh', {
            url,
            method: config.method,
            attempt,
            timestamp
          });

          const refreshed = await this.handleTokenRefresh();
          if (refreshed && config.headers) {
            log.info('Token refresh successful, retrying request');
            // Update Authorization header with new token
            const token = authService.getAccessToken();
            if (token) {
              (config.headers as Headers).set('Authorization', `Bearer ${token}`);
              // Retry the request with new token
              return fetch(url, config);
            }
          } else {
            // Refresh failed - logout and redirect to login
            log.error('Token refresh failed - triggering auto-logout', {
              reason: 'Token refresh failed in httpClient',
              url,
              userInitiated: false,
              timestamp: new Date().toISOString()
            });
            authService.logout();
            window.location.href = '/login';
            throw new TokenExpiredError();
          }
        }

        return response;
      } catch (error) {
        lastError = error as Error;

        // Don't retry on certain errors
        if (error instanceof TypeError && error.message.includes('aborted')) {
          throw new HttpError('Request timeout', 408);
        }

        // Don't retry on last attempt
        if (attempt === this.retryConfig.attempts) {
          break;
        }

        // Wait before retry
        await this.delay(this.retryConfig.delay * attempt);
      }
    }

    throw lastError!;
  }

  /**
   * Handle token refresh with deduplication
   */
  private async handleTokenRefresh(): Promise<boolean> {
    if (this.isRefreshing && this.refreshPromise) {
      // If already refreshing, wait for the existing promise
      return this.refreshPromise;
    }

    this.isRefreshing = true;
    this.refreshPromise = authService.refreshAccessToken();

    try {
      const success = await this.refreshPromise;
      return success;
    } finally {
      this.isRefreshing = false;
      this.refreshPromise = null;
    }
  }

  /**
   * Handle response and parse data
   */
  private async handleResponse<T>(response: Response): Promise<HttpResponse<T>> {
    const httpResponse: HttpResponse<T> = {
      data: null as T,
      status: response.status,
      statusText: response.statusText,
      headers: response.headers,
    };

    // Handle different content types
    const contentType = response.headers.get('content-type');

    log.debug('Response received', { 
      contentType, 
      url: response.url,
      status: response.status 
    });

    if (contentType?.includes('application/json')) {
      try {
        httpResponse.data = await response.json();
      } catch (error) {
        log.error('Failed to parse JSON response', { error });
        const text = await response.text();
        log.error('Response text preview', { 
          text: text.substring(0, 200),
          url: response.url 
        });
        throw new HttpError(
          `Invalid JSON response: ${error instanceof Error ? error.message : 'Unknown error'}`,
          response.status,
          { responseText: text.substring(0, 500) }
        );
      }
    } else if (contentType?.includes('text/html')) {
      // HTML response when expecting JSON - likely nginx serving index.html
      const htmlText = await response.text();
      log.error('Received HTML instead of JSON', {
        url: response.url,
        status: response.status,
        contentType,
        htmlPreview: htmlText.substring(0, 200)
      });
      throw new HttpError(
        'Received HTML response instead of JSON. This may be a routing or proxy configuration issue.',
        response.status,
        { responseText: htmlText.substring(0, 500) }
      );
    } else if (contentType?.includes('text/')) {
      httpResponse.data = await response.text() as T;
    } else {
      httpResponse.data = await response.blob() as T;
    }

    // Handle HTTP errors
    if (!response.ok) {
      const errorMessage = this.extractErrorMessage(httpResponse.data);
      throw new HttpError(errorMessage, response.status, httpResponse.data);
    }

    return httpResponse;
  }

  /**
   * Extract error message from response
   */
  private extractErrorMessage(data: unknown): string {
    if (typeof data === 'string') {
      return data;
    }

    if (data && typeof data === 'object') {
      const errorObj = data as Record<string, unknown>;
      return (errorObj.detail as string) || (errorObj.message as string) || (errorObj.error as string) || 'An error occurred';
    }

    return 'An unexpected error occurred';
  }

  /**
   * Handle and normalize errors
   */
  private handleError(error: unknown): Error {
    if (error instanceof HttpError) {
      return error;
    }

    if (error instanceof Error) {
      if (error.name === 'AbortError') {
        return new HttpError('Request timeout', 408);
      }

      if (error instanceof TypeError && error.message.includes('fetch')) {
        return new HttpError('Network error', 0);
      }

      return new HttpError(error.message || 'An unexpected error occurred', 0);
    }

    return new HttpError('An unexpected error occurred', 0);
  }

  /**
   * Utility method for delays
   */
  private delay(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  // Convenience methods
  async get<T = unknown>(url: string, config: Omit<RequestConfig, 'url' | 'method'> = {}): Promise<HttpResponse<T>> {
    return this.request<T>({ ...config, url, method: 'GET' });
  }

  async post<T = unknown>(url: string, data?: unknown, config: Omit<RequestConfig, 'url' | 'method' | 'data'> = {}): Promise<HttpResponse<T>> {
    return this.request<T>({ ...config, url, method: 'POST', data });
  }

  async put<T = unknown>(url: string, data?: unknown, config: Omit<RequestConfig, 'url' | 'method' | 'data'> = {}): Promise<HttpResponse<T>> {
    return this.request<T>({ ...config, url, method: 'PUT', data });
  }

  async patch<T = unknown>(url: string, data?: unknown, config: Omit<RequestConfig, 'url' | 'method' | 'data'> = {}): Promise<HttpResponse<T>> {
    return this.request<T>({ ...config, url, method: 'PATCH', data });
  }

  async delete<T = unknown>(url: string, config: Omit<RequestConfig, 'url' | 'method'> = {}): Promise<HttpResponse<T>> {
    return this.request<T>({ ...config, url, method: 'DELETE' });
  }
}

// Export singleton instance
export const httpClient = new HttpClient();