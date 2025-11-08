/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React from 'react';

interface SocialProofBadgeProps {
  className?: string;
}

/**
 * SocialProofBadge Component
 *
 * Trust indicators displayed below authentication forms.
 * Shows security, privacy, and compliance badges to build user confidence.
 *
 * Features:
 * - Security badge (encrypted, secure)
 * - Privacy badge (GDPR, privacy-first)
 * - Compliance badge (standards, certifications)
 * - Links to legal documents
 * - Accessible icon + text combinations
 *
 * @param className - Additional CSS classes
 */
export const SocialProofBadge: React.FC<SocialProofBadgeProps> = ({ className = '' }) => {
  return (
    <div className={`flex flex-col items-center justify-center space-y-3 ${className}`}>
      {/* Trust indicators */}
      <div className="flex flex-wrap items-center justify-center gap-4 sm:gap-6 text-sm text-gray-600">
        <div className="flex items-center gap-2">
          <svg
            className="w-5 h-5 text-green-600 flex-shrink-0"
            fill="currentColor"
            viewBox="0 0 20 20"
            aria-hidden="true"
          >
            <path fillRule="evenodd" d="M2.166 4.999A11.954 11.954 0 0010 1.944 11.954 11.954 0 0017.834 5c.11.65.166 1.32.166 2.001 0 5.225-3.34 9.67-8 11.317C5.34 16.67 2 12.225 2 7c0-.682.057-1.35.166-2.001zm11.541 3.708a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
          </svg>
          <span className="font-medium">Secure & Encrypted</span>
        </div>

        <div className="flex items-center gap-2">
          <svg
            className="w-5 h-5 text-brand-artemis flex-shrink-0"
            fill="currentColor"
            viewBox="0 0 20 20"
            aria-hidden="true"
          >
            <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
          </svg>
          <span className="font-medium">Privacy First</span>
        </div>

        <div className="flex items-center gap-2">
          <svg
            className="w-5 h-5 text-blue-600 flex-shrink-0"
            fill="currentColor"
            viewBox="0 0 20 20"
            aria-hidden="true"
          >
            <path d="M9 2a1 1 0 000 2h2a1 1 0 100-2H9z" />
            <path fillRule="evenodd" d="M4 5a2 2 0 012-2 3 3 0 003 3h2a3 3 0 003-3 2 2 0 012 2v11a2 2 0 01-2 2H6a2 2 0 01-2-2V5zm3 4a1 1 0 000 2h.01a1 1 0 100-2H7zm3 0a1 1 0 000 2h3a1 1 0 100-2h-3zm-3 4a1 1 0 100 2h.01a1 1 0 100-2H7zm3 0a1 1 0 100 2h3a1 1 0 100-2h-3z" clipRule="evenodd" />
          </svg>
          <span className="font-medium">GDPR Compliant</span>
        </div>
      </div>

      {/* Legal footer */}
      <p className="text-xs text-gray-500 text-center max-w-md px-4">
        By continuing, you agree to our{' '}
        <a
          href="/legal/terms"
          className="text-brand-artemis hover:text-brand-artemis-dark hover:underline transition-colors"
          target="_blank"
          rel="noopener noreferrer"
        >
          Terms of Service
        </a>
        {' '}and{' '}
        <a
          href="/legal/privacy"
          className="text-brand-artemis hover:text-brand-artemis-dark hover:underline transition-colors"
          target="_blank"
          rel="noopener noreferrer"
        >
          Privacy Policy
        </a>
        .
      </p>
    </div>
  );
};
