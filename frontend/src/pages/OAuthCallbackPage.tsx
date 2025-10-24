/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * OAuth Callback Page
 * Handles OAuth redirects from:
 * 1. User authentication providers (Google, GitHub, Microsoft)
 * 2. Social media publishing platforms (Facebook, LinkedIn)
 */

import { useEffect, useState, useRef } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { Loader2, AlertCircle } from 'lucide-react';
import { httpClient } from '../services/httpClient';
import { AuthContext } from '../contexts/AuthContext';
import { OAuthCallbackResponse } from '../services/oauthService';
import { OAuthCallbackResponse as SocialOAuthResponse } from '../services/socialMediaService';
import toast from 'react-hot-toast';
import { useContext } from 'react';

export function OAuthCallbackPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const authContext = useContext(AuthContext);
  const [error, setError] = useState<string | null>(null);
  const hasProcessed = useRef(false);

  if (!authContext) {
    throw new Error('OAuthCallbackPage must be used within an AuthProvider');
  }

  const { setToken, setUser } = authContext;

  useEffect(() => {
    // Prevent duplicate processing (React StrictMode causes double-render)
    if (hasProcessed.current) {
      console.log('[OAuth Callback] Already processed, skipping duplicate call');
      return;
    }
    hasProcessed.current = true;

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

      // Determine OAuth flow type
      const isUserAuth = ['google', 'github', 'microsoft'].includes(platform.toLowerCase());
      const isSocialMedia = ['facebook', 'linkedin'].includes(platform.toLowerCase());

      if (errorParam) {
        // OAuth error occurred
        console.error('[OAuth Callback] OAuth error:', errorParam, errorDescription);
        setError(errorDescription || errorParam);
        toast.error(`Authentication failed: ${errorDescription || errorParam}`);
        setTimeout(() => navigate(isUserAuth ? '/login' : '/social-accounts'), 3000);
        return;
      }

      if (!code || !state) {
        // Missing required parameters
        console.error('[OAuth Callback] Missing OAuth parameters');
        setError('Missing authorization code or state parameter');
        toast.error('Authentication failed. Please try again.');
        setTimeout(() => navigate(isUserAuth ? '/login' : '/social-accounts'), 3000);
        return;
      }

      try {
        if (isUserAuth) {
          // ===== USER AUTHENTICATION FLOW (Google/GitHub/Microsoft) =====
          console.log('[OAuth Callback] User authentication flow');
          const response = await httpClient.get<OAuthCallbackResponse>(`/api/v1/auth/oauth/${platform}/callback`, {
            params: { code, state }
          });

          console.log('[OAuth Callback] Success! Response:', response.data);

          // Store access token
          if (response.data.access_token) {
            console.log('[OAuth Callback] Storing access token in localStorage');
            localStorage.setItem('access_token', response.data.access_token);
            setToken(response.data.access_token);
            console.log('[OAuth Callback] Access token set in context');
          }

          // Set user data
          if (response.data.user) {
            console.log('[OAuth Callback] Setting user data:', response.data.user);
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
            console.log('[OAuth Callback] User data set in context');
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
          console.log('[OAuth Callback] Navigating to /dashboard');
          navigate('/dashboard');

        } else if (isSocialMedia) {
          // ===== SOCIAL MEDIA PUBLISHING FLOW (Facebook/LinkedIn) =====
          console.log('[OAuth Callback] Social media publishing flow');
          const response = await httpClient.get<SocialOAuthResponse>(`/api/v1/social/auth/${platform}/callback`, {
            params: { code, state }
          });

          console.log('[OAuth Callback] Social media response:', response.data);

          // Handle different response formats
          if (response.data.success && response.data.accounts) {
            // Old format (Facebook auto-connect)
            toast.success(response.data.message || `Connected ${response.data.accounts.length} account(s)`);
            navigate('/social-accounts');
          } else if (response.data.destinations && response.data.oauth_data) {
            // New format (LinkedIn destination chooser)
            // Store data in sessionStorage for the SocialAccountsPage to pick up
            sessionStorage.setItem('oauth_destinations', JSON.stringify(response.data.destinations));
            sessionStorage.setItem('oauth_data', JSON.stringify(response.data.oauth_data));
            sessionStorage.setItem('oauth_platform', platform);
            toast.success('Please choose which account(s) to connect');
            navigate('/social-accounts');
          } else {
            throw new Error('Unexpected response format from social media OAuth');
          }

        } else {
          throw new Error(`Unsupported OAuth platform: ${platform}`);
        }

      } catch (err) {
        console.error('[OAuth Callback] Error:', err);
        const errorMessage = err instanceof Error ? err.message : 'Authentication failed';
        setError(errorMessage);
        toast.error(errorMessage);
        setTimeout(() => navigate(isUserAuth ? '/login' : '/social-accounts'), 3000);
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
