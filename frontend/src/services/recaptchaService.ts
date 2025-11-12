/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Google reCAPTCHA v3 Service
 *
 * Invisible CAPTCHA that runs in the background to protect against bots.
 * No user interaction required.
 */

import { logger } from '../utils/logger';

const RECAPTCHA_SITE_KEY = import.meta.env.VITE_RECAPTCHA_SITE_KEY || '';
const log = logger.child({ component: 'RecaptchaService' });

// Debug logging
log.debug('Initialized with site key', {
  siteKeyPresent: !!RECAPTCHA_SITE_KEY,
  siteKeyPrefix: RECAPTCHA_SITE_KEY ? RECAPTCHA_SITE_KEY.substring(0, 20) : 'EMPTY'
});

class RecaptchaService {
  private isLoaded = false;
  private isLoading = false;
  private loadPromise: Promise<void> | null = null;

  /**
   * Load the reCAPTCHA v3 script
   */
  async loadRecaptcha(): Promise<void> {
    log.debug('loadRecaptcha called', { siteKeyPresent: !!RECAPTCHA_SITE_KEY });

    // Don't load if no site key configured
    if (!RECAPTCHA_SITE_KEY) {
      log.warn('Site key not configured, skipping script load');
      return;
    }

    if (this.isLoaded) {
      log.debug('Already loaded, returning early');
      return;
    }

    if (this.isLoading && this.loadPromise) {
      log.debug('Load in progress, returning existing promise');
      return this.loadPromise;
    }

    log.debug('Starting new load');
    this.isLoading = true;

    this.loadPromise = new Promise((resolve, reject) => {
      // Check if already loaded
      if (typeof window.grecaptcha !== 'undefined') {
        log.debug('grecaptcha already exists in window');
        this.isLoaded = true;
        this.isLoading = false;
        resolve();
        return;
      }

      // Set timeout to prevent hanging forever
      const timeout = setTimeout(() => {
        this.isLoading = false;
        log.error('Load timeout - script took too long');
        reject(new Error('reCAPTCHA load timeout'));
      }, 10000); // 10 second timeout

      // Load script
      log.debug('Creating script element');
      const script = document.createElement('script');
      script.src = `https://www.google.com/recaptcha/api.js?render=${RECAPTCHA_SITE_KEY}`;
      script.async = true;
      script.defer = true;

      script.onload = () => {
        log.debug('Script onload fired');
        window.grecaptcha.ready(() => {
          clearTimeout(timeout);
          this.isLoaded = true;
          this.isLoading = false;
          log.info('Loaded successfully');
          resolve();
        });
      };

      script.onerror = (error) => {
        clearTimeout(timeout);
        this.isLoading = false;
        log.error('Script onerror fired', { error });
        reject(new Error('Failed to load reCAPTCHA'));
      };

      log.debug('Appending script to head');
      document.head.appendChild(script);
    });

    return this.loadPromise;
  }

  /**
   * Execute reCAPTCHA v3 and get token
   * @param action - The action name (e.g., 'register', 'login')
   * @returns Promise resolving to the reCAPTCHA token
   */
  async executeRecaptcha(action: string): Promise<string> {
    log.debug('executeRecaptcha called', { action, siteKeyPresent: !!RECAPTCHA_SITE_KEY });

    if (!RECAPTCHA_SITE_KEY) {
      log.warn('Site key not configured, skipping verification');
      return '';
    }

    try {
      // Ensure reCAPTCHA is loaded
      log.debug('Calling loadRecaptcha');
      await this.loadRecaptcha();
      log.debug('loadRecaptcha completed');

      // Execute reCAPTCHA
      log.debug('Executing grecaptcha', { action });
      const token = await window.grecaptcha.execute(RECAPTCHA_SITE_KEY, { action });
      log.info('Token obtained for action', { action });
      return token;
    } catch (error) {
      log.error('Error executing reCAPTCHA', { action, error });
      // Return empty string to allow request to proceed (backend will handle)
      return '';
    }
  }

  /**
   * Get token for register action
   */
  async getRegisterToken(): Promise<string> {
    log.debug('getRegisterToken called');
    const result = await this.executeRecaptcha('register');
    log.debug('getRegisterToken result', { hasToken: !!result });
    return result;
  }

  /**
   * Get token for login action
   */
  async getLoginToken(): Promise<string> {
    return this.executeRecaptcha('login');
  }

  /**
   * Check if reCAPTCHA is configured
   */
  isConfigured(): boolean {
    return !!RECAPTCHA_SITE_KEY;
  }
}

// Extend Window interface to include grecaptcha
declare global {
  interface Window {
    grecaptcha: {
      ready: (callback: () => void) => void;
      execute: (siteKey: string, options: { action: string }) => Promise<string>;
    };
  }
}

// Export singleton instance
export const recaptchaService = new RecaptchaService();
