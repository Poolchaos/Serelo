/**
 * OAuth Callback Page
 * Handles OAuth redirects from authentication providers (Google, GitHub)
 * Exchanges authorization code for tokens and completes authentication
 */

import { useEffect, useState } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { Loader2, AlertCircle } from 'lucide-react';
import { httpClient } from '../services/httpClient';
import { AuthContext } from '../contexts/AuthContext';
import { OAuthCallbackResponse } from '../services/oauthService';
import toast from 'react-hot-toast';
import { useContext } from 'react';

export function OAuthCallbackPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const authContext = useContext(AuthContext);
  const [error, setError] = useState<string | null>(null);

  if (!authContext) {
    throw new Error('OAuthCallbackPage must be used within an AuthProvider');
  }

  const { setToken, setUser } = authContext;

  useEffect(() => {
    const handleCallback = async () => {
      console.log('[OAuth Callback] Page loaded');
      console.log('[OAuth Callback] Current URL:', window.location.href);

      // Get OAuth parameters from URL
      const code = searchParams.get('code');
      const state = searchParams.get('state');
      const errorParam = searchParams.get('error');
      const errorDescription = searchParams.get('error_description');

      // Get platform from path: /auth/google/callback → google
      const pathParts = window.location.pathname.split('/');
      const platform = pathParts[2]; // /auth/:platform/callback

      console.log('[OAuth Callback] Platform:', platform);
      console.log('[OAuth Callback] Parameters:', { code, state, errorParam });

      if (errorParam) {
        // OAuth error occurred
        console.error('[OAuth Callback] OAuth error:', errorParam, errorDescription);
        setError(errorDescription || errorParam);
        toast.error(`Authentication failed: ${errorDescription || errorParam}`);
        setTimeout(() => navigate('/login'), 3000);
        return;
      }

      if (!code || !state) {
        // Missing required parameters
        console.error('[OAuth Callback] Missing OAuth parameters');
        setError('Missing authorization code or state parameter');
        toast.error('Authentication failed. Please try again.');
        setTimeout(() => navigate('/login'), 3000);
        return;
      }

      try {
        // Exchange code for tokens
        console.log('[OAuth Callback] Exchanging code for tokens...');
        const response = await httpClient.get<OAuthCallbackResponse>(`/api/v1/auth/oauth/${platform}/callback`, {
          params: { code, state }
        });

        console.log('[OAuth Callback] Success! Response:', response.data);

        // Store access token
        if (response.data.access_token) {
          localStorage.setItem('access_token', response.data.access_token);
          setToken(response.data.access_token);
        }

        // Set user data
        if (response.data.user) {
          setUser({
            id: response.data.user.id,
            email: response.data.user.email,
            first_name: response.data.user.first_name || '',
            last_name: response.data.user.last_name || '',
            is_verified: response.data.user.is_verified,
            plan: 'free',
            created_at: response.data.user.created_at,
            social_connections: response.data.user.social_connections,
          });
        }

        // Show success message based on scenario
        if (response.data.scenario === 'new_user') {
          toast.success('Welcome to Serelo! Your account has been created.');
        } else if (response.data.scenario === 'existing_user_linked') {
          toast.success('Account linked successfully!');
        } else {
          toast.success('Welcome back!');
        }

        // Redirect to dashboard
        navigate('/dashboard');
      } catch (err) {
        console.error('[OAuth Callback] Error:', err);
        const errorMessage = err instanceof Error ? err.message : 'Authentication failed';
        setError(errorMessage);
        toast.error(errorMessage);
        setTimeout(() => navigate('/login'), 3000);
      }
    };

    handleCallback();
  }, [searchParams, navigate, setToken, setUser]);

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100">
        <div className="text-center max-w-md mx-auto px-4">
          <AlertCircle className="w-16 h-16 text-red-600 mx-auto mb-4" aria-hidden="true" />
          <h2 className="text-xl font-semibold text-gray-900 mb-2">
            Authentication Failed
          </h2>
          <p className="text-gray-600 mb-4">{error}</p>
          <p className="text-sm text-gray-500">
            Redirecting to login page...
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="text-center">
        <Loader2 className="w-16 h-16 animate-spin text-blue-600 mx-auto mb-4" aria-hidden="true" />
        <h2 className="text-xl font-semibold text-gray-900 mb-2">
          Completing authentication...
        </h2>
        <p className="text-gray-600">
          Please wait while we sign you in.
        </p>
      </div>
    </div>
  );
}
