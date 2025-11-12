/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * useOAuth Hook
 * Manages OAuth flow for social media platform connections
 */

import { useState, useEffect, useCallback } from 'react';
import { socialMediaService, SocialPlatform, OAuthCallbackResponse } from '../services/socialMediaService';
import toast from 'react-hot-toast';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'useOAuth' });

interface UseOAuthOptions {
  onSuccess?: (response: OAuthCallbackResponse) => void;
  onError?: (error: Error) => void;
}

interface UseOAuthReturn {
  initiateOAuth: (platform: SocialPlatform) => Promise<void>;
  isConnecting: boolean;
  error: Error | null;
}

/**
 * Hook for managing OAuth flows
 *
 * Example usage:
 * ```tsx
 * const { initiateOAuth, isConnecting } = useOAuth({
 *   onSuccess: (response) => {
 *     console.log('Connected accounts:', response.accounts);
 *     refreshAccountList();
 *   },
 * });
 *
 * <button onClick={() => initiateOAuth('facebook')}>
 *   Connect Facebook
 * </button>
 * ```
 */
export function useOAuth(options: UseOAuthOptions = {}): UseOAuthReturn {
  const [isConnecting, setIsConnecting] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [oauthWindow, setOauthWindow] = useState<Window | null>(null);
  const [oauthCompleted, setOauthCompleted] = useState(false);

  /**
   * Initiate OAuth flow for a platform
   */
  const initiateOAuth = useCallback(async (platform: SocialPlatform) => {
    try {
      setIsConnecting(true);
      setError(null);
      setOauthCompleted(false);

      // Get authorization URL from backend
      const { authorization_url, state } = await socialMediaService.initiateOAuth(platform);

      // Store state for validation on callback
      sessionStorage.setItem(`oauth_state_${platform}`, state);
      sessionStorage.setItem(`oauth_platform`, platform);

      // Open OAuth window
      const popup = socialMediaService.openOAuthPopup(authorization_url, platform);
      setOauthWindow(popup);

      if (!popup) {
        throw new Error('Failed to open OAuth window. Please allow popups and try again.');
      }

      // Show loading toast
      toast.loading(`Connecting to ${socialMediaService.getPlatformName(platform)}...`, {
        id: `oauth-${platform}`,
      });

    } catch (err) {
      const error = err instanceof Error ? err : new Error('Failed to initiate OAuth flow');
      setError(error);
      setIsConnecting(false);
      toast.error(error.message);

      if (options.onError) {
        options.onError(error);
      }
    }
  }, [options]);

  /**
   * Handle OAuth callback message from popup
   */
  useEffect(() => {
    const handleMessage = async (event: MessageEvent) => {
      // Validate origin for security
      const allowedOrigins = [
        window.location.origin,
        import.meta.env.VITE_API_URL || 'http://localhost:8000',
      ];

      if (!allowedOrigins.includes(event.origin)) {
        return;
      }

      // Check if this is an OAuth callback message
      if (event.data?.type === 'oauth-callback') {
        const { platform, code, state } = event.data;

        log.debug('Received OAuth callback message', { 
          platform, 
          codePreview: code?.substring(0, 10), 
          statePreview: state?.substring(0, 10) 
        });

        // Validate state parameter FIRST (before making API call)
        const storedState = sessionStorage.getItem(`oauth_state_${platform}`);
        log.debug('Validating OAuth state', { 
          storedPreview: storedState?.substring(0, 10), 
          receivedPreview: state?.substring(0, 10), 
          match: storedState === state 
        });

        if (!storedState || storedState !== state) {
          // State already consumed or invalid - this is likely a duplicate message
          log.info('OAuth state mismatch - ignoring duplicate callback');
          return; // Exit early without throwing error
        }

        // Clear state IMMEDIATELY to prevent duplicate processing if message fires twice
        sessionStorage.removeItem(`oauth_state_${platform}`);
        sessionStorage.removeItem(`oauth_platform`);

        // Mark OAuth as completed successfully IMMEDIATELY to prevent "cancelled" message
        // This happens as soon as we receive the callback, before the API call
        setOauthCompleted(true);

        try {
          log.debug('Calling backend OAuth callback API', { platform });
          // Complete OAuth flow on backend
          const response = await socialMediaService.handleOAuthCallback(platform, code, state);
          log.debug('Backend callback response received', { platform, hasDestinations: !!response.destinations });

          // Close popup if still open
          if (oauthWindow && !oauthWindow.closed) {
            oauthWindow.close();
          }

          // Check response format
          if (response.destinations && response.oauth_data) {
            // New format (LinkedIn) - destinations available for selection
            // Don't show success toast yet - let the component handle destination selection
            toast.dismiss(`oauth-${platform}`);
            setIsConnecting(false);

            if (options.onSuccess) {
              options.onSuccess(response);
            }
          } else if (response.success && response.message) {
            // Old format (Facebook) - auto-connected
            toast.success(response.message, { id: `oauth-${platform}` });
            setIsConnecting(false);

            if (options.onSuccess) {
              options.onSuccess(response);
            }
          } else {
            // Unknown format
            toast.error('Unexpected response format', { id: `oauth-${platform}` });
            setIsConnecting(false);
          }

        } catch (err) {
          const error = err instanceof Error ? err : new Error('Failed to complete OAuth flow');
          setError(error);
          setIsConnecting(false);
          toast.error(error.message, { id: `oauth-${platform}` });

          if (options.onError) {
            options.onError(error);
          }
        }
      }
    };

    // Listen for postMessage from OAuth callback window
    window.addEventListener('message', handleMessage);

    return () => {
      window.removeEventListener('message', handleMessage);
    };
  }, [oauthWindow, options]);

  /**
   * Check if OAuth window was closed without completing
   */
  useEffect(() => {
    if (!oauthWindow || oauthWindow.closed) {
      return;
    }

    const checkInterval = setInterval(() => {
      if (oauthWindow.closed) {
        const platform = sessionStorage.getItem('oauth_platform');

        // Only show cancellation message if we're still connecting AND OAuth didn't complete
        if (isConnecting && !oauthCompleted) {
          toast.dismiss(`oauth-${platform}`);
          toast.error('OAuth connection cancelled');
          setIsConnecting(false);

          // Clean up
          if (platform) {
            sessionStorage.removeItem(`oauth_state_${platform}`);
          }
          sessionStorage.removeItem('oauth_platform');
        }

        clearInterval(checkInterval);
      }
    }, 500);

    return () => clearInterval(checkInterval);
  }, [oauthWindow, isConnecting, oauthCompleted]);

  return {
    initiateOAuth,
    isConnecting,
    error,
  };
}
