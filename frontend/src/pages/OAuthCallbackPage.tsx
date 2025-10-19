/**
 * OAuth Callback Page
 * Handles OAuth redirects from social media platforms
 * Posts message to parent window and closes itself
 */

import { useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Loader2 } from 'lucide-react';

export function OAuthCallbackPage() {
  const [searchParams] = useSearchParams();

  useEffect(() => {
    console.log('[OAuth Callback] Page loaded');
    console.log('[OAuth Callback] Current URL:', window.location.href);
    console.log('[OAuth Callback] Pathname:', window.location.pathname);

    // Get OAuth parameters from URL
    const code = searchParams.get('code');
    const state = searchParams.get('state');
    const error = searchParams.get('error');
    const errorDescription = searchParams.get('error_description');

    console.log('[OAuth Callback] Parameters:', { code, state, error, errorDescription });

    // Get platform from path (e.g., /auth/facebook/callback)
    const pathParts = window.location.pathname.split('/');
    const platform = pathParts[pathParts.length - 2]; // Second to last segment

    console.log('[OAuth Callback] Detected platform:', platform);
    console.log('[OAuth Callback] Has opener:', !!window.opener);

    if (error) {
      // OAuth error occurred
      if (window.opener) {
        window.opener.postMessage(
          {
            type: 'oauth-error',
            platform,
            error,
            error_description: errorDescription,
          },
          window.location.origin
        );
      }
      window.close();
      return;
    }

    if (code && state) {
      // OAuth success - send data to parent window
      if (window.opener) {
        window.opener.postMessage(
          {
            type: 'oauth-callback',
            platform,
            code,
            state,
          },
          window.location.origin
        );
      }

      // Close popup after sending message
      setTimeout(() => {
        window.close();
      }, 500);
    } else {
      // Missing required parameters
      console.error('Missing OAuth parameters:', { code, state });

      if (window.opener) {
        window.opener.postMessage(
          {
            type: 'oauth-error',
            platform,
            error: 'missing_parameters',
            error_description: 'Authorization code or state parameter missing',
          },
          window.location.origin
        );
      }

      window.close();
    }
  }, [searchParams]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="text-center">
        <Loader2 className="w-12 h-12 animate-spin text-blue-600 mx-auto mb-4" />
        <h2 className="text-xl font-semibold text-gray-900 mb-2">
          Completing connection...
        </h2>
        <p className="text-gray-600">
          This window will close automatically.
        </p>
      </div>
    </div>
  );
}
