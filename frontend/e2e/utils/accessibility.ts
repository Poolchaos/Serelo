/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

/**
 * Accessibility testing utilities with axe-core integration
 *
 * Provides WCAG 2.1 AA compliance testing for all pages
 */
export class AccessibilityUtils {
  constructor(private page: Page) {}

  /**
   * Run comprehensive accessibility scan on current page
   */
  async scanForAccessibilityViolations() {
    const accessibilityScanResults = await new AxeBuilder({ page: this.page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
      .analyze();

    return accessibilityScanResults;
  }

  /**
   * Check for specific accessibility features
   */
  async checkAccessibilityFeatures() {
    const results = {
      hasSkipLinks: false,
      hasProperHeadings: false,
      hasAriaLabels: false,
      hasKeyboardNavigation: false,
      hasColorContrast: false,
    };

    // Check for skip links
    const skipLinks = await this.page.locator('a[href="#main-content"], a[href="#main"]').count();
    results.hasSkipLinks = skipLinks > 0;

    // Check for proper heading hierarchy
    const h1Count = await this.page.locator('h1').count();
    results.hasProperHeadings = h1Count === 1;

    // Check for ARIA labels on interactive elements
    const ariaElements = await this.page.locator('[aria-label], [aria-labelledby], [aria-describedby]').count();
    results.hasAriaLabels = ariaElements > 0;

    return results;
  }

  /**
   * Test keyboard navigation
   */
  async testKeyboardNavigation() {
    // Tab through all focusable elements
    let tabCount = 0;
    const maxTabs = 50; // Prevent infinite loops

    while (tabCount < maxTabs) {
      await this.page.keyboard.press('Tab');
      const focusedElement = await this.page.evaluate(() => document.activeElement?.tagName);

      if (!focusedElement) break;
      tabCount++;
    }

    return tabCount > 0;
  }

  /**
   * Test screen reader announcements
   */
  async checkAriaLiveRegions() {
    const liveRegions = await this.page.locator('[aria-live]').count();
    return liveRegions > 0;
  }
}