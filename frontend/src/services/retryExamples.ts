/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Retry Utility - Usage Examples
 *
 * This file demonstrates various ways to use the retry utility
 */

import { withRetry, withRetryWrapper, RetryPresets, retryFetch } from '../utils/retry';
import apiClient from './apiClient';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'RetryExamples' });

/**
 * Example 1: Basic retry with default options
 */
export async function fetchUserWithRetry(userId: string) {
  return withRetry(
    () => apiClient.get(`/users/${userId}`),
    { maxRetries: 3 }
  );
}

/**
 * Example 2: Using retry presets
 */
export async function fetchCriticalData() {
  return withRetry(
    () => apiClient.get('/critical-data'),
    RetryPresets.aggressive // 5 retries, 30s max delay
  );
}

/**
 * Example 3: Custom retry with callback
 */
export async function fetchWithProgress(url: string, onProgress: (attempt: number) => void) {
  return withRetry(
    () => apiClient.get(url),
    {
      maxRetries: 3,
      initialDelay: 1000,
      onRetry: (attempt, error) => {
        log.debug('Retry attempt with progress callback', { attempt, error: error.message });
        onProgress(attempt);
      },
    }
  );
}

/**
 * Example 4: Wrapping a function with retry logic
 */
export const fetchProjectWithRetry = withRetryWrapper(
  (projectId: string) => apiClient.get(`/projects/${projectId}`),
  RetryPresets.standard
);

/**
 * Example 5: Using retryFetch for native fetch API
 */
export async function fetchExternalAPI(url: string) {
  const response = await retryFetch(
    url,
    {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' },
    },
    { maxRetries: 2 }
  );

  return response.json();
}

/**
 * Example 6: No retry for operations that should fail fast
 */
export async function deleteResource(id: string) {
  return withRetry(
    () => apiClient.delete(`/resources/${id}`),
    RetryPresets.none // Don't retry deletes
  );
}

/**
 * Example 7: Fast retry for quick operations
 */
export async function quickHealthCheck() {
  return withRetry(
    () => apiClient.get('/health'),
    RetryPresets.fast // 2 retries, 2s max delay
  );
}

/**
 * Example 8: Custom retryable status codes
 */
export async function fetchWithCustomRetry() {
  return withRetry(
    () => apiClient.get('/data'),
    {
      maxRetries: 2,
      retryableStatuses: [408, 429, 503], // Only retry these statuses
    }
  );
}
