// Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
// All Rights Reserved

/**
 * useSessionWarning Hook
 *
 * Monitors token expiration and triggers warning modal 60 seconds before expiry.
 * Automatically checks if token refresh is failing and shows warning.
 *
 * Usage:
 * ```tsx
 * const { showWarning, handleExtendSession, handleDismiss, handleExpired } = useSessionWarning();
 *
 * return <SessionWarningModal
 *   isOpen={showWarning}
 *   onSessionExtended={handleExtendSession}
 *   onClose={handleDismiss}
 *   onSessionExpired={handleExpired}
 * />
 * ```
 */

import { useState, useEffect, useCallback } from 'react';
import { authService } from '@/services/authService';
import { log } from '@/lib/logger';

interface UseSessionWarningReturn {
  showWarning: boolean;
  handleExtendSession: () => void;
  handleDismiss: () => void;
  handleExpired: () => void;
}

export const useSessionWarning = (): UseSessionWarningReturn => {
  const [showWarning, setShowWarning] = useState<boolean>(false);
  const [checkInterval, setCheckInterval] = useState<NodeJS.Timeout | null>(null);

  /**
   * Check if we should show the session warning
   * Shows warning 60 seconds before token expiration
   */
  const checkTokenExpiration = useCallback(() => {
    const timeUntilExpiration = authService.getTimeUntilExpiration();

    if (timeUntilExpiration === null) {
      // No token, don't show warning
      return;
    }

    // Show warning if less than 60 seconds until expiration
    if (timeUntilExpiration <= 60 && timeUntilExpiration > 0) {
      log.warn('Session expiring soon, showing warning modal', {
        secondsRemaining: timeUntilExpiration
      });
      setShowWarning(true);
    }

    // Token already expired, trigger logout
    if (timeUntilExpiration <= 0) {
      log.error('Token expired, triggering logout');
      handleExpired();
    }
  }, []);

  /**
   * Start monitoring token expiration
   */
  useEffect(() => {
    // Only check if user is authenticated
    if (!authService.isAuthenticated()) {
      return;
    }

    // Check immediately on mount
    checkTokenExpiration();

    // Check every 10 seconds
    const interval = setInterval(checkTokenExpiration, 10000);
    setCheckInterval(interval);

    return () => {
      if (checkInterval) {
        clearInterval(checkInterval);
      }
      if (interval) {
        clearInterval(interval);
      }
    };
  }, [checkTokenExpiration]);

  /**
   * Handle successful session extension
   */
  const handleExtendSession = useCallback(() => {
    log.info('Session extended successfully');
    setShowWarning(false);
  }, []);

  /**
   * Handle user dismissing the warning
   */
  const handleDismiss = useCallback(() => {
    log.info('Session warning dismissed by user');
    setShowWarning(false);
  }, []);

  /**
   * Handle session expiration - force logout
   */
  const handleExpired = useCallback(() => {
    log.error('Session expired, logging out user');
    setShowWarning(false);

    // Force logout
    authService.logout();

    // Redirect to login with message
    window.location.href = '/login?session_expired=true';
  }, []);

  return {
    showWarning,
    handleExtendSession,
    handleDismiss,
    handleExpired,
  };
};
