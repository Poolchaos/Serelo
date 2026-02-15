/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React, { forwardRef } from 'react';
import { useAriaAttributes } from '../hooks/useAccessibility';

export interface AccessibleButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'ghost' | 'danger' | 'destructive';
  size?: 'xs' | 'sm' | 'md' | 'lg' | 'xl';
  loading?: boolean;
  loadingText?: string;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
  children: React.ReactNode;
}

export const AccessibleButton = forwardRef<HTMLButtonElement, AccessibleButtonProps>(
  (
    {
      variant = 'primary',
      size = 'md',
      loading = false,
      loadingText,
      leftIcon,
      rightIcon,
      children,
      disabled,
      className,
      ...props
    },
    ref
  ) => {
    const { createAriaProps } = useAriaAttributes();

    const baseClasses = `
      inline-flex items-center justify-center font-medium rounded-lg
      focus:outline-none focus:ring-2 focus:ring-offset-2
      disabled:opacity-50 disabled:cursor-not-allowed
      transition-colors duration-200
    `;

    const variantClasses = {
      primary: `
        bg-primary-700 text-white hover:bg-primary-800
        focus:ring-primary-500 disabled:bg-primary-300
        dark:bg-primary-600 dark:hover:bg-primary-700 dark:disabled:bg-primary-800
      `,
      secondary: `
        bg-gray-600 text-white hover:bg-gray-700
        focus:ring-gray-500 disabled:bg-gray-300
        dark:bg-gray-700 dark:hover:bg-gray-600 dark:disabled:bg-gray-800
      `,
      outline: `
        border-2 border-gray-300 bg-white text-gray-700
        hover:bg-gray-50 focus:ring-primary-500
        disabled:bg-gray-50 disabled:text-gray-400
        dark:border-gray-600 dark:bg-gray-800 dark:text-gray-300
        dark:hover:bg-gray-700 dark:disabled:bg-gray-900 dark:disabled:text-gray-600
      `,
      ghost: `
        bg-transparent text-gray-700 hover:bg-gray-100
        focus:ring-gray-500 disabled:text-gray-400
        dark:text-gray-300 dark:hover:bg-gray-800 dark:disabled:text-gray-600
      `,
      danger: `
        bg-red-600 text-white hover:bg-red-700
        focus:ring-red-500 disabled:bg-red-300
        dark:bg-red-700 dark:hover:bg-red-800 dark:disabled:bg-red-900
      `,
      destructive: `
        bg-red-600 text-white hover:bg-red-700
        focus:ring-red-500 disabled:bg-red-300
        dark:bg-red-700 dark:hover:bg-red-800 dark:disabled:bg-red-900
      `,
    };

    const sizeClasses = {
      xs: 'px-2 py-1 text-xs min-h-[32px]',
      sm: 'px-3 py-2 text-sm min-h-[40px]',
      md: 'px-4 py-3 text-sm min-h-[48px]',
      lg: 'px-6 py-3 text-base min-h-[52px]',
      xl: 'px-8 py-4 text-lg min-h-[56px]',
    };

    const ariaProps = createAriaProps({
      disabled: disabled || loading,
    });

    const isDisabled = disabled || loading;

    return (
      <button
        ref={ref}
        className={`
          ${baseClasses}
          ${variantClasses[variant]}
          ${sizeClasses[size]}
          ${className || ''}
        `}
        disabled={isDisabled}
        {...ariaProps}
        {...props}
      >
        {loading && (
          <svg
            className={`animate-spin -ml-1 mr-2 h-4 w-4`}
            fill="none"
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
            />
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
            />
          </svg>
        )}

        {!loading && leftIcon && (
          <span className="mr-2" aria-hidden="true">
            {leftIcon}
          </span>
        )}

        <span className="inline-flex items-center">
          {loading && loadingText ? loadingText : children}
        </span>

        {!loading && rightIcon && (
          <span className="ml-2" aria-hidden="true">
            {rightIcon}
          </span>
        )}
      </button>
    );
  }
);

AccessibleButton.displayName = 'AccessibleButton';

export interface AccessibleIconButtonProps extends Omit<AccessibleButtonProps, 'children'> {
  icon: React.ReactNode;
  label: string;
  tooltip?: string;
}

export const AccessibleIconButton = forwardRef<HTMLButtonElement, AccessibleIconButtonProps>(
  ({ icon, label, tooltip, ...props }, ref) => {
    return (
      <AccessibleButton
        ref={ref}
        aria-label={label}
        title={tooltip || label}
        {...props}
      >
        <span aria-hidden="true">{icon}</span>
      </AccessibleButton>
    );
  }
);

AccessibleIconButton.displayName = 'AccessibleIconButton';

export interface BreadcrumbItem {
  label: string;
  href?: string;
  current?: boolean;
}

export interface AccessibleBreadcrumbsProps {
  items: BreadcrumbItem[];
  separator?: React.ReactNode;
  maxItems?: number;
}

export const AccessibleBreadcrumbs: React.FC<AccessibleBreadcrumbsProps> = ({
  items,
  separator = '/',
  maxItems = 4,
}) => {
  const displayItems = items.length > maxItems
    ? [
        items[0],
        { label: '...', href: undefined },
        ...items.slice(-(maxItems - 2))
      ]
    : items;

  return (
    <nav aria-label="Breadcrumb" className="flex" role="navigation">
      <ol className="flex items-center space-x-2">
        {displayItems.map((item, index) => {
          const isLast = index === displayItems.length - 1;
          const isEllipsis = item.label === '...';

          return (
            <li key={index} className="flex items-center">
              {index > 0 && (
                <span className="mx-2 text-gray-400" aria-hidden="true">
                  {separator}
                </span>
              )}

              {isEllipsis ? (
                <span className="text-gray-500" aria-hidden="true">
                  {item.label}
                </span>
              ) : isLast || !item.href ? (
                <span
                  className="text-gray-900 font-medium"
                  aria-current={isLast ? 'page' : undefined}
                >
                  {item.label}
                </span>
              ) : (
                <a
                  href={item.href}
                  className="
                    text-blue-600 hover:text-blue-800 hover:underline
                    focus:outline-none focus:ring-2 focus:ring-blue-500 rounded
                  "
                >
                  {item.label}
                </a>
              )}
            </li>
          );
        })}
      </ol>
    </nav>
  );
};

export interface AccessiblePaginationProps {
  currentPage: number;
  totalPages: number;
  onPageChange: (page: number) => void;
  showFirstLast?: boolean;
  showPrevNext?: boolean;
  maxVisiblePages?: number;
  disabled?: boolean;
}

export const AccessiblePagination: React.FC<AccessiblePaginationProps> = ({
  currentPage,
  totalPages,
  onPageChange,
  showFirstLast = true,
  showPrevNext = true,
  maxVisiblePages = 5,
  disabled = false,
}) => {
  const getVisiblePages = () => {
    const delta = Math.floor(maxVisiblePages / 2);
    let start = Math.max(1, currentPage - delta);
    const end = Math.min(totalPages, start + maxVisiblePages - 1);

    if (end - start + 1 < maxVisiblePages) {
      start = Math.max(1, end - maxVisiblePages + 1);
    }

    return Array.from({ length: end - start + 1 }, (_, i) => start + i);
  };

  const visiblePages = getVisiblePages();
  const canGoPrevious = currentPage > 1 && !disabled;
  const canGoNext = currentPage < totalPages && !disabled;

  return (
    <nav aria-label="Pagination" role="navigation">
      <ul className="flex items-center space-x-1">
        {/* First Page */}
        {showFirstLast && currentPage > 2 && (
          <li>
            <AccessibleButton
              variant="ghost"
              size="sm"
              onClick={() => onPageChange(1)}
              disabled={disabled}
              aria-label="Go to first page"
            >
              First
            </AccessibleButton>
          </li>
        )}

        {/* Previous Page */}
        {showPrevNext && (
          <li>
            <AccessibleButton
              variant="ghost"
              size="sm"
              onClick={() => onPageChange(currentPage - 1)}
              disabled={!canGoPrevious}
              aria-label="Go to previous page"
            >
              Previous
            </AccessibleButton>
          </li>
        )}

        {/* Ellipsis before */}
        {visiblePages[0] > 1 && (
          <li>
            <span className="px-3 py-1 text-gray-500" aria-hidden="true">
              ...
            </span>
          </li>
        )}

        {/* Page Numbers */}
        {visiblePages.map((page) => (
          <li key={page}>
            <AccessibleButton
              variant={page === currentPage ? 'primary' : 'ghost'}
              size="sm"
              onClick={() => onPageChange(page)}
              disabled={disabled}
              aria-label={`Go to page ${page}`}
              aria-current={page === currentPage ? 'page' : undefined}
            >
              {page}
            </AccessibleButton>
          </li>
        ))}

        {/* Ellipsis after */}
        {visiblePages[visiblePages.length - 1] < totalPages && (
          <li>
            <span className="px-3 py-1 text-gray-500" aria-hidden="true">
              ...
            </span>
          </li>
        )}

        {/* Next Page */}
        {showPrevNext && (
          <li>
            <AccessibleButton
              variant="ghost"
              size="sm"
              onClick={() => onPageChange(currentPage + 1)}
              disabled={!canGoNext}
              aria-label="Go to next page"
            >
              Next
            </AccessibleButton>
          </li>
        )}

        {/* Last Page */}
        {showFirstLast && currentPage < totalPages - 1 && (
          <li>
            <AccessibleButton
              variant="ghost"
              size="sm"
              onClick={() => onPageChange(totalPages)}
              disabled={disabled}
              aria-label="Go to last page"
            >
              Last
            </AccessibleButton>
          </li>
        )}
      </ul>
    </nav>
  );
};

export interface AccessibleSkipLinkProps {
  href: string;
  children: React.ReactNode;
}

export const AccessibleSkipLink: React.FC<AccessibleSkipLinkProps> = ({
  href,
  children,
}) => {
  return (
    <a
      href={href}
      className="
        skip-link
        absolute left-[-9999px] top-0
        focus:left-4 focus:top-4
        focus-visible:left-4 focus-visible:top-4
        bg-blue-600 text-white px-4 py-3 rounded-md z-[9999]
        focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2
        transition-all duration-200
        min-h-[44px] min-w-[44px] inline-flex items-center justify-center
      "
    >
      {children}
    </a>
  );
};