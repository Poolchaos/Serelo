/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Usage Gate Component
 * Prevents actions when usage limits are exceeded and shows upgrade prompts
 */
import { useState } from 'react';
import { useUserPlan } from '../../hooks/useUserPlan';

interface UsageGateProps {
  children: React.ReactNode;
  action?: string;
  onBlock?: () => void;
  className?: string;
}

export function UsageGate({
  children,
  action = 'create content',
  onBlock,
  className = ''
}: UsageGateProps) {
  const {
    usage,
    checkUsageLimit,
    getUpgradeRecommendation
  } = useUserPlan();

  const [showUpgradeModal, setShowUpgradeModal] = useState(false);

  const handleClick = async (e: React.MouseEvent) => {
    const canProceed = await checkUsageLimit();

    // Check if blocked: not unlimited (-1) AND no words remaining
    if (!canProceed || (usage && usage.words_limit !== -1 && usage.words_remaining <= 0)) {
      e.preventDefault();
      e.stopPropagation();

      if (onBlock) {
        onBlock();
      } else {
        setShowUpgradeModal(true);
      }
      return;
    }
  };

  const upgradeRecommendation = getUpgradeRecommendation();
  const isBlocked = usage && usage.words_limit !== -1 && usage.words_remaining <= 0;

  const formatPlanName = (planType: string) => {
    return planType.charAt(0).toUpperCase() + planType.slice(1);
  };

  return (
    <>
      <div
        className={`${className} ${isBlocked ? 'opacity-50 cursor-not-allowed' : ''}`}
        onClick={handleClick}
      >
        {children}
      </div>

      {/* Upgrade Modal */}
      {showUpgradeModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 max-w-md w-full mx-4">
            <div className="text-center">
              <div className="mx-auto flex items-center justify-center h-12 w-12 rounded-full bg-red-100 mb-4">
                <svg className="h-6 w-6 text-red-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.732-.833-2.5 0L4.268 18.5c-.77.833.192 2.5 1.732 2.5z" />
                </svg>
              </div>

              <h3 className="text-lg font-semibold text-gray-900 mb-2">
                Usage Limit Reached
              </h3>

              <p className="text-gray-600 mb-4">
                You've reached your monthly limit of {usage?.words_limit === -1 ? 'unlimited' : usage?.words_limit.toLocaleString()} characters.
                To {action}, please upgrade your plan.
              </p>

              {upgradeRecommendation && (
                <div className="bg-blue-50 rounded-lg p-4 mb-4">
                  <h4 className="font-medium text-blue-900 mb-2">
                    Recommended: {formatPlanName(upgradeRecommendation.plan_type)} Plan
                  </h4>
                  <ul className="text-sm text-blue-800 space-y-1">
                    <li>• {upgradeRecommendation.word_limit.toLocaleString()} characters per month</li>
                    <li>• R{upgradeRecommendation.price.toFixed(2)} per month</li>
                    {upgradeRecommendation.features.slice(0, 2).map((feature, index) => (
                      <li key={index}>• {feature}</li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="flex space-x-3">
                <a
                  href="/billing"
                  className="flex-1 bg-blue-600 hover:bg-blue-700 text-white text-center py-2 px-4 rounded-md font-medium transition-colors"
                >
                  Upgrade Now
                </a>
                <button
                  onClick={() => setShowUpgradeModal(false)}
                  className="flex-1 bg-gray-200 hover:bg-gray-300 text-gray-800 py-2 px-4 rounded-md font-medium transition-colors"
                >
                  Cancel
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Click Outside Handler */}
      {showUpgradeModal && (
        <div
          className="fixed inset-0 z-40"
          onClick={() => setShowUpgradeModal(false)}
        />
      )}
    </>
  );
}

/**
 * Usage Warning Component
 * Shows warnings as users approach their limits
 */
interface UsageWarningProps {
  className?: string;
  threshold?: number; // Show warning when usage exceeds this percentage
}

export function UsageWarning({ className = '', threshold = 75 }: UsageWarningProps) {
  const { usage, getUsageWarningMessage, getUpgradeRecommendation } = useUserPlan();

  const warningMessage = getUsageWarningMessage();
  const upgradeRecommendation = getUpgradeRecommendation();

  if (!usage || !warningMessage || usage.usage_percentage < threshold) {
    return null;
  }

  const formatPlanName = (planType: string) => {
    return planType.charAt(0).toUpperCase() + planType.slice(1);
  };

  return (
    <div className={`rounded-lg p-4 mb-4 ${
      usage.words_remaining === 0 ? 'bg-red-50 border border-red-200' :
      usage.usage_percentage >= 90 ? 'bg-orange-50 border border-orange-200' :
      'bg-yellow-50 border border-yellow-200'
    } ${className}`}>
      <div className="flex items-start">
        <div className="flex-shrink-0">
          <svg className={`h-5 w-5 ${
            usage.words_remaining === 0 ? 'text-red-400' :
            usage.usage_percentage >= 90 ? 'text-orange-400' :
            'text-yellow-400'
          }`} fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
          </svg>
        </div>

        <div className="ml-3 flex-1">
          <p className={`text-sm ${
            usage.words_remaining === 0 ? 'text-red-800' :
            usage.usage_percentage >= 90 ? 'text-orange-800' :
            'text-yellow-800'
          }`}>
            {warningMessage}
          </p>

          {upgradeRecommendation && (
            <div className="mt-2">
              <a
                href="/billing"
                className={`text-sm font-medium underline hover:no-underline ${
                  usage.words_remaining === 0 ? 'text-red-800' :
                  usage.usage_percentage >= 90 ? 'text-orange-800' :
                  'text-yellow-800'
                }`}
              >
                Upgrade to {formatPlanName(upgradeRecommendation.plan_type)} Plan
              </a>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}