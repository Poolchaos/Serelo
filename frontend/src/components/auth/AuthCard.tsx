/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React from 'react';

interface AuthCardProps {
  children: React.ReactNode;
  className?: string;
}

/**
 * AuthCard Component
 *
 * Premium glassmorphic card container for authentication forms.
 * Provides a modern, elevated look with subtle backdrop blur and shadows.
 *
 * Features:
 * - Glassmorphism effect (semi-transparent with backdrop blur)
 * - Soft elevation with shadows
 * - Hover micro-interaction
 * - Responsive padding
 * - Accessible contrast ratios
 *
 * @param children - Form content to display inside the card
 * @param className - Additional CSS classes for customization
 */
export const AuthCard: React.FC<AuthCardProps> = ({
  children,
  className = ''
}) => {
  return (
    <div
      className={`
        bg-white/90 backdrop-blur-sm
        rounded-2xl shadow-medium
        border border-gray-100/50
        p-8 sm:p-10
        transition-shadow duration-300
        hover:shadow-strong
        ${className}
      `}
      role="region"
      aria-label="Authentication form"
    >
      {children}
    </div>
  );
};
