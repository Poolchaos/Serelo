/**
 * OAuth Callback Page
 * Handles OAuth redirects from authentication providers (Google, GitHub)
 * This page receives the authorization code and posts it back to the parent window
 * Used for both social media integration AND user authentication OAuth flows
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

    // Get platform from path
    // Supports both:
    // - /auth/google/callback (user authentication)
    // - /auth/facebook/callback (social media linking)
    const pathParts = window.location.pathname.split('/');
    const platform = pathParts[pathParts.length - 2]; // Second to last segment

    console.log('[OAuth Callback] Detected platform:', platform);
    console.log('[OAuth Callback] Has opener:', !!window.opener);

    if (error) {
      // OAuth error occurred
      console.error('[OAuth Callback] OAuth error:', error, errorDescription);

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

      // Close popup after short delay
      setTimeout(() => {
        window.close();
      }, 1000);
      return;
    }

    if (code && state) {
      // OAuth success - send data to parent window
      console.log('[OAuth Callback] Success! Posting message to parent...');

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
        console.log('[OAuth Callback] Closing window...');
        window.close();
      }, 500);
    } else {
      // Missing required parameters
      console.error('[OAuth Callback] Missing OAuth parameters:', { code, state });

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

      setTimeout(() => {
        window.close();
      }, 1000);
    }
  }, [searchParams]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="text-center">
        <Loader2 className="w-16 h-16 animate-spin text-blue-600 mx-auto mb-4" aria-hidden="true" />
        <h2 className="text-xl font-semibold text-gray-900 mb-2">
          Completing authentication...
        </h2>
        <p className="text-gray-600">
          This window will close automatically.
        </p>
      </div>
    </div>
  );
}
