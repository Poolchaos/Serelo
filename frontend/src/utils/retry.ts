/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Retry Utility
 *
 * Provides retry logic with exponential backoff for failed API calls
 * Improves reliability and user experience when network issues occur
 */

import { logger } from './logger';

const log = logger.child({ component: 'RetryUtil' });

export interface RetryOptions {
  maxRetries?: number;
  initialDelay?: number;
  maxDelay?: number;
  backoffMultiplier?: number;
  retryableStatuses?: number[];
  onRetry?: (attempt: number, error: Error) => void;
}

const DEFAULT_OPTIONS: Required<RetryOptions> = {
  maxRetries: 3,
  initialDelay: 1000, // 1 second
  maxDelay: 10000, // 10 seconds
  backoffMultiplier: 2,
  retryableStatuses: [408, 429, 500, 502, 503, 504], // Timeout, rate limit, server errors
  onRetry: () => {},
};

/**
 * Check if an error is retryable
 */
function isRetryableError(error: unknown, retryableStatuses: number[]): boolean {
  const err = error as { response?: { status: number }; request?: unknown; code?: string };

  // Network errors (no response)
  if (!err.response && err.request) {
    return true;
  }

  // HTTP errors with retryable status codes
  if (err.response && retryableStatuses.includes(err.response.status)) {
    return true;
  }

  // Axios network errors
  if (err.code === 'ECONNABORTED' || err.code === 'ETIMEDOUT') {
    return true;
  }

  return false;
}

/**
 * Calculate delay with exponential backoff
 */
function calculateDelay(
  attempt: number,
  initialDelay: number,
  maxDelay: number,
  backoffMultiplier: number
): number {
  const delay = initialDelay * Math.pow(backoffMultiplier, attempt - 1);
  return Math.min(delay, maxDelay);
}

/**
 * Sleep for specified milliseconds
 */
function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Execute a function with retry logic and exponential backoff
 *
 * @param fn - Async function to execute
 * @param options - Retry configuration options
 * @returns Promise with function result
 *
 * @example
 * ```typescript
 * const data = await withRetry(
 *   () => apiClient.get('/users'),
 *   { maxRetries: 3, onRetry: (attempt) => console.log(`Retry ${attempt}`) }
 * );
 * ```
 */
export async function withRetry<T>(
  fn: () => Promise<T>,
  options: RetryOptions = {}
): Promise<T> {
  const config = { ...DEFAULT_OPTIONS, ...options };
  let lastError: Error;

  for (let attempt = 1; attempt <= config.maxRetries + 1; attempt++) {
    try {
      return await fn();
    } catch (error) {
      lastError = error as Error;

      // Don't retry if it's the last attempt
      if (attempt > config.maxRetries) {
        throw lastError;
      }

      // Check if error is retryable
      if (!isRetryableError(error, config.retryableStatuses)) {
        throw lastError;
      }

      // Call retry callback
      config.onRetry(attempt, lastError);

      // Calculate and apply delay
      const delay = calculateDelay(
        attempt,
        config.initialDelay,
        config.maxDelay,
        config.backoffMultiplier
      );

      log.debug('Retry attempt failed, retrying', {
        attempt,
        maxRetries: config.maxRetries,
        delayMs: delay,
        error: lastError.message
      });

      await sleep(delay);
    }
  }

  // This should never be reached, but TypeScript needs it
  throw lastError!;
}

/**
 * Higher-order function to wrap an async function with retry logic
 *
 * @param fn - Async function to wrap
 * @param options - Retry configuration options
 * @returns Wrapped function with retry logic
 *
 * @example
 * ```typescript
 * const fetchUserWithRetry = withRetryWrapper(
 *   (id: string) => apiClient.get(`/users/${id}`),
 *   { maxRetries: 2 }
 * );
 *
 * const user = await fetchUserWithRetry('123');
 * ```
 */
export function withRetryWrapper<TArgs extends unknown[], TResult>(
  fn: (...args: TArgs) => Promise<TResult>,
  options: RetryOptions = {}
): (...args: TArgs) => Promise<TResult> {
  return (...args: TArgs) => withRetry(() => fn(...args), options);
}

/**
 * Retry configuration presets for common scenarios
 */
export const RetryPresets = {
  /**
   * Fast retry for quick operations (e.g., simple GET requests)
   */
  fast: {
    maxRetries: 2,
    initialDelay: 500,
    maxDelay: 2000,
    backoffMultiplier: 2,
  } as RetryOptions,

  /**
   * Standard retry for most operations
   */
  standard: {
    maxRetries: 3,
    initialDelay: 1000,
    maxDelay: 10000,
    backoffMultiplier: 2,
  } as RetryOptions,

  /**
   * Aggressive retry for critical operations
   */
  aggressive: {
    maxRetries: 5,
    initialDelay: 500,
    maxDelay: 30000,
    backoffMultiplier: 2,
  } as RetryOptions,

  /**
   * No retry for operations that should fail fast
   */
  none: {
    maxRetries: 0,
  } as RetryOptions,
};

/**
 * Create a retry-enabled version of fetch
 *
 * @example
 * ```typescript
 * const response = await retryFetch('https://api.example.com/data', {
 *   method: 'GET',
 *   headers: { 'Content-Type': 'application/json' }
 * }, { maxRetries: 3 });
 * ```
 */
export async function retryFetch(
  url: string,
  init?: RequestInit,
  retryOptions: RetryOptions = {}
): Promise<Response> {
  return withRetry(
    async () => {
      const response = await fetch(url, init);

      // Check if status is retryable
      if (!response.ok) {
        const error = new Error(`HTTP ${response.status}: ${response.statusText}`) as Error & {
          response: { status: number };
        };
        error.response = { status: response.status };
        throw error;
      }

      return response;
    },
    retryOptions
  );
}
