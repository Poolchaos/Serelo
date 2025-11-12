/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Currency detection and formatting utilities.
 *
 * Provides client-side currency detection based on browser/system settings
 * and localStorage preferences.
 */

import { logger } from './logger';

const log = logger.child({ component: 'CurrencyUtils' });

const SUPPORTED_CURRENCIES = ['USD', 'ZAR', 'EUR', 'GBP', 'NGN'] as const;
type SupportedCurrency = typeof SUPPORTED_CURRENCIES[number];

const CURRENCY_SYMBOLS: Record<SupportedCurrency, string> = {
  USD: '$',
  ZAR: 'R',
  EUR: '€',
  GBP: '£',
  NGN: '₦',
};

const STORAGE_KEY = 'user_currency_preference';

/**
 * Get user's preferred currency.
 *
 * Priority order:
 * 1. Explicitly saved preference in localStorage
 * 2. Browser locale detection (navigator.language)
 * 3. Default to USD (international standard)
 *
 * Note: The backend API will detect currency from IP address and return
 * prices in the appropriate currency. This function is primarily for
 * client-side preferences and fallbacks.
 *
 * @returns Currency code (e.g., 'ZAR', 'USD')
 */
export function getUserCurrency(): SupportedCurrency {
  // Check localStorage first
  const savedCurrency = localStorage.getItem(STORAGE_KEY);
  if (savedCurrency && isSupportedCurrency(savedCurrency)) {
    return savedCurrency as SupportedCurrency;
  }

  // Detect from browser locale
  const detectedCurrency = detectCurrencyFromLocale();
  if (detectedCurrency) {
    return detectedCurrency;
  }

  // Default to USD (international standard)
  // Backend will detect actual currency from IP and override this
  return 'USD';
}

/**
 * Set user's currency preference.
 * Saves to localStorage for persistence.
 *
 * @param currency - Currency code to save
 */
export function setUserCurrency(currency: SupportedCurrency): void {
  if (!isSupportedCurrency(currency)) {
    log.warn('Unsupported currency, using ZAR fallback', { currency });
    currency = 'ZAR';
  }
  localStorage.setItem(STORAGE_KEY, currency);
}

/**
 * Clear saved currency preference.
 * Will revert to automatic detection on next call to getUserCurrency().
 */
export function clearUserCurrency(): void {
  localStorage.removeItem(STORAGE_KEY);
}

/**
 * Detect currency from browser locale settings.
 *
 * Maps common locale codes to currencies:
 * - en-ZA, af-ZA → ZAR (South Africa)
 * - en-US → USD (United States)
 * - en-GB → GBP (United Kingdom)
 * - en-NG → NGN (Nigeria)
 * - de-*, fr-*, etc. → EUR (European Union)
 *
 * @returns Detected currency or null if can't determine
 */
function detectCurrencyFromLocale(): SupportedCurrency | null {
  try {
    // Get browser locale (e.g., 'en-ZA', 'en-US')
    const locale = navigator.language;
    if (!locale) {
      return null;
    }

    const country = locale.split('-')[1]?.toUpperCase();

    // Map country codes to currencies
    const countryToCurrency: Record<string, SupportedCurrency> = {
      'ZA': 'ZAR', // South Africa
      'US': 'USD', // United States
      'GB': 'GBP', // United Kingdom
      'NG': 'NGN', // Nigeria
      // European Union countries
      'DE': 'EUR', 'FR': 'EUR', 'IT': 'EUR', 'ES': 'EUR',
      'NL': 'EUR', 'BE': 'EUR', 'AT': 'EUR', 'IE': 'EUR',
      'PT': 'EUR', 'FI': 'EUR', 'GR': 'EUR', 'LU': 'EUR',
    };

    if (country && countryToCurrency[country]) {
      return countryToCurrency[country];
    }

    // Fallback: try to detect timezone
    const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
    if (timezone.includes('Africa/Johannesburg') || timezone.includes('Africa/Cape_Town')) {
      return 'ZAR';
    }

    return null;

    return null;
  } catch (error) {
    log.error('Error detecting currency from locale', { error });
    return null;
  }
}

/**
 * Check if currency code is supported.
 *
 * @param currency - Currency code to check
 * @returns True if supported
 */
function isSupportedCurrency(currency: string): currency is SupportedCurrency {
  return SUPPORTED_CURRENCIES.includes(currency as SupportedCurrency);
}

/**
 * Get display symbol for currency.
 *
 * @param currency - Currency code
 * @returns Symbol (e.g., '$', 'R') or currency code if not found
 */
export function getCurrencySymbol(currency: string): string {
  if (isSupportedCurrency(currency)) {
    return CURRENCY_SYMBOLS[currency];
  }
  return currency;
}

/**
 * Format price with currency symbol.
 *
 * @param amount - Price amount
 * @param currency - Currency code
 * @returns Formatted price string (e.g., 'R 399.00', '$19.00')
 */
export function formatPrice(amount: number, currency: string): string {
  const symbol = getCurrencySymbol(currency);

  // Format with 2 decimal places
  const formatted = amount.toFixed(2);

  // ZAR uses space after symbol, others don't
  if (currency === 'ZAR') {
    return `${symbol} ${formatted}`;
  }

  return `${symbol}${formatted}`;
}

/**
 * Get all supported currencies.
 *
 * @returns Array of supported currency codes
 */
export function getSupportedCurrencies(): readonly SupportedCurrency[] {
  return SUPPORTED_CURRENCIES;
}
