/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { Link } from 'react-router-dom';
import { Zap } from 'lucide-react';

interface UpgradePromptProps {
  featureName: string;
  description: string;
  features: string[];
  requiredPlan?: 'Starter' | 'Pro' | 'Business';
  currentPlan?: string;
  isCancelled?: boolean;
  backLink?: string;
  backLinkText?: string;
}

/**
 * Reusable upgrade prompt component for gated features
 * Shows a beautiful upgrade UI with feature benefits and CTAs
 */
export function UpgradePrompt({
  featureName,
  description,
  features,
  requiredPlan = 'Starter',
  currentPlan = 'Free',
  isCancelled = false,
  backLink,
  backLinkText = 'Back to Overview',
}: UpgradePromptProps) {
  return (
    <div className="max-w-4xl mx-auto">
      <div className="bg-gradient-to-br from-purple-50 to-blue-50 dark:from-purple-900/20 dark:to-blue-900/20 rounded-2xl shadow-lg border border-purple-100 dark:border-purple-800 p-8 md:p-12">
        {/* Icon */}
        <div className="text-center mb-6">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-purple-100 dark:bg-purple-900/50 rounded-full">
            <Zap className="w-8 h-8 text-purple-600 dark:text-purple-400" />
          </div>
        </div>

        {/* Header */}
        <div className="text-center mb-8">
          <h2 className="text-3xl font-bold text-gray-900 dark:text-white mb-4">
            {featureName} - {requiredPlan} Feature
          </h2>
          <p className="text-gray-600 dark:text-gray-400 max-w-2xl mx-auto">
            {description}
          </p>
        </div>

        {/* Current Plan Notice */}
        <div className="bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg p-4 mb-8">
          <div className="flex items-center justify-center gap-2 mb-2">
            <Zap className="w-5 h-5 text-yellow-600 dark:text-yellow-400" />
            <p className="font-semibold text-yellow-800 dark:text-yellow-200">
              Current Plan: {currentPlan.charAt(0).toUpperCase() + currentPlan.slice(1)}
            </p>
          </div>
          <p className="text-center text-sm text-yellow-700 dark:text-yellow-300">
            {isCancelled
              ? `Your subscription is cancelled. ${featureName} is no longer available. Please reactivate to continue.`
              : `${featureName} is available on ${requiredPlan} and higher plans. Upgrade to unlock this feature.`}
          </p>
        </div>

        {/* Features List */}
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-100 dark:border-gray-700 p-6 mb-8">
          <h3 className="font-bold text-gray-900 dark:text-white mb-4">What you'll get:</h3>
          <ul className="space-y-3">
            {features.map((feature, index) => (
              <li key={index} className="flex items-start gap-3 text-gray-700 dark:text-gray-300">
                <svg
                  className="w-6 h-6 text-green-600 dark:text-green-400 flex-shrink-0 mt-0.5"
                  fill="currentColor"
                  viewBox="0 0 20 20"
                >
                  <path
                    fillRule="evenodd"
                    d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                    clipRule="evenodd"
                  />
                </svg>
                <span>{feature}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* CTA Buttons */}
        <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
          <Link
            to="/billing"
            className="inline-flex items-center gap-2 px-6 py-3 bg-gradient-to-r from-purple-600 to-blue-600 text-white font-semibold rounded-lg shadow-md hover:from-purple-700 hover:to-blue-700 transition-all"
          >
            <Zap className="w-5 h-5" />
            View Plans & Upgrade
          </Link>
          {backLink && (
            <Link
              to={backLink}
              className="px-6 py-3 bg-white dark:bg-gray-800 text-gray-700 dark:text-gray-300 font-semibold rounded-lg shadow-md hover:bg-gray-50 dark:hover:bg-gray-700 transition-all border border-gray-300 dark:border-gray-600"
            >
              {backLinkText}
            </Link>
          )}
        </div>
      </div>
    </div>
  );
}
