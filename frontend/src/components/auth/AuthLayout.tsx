/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React from 'react';
import { AuthCard } from './AuthCard';
import { SocialProofBadge } from './SocialProofBadge';
import { Sparkles, Shield, Zap } from 'lucide-react';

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
 * Split-panel layout for authentication pages.
 * Left panel: branded feature highlights (hidden on mobile).
 * Right panel: auth form card.
 */
export const AuthLayout: React.FC<AuthLayoutProps> = ({
  children,
  showSocialProof = false,
  maxWidth = 'md',
  title,
  subtitle,
}) => {
  const widths = {
    sm: 'max-w-md',
    md: 'max-w-lg',
    lg: 'max-w-2xl'
  };

  return (
    <div className="min-h-screen flex">
      {/* Left panel - brand showcase (hidden on small screens) */}
      <div className="hidden lg:flex lg:w-[45%] xl:w-[40%] relative overflow-hidden bg-gradient-to-br from-primary-800 via-primary-700 to-primary-900">
        {/* Decorative circles */}
        <div className="absolute -top-24 -left-24 w-96 h-96 rounded-full bg-primary-600/20 blur-3xl" aria-hidden="true" />
        <div className="absolute -bottom-32 -right-32 w-[500px] h-[500px] rounded-full bg-primary-500/10 blur-3xl" aria-hidden="true" />
        <div className="absolute top-1/2 left-1/4 w-64 h-64 rounded-full bg-white/5 blur-2xl" aria-hidden="true" />

        {/* Grid pattern overlay */}
        <div
          className="absolute inset-0 opacity-[0.04]"
          style={{
            backgroundImage: `url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23ffffff' fill-opacity='1'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E")`,
          }}
          aria-hidden="true"
        />

        {/* Content */}
        <div className="relative z-10 flex flex-col justify-between p-10 xl:p-14 w-full">
          {/* Logo / Brand */}
          <div>
            <h2 className="text-2xl font-bold text-white tracking-tight">
              Serelo
            </h2>
            <p className="text-primary-200 text-sm mt-1">Content, orchestrated.</p>
          </div>

          {/* Feature highlights */}
          <div className="space-y-8">
            <div className="flex items-start gap-4">
              <div className="flex-shrink-0 w-10 h-10 rounded-lg bg-white/10 backdrop-blur-sm flex items-center justify-center">
                <Sparkles className="w-5 h-5 text-primary-200" />
              </div>
              <div>
                <h3 className="text-white font-semibold text-sm">Source-Grounded AI</h3>
                <p className="text-primary-200/80 text-sm mt-1 leading-relaxed">
                  Generate content from your own documents. No hallucinations, no guesswork.
                </p>
              </div>
            </div>

            <div className="flex items-start gap-4">
              <div className="flex-shrink-0 w-10 h-10 rounded-lg bg-white/10 backdrop-blur-sm flex items-center justify-center">
                <Zap className="w-5 h-5 text-primary-200" />
              </div>
              <div>
                <h3 className="text-white font-semibold text-sm">One-Click Publishing</h3>
                <p className="text-primary-200/80 text-sm mt-1 leading-relaxed">
                  Publish directly to WordPress with SEO metadata, categories, and tags - instantly.
                </p>
              </div>
            </div>

            <div className="flex items-start gap-4">
              <div className="flex-shrink-0 w-10 h-10 rounded-lg bg-white/10 backdrop-blur-sm flex items-center justify-center">
                <Shield className="w-5 h-5 text-primary-200" />
              </div>
              <div>
                <h3 className="text-white font-semibold text-sm">Built for Teams</h3>
                <p className="text-primary-200/80 text-sm mt-1 leading-relaxed">
                  Role-based access, shared connections, and org-level billing for agencies.
                </p>
              </div>
            </div>
          </div>

          {/* Testimonial / stat */}
          <div className="mt-auto pt-8">
            <div className="border-t border-white/10 pt-6">
              <blockquote className="text-white/90 text-sm italic leading-relaxed">
                "Transforms 30–60 minutes of writing into 60 seconds of AI generation."
              </blockquote>
              <p className="text-primary-300 text-xs mt-3 font-medium">
                ~$0.08 per article &middot; SEO-optimized &middot; GDPR compliant
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Right panel - auth form */}
      <div className="flex-1 flex items-center justify-center px-4 py-12 sm:px-6 lg:px-12 bg-gradient-to-br from-gray-50 via-white to-primary-50/30">
        <div className={`w-full ${widths[maxWidth]} animate-slide-up`}>
          {/* Mobile logo (only shown when left panel is hidden) */}
          <div className="lg:hidden text-center mb-6">
            <h2 className="text-xl font-bold text-primary-700 tracking-tight">Serelo</h2>
          </div>

          {/* Optional header section */}
          {(title || subtitle) && (
            <div className="text-center mb-8">
              {title && (
                <h1 className="text-3xl sm:text-4xl font-bold text-brand-charcoal mb-2">
                  {title}
                </h1>
              )}
              {subtitle && (
                <p className="text-base text-gray-500">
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
    </div>
  );
};
