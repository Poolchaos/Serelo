/**
 * useOAuth Hook
 * Manages OAuth flow for social media platform connections
 */

import { useState, useEffect, useCallback } from 'react';
import { socialMediaService, SocialPlatform, OAuthCallbackResponse } from '../services/socialMediaService';
import toast from 'react-hot-toast';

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

  /**
   * Initiate OAuth flow for a platform
   */
  const initiateOAuth = useCallback(async (platform: SocialPlatform) => {
    try {
      setIsConnecting(true);
      setError(null);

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

        try {
          // Validate state parameter
          const storedState = sessionStorage.getItem(`oauth_state_${platform}`);
          if (!storedState || storedState !== state) {
            throw new Error('Invalid OAuth state. Please try connecting again.');
          }

          // Complete OAuth flow on backend
          const response = await socialMediaService.handleOAuthCallback(platform, code, state);

          // Clean up
          sessionStorage.removeItem(`oauth_state_${platform}`);
          sessionStorage.removeItem(`oauth_platform`);

          // Close popup if still open
          if (oauthWindow && !oauthWindow.closed) {
            oauthWindow.close();
          }

          // Success!
          toast.success(response.message, { id: `oauth-${platform}` });
          setIsConnecting(false);

          if (options.onSuccess) {
            options.onSuccess(response);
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

        // Only show cancellation message if we're still in connecting state
        if (isConnecting) {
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
  }, [oauthWindow, isConnecting]);

  return {
    initiateOAuth,
    isConnecting,
    error,
  };
}
