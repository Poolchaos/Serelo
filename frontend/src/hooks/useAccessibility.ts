/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useEffect, useRef, useCallback } from 'react';
import { accessibilityService, AriaAnnouncement } from '../services/accessibilityService';

export interface UseAccessibilityOptions {
  skipLinks?: boolean;
  focusManagement?: boolean;
  ariaAnnouncements?: boolean;
  keyboardNavigation?: boolean;
  autoFocus?: boolean;
  landmarkRoles?: boolean;
}

export interface AccessibilityHelpers {
  announce: (announcement: AriaAnnouncement) => void;
  focusElement: (element: HTMLElement | string, announcement?: string) => boolean;
  validateForm: (form: HTMLFormElement) => string[];
  checkContrast: (foreground: string, background: string) => { ratio: number; passes: boolean };
  announcePageChange: (pageName: string) => void;
  announceError: (message: string) => void;
  announceSuccess: (message: string) => void;
  trapFocus: (container: HTMLElement) => () => void;
  setFocusToFirstError: (container?: HTMLElement) => boolean;
}

/**
 * Hook for managing accessibility features
 */
export function useAccessibility(options: UseAccessibilityOptions = {}): AccessibilityHelpers {
  const isInitialized = useRef(false);

  useEffect(() => {
    if (!isInitialized.current) {
      accessibilityService.initialize(options);

      if (options.landmarkRoles !== false) {
        accessibilityService.addLandmarkRoles();
      }

      isInitialized.current = true;
    }
  }, [options]);

  const announce = useCallback((announcement: AriaAnnouncement) => {
    accessibilityService.announce(announcement);
  }, []);

  const focusElement = useCallback((element: HTMLElement | string, announcement?: string) => {
    return accessibilityService.focusElement(element, announcement);
  }, []);

  const validateForm = useCallback((form: HTMLFormElement) => {
    return accessibilityService.validateFormAccessibility(form);
  }, []);

  const checkContrast = useCallback((foreground: string, background: string) => {
    return accessibilityService.checkColorContrast(foreground, background);
  }, []);

  const announcePageChange = useCallback((pageName: string) => {
    announce({
      message: `Navigated to ${pageName} page`,
      priority: 'polite',
    });
  }, [announce]);

  const announceError = useCallback((message: string) => {
    announce({
      message: `Error: ${message}`,
      priority: 'assertive',
    });
  }, [announce]);

  const announceSuccess = useCallback((message: string) => {
    announce({
      message: `Success: ${message}`,
      priority: 'polite',
    });
  }, [announce]);

  const trapFocus = useCallback((container: HTMLElement) => {
    const focusableElements = container.querySelectorAll(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    ) as NodeListOf<HTMLElement>;

    const firstFocusable = focusableElements[0];
    const lastFocusable = focusableElements[focusableElements.length - 1];

    const handleTabKey = (event: KeyboardEvent) => {
      if (event.key !== 'Tab') return;

      if (event.shiftKey) {
        // Shift + Tab
        if (document.activeElement === firstFocusable) {
          event.preventDefault();
          lastFocusable.focus();
        }
      } else {
        // Tab
        if (document.activeElement === lastFocusable) {
          event.preventDefault();
          firstFocusable.focus();
        }
      }
    };

    container.addEventListener('keydown', handleTabKey);

    // Return cleanup function
    return () => {
      container.removeEventListener('keydown', handleTabKey);
    };
  }, []);

  const setFocusToFirstError = useCallback((container?: HTMLElement) => {
    const searchContainer = container || document;
    const firstError = searchContainer.querySelector(
      '[aria-invalid="true"], .error, .has-error, [data-error]'
    ) as HTMLElement;

    if (firstError) {
      firstError.focus();
      announce({
        message: 'Please correct the errors in the form',
        priority: 'assertive',
      });
      return true;
    }

    return false;
  }, [announce]);

  return {
    announce,
    focusElement,
    validateForm,
    checkContrast,
    announcePageChange,
    announceError,
    announceSuccess,
    trapFocus,
    setFocusToFirstError,
  };
}

/**
 * Hook for keyboard navigation
 */
export function useKeyboardNavigation() {
  const handleKeyDown = useCallback((event: KeyboardEvent, handlers: Record<string, () => void>) => {
    const handler = handlers[event.key];
    if (handler) {
      event.preventDefault();
      handler();
    }
  }, []);

  const createKeyHandler = useCallback((handlers: Record<string, () => void>) => {
    return (event: React.KeyboardEvent) => {
      handleKeyDown(event.nativeEvent, handlers);
    };
  }, [handleKeyDown]);

  return {
    handleKeyDown,
    createKeyHandler,
  };
}

/**
 * Hook for managing ARIA attributes
 */
export function useAriaAttributes() {
  const generateId = useCallback((prefix: string = 'aria') => {
    return `${prefix}-${Math.random().toString(36).substr(2, 9)}`;
  }, []);

  const createAriaProps = useCallback((config: {
    label?: string;
    labelledBy?: string;
    describedBy?: string;
    expanded?: boolean;
    selected?: boolean;
    checked?: boolean;
    disabled?: boolean;
    required?: boolean;
    invalid?: boolean;
    live?: 'polite' | 'assertive' | 'off';
    role?: string;
  }) => {
    const props: Record<string, unknown> = {};

    if (config.label) props['aria-label'] = config.label;
    if (config.labelledBy) props['aria-labelledby'] = config.labelledBy;
    if (config.describedBy) props['aria-describedby'] = config.describedBy;
    if (config.expanded !== undefined) props['aria-expanded'] = config.expanded;
    if (config.selected !== undefined) props['aria-selected'] = config.selected;
    if (config.checked !== undefined) props['aria-checked'] = config.checked;
    if (config.disabled !== undefined) props['aria-disabled'] = config.disabled;
    if (config.required !== undefined) props['aria-required'] = config.required;
    if (config.invalid !== undefined) props['aria-invalid'] = config.invalid;
    if (config.live) props['aria-live'] = config.live;
    if (config.role) props['role'] = config.role;

    return props;
  }, []);

  return {
    generateId,
    createAriaProps,
  };
}

/**
 * Hook for focus management
 */
export function useFocusManagement() {
  const previousFocus = useRef<HTMLElement | null>(null);

  const saveFocus = useCallback(() => {
    previousFocus.current = document.activeElement as HTMLElement;
  }, []);

  const restoreFocus = useCallback(() => {
    if (previousFocus.current && document.contains(previousFocus.current)) {
      previousFocus.current.focus();
    }
  }, []);

  const focusFirst = useCallback((container: HTMLElement) => {
    const focusable = container.querySelector(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    ) as HTMLElement;

    if (focusable) {
      focusable.focus();
      return true;
    }
    return false;
  }, []);

  const focusLast = useCallback((container: HTMLElement) => {
    const focusableElements = container.querySelectorAll(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    ) as NodeListOf<HTMLElement>;

    const lastFocusable = focusableElements[focusableElements.length - 1];
    if (lastFocusable) {
      lastFocusable.focus();
      return true;
    }
    return false;
  }, []);

  return {
    saveFocus,
    restoreFocus,
    focusFirst,
    focusLast,
  };
}