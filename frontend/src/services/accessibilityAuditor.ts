/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Accessibility Audit Utility
 * Helps identify common accessibility issues in the application
 */

export interface AccessibilityIssue {
  type: 'error' | 'warning' | 'info';
  category: 'images' | 'forms' | 'navigation' | 'structure' | 'color' | 'keyboard';
  element: Element;
  message: string;
  wcagGuideline?: string;
  suggestion?: string;
}

export interface AuditResults {
  issues: AccessibilityIssue[];
  score: number;
  totalChecks: number;
  passedChecks: number;
}

class AccessibilityAuditor {
  private issues: AccessibilityIssue[] = [];

  /**
   * Run complete accessibility audit
   */
  audit(scope: Element = document.body): AuditResults {
    this.issues = [];

    // Run all audit checks
    this.auditImages(scope);
    this.auditForms(scope);
    this.auditHeadings(scope);
    this.auditLandmarks(scope);
    this.auditLinks(scope);
    this.auditButtons(scope);
    this.auditTables(scope);
    this.auditColorContrast(scope);
    this.auditKeyboardNavigation(scope);
    this.auditAriaAttributes(scope);

    const totalChecks = this.getTotalChecks();
    const passedChecks = totalChecks - this.issues.filter(issue => issue.type === 'error').length;
    const score = totalChecks > 0 ? Math.round((passedChecks / totalChecks) * 100) : 100;

    return {
      issues: this.issues,
      score,
      totalChecks,
      passedChecks,
    };
  }

  /**
   * Audit images for alt text and accessibility
   */
  private auditImages(scope: Element): void {
    const images = scope.querySelectorAll('img');

    images.forEach((img) => {
      // Check for alt attribute
      if (!img.hasAttribute('alt')) {
        this.addIssue({
          type: 'error',
          category: 'images',
          element: img,
          message: 'Image missing alt attribute',
          wcagGuideline: 'WCAG 1.1.1',
          suggestion: 'Add descriptive alt text or alt="" for decorative images',
        });
      }

      // Check for empty alt on non-decorative images
      const alt = img.getAttribute('alt') || '';
      const hasTitle = img.hasAttribute('title');
      const hasAriaLabel = img.hasAttribute('aria-label');

      if (alt === '' && !hasTitle && !hasAriaLabel && img.getAttribute('role') !== 'presentation') {
        this.addIssue({
          type: 'warning',
          category: 'images',
          element: img,
          message: 'Image with empty alt may need description',
          wcagGuideline: 'WCAG 1.1.1',
          suggestion: 'Ensure this image is truly decorative or add descriptive text',
        });
      }
    });
  }

  /**
   * Audit form controls for labels and accessibility
   */
  private auditForms(scope: Element): void {
    const formControls = scope.querySelectorAll('input, textarea, select');

    formControls.forEach((control) => {
      const element = control as HTMLInputElement;

      // Skip hidden inputs
      if (element.type === 'hidden') return;

      // Check for labels
      const hasLabel = element.labels && element.labels.length > 0;
      const hasAriaLabel = element.hasAttribute('aria-label');
      const hasAriaLabelledBy = element.hasAttribute('aria-labelledby');

      if (!hasLabel && !hasAriaLabel && !hasAriaLabelledBy) {
        this.addIssue({
          type: 'error',
          category: 'forms',
          element,
          message: 'Form control missing label',
          wcagGuideline: 'WCAG 1.3.1, 3.3.2',
          suggestion: 'Add a <label> element or aria-label attribute',
        });
      }

      // Check for required field indicators
      if (element.required && !element.hasAttribute('aria-required')) {
        this.addIssue({
          type: 'warning',
          category: 'forms',
          element,
          message: 'Required field missing aria-required',
          wcagGuideline: 'WCAG 3.3.2',
          suggestion: 'Add aria-required="true" to required fields',
        });
      }

      // Check for error handling
      if (element.hasAttribute('aria-invalid') && element.getAttribute('aria-invalid') === 'true') {
        const hasErrorMessage = element.hasAttribute('aria-describedby');
        if (!hasErrorMessage) {
          this.addIssue({
            type: 'error',
            category: 'forms',
            element,
            message: 'Invalid field missing error message',
            wcagGuideline: 'WCAG 3.3.1',
            suggestion: 'Add aria-describedby pointing to error message',
          });
        }
      }
    });
  }

  /**
   * Audit heading structure
   */
  private auditHeadings(scope: Element): void {
    const headings = scope.querySelectorAll('h1, h2, h3, h4, h5, h6');
    let previousLevel = 0;
    let hasH1 = false;

    headings.forEach((heading) => {
      const level = parseInt(heading.tagName.charAt(1));

      if (level === 1) {
        hasH1 = true;
      }

      // Check for skipped heading levels
      if (previousLevel > 0 && level > previousLevel + 1) {
        this.addIssue({
          type: 'warning',
          category: 'structure',
          element: heading,
          message: `Heading level skipped (h${previousLevel} to h${level})`,
          wcagGuideline: 'WCAG 1.3.1',
          suggestion: 'Use consecutive heading levels for proper document structure',
        });
      }

      // Check for empty headings
      if (!heading.textContent?.trim()) {
        this.addIssue({
          type: 'error',
          category: 'structure',
          element: heading,
          message: 'Empty heading element',
          wcagGuideline: 'WCAG 1.3.1',
          suggestion: 'Remove empty heading or add descriptive text',
        });
      }

      previousLevel = level;
    });

    // Check for missing h1
    if (headings.length > 0 && !hasH1) {
      this.addIssue({
        type: 'warning',
        category: 'structure',
        element: scope,
        message: 'Page missing h1 heading',
        wcagGuideline: 'WCAG 1.3.1',
        suggestion: 'Add an h1 element to identify the main topic',
      });
    }
  }

  /**
   * Audit landmark roles and page structure
   */
  private auditLandmarks(scope: Element): void {
    const hasMain = scope.querySelector('main, [role="main"]');

    if (!hasMain) {
      this.addIssue({
        type: 'warning',
        category: 'structure',
        element: scope,
        message: 'Page missing main landmark',
        wcagGuideline: 'WCAG 1.3.1',
        suggestion: 'Add <main> element or role="main" to identify main content',
      });
    }

    // Check for multiple main landmarks
    const mains = scope.querySelectorAll('main, [role="main"]');
    if (mains.length > 1) {
      mains.forEach((main, index) => {
        if (index > 0) {
          this.addIssue({
            type: 'error',
            category: 'structure',
            element: main,
            message: 'Multiple main landmarks found',
            wcagGuideline: 'WCAG 1.3.1',
            suggestion: 'Use only one main landmark per page',
          });
        }
      });
    }
  }

  /**
   * Audit links for accessibility
   */
  private auditLinks(scope: Element): void {
    const links = scope.querySelectorAll('a');

    links.forEach((link) => {
      // Check for empty links
      const hasText = link.textContent?.trim();
      const hasAriaLabel = link.hasAttribute('aria-label');
      const hasTitle = link.hasAttribute('title');

      if (!hasText && !hasAriaLabel && !hasTitle) {
        this.addIssue({
          type: 'error',
          category: 'navigation',
          element: link,
          message: 'Link with no accessible text',
          wcagGuideline: 'WCAG 2.4.4',
          suggestion: 'Add descriptive text, aria-label, or title attribute',
        });
      }

      // Check for generic link text
      const genericTexts = ['click here', 'read more', 'more', 'link'];
      const linkText = link.textContent?.toLowerCase().trim() || '';

      if (genericTexts.includes(linkText)) {
        this.addIssue({
          type: 'warning',
          category: 'navigation',
          element: link,
          message: 'Link has generic text',
          wcagGuideline: 'WCAG 2.4.4',
          suggestion: 'Use descriptive link text that explains the destination',
        });
      }
    });
  }

  /**
   * Audit buttons for accessibility
   */
  private auditButtons(scope: Element): void {
    const buttons = scope.querySelectorAll('button, [role="button"]');

    buttons.forEach((button) => {
      // Check for empty buttons
      const hasText = button.textContent?.trim();
      const hasAriaLabel = button.hasAttribute('aria-label');
      const hasTitle = button.hasAttribute('title');

      if (!hasText && !hasAriaLabel && !hasTitle) {
        this.addIssue({
          type: 'error',
          category: 'navigation',
          element: button,
          message: 'Button with no accessible text',
          wcagGuideline: 'WCAG 2.4.4',
          suggestion: 'Add descriptive text, aria-label, or title attribute',
        });
      }
    });
  }

  /**
   * Audit tables for accessibility
   */
  private auditTables(scope: Element): void {
    const tables = scope.querySelectorAll('table');

    tables.forEach((table) => {
      // Check for table headers
      const hasHeaders = table.querySelector('th');
      if (!hasHeaders) {
        this.addIssue({
          type: 'warning',
          category: 'structure',
          element: table,
          message: 'Table missing header cells',
          wcagGuideline: 'WCAG 1.3.1',
          suggestion: 'Use <th> elements for table headers',
        });
      }

      // Check for table caption
      const hasCaption = table.querySelector('caption');
      if (!hasCaption && !table.hasAttribute('aria-label')) {
        this.addIssue({
          type: 'info',
          category: 'structure',
          element: table,
          message: 'Table missing caption or label',
          wcagGuideline: 'WCAG 1.3.1',
          suggestion: 'Add <caption> element or aria-label to describe table purpose',
        });
      }
    });
  }

  /**
   * Basic color contrast check (simplified)
   */
  private auditColorContrast(scope: Element): void {
    const textElements = scope.querySelectorAll('p, span, div, a, button, h1, h2, h3, h4, h5, h6');

    textElements.forEach((element) => {
      if (!element.textContent?.trim()) return;

      const styles = window.getComputedStyle(element);
      const fontSize = parseFloat(styles.fontSize);

      // Skip if text is too small to measure accurately
      if (fontSize < 12) return;

      // This is a simplified check - in a real audit you'd calculate actual contrast ratios
      const color = styles.color;
      const backgroundColor = styles.backgroundColor;

      if (color === backgroundColor) {
        this.addIssue({
          type: 'error',
          category: 'color',
          element,
          message: 'Text color same as background color',
          wcagGuideline: 'WCAG 1.4.3',
          suggestion: 'Ensure sufficient color contrast (4.5:1 for normal text, 3:1 for large text)',
        });
      }
    });
  }

  /**
   * Audit keyboard navigation
   */
  private auditKeyboardNavigation(scope: Element): void {
    const focusableElements = scope.querySelectorAll(
      'a, button, input, textarea, select, details, [tabindex]:not([tabindex="-1"])'
    );

    focusableElements.forEach((element) => {
      const tabIndex = element.getAttribute('tabindex');

      // Check for positive tabindex (anti-pattern)
      if (tabIndex && parseInt(tabIndex) > 0) {
        this.addIssue({
          type: 'warning',
          category: 'keyboard',
          element,
          message: 'Positive tabindex found',
          wcagGuideline: 'WCAG 2.4.3',
          suggestion: 'Use tabindex="0" or natural tab order instead of positive values',
        });
      }
    });
  }

  /**
   * Audit ARIA attributes
   */
  private auditAriaAttributes(scope: Element): void {
    const elementsWithAria = scope.querySelectorAll('[aria-labelledby], [aria-describedby]');

    elementsWithAria.forEach((element) => {
      // Check aria-labelledby references
      const labelledBy = element.getAttribute('aria-labelledby');
      if (labelledBy) {
        const ids = labelledBy.split(' ');
        ids.forEach(id => {
          if (id && !document.getElementById(id)) {
            this.addIssue({
              type: 'error',
              category: 'structure',
              element,
              message: `aria-labelledby references non-existent ID: ${id}`,
              wcagGuideline: 'WCAG 1.3.1',
              suggestion: 'Ensure referenced elements exist and have the correct IDs',
            });
          }
        });
      }

      // Check aria-describedby references
      const describedBy = element.getAttribute('aria-describedby');
      if (describedBy) {
        const ids = describedBy.split(' ');
        ids.forEach(id => {
          if (id && !document.getElementById(id)) {
            this.addIssue({
              type: 'error',
              category: 'structure',
              element,
              message: `aria-describedby references non-existent ID: ${id}`,
              wcagGuideline: 'WCAG 1.3.1',
              suggestion: 'Ensure referenced elements exist and have the correct IDs',
            });
          }
        });
      }
    });
  }

  /**
   * Add an issue to the audit results
   */
  private addIssue(issue: AccessibilityIssue): void {
    this.issues.push(issue);
  }

  /**
   * Get total number of checks performed
   */
  private getTotalChecks(): number {
    // This is a simplified count - in reality you'd track each individual check
    return 50; // Approximate number of checks performed
  }

  /**
   * Generate audit report
   */
  generateReport(results: AuditResults): string {
    const { issues, score, totalChecks, passedChecks } = results;

    let report = `Accessibility Audit Report\n`;
    report += `Score: ${score}/100 (${passedChecks}/${totalChecks} checks passed)\n\n`;

    const errorCount = issues.filter(i => i.type === 'error').length;
    const warningCount = issues.filter(i => i.type === 'warning').length;
    const infoCount = issues.filter(i => i.type === 'info').length;

    report += `Issues Found:\n`;
    report += `- Errors: ${errorCount}\n`;
    report += `- Warnings: ${warningCount}\n`;
    report += `- Info: ${infoCount}\n\n`;

    if (issues.length === 0) {
      report += `No issues found! 🎉\n`;
    } else {
      issues.forEach((issue, index) => {
        report += `${index + 1}. [${issue.type.toUpperCase()}] ${issue.message}\n`;
        report += `   Category: ${issue.category}\n`;
        if (issue.wcagGuideline) {
          report += `   WCAG: ${issue.wcagGuideline}\n`;
        }
        if (issue.suggestion) {
          report += `   Suggestion: ${issue.suggestion}\n`;
        }
        report += `\n`;
      });
    }

    return report;
  }
}

export const accessibilityAuditor = new AccessibilityAuditor();