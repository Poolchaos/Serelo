/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React, { createContext, useCallback, useEffect, useMemo, useState } from 'react';

export type ConsentCategories = {
  essential: true; // always true, locked
  functional: boolean;
  analytics: boolean;
};

export type ConsentState = {
  version: number; // policy/config version for migrations
  categories: ConsentCategories;
  updatedAt: string; // ISO timestamp
};

type ConsentContextValue = {
  consent: ConsentState | null; // null means not decided yet (default-deny applied in runtime)
  isSettingsOpen: boolean;
  openSettings: () => void;
  closeSettings: () => void;
  acceptAll: () => void;
  rejectAll: () => void;
  save: (categories: Omit<ConsentCategories, 'essential'>) => void;
  allow: (category: keyof ConsentCategories) => boolean;
};

const ConsentContext = createContext<ConsentContextValue | undefined>(undefined);

const STORAGE_KEY = 'serelo.cookieConsent.v1';
const COOKIE_NAME = 'cookie_consent';
const VERSION = 1;

function writeCookie(name: string, value: string, days = 365) {
  try {
    const expires = new Date(Date.now() + days * 864e5).toUTCString();
    // Don't encode the value - keep it readable
    document.cookie = `${name}=${value}; expires=${expires}; path=/; SameSite=Lax`;
  } catch (e) {
    // ignore cookie write errors (privacy modes)
  }
}

function readStorage(): ConsentState | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as ConsentState;
    if (!parsed || typeof parsed !== 'object') return null;
    return parsed;
  } catch (e) {
    // ignore parse errors
    return null;
  }
}

function writeStorage(state: ConsentState) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch (e) {
    // ignore storage write errors
  }
}

function emitChange(state: ConsentState) {
  try {
    window.dispatchEvent(new CustomEvent('consent-changed', { detail: state }));
  } catch (e) {
    // ignore
  }
}

declare global {
  interface Window {
    __sereloConsent?: {
      get: () => ConsentState | null;
      allow: (category: keyof ConsentCategories) => boolean;
      version: number;
      onChange: (cb: (state: ConsentState) => void) => () => void;
      openSettings: () => void;
    };
  }
}

export function ConsentProvider({ children }: { children: React.ReactNode }) {
  // Read from storage synchronously before first render to avoid banner flash
  const [consent, setConsent] = useState<ConsentState | null>(() => {
    if (typeof window === 'undefined') return null;
    return readStorage();
  });
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);

  // Default-deny at runtime if consent is null
  const allow = useCallback(
    (category: keyof ConsentCategories) => {
      if (category === 'essential') return true;
      if (!consent) return false; // default deny if not decided
      return !!consent.categories[category];
    },
    [consent]
  );

  const persist = useCallback((next: ConsentState) => {
    setConsent(next);
    writeStorage(next);
    // compact cookie value for server-side awareness
    writeCookie(COOKIE_NAME, `v${next.version}:f${Number(next.categories.functional)}:a${Number(next.categories.analytics)}`);
    emitChange(next);
  }, []);

  const acceptAll = useCallback(() => {
    const next: ConsentState = {
      version: VERSION,
      categories: { essential: true, functional: true, analytics: true },
      updatedAt: new Date().toISOString(),
    };
    persist(next);
    setIsSettingsOpen(false);
  }, [persist]);

  const rejectAll = useCallback(() => {
    const next: ConsentState = {
      version: VERSION,
      categories: { essential: true, functional: false, analytics: false },
      updatedAt: new Date().toISOString(),
    };
    persist(next);
    setIsSettingsOpen(false);
  }, [persist]);

  const save = useCallback((categories: Omit<ConsentCategories, 'essential'>) => {
    const next: ConsentState = {
      version: VERSION,
      categories: { essential: true, ...categories },
      updatedAt: new Date().toISOString(),
    };
    persist(next);
    setIsSettingsOpen(false);
  }, [persist]);

  const openSettings = useCallback(() => setIsSettingsOpen(true), []);
  const closeSettings = useCallback(() => setIsSettingsOpen(false), []);

  // Listen for global open-cookie-settings
  useEffect(() => {
    const onOpen = () => setIsSettingsOpen(true);
    window.addEventListener('open-cookie-settings', onOpen as EventListener);
    return () => window.removeEventListener('open-cookie-settings', onOpen as EventListener);
  }, []);

  // Cross-tab sync
  useEffect(() => {
    const onStorage = (e: StorageEvent) => {
      if (e.key === STORAGE_KEY) {
        const next = readStorage();
        if (next) setConsent(next);
      }
    };
    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, []);

  // Expose minimal global API
  useEffect(() => {
    const api = {
      get: () => consent,
      allow,
      version: VERSION,
      onChange: (cb: (state: ConsentState) => void) => {
        const handler = (e: Event) => {
          const ce = e as CustomEvent<ConsentState>;
          if (ce.detail) cb(ce.detail);
        };
        window.addEventListener('consent-changed', handler as EventListener);
        return () => window.removeEventListener('consent-changed', handler as EventListener);
      },
      openSettings: () => setIsSettingsOpen(true),
    } as const;
    window.__sereloConsent = api;

    // Clean up on unmount
    return () => {
      delete window.__sereloConsent;
    };
  }, [consent, allow]);

  const value = useMemo<ConsentContextValue>(() => ({
    consent,
    isSettingsOpen,
    openSettings,
    closeSettings,
    acceptAll,
    rejectAll,
    save,
    allow,
  }), [consent, isSettingsOpen, openSettings, closeSettings, acceptAll, rejectAll, save, allow]);

  return (
    <ConsentContext.Provider value={value}>{children}</ConsentContext.Provider>
  );
}
// Internal hook for subcomponents in this module only
function useConsentInternal() {
  // Using React.useContext directly to avoid exporting non-component symbols
  const ctx = React.useContext(ConsentContext);
  if (!ctx) throw new Error('useConsent must be used within ConsentProvider');
  return ctx;
}

// Cookie Banner Component
export function CookieBanner() {
  const { consent, acceptAll, rejectAll, openSettings } = useConsentInternal();
  const [visible, setVisible] = useState(() => consent === null);

  useEffect(() => {
    setVisible(consent === null);
  }, [consent]);

  if (!visible) return null;

  return (
    <div data-testid="cookie-banner" className="fixed bottom-0 inset-x-0 z-50">
      <div className="max-w-5xl mx-auto m-4 p-4 sm:p-5 rounded-xl shadow-lg border border-gray-200 bg-white">
        <div className="flex flex-col sm:flex-row items-start sm:items-center gap-4">
          <p className="text-sm text-gray-700 leading-relaxed flex-1">
            We use cookies to run Serelo and improve your experience. Non‑essential cookies are disabled by default. You can change your choices anytime.{' '}
            <button
              onClick={openSettings}
              className="text-primary-600 underline underline-offset-2 hover:text-primary-700 font-medium"
            >
              Manage settings
            </button>
          </p>
          <div className="flex gap-2 shrink-0">
            <button
              onClick={rejectAll}
              className="whitespace-nowrap px-4 py-2.5 text-sm font-medium rounded-lg border border-gray-300 text-gray-700 hover:bg-gray-50 transition-colors"
            >
              Reject all
            </button>
            <button
              onClick={acceptAll}
              className="whitespace-nowrap px-4 py-2.5 text-sm font-medium rounded-lg bg-primary-600 text-white hover:bg-primary-700 transition-colors shadow-sm"
            >
              Accept all
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

// Cookie Settings Modal Component
export function CookieSettingsModal() {
  const { isSettingsOpen, closeSettings, consent, save, acceptAll, rejectAll } = useConsentInternal();
  const initial = consent?.categories ?? { essential: true, functional: false, analytics: false };
  const [functional, setFunctional] = useState<boolean>(initial.functional);
  const [analytics, setAnalytics] = useState<boolean>(initial.analytics);

  useEffect(() => {
    setFunctional(initial.functional);
    setAnalytics(initial.analytics);
  }, [isSettingsOpen, initial.functional, initial.analytics]);

  if (!isSettingsOpen) return null;

  return (
    <div data-testid="cookie-settings-modal" role="dialog" aria-modal="true" aria-labelledby="cookie-settings-title" className="fixed inset-0 z-50">
      <div
        data-testid="modal-backdrop"
        className="absolute inset-0 bg-black/40"
        onClick={closeSettings}
        aria-label="Close modal"
      />
      <div className="relative max-w-lg mx-auto mt-24 bg-white rounded-lg shadow-xl border">
        <div className="px-6 py-4 border-b">
          <h2 id="cookie-settings-title" className="text-xl font-semibold text-gray-900">Cookie Settings</h2>
          <p className="text-sm text-gray-600 mt-1">Control how Serelo uses cookies on your device.</p>
        </div>
        <div className="px-6 py-4 space-y-4">
          <div className="p-3 rounded border bg-gray-50">
            <div className="flex items-start gap-3">
              <input
                id="consent-essential"
                type="checkbox"
                checked
                readOnly
                aria-readonly
                aria-label="Essential cookies (required)"
                className="mt-1"
              />
              <label htmlFor="consent-essential" className="cursor-default">
                <p className="font-medium text-gray-900">Essential (Required)</p>
                <p className="text-sm text-gray-700">Required for core functionality like secure login and CSRF protection. Always on.</p>
              </label>
            </div>
          </div>
          <div className="p-3 rounded border">
            <div className="flex items-start gap-3">
              <input
                id="consent-functional"
                data-testid="toggle-functional"
                type="checkbox"
                checked={functional}
                onChange={(e) => setFunctional(e.target.checked)}
                className="mt-1"
              />
              <label htmlFor="consent-functional" className="cursor-pointer">
                <p className="font-medium text-gray-900">Functional</p>
                <p className="text-sm text-gray-700">Enhancements like preferences and error monitoring (Sentry) to improve service quality.</p>
              </label>
            </div>
          </div>
          <div className="p-3 rounded border">
            <div className="flex items-start gap-3">
              <input
                id="consent-analytics"
                data-testid="toggle-analytics"
                type="checkbox"
                checked={analytics}
                onChange={(e) => setAnalytics(e.target.checked)}
                className="mt-1"
              />
              <label htmlFor="consent-analytics" className="cursor-pointer">
                <p className="font-medium text-gray-900">Analytics</p>
                <p className="text-sm text-gray-700">Privacy-friendly insights to improve Serelo using PostHog. You can opt out anytime.</p>
              </label>
            </div>
          </div>
        </div>
        <div className="px-6 py-4 border-t flex items-center justify-between">
          <div className="flex gap-2">
            <button onClick={rejectAll} className="px-3 py-2 text-sm rounded border border-gray-300 text-gray-700 hover:bg-gray-50">Reject all</button>
            <button onClick={acceptAll} className="px-3 py-2 text-sm rounded bg-blue-600 text-white hover:bg-blue-700">Accept all</button>
          </div>
          <div className="flex gap-2">
            <button onClick={closeSettings} className="px-3 py-2 text-sm rounded border border-gray-300 text-gray-700 hover:bg-gray-50">Cancel</button>
            <button
              onClick={() => save({ functional, analytics })}
              className="px-3 py-2 text-sm rounded bg-indigo-600 text-white hover:bg-indigo-700"
            >
              Save
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
