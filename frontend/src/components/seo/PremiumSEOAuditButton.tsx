/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Premium SEO Audit Button Component
 *
 * Phase 1.5: "Locked Feature" for demand validation.
 * Shows upgrade prompt for non-Professional users.
 */
import { useState } from 'react';
import { useUserPlan } from '../../hooks/useUserPlan';
import { logger } from '../../utils/logger';
import { AlertModal } from '../AlertModal';

const log = logger.child({ component: 'PremiumSEOAuditButton' });

interface PremiumSEOAuditButtonProps {
  postId: string;
  onUpgradeClick?: () => void;
}

export function PremiumSEOAuditButton({ postId, onUpgradeClick }: PremiumSEOAuditButtonProps) {
  const { subscription } = useUserPlan();
  const [showModal, setShowModal] = useState(false);
  const [showComingSoonAlert, setShowComingSoonAlert] = useState(false);

  // Premium SEO Audit is available on Pro tier
  const isProfessional = subscription?.plan_type === 'pro';

  const handleClick = () => {
    if (isProfessional) {
      // Phase 3: This will trigger the actual premium audit
      log.debug('Premium audit will be implemented in Phase 3', { postId });
      setShowComingSoonAlert(true);
    } else {
      // Track analytics event (Phase 1.5 validation)
      trackPremiumAuditClick();
      setShowModal(true);
    }
  };

  const trackPremiumAuditClick = () => {
    // Track this click for demand validation
    try {
      // Send analytics event
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      const gtag = (window as any).gtag;
      if (gtag) {
        gtag('event', 'premium_seo_audit_click', {
          event_category: 'engagement',
          event_label: 'locked_feature',
          post_id: postId
        });
      }

      // Also log to console for development
      log.debug('Premium SEO Audit clicked - non-Professional user', { postId });
    } catch (error) {
      log.error('Analytics tracking error', { error, postId });
    }
  };

  const handleUpgrade = () => {
    setShowModal(false);
    if (onUpgradeClick) {
      onUpgradeClick();
    } else {
      window.location.href = '/billing';
    }
  };

  return (
    <>
      <button
        onClick={handleClick}
        className="px-4 py-2 bg-gradient-to-r from-purple-600 to-indigo-600 text-white rounded-lg hover:from-purple-700 hover:to-indigo-700 flex items-center gap-2 relative group"
      >
        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
        </svg>
        <span className="font-medium">Premium SEO Audit</span>
        {!isProfessional && (
          <span className="absolute -top-2 -right-2 bg-yellow-400 text-yellow-900 text-xs font-bold px-2 py-0.5 rounded-full">
            PRO
          </span>
        )}
      </button>

      {/* Upgrade Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-lg max-w-md w-full p-6">
            <div className="flex items-start gap-4">
              <div className="flex-shrink-0 w-12 h-12 bg-gradient-to-br from-purple-500 to-indigo-500 rounded-full flex items-center justify-center">
                <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
                </svg>
              </div>
              <div className="flex-1">
                <h3 className="text-lg font-semibold text-gray-900 mb-2">
                  Upgrade to Professional
                </h3>
                <p className="text-sm text-gray-600 mb-4">
                  Unlock Premium SEO Audit with AI-powered SERP analysis and actionable recommendations from top-ranking content.
                </p>

                <div className="bg-purple-50 rounded-lg p-4 mb-4">
                  <h4 className="font-medium text-purple-900 mb-2">What you'll get:</h4>
                  <ul className="space-y-2 text-sm text-purple-800">
                    <li className="flex items-start gap-2">
                      <svg className="w-5 h-5 flex-shrink-0 text-purple-600 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                      </svg>
                      <span>Competitor SERP analysis</span>
                    </li>
                    <li className="flex items-start gap-2">
                      <svg className="w-5 h-5 flex-shrink-0 text-purple-600 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                      </svg>
                      <span>Content gap recommendations</span>
                    </li>
                    <li className="flex items-start gap-2">
                      <svg className="w-5 h-5 flex-shrink-0 text-purple-600 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                      </svg>
                      <span>Optimal word count targets</span>
                    </li>
                    <li className="flex items-start gap-2">
                      <svg className="w-5 h-5 flex-shrink-0 text-purple-600 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                      </svg>
                      <span>10 premium audits per month</span>
                    </li>
                  </ul>
                </div>

                <div className="flex gap-3">
                  <button
                    onClick={handleUpgrade}
                    className="flex-1 bg-gradient-to-r from-purple-600 to-indigo-600 text-white px-4 py-2 rounded-lg font-medium hover:from-purple-700 hover:to-indigo-700"
                  >
                    Upgrade Now
                  </button>
                  <button
                    onClick={() => setShowModal(false)}
                    className="px-4 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300"
                  >
                    Maybe Later
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Coming Soon Alert */}
      <AlertModal
        isOpen={showComingSoonAlert}
        onClose={() => setShowComingSoonAlert(false)}
        message="Premium SEO Audit feature coming soon in Phase 3!"
        variant="info"
      />
    </>
  );
}
