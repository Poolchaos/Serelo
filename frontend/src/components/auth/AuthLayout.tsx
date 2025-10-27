/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React from 'react';
import { GradientBackground } from '../common/GradientBackground';
import { AuthCard } from './AuthCard';
import { SocialProofBadge } from './SocialProofBadge';

interface AuthLayoutProps {
  children: React.ReactNode;
  showSocialProof?: boolean;
  maxWidth?: 'sm' | 'md' | 'lg';
  title?: string;
  subtitle?: string;
  animated?: boolean;
}

/**
 * AuthLayout Component
 *
 * Shared layout wrapper for all authentication pages (Login, Register, Forgot Password, etc.)
 * Provides consistent structure, branding, and visual hierarchy.
 *
 * Features:
 * - Gradient background with optional animation
 * - Centered card layout
 * - Optional header with title/subtitle
 * - Optional social proof badges
 * - Responsive width controls
 * - Smooth entry animation
 *
 * Clean Code Principles:
 * - Single Responsibility: Only handles layout structure
 * - Composition: Wraps AuthCard and SocialProofBadge
 * - Configurable: Props control all visual variations
 * - Reusable: All auth pages use this component
 *
 * @param children - Auth form content
 * @param showSocialProof - Display trust badges below card
 * @param maxWidth - Card width preset ('sm', 'md', 'lg')
 * @param title - Optional page title
 * @param subtitle - Optional page subtitle
 * @param animated - Enable animated background orbs
 */
export const AuthLayout: React.FC<AuthLayoutProps> = ({
  children,
  showSocialProof = false,
  maxWidth = 'md',
  title,
  subtitle,
  animated = false
}) => {
  const widths = {
    sm: 'max-w-md',
    md: 'max-w-lg',
    lg: 'max-w-2xl'
  };

  return (
    <GradientBackground variant="auth" animated={animated}>
      <div className="min-h-screen flex items-center justify-center px-4 py-12">
        <div className={`w-full ${widths[maxWidth]} animate-slide-up`}>
          {/* Optional header section */}
          {(title || subtitle) && (
            <div className="text-center mb-8">
              {title && (
                <h1 className="text-4xl font-bold text-brand-charcoal mb-3">
                  {title}
                </h1>
              )}
              {subtitle && (
                <p className="text-lg text-gray-600">
                  {subtitle}
                </p>
              )}
            </div>
          )}

          {/* Main content card */}
          <AuthCard>
            {children}
          </AuthCard>

          {/* Social proof badges */}
          {showSocialProof && (
            <SocialProofBadge className="mt-6" />
          )}
        </div>
      </div>
    </GradientBackground>
  );
};
