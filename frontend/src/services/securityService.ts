/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Security Headers Middleware
 * Ensures security headers are present in development and provides warnings
 */

import { logger } from '../utils/logger';

const log = logger.child({ component: 'SecurityService' });

export interface SecurityHeaders {
  'Content-Security-Policy'?: string;
  'X-Frame-Options'?: string;
  'X-Content-Type-Options'?: string;
  'Referrer-Policy'?: string;
  'Permissions-Policy'?: string;
  'Strict-Transport-Security'?: string;
}

export const DEFAULT_SECURITY_HEADERS: SecurityHeaders = {
  'Content-Security-Policy':
    "default-src 'self'; " +
    "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://js.paystack.co; " +
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; " +
    "font-src 'self' https://fonts.gstatic.com; " +
    "img-src 'self' data: https:; " +
    "connect-src 'self' http://localhost:8000 https://api.paystack.co https://*.ingest.sentry.io https://*.sentry.io https://*.posthog.com https://us.i.posthog.com; " +
    "frame-src https://js.paystack.co;",
  'X-Frame-Options': 'DENY',
  'X-Content-Type-Options': 'nosniff',
  'Referrer-Policy': 'strict-origin-when-cross-origin',
  'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
};

class SecurityHeadersService {
  private isDevelopment = import.meta.env.DEV;

  /**
   * Check if security headers are present
   */
  checkSecurityHeaders(): void {
    if (!this.isDevelopment) {
      return; // Only check in development
    }

    // In production, these headers should be set by the server
    log.debug('Checking security headers');

    Object.entries(DEFAULT_SECURITY_HEADERS).forEach(([header, value]) => {
      const meta = document.querySelector(`meta[http-equiv="${header}"]`);
      if (!meta) {
        log.warn('Missing security header', { header, recommendedValue: value });
      } else {
        log.debug('Security header present', { header });
      }
    });
  }

  /**
   * Add security meta tags for development
   */
  addDevelopmentHeaders(): void {
    if (!this.isDevelopment) {
      return;
    }

    Object.entries(DEFAULT_SECURITY_HEADERS).forEach(([header, value]) => {
      const existing = document.querySelector(`meta[http-equiv="${header}"]`);
      if (!existing && value) {
        const meta = document.createElement('meta');
        meta.setAttribute('http-equiv', header);
        meta.setAttribute('content', value);
        document.head.appendChild(meta);
        log.debug('Added security meta tag', { header });
      }
    });
  }

  /**
   * Validate CSP compliance
   */
  validateCSP(): boolean {
    try {
      // Check if inline scripts are properly handled
      const hasUnsafeInline = DEFAULT_SECURITY_HEADERS['Content-Security-Policy']?.includes("'unsafe-inline'");
      if (hasUnsafeInline) {
        log.warn('CSP allows unsafe-inline scripts. Consider using nonces or hashes in production.');
      }

      // Check if eval is allowed
      const hasUnsafeEval = DEFAULT_SECURITY_HEADERS['Content-Security-Policy']?.includes("'unsafe-eval'");
      if (hasUnsafeEval) {
        log.warn('CSP allows unsafe-eval. Required for Vite in development but should be removed in production.');
      }

      return true;
    } catch (error) {
      log.error('CSP validation failed', { error });
      return false;
    }
  }

  /**
   * Initialize security checks
   */
  initialize(): void {
    if (this.isDevelopment) {
      // Add headers for development
      this.addDevelopmentHeaders();

      // Check headers after DOM is loaded
      setTimeout(() => {
        this.checkSecurityHeaders();
        this.validateCSP();
      }, 100);
    }
  }

  /**
   * Check if current page is served over HTTPS
   */
  isHTTPS(): boolean {
    return window.location.protocol === 'https:';
  }

  /**
   * Validate secure context requirements
   */
  validateSecureContext(): void {
    if (!this.isDevelopment && !this.isHTTPS()) {
      log.error('Application should be served over HTTPS in production');
    }

    // Check for secure cookie requirements
    if (!this.isDevelopment && !window.isSecureContext) {
      log.error('Application requires a secure context for full functionality');
    }
  }
}

export const securityHeadersService = new SecurityHeadersService();