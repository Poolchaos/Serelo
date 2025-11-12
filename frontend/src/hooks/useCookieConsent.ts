/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Cookie consent management hook
 * Handles cookie preferences state and localStorage persistence
 */
import { useState, useEffect } from 'react';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'useCookieConsent' });

export interface CookiePreferences {
  essential: boolean;
  functional: boolean;
  analytics: boolean;
  marketing: boolean;
}

export const DEFAULT_PREFERENCES: CookiePreferences = {
  essential: true, // Always true - cannot be disabled
  functional: false,
  analytics: false,
  marketing: false,
};

/**
 * Hook to manage cookie consent state
 */
export function useCookieConsent() {
  const [consent, setConsent] = useState<CookiePreferences | null>(null);
  const [hasConsent, setHasConsent] = useState(false);

  useEffect(() => {
    const savedConsent = localStorage.getItem('cookie-consent');
    if (savedConsent) {
      try {
        const parsed = JSON.parse(savedConsent);
        setConsent(parsed);
        setHasConsent(true);
      } catch (error) {
        log.error('Failed to parse cookie consent from localStorage', { error });
      }
    }
  }, []);

  const updateConsent = (newConsent: CookiePreferences) => {
    localStorage.setItem('cookie-consent', JSON.stringify(newConsent));
    localStorage.setItem('cookie-consent-date', new Date().toISOString());
    setConsent(newConsent);
    setHasConsent(true);
  };

  const clearConsent = () => {
    localStorage.removeItem('cookie-consent');
    localStorage.removeItem('cookie-consent-date');
    setConsent(null);
    setHasConsent(false);
  };

  const hasConsentFor = (type: keyof CookiePreferences): boolean => {
    return consent?.[type] ?? false;
  };

  const getConsentDate = (): Date | null => {
    const dateStr = localStorage.getItem('cookie-consent-date');
    return dateStr ? new Date(dateStr) : null;
  };

  return {
    consent,
    hasConsent,
    updateConsent,
    clearConsent,
    hasConsentFor,
    getConsentDate,
  };
}