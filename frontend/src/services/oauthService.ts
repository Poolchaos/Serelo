/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * OAuth Service
 * Handles OAuth 2.0 authentication flows with Google and GitHub
 * Implements PKCE (Proof Key for Code Exchange) for enhanced security
 */

import { httpClient } from './httpClient';
import { auditLogger } from './auditLogger';

export type OAuthProvider = 'google' | 'github';

export interface OAuthLoginResponse {
  authorization_url: string;
  state: string;
}

export interface OAuthCallbackParams {
  code: string;
  state: string;
}

export interface OAuthCallbackResponse {
  access_token: string;
  token_type: string;
  expires_in?: number;
  user: OAuthUser;
  scenario: 'new_user' | 'existing_user_linked' | 'existing_user_logged_in' | 'account_conflict' | 'link_to_authenticated';
  message: string;
}

export interface OAuthUser {
  id: string;
  email: string;
  first_name?: string;
  last_name?: string;
  is_verified: boolean;
  created_at: string;
  social_connections?: SocialConnection[];
}

export interface SocialConnection {
  provider: OAuthProvider;
  provider_user_id: string;
  email: string;
  connected_at: string;
}

export interface OAuthError {
  error: string;
  error_description?: string;
  provider: OAuthProvider;
}

class OAuthService {
  /**
   * Initiate OAuth login flow
   * Redirects to OAuth provider authorization page
   * @param provider OAuth provider (google or github)
   */
  initiateLogin(provider: OAuthProvider): void {
    auditLogger.logAuthEvent(
      'oauth_login_initiated',
      `OAuth login initiated for provider: ${provider}`,
      { provider, loginMethod: 'oauth' }
    );

    // Direct navigation to backend OAuth endpoint
    // Backend will redirect to OAuth provider (302)
    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
    window.location.href = `${apiUrl}/api/v1/auth/oauth/${provider}`;
  }

  /**
   * Link OAuth provider to existing authenticated account
   * User must be already logged in
   * @param provider OAuth provider to link
   */
  linkAccount(provider: OAuthProvider): void {
    auditLogger.logAuthEvent(
      'oauth_link_initiated',
      `OAuth account linking initiated for provider: ${provider}`,
      { provider }
    );

    // Direct navigation to backend OAuth endpoint with linking parameter
    // Backend will redirect to OAuth provider (302)
    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
    window.location.href = `${apiUrl}/api/v1/auth/oauth/${provider}?linking=true`;
  }

  /**
   * Unlink OAuth provider from account
   * @param provider OAuth provider to unlink
   * @returns Promise that resolves with success message
   */
  async unlinkAccount(provider: OAuthProvider): Promise<{ message: string }> {
    try {
      auditLogger.logAuthEvent(
        'oauth_unlink_initiated',
        `OAuth account unlinking initiated for provider: ${provider}`,
        { provider }
      );

      const response = await httpClient.delete<{ message: string }>(
        `/api/v1/auth/oauth/${provider}/unlink`
      );

      auditLogger.logAuthEvent(
        'oauth_unlink_success',
        `OAuth account unlinked successfully for provider: ${provider}`,
        { provider }
      );

      return response.data;
    } catch (error) {
      auditLogger.logAuthEvent(
        'oauth_unlink_failed',
        `OAuth account unlinking failed for provider: ${provider}`,
        {
          provider,
          failureReason: error instanceof Error ? error.message : 'Unknown error',
        },
        'error'
      );
      throw error;
    }
  }

  /**
   * Get display name for provider
   */
  getProviderDisplayName(provider: OAuthProvider): string {
    const names: Record<OAuthProvider, string> = {
      google: 'Google',
      github: 'GitHub',
    };
    return names[provider];
  }

  /**
   * Check if user has linked a specific provider
   */
  isProviderLinked(provider: OAuthProvider, connections?: SocialConnection[]): boolean {
    if (!connections) return false;
    return connections.some((conn) => conn.provider === provider);
  }
}

// Export singleton instance
export const oauthService = new OAuthService();
