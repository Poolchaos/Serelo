/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Banner Component
 *
 * Unified banner/alert component for displaying important messages.
 * Replaces StatusBanner, NeedsInputBanner, and other ad-hoc alert implementations.
 *
 * Features:
 * - Semantic variants (info, success, warning, error)
 * - Dismissible option
 * - Custom actions support
 * - WCAG 2.1 AA compliant contrast ratios
 * - Icon system with automatic variant-based icons
 */

import React from 'react';
import { Info, CheckCircle, AlertTriangle, XCircle, X } from 'lucide-react';

export type BannerVariant = 'info' | 'success' | 'warning' | 'error';

export interface BannerProps {
  variant: BannerVariant;
  title: string;
  message: string | React.ReactNode;
  dismissible?: boolean;
  onDismiss?: () => void;
  actions?: React.ReactNode;
  className?: string;
  icon?: React.ReactNode; // Override default icon
}

/**
 * Banner Component
 *
 * @param variant - Semantic variant (info, success, warning, error)
 * @param title - Bold heading text
 * @param message - Body text or React node
 * @param dismissible - Show close button (requires onDismiss)
 * @param onDismiss - Callback for dismiss action
 * @param actions - Optional action buttons or links
 * @param icon - Override default variant icon
 */
export const Banner: React.FC<BannerProps> = ({
  variant,
  title,
  message,
  dismissible = false,
  onDismiss,
  actions,
  className = '',
  icon,
}) => {
  const styles: Record<BannerVariant, {
    bg: string;
    border: string;
    text: string;
    icon: string;
    defaultIcon: React.ReactNode;
  }> = {
    info: {
      bg: 'bg-info-50 dark:bg-info-900/20',
      border: 'border-info-200 dark:border-info-800',
      text: 'text-info-900 dark:text-info-100',
      icon: 'text-info-600 dark:text-info-400',
      defaultIcon: <Info className="w-5 h-5" />
    },
    success: {
      bg: 'bg-success-50 dark:bg-success-900/20',
      border: 'border-success-600 dark:border-success-700',
      text: 'text-success-900 dark:text-success-100',
      icon: 'text-success-600 dark:text-success-400',
      defaultIcon: <CheckCircle className="w-5 h-5" />
    },
    warning: {
      bg: 'bg-warning-50 dark:bg-warning-900/20',
      border: 'border-warning-600 dark:border-warning-700',
      text: 'text-warning-900 dark:text-warning-100',
      icon: 'text-warning-600 dark:text-warning-400',
      defaultIcon: <AlertTriangle className="w-5 h-5" />
    },
    error: {
      bg: 'bg-error-50 dark:bg-error-900/20',
      border: 'border-error-600 dark:border-error-700',
      text: 'text-error-900 dark:text-error-100',
      icon: 'text-error-600 dark:text-error-400',
      defaultIcon: <XCircle className="w-5 h-5" />
    }
  };

  const currentStyle = styles[variant];
  const iconElement = icon || currentStyle.defaultIcon;

  // ARIA role based on variant
  const role = variant === 'error' ? 'alert' : 'status';
  const ariaLive = variant === 'error' ? 'assertive' : 'polite';

  return (
    <div
      className={`${currentStyle.bg} ${currentStyle.border} border-l-4 rounded-r-lg p-4 mb-6 ${className}`}
      role={role}
      aria-live={ariaLive}
      aria-atomic="true"
    >
      <div className="flex items-start gap-3">
        {/* Icon */}
        <div className={`${currentStyle.icon} flex-shrink-0 mt-0.5`} aria-hidden="true">
          {iconElement}
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <h4 className={`text-sm font-semibold ${currentStyle.text}`}>
            {title}
          </h4>

          {typeof message === 'string' ? (
            <p className={`text-sm ${currentStyle.text} mt-1 opacity-90`}>
              {message}
            </p>
          ) : (
            <div className={`text-sm ${currentStyle.text} mt-1 opacity-90`}>
              {message}
            </div>
          )}

          {/* Actions */}
          {actions && (
            <div className="mt-3">
              {actions}
            </div>
          )}
        </div>

        {/* Dismiss Button */}
        {dismissible && onDismiss && (
          <button
            onClick={onDismiss}
            className={`${currentStyle.icon} hover:opacity-70 transition-opacity flex-shrink-0 p-1 rounded hover:bg-black/5 dark:hover:bg-white/10`}
            aria-label="Dismiss notification"
          >
            <X className="w-5 h-5" />
          </button>
        )}
      </div>
    </div>
  );
};

/**
 * Usage Examples:
 *
 * // Info banner
 * <Banner
 *   variant="info"
 *   title="New Feature Available"
 *   message="Check out our latest content generation enhancements."
 * />
 *
 * // Warning banner with actions
 * <Banner
 *   variant="warning"
 *   title="Quota Almost Reached"
 *   message="You've used 9 of 10 posts this month."
 *   actions={
 *     <AccessibleButton variant="outline" size="sm">
 *       Upgrade Plan
 *     </AccessibleButton>
 *   }
 * />
 *
 * // Dismissible error banner
 * <Banner
 *   variant="error"
 *   title="Generation Failed"
 *   message="OpenAI API is temporarily unavailable. Please try again in a few minutes."
 *   dismissible
 *   onDismiss={() => setShowError(false)}
 * />
 *
 * // Success banner with custom content
 * <Banner
 *   variant="success"
 *   title="Post Published"
 *   message={
 *     <>
 *       Your post has been successfully published to <strong>Facebook</strong>.
 *       <a href="/posts/123" className="underline ml-1">View post</a>
 *     </>
 *   }
 * />
 */
