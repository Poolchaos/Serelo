// Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
// All Rights Reserved

/**
 * SessionWarningModal Component
 *
 * Displays a warning when the user's session is about to expire.
 * Shows 60 seconds before the access token expires if automatic refresh fails.
 * Provides a "Continue Session" button to manually trigger token refresh.
 *
 * UX Goals:
 * - Prevent sudden logouts that lose user work
 * - Give users control over their session
 * - Clear communication about session status
 */

import React, { useEffect, useState } from 'react';
import { authService } from '@/services/authService';
import { log } from '@/lib/logger';

interface SessionWarningModalProps {
  /** Whether the modal is visible */
  isOpen: boolean;
  /** Callback when modal should close */
  onClose: () => void;
  /** Callback after successful session extension */
  onSessionExtended: () => void;
  /** Callback when session expires */
  onSessionExpired: () => void;
}

export const SessionWarningModal: React.FC<SessionWarningModalProps> = ({
  isOpen,
  onClose,
  onSessionExtended,
  onSessionExpired
}) => {
  const [countdown, setCountdown] = useState<number>(60);
  const [isRefreshing, setIsRefreshing] = useState<boolean>(false);

  useEffect(() => {
    if (!isOpen) {
      setCountdown(60);
      return;
    }

    // Start countdown timer
    const interval = setInterval(() => {
      setCountdown((prev) => {
        if (prev <= 1) {
          clearInterval(interval);
          log.warn('Session expired - countdown reached zero');
          onSessionExpired();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(interval);
  }, [isOpen, onSessionExpired]);

  const handleContinueSession = async () => {
    setIsRefreshing(true);
    log.info('User requested session extension');

    try {
      const success = await authService.refreshAccessToken();

      if (success) {
        log.info('Session successfully extended');
        onSessionExtended();
        onClose();
      } else {
        log.error('Session extension failed - refresh returned false');
        onSessionExpired();
      }
    } catch (error) {
      log.error('Session extension failed with exception', { error });
      onSessionExpired();
    } finally {
      setIsRefreshing(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black bg-opacity-50 backdrop-blur-sm"
        aria-hidden="true"
      />

      {/* Modal */}
      <div className="relative bg-white dark:bg-gray-800 rounded-lg shadow-xl max-w-md w-full mx-4 p-6">
        <div className="flex items-start space-x-4">
          {/* Warning Icon */}
          <div className="flex-shrink-0">
            <svg
              className="h-6 w-6 text-yellow-600 dark:text-yellow-500"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              aria-hidden="true"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
              />
            </svg>
          </div>

          {/* Content */}
          <div className="flex-1">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
              Session Expiring Soon
            </h3>
            <p className="text-sm text-gray-600 dark:text-gray-300 mb-4">
              Your session will expire in <span className="font-bold text-red-600 dark:text-red-400">{countdown} seconds</span>.
              Any unsaved work may be lost.
            </p>
            <p className="text-sm text-gray-600 dark:text-gray-300 mb-6">
              Click "Continue Session" to stay logged in.
            </p>

            {/* Action Buttons */}
            <div className="flex space-x-3">
              <button
                onClick={handleContinueSession}
                disabled={isRefreshing}
                className="flex-1 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white font-medium py-2 px-4 rounded-md transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2"
              >
                {isRefreshing ? (
                  <span className="flex items-center justify-center">
                    <svg
                      className="animate-spin -ml-1 mr-2 h-4 w-4 text-white"
                      xmlns="http://www.w3.org/2000/svg"
                      fill="none"
                      viewBox="0 0 24 24"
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
                    Extending...
                  </span>
                ) : (
                  'Continue Session'
                )}
              </button>
              <button
                onClick={() => {
                  log.info('User dismissed session warning');
                  onClose();
                }}
                disabled={isRefreshing}
                className="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-md transition-colors focus:outline-none focus:ring-2 focus:ring-gray-500 focus:ring-offset-2"
              >
                Dismiss
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
