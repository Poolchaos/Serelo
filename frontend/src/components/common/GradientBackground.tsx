/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React from 'react';

interface GradientBackgroundProps {
  variant?: 'auth' | 'hero' | 'subtle';
  animated?: boolean;
  children?: React.ReactNode;
  className?: string;
}

/**
 * GradientBackground Component
 *
 * Provides a branded background with subtle gradients and optional animated orbs.
 * Used as the foundation layer for public-facing pages (auth, marketing, etc.)
 *
 * Features:
 * - Subtle gradient from Parchment to Stone
 * - Optional animated gradient orbs for visual interest
 * - SVG texture overlay for depth
 * - Responsive and performant
 *
 * @param variant - Background style preset ('auth', 'hero', 'subtle')
 * @param animated - Enable animated gradient orbs
 * @param children - Page content to render on top
 * @param className - Additional CSS classes
 */
export const GradientBackground: React.FC<GradientBackgroundProps> = ({
  variant = 'auth',
  animated = false,
  children,
  className = ''
}) => {
  const gradients = {
    auth: 'bg-gradient-parchment',
    hero: 'bg-gradient-hero',
    subtle: 'bg-gradient-subtle'
  };

  return (
    <div className={`relative min-h-screen overflow-hidden ${gradients[variant]} ${className}`}>
      {/* Subtle texture overlay for depth */}
      <div
        className="absolute inset-0 pointer-events-none z-0 opacity-40"
        style={{
          backgroundImage: 'url(/patterns/subtle-texture.svg)',
          backgroundRepeat: 'repeat'
        }}
        aria-hidden="true"
      />

      {/* Animated gradient orbs (optional) */}
      {animated && (
        <>
          <div
            className="absolute top-0 left-0 w-96 h-96 bg-brand-artemis-100 rounded-full mix-blend-multiply filter blur-3xl opacity-30 animate-pulse-slow"
            aria-hidden="true"
          />
          <div
            className="absolute bottom-0 right-0 w-96 h-96 bg-brand-artemis-200 rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-pulse-slow"
            style={{ animationDelay: '1s' }}
            aria-hidden="true"
          />
        </>
      )}

      {/* Content */}
      <div className="relative z-10">
        {children}
      </div>
    </div>
  );
};
