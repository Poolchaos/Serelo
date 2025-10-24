/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Development Accessibility Tools
 * Helper functions for testing accessibility during development
 */

import { accessibilityAuditor, AuditResults } from './accessibilityAuditor';

export interface A11yDevTools {
  runAudit: () => AuditResults;
  logAuditResults: () => void;
  highlightIssues: () => void;
  clearHighlights: () => void;
  checkColorContrast: (foreground: string, background: string) => number;
  simulateScreenReader: () => void;
  testKeyboardNavigation: () => void;
}

/**
 * Create accessibility development tools
 */
export function createA11yDevTools(): A11yDevTools {
  let highlightedElements: HTMLElement[] = [];

  const runAudit = (): AuditResults => {
    return accessibilityAuditor.audit();
  };

  const logAuditResults = (): void => {
    const results = runAudit();
    const report = accessibilityAuditor.generateReport(results);

    console.group('🔍 Accessibility Audit Results');
    console.log(`Score: ${results.score}/100`);
    console.log(`Issues found: ${results.issues.length}`);
    console.log('Full report:');
    console.log(report);
    console.groupEnd();

    // Also log individual issues for better debugging
    if (results.issues.length > 0) {
      console.group('🚨 Individual Issues');
      results.issues.forEach((issue, index) => {
        const style = issue.type === 'error' ? 'color: red' :
                     issue.type === 'warning' ? 'color: orange' : 'color: blue';

        console.group(`%c${index + 1}. ${issue.message}`, style);
        console.log('Element:', issue.element);
        console.log('Category:', issue.category);
        console.log('WCAG:', issue.wcagGuideline);
        console.log('Suggestion:', issue.suggestion);
        console.groupEnd();
      });
      console.groupEnd();
    }
  };

  const highlightIssues = (): void => {
    clearHighlights();
    const results = runAudit();

    results.issues.forEach((issue, index) => {
      const element = issue.element as HTMLElement;

      // Create highlight overlay
      const highlight = document.createElement('div');
      highlight.className = 'a11y-highlight';
      highlight.style.cssText = `
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        border: 2px solid ${issue.type === 'error' ? '#dc2626' : issue.type === 'warning' ? '#d97706' : '#3b82f6'};
        background-color: ${issue.type === 'error' ? 'rgba(220, 38, 38, 0.1)' :
                           issue.type === 'warning' ? 'rgba(217, 119, 6, 0.1)' : 'rgba(59, 130, 246, 0.1)'};
        pointer-events: none;
        z-index: 9999;
        box-sizing: border-box;
      `;

      // Position highlight
      const rect = element.getBoundingClientRect();
      highlight.style.position = 'fixed';
      highlight.style.top = rect.top + 'px';
      highlight.style.left = rect.left + 'px';
      highlight.style.width = rect.width + 'px';
      highlight.style.height = rect.height + 'px';

      // Add tooltip
      const tooltip = document.createElement('div');
      tooltip.className = 'a11y-tooltip';
      tooltip.style.cssText = `
        position: absolute;
        top: -30px;
        left: 0;
        background: #1f2937;
        color: white;
        padding: 4px 8px;
        border-radius: 4px;
        font-size: 12px;
        white-space: nowrap;
        z-index: 10000;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
      `;
      tooltip.textContent = `#${index + 1}: ${issue.message}`;
      highlight.appendChild(tooltip);

      document.body.appendChild(highlight);
      highlightedElements.push(highlight);
    });

    if (results.issues.length > 0) {
      console.log(`🎯 Highlighted ${results.issues.length} accessibility issues on the page`);
    }
  };

  const clearHighlights = (): void => {
    highlightedElements.forEach(element => {
      if (element.parentNode) {
        element.parentNode.removeChild(element);
      }
    });
    highlightedElements = [];
  };

  const checkColorContrast = (foreground: string, background: string): number => {
    // Simple contrast ratio calculation
    const getLuminance = (color: string): number => {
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

    const l1 = getLuminance(foreground);
    const l2 = getLuminance(background);
    const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);

    console.log(`Color contrast ratio: ${ratio.toFixed(2)}:1`);
    console.log(`WCAG AA compliance: ${ratio >= 4.5 ? '✅ Pass' : '❌ Fail'}`);
    console.log(`WCAG AAA compliance: ${ratio >= 7 ? '✅ Pass' : '❌ Fail'}`);

    return ratio;
  };

  const simulateScreenReader = (): void => {
    console.group('📢 Screen Reader Simulation');

    // Get all focusable elements in tab order
    const focusableElements = document.querySelectorAll(
      'a, button, input, textarea, select, details, [tabindex]:not([tabindex="-1"])'
    );

    console.log(`Found ${focusableElements.length} focusable elements:`);

    focusableElements.forEach((element, index) => {
      const tag = element.tagName.toLowerCase();
      const text = element.textContent?.trim() || '';
      const ariaLabel = element.getAttribute('aria-label') || '';
      const role = element.getAttribute('role') || '';
      const alt = element.getAttribute('alt') || '';

      let announcement = `${index + 1}. ${tag}`;

      if (role) announcement += ` (${role})`;
      if (text) announcement += `: "${text}"`;
      if (ariaLabel) announcement += ` [${ariaLabel}]`;
      if (alt) announcement += ` (alt: ${alt})`;

      console.log(announcement);
    });

    console.groupEnd();
  };

  const testKeyboardNavigation = (): void => {
    console.group('⌨️ Keyboard Navigation Test');

    const focusableElements = Array.from(document.querySelectorAll(
      'a, button, input, textarea, select, details, [tabindex]:not([tabindex="-1"])'
    )) as HTMLElement[];

    if (focusableElements.length === 0) {
      console.warn('No focusable elements found!');
      console.groupEnd();
      return;
    }

    let currentIndex = 0;
    const highlight = document.createElement('div');
    highlight.style.cssText = `
      position: absolute;
      border: 3px solid #3b82f6;
      background: rgba(59, 130, 246, 0.2);
      pointer-events: none;
      z-index: 9999;
      transition: all 0.2s ease;
    `;
    document.body.appendChild(highlight);

    const updateHighlight = () => {
      const element = focusableElements[currentIndex];
      const rect = element.getBoundingClientRect();
      highlight.style.top = (rect.top - 2) + 'px';
      highlight.style.left = (rect.left - 2) + 'px';
      highlight.style.width = (rect.width + 4) + 'px';
      highlight.style.height = (rect.height + 4) + 'px';

      console.log(`Focus on: ${element.tagName} - "${element.textContent?.trim() || element.getAttribute('aria-label') || 'No text'}"`);
    };

    updateHighlight();

    console.log('Use Tab (next) and Shift+Tab (previous) to navigate. Press Escape to exit.');
    console.log('Or use a11y.next() and a11y.prev() in console');

    // Add global navigation functions
    (window as unknown as { a11y: unknown }).a11y = {
      next: () => {
        currentIndex = (currentIndex + 1) % focusableElements.length;
        updateHighlight();
      },
      prev: () => {
        currentIndex = currentIndex === 0 ? focusableElements.length - 1 : currentIndex - 1;
        updateHighlight();
      },
      exit: () => {
        highlight.remove();
        delete (window as unknown as { a11y: unknown }).a11y;
        console.log('Keyboard navigation test ended');
      }
    };

    // Auto-exit after 30 seconds
    setTimeout(() => {
      if (highlight.parentNode) {
        (window as unknown as { a11y: { exit: () => void } }).a11y.exit();
      }
    }, 30000);

    console.groupEnd();
  };

  return {
    runAudit,
    logAuditResults,
    highlightIssues,
    clearHighlights,
    checkColorContrast,
    simulateScreenReader,
    testKeyboardNavigation,
  };
}

// Make dev tools available globally in development
if (process.env.NODE_ENV === 'development') {
  (window as unknown as { a11yDevTools: A11yDevTools }).a11yDevTools = createA11yDevTools();

  console.log('🛠️ Accessibility dev tools loaded!');
  console.log('Usage:');
  console.log('- a11yDevTools.runAudit() - Run accessibility audit');
  console.log('- a11yDevTools.logAuditResults() - Log detailed audit results');
  console.log('- a11yDevTools.highlightIssues() - Highlight issues on page');
  console.log('- a11yDevTools.clearHighlights() - Clear issue highlights');
  console.log('- a11yDevTools.simulateScreenReader() - Test screen reader output');
  console.log('- a11yDevTools.testKeyboardNavigation() - Test keyboard navigation');
}