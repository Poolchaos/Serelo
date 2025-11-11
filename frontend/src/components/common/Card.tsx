/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Card Component System
 *
 * Standardized card components with consistent styling, spacing, and structure.
 * Provides atomic subcomponents for header, content, and footer sections.
 *
 * Features:
 * - Variant system (default, bordered, elevated, ghost)
 * - Padding options (compact, default, spacious)
 * - Structured subcomponents (CardHeader, CardTitle, CardContent, CardFooter)
 * - Accessible and responsive
 * - Ready for dark mode (when implemented)
 */

import React from 'react';

export type CardVariant = 'default' | 'bordered' | 'elevated' | 'ghost';
export type CardPadding = 'compact' | 'default' | 'spacious';

export interface CardProps {
  children: React.ReactNode;
  variant?: CardVariant;
  padding?: CardPadding;
  className?: string;
  role?: string;
  'aria-label'?: string;
}

/**
 * Base Card Component
 *
 * @param variant - Visual style variant
 * @param padding - Internal spacing (compact: p-4, default: p-6, spacious: p-8)
 * @param className - Additional CSS classes
 */
export const Card: React.FC<CardProps> = ({
  children,
  variant = 'default',
  padding = 'default',
  className = '',
  role,
  'aria-label': ariaLabel,
}) => {
  const variantClasses: Record<CardVariant, string> = {
    default: 'bg-white dark:bg-gray-800 shadow-sm border border-gray-200 dark:border-gray-700',
    bordered: 'bg-white dark:bg-gray-800 border-2 border-gray-300 dark:border-gray-600',
    elevated: 'bg-white dark:bg-gray-800 shadow-md border border-gray-100 dark:border-gray-700',
    ghost: 'bg-transparent',
  };

  const paddingClasses: Record<CardPadding, string> = {
    compact: 'p-card-compact',   // p-4 (16px)
    default: 'p-card-default',   // p-6 (24px)
    spacious: 'p-card-spacious', // p-8 (32px)
  };

  return (
    <div
      className={`rounded-lg ${variantClasses[variant]} ${paddingClasses[padding]} ${className}`}
      role={role}
      aria-label={ariaLabel}
    >
      {children}
    </div>
  );
};

/**
 * CardHeader Component
 *
 * Container for card title and optional description.
 * Includes bottom border for visual separation.
 */
export interface CardHeaderProps {
  children: React.ReactNode;
  className?: string;
}

export const CardHeader: React.FC<CardHeaderProps> = ({ children, className = '' }) => (
  <div className={`mb-4 pb-4 border-b border-gray-200 dark:border-gray-700 ${className}`}>
    {children}
  </div>
);

/**
 * CardTitle Component
 *
 * Semantic heading for card title (H3 by default).
 */
export interface CardTitleProps {
  children: React.ReactNode;
  className?: string;
  as?: 'h1' | 'h2' | 'h3' | 'h4' | 'h5' | 'h6';
}

export const CardTitle: React.FC<CardTitleProps> = ({
  children,
  className = '',
  as: Component = 'h3'
}) => (
  <Component className={`heading-3 ${className}`}>
    {children}
  </Component>
);

/**
 * CardDescription Component
 *
 * Optional subtitle or description below card title.
 */
export interface CardDescriptionProps {
  children: React.ReactNode;
  className?: string;
}

export const CardDescription: React.FC<CardDescriptionProps> = ({ children, className = '' }) => (
  <p className={`text-small mt-1 ${className}`}>
    {children}
  </p>
);

/**
 * CardContent Component
 *
 * Main content area of the card.
 * No default styling to allow flexible content.
 */
export interface CardContentProps {
  children: React.ReactNode;
  className?: string;
}

export const CardContent: React.FC<CardContentProps> = ({ children, className = '' }) => (
  <div className={className}>
    {children}
  </div>
);

/**
 * CardFooter Component
 *
 * Footer section for actions or metadata.
 * Includes top border for visual separation.
 */
export interface CardFooterProps {
  children: React.ReactNode;
  className?: string;
}

export const CardFooter: React.FC<CardFooterProps> = ({ children, className = '' }) => (
  <div className={`mt-4 pt-4 border-t border-gray-200 dark:border-gray-700 ${className}`}>
    {children}
  </div>
);

/**
 * Usage Examples:
 *
 * // Basic card
 * <Card>
 *   <CardHeader>
 *     <CardTitle>Project Title</CardTitle>
 *     <CardDescription>Optional description</CardDescription>
 *   </CardHeader>
 *   <CardContent>
 *     Main content here
 *   </CardContent>
 *   <CardFooter>
 *     Footer actions
 *   </CardFooter>
 * </Card>
 *
 * // Compact card without border
 * <Card variant="ghost" padding="compact">
 *   <CardContent>Minimal content</CardContent>
 * </Card>
 *
 * // Elevated card with spacious padding
 * <Card variant="elevated" padding="spacious">
 *   <CardTitle>Large Card</CardTitle>
 *   <CardContent>Content with more breathing room</CardContent>
 * </Card>
 */
