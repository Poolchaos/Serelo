/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Accessibility Service
 * Provides utilities for WCAG 2.1 AA compliance
 */

import { logger } from '../utils/logger';

const log = logger.child({ component: 'AccessibilityService' });

export interface AccessibilityOptions {
  skipLinks?: boolean;
  focusManagement?: boolean;
  ariaAnnouncements?: boolean;
  keyboardNavigation?: boolean;
}

export interface AriaAnnouncement {
  message: string;
  priority: 'polite' | 'assertive';
  timeout?: number;
}

class AccessibilityService {
  private announcementRegion: HTMLElement | null = null;
  private skipLinksContainer: HTMLElement | null = null;
  private focusHistory: HTMLElement[] = [];
  private isInitialized = false;

  /**
   * Initialize accessibility features
   */
  initialize(options: AccessibilityOptions = {}): void {
    if (this.isInitialized) {
      return;
    }

    const {
      skipLinks = true,
      focusManagement = true,
      ariaAnnouncements = true,
      keyboardNavigation = true,
    } = options;

    if (ariaAnnouncements) {
      this.createAriaLiveRegion();
    }

    if (skipLinks) {
      this.createSkipLinks();
    }

    if (focusManagement) {
      this.initializeFocusManagement();
    }

    if (keyboardNavigation) {
      this.initializeKeyboardNavigation();
    }

    this.isInitialized = true;
    log.info('Accessibility service initialized');
  }

  /**
   * Create ARIA live region for announcements
   */
  private createAriaLiveRegion(): void {
    this.announcementRegion = document.createElement('div');
    this.announcementRegion.id = 'aria-live-region';
    this.announcementRegion.setAttribute('aria-live', 'polite');
    this.announcementRegion.setAttribute('aria-atomic', 'true');
    this.announcementRegion.className = 'sr-only';
    this.announcementRegion.style.cssText = `
      position: absolute !important;
      width: 1px !important;
      height: 1px !important;
      padding: 0 !important;
      margin: -1px !important;
      overflow: hidden !important;
      clip: rect(0, 0, 0, 0) !important;
      white-space: nowrap !important;
      border: 0 !important;
    `;

    document.body.appendChild(this.announcementRegion);
  }

  /**
   * Create skip links for keyboard navigation
   */
  private createSkipLinks(): void {
    this.skipLinksContainer = document.createElement('div');
    this.skipLinksContainer.id = 'skip-links';
    this.skipLinksContainer.className = 'skip-links';
    this.skipLinksContainer.innerHTML = `
      <a href="#main-content" class="skip-link">Skip to main content</a>
      <a href="#navigation" class="skip-link">Skip to navigation</a>
    `;

    // Add CSS for skip links
    const style = document.createElement('style');
    style.textContent = `
      .skip-links {
        position: absolute;
        top: -100px;
        left: 0;
        z-index: 9999;
      }

      .skip-link {
        position: absolute;
        top: -100px;
        left: 8px;
        background: #000;
        color: #fff;
        padding: 8px 16px;
        text-decoration: none;
        border-radius: 4px;
        font-weight: bold;
        transition: top 0.2s ease;
      }

      .skip-link:focus {
        top: 8px;
      }
    `;
    document.head.appendChild(style);
    document.body.insertBefore(this.skipLinksContainer, document.body.firstChild);
  }

  /**
   * Initialize focus management
   */
  private initializeFocusManagement(): void {
    // Track focus history for better navigation
    document.addEventListener('focusin', (event) => {
      const target = event.target as HTMLElement;
      if (target && target !== document.body) {
        this.focusHistory.push(target);
        // Keep only last 10 focused elements
        if (this.focusHistory.length > 10) {
          this.focusHistory.shift();
        }
      }
    });

    // Handle escape key to close modals/dropdowns
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') {
        const activeElement = document.activeElement as HTMLElement;
        const modal = activeElement?.closest('[role="dialog"], [role="menu"]');
        if (modal) {
          this.handleEscapeKey(modal);
        }
      }
    });
  }

  /**
   * Initialize keyboard navigation helpers
   */
  private initializeKeyboardNavigation(): void {
    // Add visible focus indicators
    const style = document.createElement('style');
    style.textContent = `
      *:focus-visible {
        outline: 2px solid #3b82f6 !important;
        outline-offset: 2px !important;
      }

      button:focus-visible,
      [role="button"]:focus-visible {
        box-shadow: 0 0 0 2px #3b82f6, 0 0 0 4px rgba(59, 130, 246, 0.2) !important;
      }

      input:focus-visible,
      textarea:focus-visible,
      select:focus-visible {
        border-color: #3b82f6 !important;
        box-shadow: 0 0 0 1px #3b82f6 !important;
      }
    `;
    document.head.appendChild(style);
  }

  /**
   * Announce message to screen readers
   */
  announce(announcement: AriaAnnouncement): void {
    if (!this.announcementRegion) {
      log.warn('Announcement region not available');
      return;
    }

    const { message, priority = 'polite', timeout = 5000 } = announcement;

    // Set the priority
    this.announcementRegion.setAttribute('aria-live', priority);

    // Clear previous message
    this.announcementRegion.textContent = '';

    // Add new message after a brief delay to ensure it's announced
    setTimeout(() => {
      if (this.announcementRegion) {
        this.announcementRegion.textContent = message;
      }
    }, 100);

    // Clear message after timeout
    if (timeout > 0) {
      setTimeout(() => {
        if (this.announcementRegion) {
          this.announcementRegion.textContent = '';
        }
      }, timeout);
    }
  }

  /**
   * Focus an element and announce it
   */
  focusElement(element: HTMLElement | string, announcement?: string): boolean {
    const target = typeof element === 'string'
      ? document.getElementById(element) || document.querySelector(element)
      : element;

    if (!target) {
      log.warn('Target element not found for focus');
      return false;
    }

    try {
      target.focus();

      if (announcement) {
        this.announce({ message: announcement, priority: 'polite' });
      }

      return true;
    } catch (error) {
      log.error('Error focusing element', { error });
      return false;
    }
  }

  /**
   * Handle escape key press
   */
  private handleEscapeKey(container: Element): void {
    // Close dropdown menus
    const openMenus = container.querySelectorAll('[aria-expanded="true"]');
    openMenus.forEach(menu => {
      menu.setAttribute('aria-expanded', 'false');
    });

    // Close modals
    if (container.getAttribute('role') === 'dialog') {
      const closeButton = container.querySelector('[data-close], .modal-close, [aria-label*="close"]') as HTMLElement;
      if (closeButton) {
        closeButton.click();
      }
    }

    // Return focus to previous element
    this.returnFocus();
  }

  /**
   * Return focus to previous element
   */
  returnFocus(): void {
    if (this.focusHistory.length > 1) {
      // Get the element before the current one
      const previousElement = this.focusHistory[this.focusHistory.length - 2];
      if (previousElement && document.contains(previousElement)) {
        previousElement.focus();
      }
    }
  }

  /**
   * Check color contrast ratio
   */
  checkColorContrast(foreground: string, background: string): { ratio: number; passes: boolean } {
    const getRelativeLuminance = (color: string): number => {
      // Convert hex to RGB
      const hex = color.replace('#', '');
      const r = parseInt(hex.substr(0, 2), 16) / 255;
      const g = parseInt(hex.substr(2, 2), 16) / 255;
      const b = parseInt(hex.substr(4, 2), 16) / 255;

      // Calculate relative luminance
      const sRGB = [r, g, b].map(c => {
        return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
      });

      return 0.2126 * sRGB[0] + 0.7152 * sRGB[1] + 0.0722 * sRGB[2];
    };

    const l1 = getRelativeLuminance(foreground);
    const l2 = getRelativeLuminance(background);
    const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);

    return {
      ratio,
      passes: ratio >= 4.5, // WCAG AA standard
    };
  }

  /**
   * Validate form accessibility
   */
  validateFormAccessibility(form: HTMLFormElement): string[] {
    const issues: string[] = [];

    const inputs = form.querySelectorAll('input, textarea, select');
    inputs.forEach((input) => {
      const element = input as HTMLInputElement;

      // Check for labels
      const hasLabel = element.labels && element.labels.length > 0;
      const hasAriaLabel = element.hasAttribute('aria-label') || element.hasAttribute('aria-labelledby');

      if (!hasLabel && !hasAriaLabel) {
        issues.push(`Input "${element.name || element.id}" missing label`);
      }

      // Check for required field indicators
      if (element.required && !element.hasAttribute('aria-required')) {
        issues.push(`Required input "${element.name || element.id}" missing aria-required`);
      }

      // Check for error messages
      if (element.hasAttribute('aria-invalid') && element.getAttribute('aria-invalid') === 'true') {
        const hasErrorMessage = element.hasAttribute('aria-describedby');
        if (!hasErrorMessage) {
          issues.push(`Invalid input "${element.name || element.id}" missing error message`);
        }
      }
    });

    return issues;
  }

  /**
   * Add landmark roles to page sections
   */
  addLandmarkRoles(): void {
    // Add main role if not present
    if (!document.querySelector('main, [role="main"]')) {
      const mainContent = document.querySelector('#main-content, .main-content, main');
      if (mainContent) {
        mainContent.setAttribute('role', 'main');
      }
    }

    // Add navigation role
    const navElements = document.querySelectorAll('nav');
    navElements.forEach((nav, index) => {
      if (!nav.hasAttribute('role')) {
        nav.setAttribute('role', 'navigation');
      }
      if (!nav.hasAttribute('aria-label')) {
        nav.setAttribute('aria-label', index === 0 ? 'Main navigation' : `Navigation ${index + 1}`);
      }
    });

    // Add banner role to header
    const header = document.querySelector('header');
    if (header && !header.hasAttribute('role')) {
      header.setAttribute('role', 'banner');
    }

    // Add contentinfo role to footer
    const footer = document.querySelector('footer');
    if (footer && !footer.hasAttribute('role')) {
      footer.setAttribute('role', 'contentinfo');
    }
  }
}

export const accessibilityService = new AccessibilityService();