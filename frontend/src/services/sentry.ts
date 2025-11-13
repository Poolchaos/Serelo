// Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
// All Rights Reserved
//
// This software is the confidential and proprietary information of
// ARTEMIS INNOVATIONS (PTY) LTD.

/**
 * Sentry Error Tracking and Performance Monitoring
 *
 * Provides centralized error tracking, user context management, and
 * performance monitoring for the Serelo frontend application.
 */

import * as Sentry from '@sentry/react';

/**
 * Initialize Sentry SDK for error tracking and performance monitoring.
 *
 * Features:
 * - Automatic error capture and reporting
 * - Performance monitoring with transaction tracing
 * - User session replay (10% sample rate)
 * - React component error boundaries
 * - Breadcrumbs for debugging context
 * - Consent-aware: respects cookie consent preferences
 *
 * Configuration via environment variables:
 * - VITE_SENTRY_DSN: Sentry project DSN
 * - VITE_SENTRY_ENVIRONMENT: Environment name (development, staging, production)
 * - VITE_APP_VERSION: Application version for release tracking
 */
export function initSentry(): void {
  const dsn = import.meta.env.VITE_SENTRY_DSN;

  // Skip initialization if DSN not configured (graceful degradation)
  if (!dsn) {
    console.info('Sentry DSN not configured, error tracking disabled');
    return;
  }

  const environment = import.meta.env.VITE_SENTRY_ENVIRONMENT || import.meta.env.MODE || 'development';
  const release = import.meta.env.VITE_APP_VERSION || 'development';

  // Check consent before initializing
  const shouldInit = checkSentryConsent();

  if (!shouldInit && environment !== 'development') {
    console.info('Sentry disabled due to cookie consent preferences');
    return;
  }

  Sentry.init({
    dsn,
    environment,
    release: `serelo-frontend@${release}`,

    // Integrations
    integrations: [
      // Performance monitoring with automatic instrumentation
      Sentry.browserTracingIntegration({
        // Track navigation and user interactions
        tracingOrigins: [
          'localhost',
          /^\//,  // Same-origin requests
        ],
        // Automatically trace React component updates
        tracePropagationTargets: [
          'localhost',
          /^https:\/\/api\.serelo\.com/,
          /^https:\/\/[a-z]+\.serelo\.com/,
        ],
      }),

      // Session replay for debugging (sample rate based on environment)
      Sentry.replayIntegration({
        maskAllText: true,  // Protect user privacy
        blockAllMedia: true,  // Don't record media elements
        // Sample rates
        sessionSampleRate: environment === 'production' ? 0.1 : 0.5,  // 10% in prod, 50% in dev
        errorSampleRate: 1.0,  // Always replay sessions with errors
      }),
    ],

    // Performance monitoring sample rate
    tracesSampleRate: environment === 'production' ? 0.1 : 1.0,  // 10% in prod, 100% in dev

    // Privacy and security
    sendDefaultPii: false,  // Don't automatically send PII
    beforeSend: (event, hint) => {
      // Re-check consent before sending each event
      if (!checkSentryConsent() && environment !== 'development') {
        return null; // Block event
      }

      // Filter out sensitive data before sending to Sentry
      return filterSensitiveData(event, hint);
    },

    // Ignore common non-actionable errors
    ignoreErrors: [
      // Browser extensions
      'top.GLOBALS',
      'chrome-extension://',
      'moz-extension://',
      // Network errors (handled by app)
      'NetworkError',
      'Network request failed',
      // Aborted requests (user navigation)
      'AbortError',
      'The operation was aborted',
    ],

    // Debug mode in development
    debug: environment === 'development',

    // Max breadcrumbs for debugging context
    maxBreadcrumbs: 50,
  });

  console.info(`Sentry initialized: ${environment} (${release})`);

  // Listen for consent changes
  if (typeof window !== 'undefined') {
    window.addEventListener('consent-changed', handleSentryConsentChange as EventListener);
  }
}

/**
 * Check if Sentry should be enabled based on cookie consent
 */
function checkSentryConsent(): boolean {
  if (typeof window === 'undefined' || !window.__sereloConsent) {
    // Default: allow in development, deny in production until consent decided
    const environment = import.meta.env.VITE_SENTRY_ENVIRONMENT || import.meta.env.MODE;
    return environment === 'development';
  }

  const consentAPI = window.__sereloConsent;
  // Sentry is considered "functional" - error monitoring to improve service
  return consentAPI.allow('functional');
}

/**
 * Handle consent changes for Sentry
 */
function handleSentryConsentChange(): void {
  const shouldEnable = checkSentryConsent();

  if (!shouldEnable) {
    // Close current Sentry client
    Sentry.close();
    console.info('Sentry disabled due to consent change');
  }
  // Note: Re-enabling Sentry requires page reload in production
}

/**
 * Set user context for error tracking.
 *
 * Enriches error reports with user information to identify affected users
 * and prioritize fixes. Automatically called on login/authentication.
 *
 * @param userId - User's database ID
 * @param email - User's email (partially redacted in production)
 * @param planType - Subscription plan (free, starter, pro, business, enterprise)
 */
export function setUserContext(
  userId: string,
  email: string,
  planType: string = 'free'
): void {
  const environment = import.meta.env.VITE_SENTRY_ENVIRONMENT || import.meta.env.MODE;

  // Partially redact email in production for privacy
  const displayEmail = environment === 'production'
    ? redactEmail(email)
    : email;

  Sentry.setUser({
    id: userId,
    email: displayEmail,
    plan: planType,
  });
}

/**
 * Clear user context (e.g., on logout).
 *
 * Removes user information from subsequent error reports to prevent
 * attributing errors to the wrong user.
 */
export function clearUserContext(): void {
  Sentry.setUser(null);
}

/**
 * Capture a custom message in Sentry.
 *
 * Use for important application events or warnings that should be tracked
 * but aren't necessarily errors.
 *
 * @param message - Message to capture
 * @param level - Severity level (debug, info, warning, error, fatal)
 * @param extra - Additional context to attach
 */
export function captureMessage(
  message: string,
  level: Sentry.SeverityLevel = 'info',
  extra?: Record<string, unknown>
): void {
  Sentry.captureMessage(message, {
    level,
    ...(extra && { extra }),
  });
}

/**
 * Manually capture an exception in Sentry.
 *
 * Use when catching errors that should be reported to Sentry
 * (most errors are automatically captured).
 *
 * @param error - Error to capture
 * @param extra - Additional context to attach
 */
export function captureException(
  error: Error,
  extra?: Record<string, unknown>
): void {
  Sentry.captureException(error, {
    ...(extra && { extra }),
  });
}

/**
 * Add breadcrumb for debugging context.
 *
 * Breadcrumbs are events that lead up to an error, providing context
 * about what the user was doing. Automatically collected for navigation,
 * console logs, and user interactions.
 *
 * @param message - Breadcrumb message
 * @param category - Category (navigation, http, user, etc.)
 * @param level - Severity level
 * @param data - Additional data
 */
export function addBreadcrumb(
  message: string,
  category: string = 'custom',
  level: Sentry.SeverityLevel = 'info',
  data?: Record<string, unknown>
): void {
  Sentry.addBreadcrumb({
    message,
    category,
    level,
    ...(data && { data }),
  });
}

/**
 * Set custom context for error reports.
 *
 * Attach additional structured data to all subsequent error reports.
 * Useful for application-specific context like feature flags, A/B test
 * variants, or current workflow state.
 *
 * @param name - Context name
 * @param context - Context data
 */
export function setContext(
  name: string,
  context: Record<string, unknown>
): void {
  Sentry.setContext(name, context);
}

// ============================================================================
// Helper Functions
// ============================================================================

/**
 * Filter sensitive data from Sentry events before sending.
 *
 * Redacts passwords, tokens, API keys, and other sensitive information
 * to prevent accidental exposure in error reports.
 *
 * @param event - Sentry event
 * @param _hint - Event hint with additional context
 * @returns Filtered event or null to drop
 */
function filterSensitiveData(
  event: Sentry.Event,
  _hint: Sentry.EventHint
): Sentry.Event | null {
  const sensitiveFields = [
    'password',
    'token',
    'api_key',
    'apiKey',
    'secret',
    'authorization',
    'csrf',
    'session',
    'cookie',
  ];

  // Redact from request data
  if (event.request?.data && typeof event.request.data === 'object') {
    for (const field of sensitiveFields) {
      if (field in event.request.data) {
        event.request.data[field] = '[REDACTED]';
      }
    }
  }

  // Redact from extra context
  if (event.extra && typeof event.extra === 'object') {
    for (const field of sensitiveFields) {
      if (field in event.extra) {
        event.extra[field] = '[REDACTED]';
      }
    }
  }

  // Redact from headers
  if (event.request?.headers && typeof event.request.headers === 'object') {
    for (const field of sensitiveFields) {
      if (field in event.request.headers) {
        event.request.headers[field] = '[REDACTED]';
      }
    }
  }

  return event;
}

/**
 * Partially redact email for privacy in production.
 *
 * Shows first 2 characters + "***" + domain for user identification
 * while protecting privacy.
 *
 * Example: "user@example.com" → "us***@example.com"
 *
 * @param email - Email to redact
 * @returns Redacted email
 */
function redactEmail(email: string): string {
  const [localPart, domain] = email.split('@');

  if (!domain || localPart.length < 2) {
    return '***@***';  // Invalid email format
  }

  const redactedLocal = localPart.slice(0, 2) + '***';
  return `${redactedLocal}@${domain}`;
}

// Export Sentry namespace for advanced usage
export { Sentry };
