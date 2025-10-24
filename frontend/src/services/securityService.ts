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
    "connect-src 'self' http://localhost:8000 https://api.paystack.co; " +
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
    console.group('[Security] Checking security headers...');

    Object.entries(DEFAULT_SECURITY_HEADERS).forEach(([header, value]) => {
      const meta = document.querySelector(`meta[http-equiv="${header}"]`);
      if (!meta) {
        console.warn(`[Security] Missing header: ${header}`);
        console.log(`[Security] Recommended value: ${value}`);
      } else {
        console.log(`[Security] ${header} is present`);
      }
    });

    console.groupEnd();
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
        console.log(`[Security] Added meta tag for: ${header}`);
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
        console.warn('[Security] CSP allows unsafe-inline scripts. Consider using nonces or hashes in production.');
      }

      // Check if eval is allowed
      const hasUnsafeEval = DEFAULT_SECURITY_HEADERS['Content-Security-Policy']?.includes("'unsafe-eval'");
      if (hasUnsafeEval) {
        console.warn('[Security] CSP allows unsafe-eval. This is required for Vite in development but should be removed in production.');
      }

      return true;
    } catch (error) {
      console.error('[Security] CSP validation failed:', error);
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
      console.error('[Security] Application should be served over HTTPS in production');
    }

    // Check for secure cookie requirements
    if (!this.isDevelopment && !window.isSecureContext) {
      console.error('[Security] Application requires a secure context for full functionality');
    }
  }
}

export const securityHeadersService = new SecurityHeadersService();