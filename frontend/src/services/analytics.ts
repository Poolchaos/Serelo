// Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
// All Rights Reserved
//
// This software is the confidential and proprietary information of
// ARTEMIS INNOVATIONS (PTY) LTD.

/**
 * PostHog Analytics Service for Frontend
 *
 * Provides user behavior tracking, feature flags, and session replay.
 */

import posthog from 'posthog-js';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'Analytics' });

/**
 * Initialize PostHog for product analytics.
 *
 * Features:
 * - Automatic pageview tracking
 * - Session replay (10% sample rate)
 * - Feature flags
 * - User identification
 * - Event tracking
 * - Consent-aware: respects cookie consent preferences
 */
export function initPostHog(): void {
  const apiKey = import.meta.env.VITE_POSTHOG_API_KEY;
  const host = import.meta.env.VITE_POSTHOG_HOST || 'https://us.i.posthog.com';

  // Skip initialization if API key not configured (graceful degradation)
  if (!apiKey) {
    console.info('PostHog API key not configured, analytics disabled');
    return;
  }

  const environment = import.meta.env.VITE_SENTRY_ENVIRONMENT || import.meta.env.MODE || 'development';

  posthog.init(apiKey, {
    api_host: host,

    // Automatically capture pageviews and user interactions
    capture_pageview: true,
    capture_pageleave: true,

    // Session replay configuration - simplified for PostHog v1.96+
    session_recording: {
      maskAllInputs: true,  // Privacy: mask form inputs
      maskTextSelector: '[data-private]',  // Mask elements with data-private attribute
      recordCrossOriginIframes: false,  // Security
    },

    // Autocapture configuration
    autocapture: {
      capture_copied_text: true,
      css_selector_allowlist: ['[data-track]'],  // Only track elements with data-track
    },

    // Performance
    loaded: (_posthog: unknown) => {
      if (environment === 'development') {
        log.debug('PostHog initialized', { environment });
      }

      // Check consent after PostHog loads
      applyPostHogConsent();
    },

    // Privacy
    persistence: 'localStorage',  // Use localStorage instead of cookies
    sanitize_properties: (properties: Record<string, unknown>) => {
      // Remove sensitive properties
      const sanitized = { ...properties };
      const sensitiveKeys = ['password', 'token', 'api_key', 'secret', 'authorization'];

      for (const key of Object.keys(sanitized)) {
        if (sensitiveKeys.some(sensitive => key.toLowerCase().includes(sensitive))) {
          delete sanitized[key];
        }
      }

      return sanitized;
    },

    // Disable in development if needed
    disable_session_recording: environment === 'test',
  });

  // Listen for consent changes
  if (typeof window !== 'undefined') {
    window.addEventListener('consent-changed', applyPostHogConsent as EventListener);
  }
}

/**
 * Apply PostHog consent based on cookie preferences
 */
function applyPostHogConsent(): void {
  if (!posthog.__loaded) return;

  // Check if consent API is available
  if (typeof window === 'undefined' || !window.__sereloConsent) {
    // Default: opt out until consent is decided
    posthog.opt_out_capturing();
    return;
  }

  const consentAPI = window.__sereloConsent;
  const analyticsAllowed = consentAPI.allow('analytics');

  if (analyticsAllowed) {
    posthog.opt_in_capturing();
  } else {
    posthog.opt_out_capturing();
  }
}

/**
 * Identify a user in PostHog
 * @param userId - User's unique identifier
 * @param properties - User properties (email, plan, etc.)
 */
export function identifyUser(
  userId: string,
  properties?: Record<string, unknown>
): void {
  if (!posthog.__loaded) return;

  posthog.identify(userId, properties);
}

/**
 * Track a custom event
 * @param event - Event name (e.g., "post_generated", "button_clicked")
 * @param properties - Event properties
 */
export function trackEvent(
  event: string,
  properties?: Record<string, unknown>
): void {
  if (!posthog.__loaded) return;

  posthog.capture(event, properties);
}

/**
 * Reset user identification (e.g., on logout).
 */
export function resetUser(): void {
  if (!posthog.__loaded) return;

  posthog.reset();
}

/**
 * Check if a feature flag is enabled for current user.
 *
 * @param flag - Feature flag key
 * @param defaultValue - Default value if flag not found
 * @returns True if enabled, false otherwise
 */
export function isFeatureEnabled(
  flag: string,
  defaultValue: boolean = false
): boolean {
  if (!posthog.__loaded) return defaultValue;

  return posthog.isFeatureEnabled(flag) ?? defaultValue;
}

/**
 * Get feature flag variant (for multivariate tests).
 *
 * @param flag - Feature flag key
 * @returns Variant string or undefined
 */
export function getFeatureFlag(flag: string): string | boolean | undefined {
  if (!posthog.__loaded) return undefined;

  return posthog.getFeatureFlag(flag);
}

/**
 * Manually start session recording.
 *
 * Useful for capturing specific user sessions (e.g., after error).
 */
export function startSessionRecording(): void {
  if (!posthog.__loaded) return;

  posthog.startSessionRecording();
}

/**
 * Stop session recording.
 */
export function stopSessionRecording(): void {
  if (!posthog.__loaded) return;

  posthog.stopSessionRecording();
}

/**
 * Set user properties without identifying.
 *
 * Use for anonymous users or updating existing user properties.
 *
 * @param properties - Properties to set
 */
export function setUserProperties(properties: Record<string, unknown>): void {
  if (!posthog.__loaded) return;

  posthog.people.set(properties);
}

/**
 * Track page view manually (if autocapture is disabled).
 *
 * @param pageName - Page name or path
 * @param properties - Additional properties
 */
export function trackPageView(
  pageName?: string,
  properties?: Record<string, unknown>
): void {
  if (!posthog.__loaded) return;

  posthog.capture('$pageview', {
    ...properties,
    ...(pageName && { $current_url: pageName }),
  });
}

// Export PostHog instance for advanced usage
export { posthog };
