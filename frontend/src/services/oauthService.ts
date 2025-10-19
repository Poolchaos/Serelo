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
  private popupWindow: Window | null = null;
  private popupCheckInterval: number | null = null;

  /**
   * Initiate OAuth login flow
   * Opens authorization URL in a popup window
   * @param provider OAuth provider (google or github)
   * @returns Promise that resolves with OAuth callback response
   */
  async initiateLogin(provider: OAuthProvider): Promise<OAuthCallbackResponse> {
    try {
      auditLogger.logAuthEvent(
        'oauth_login_initiated',
        `OAuth login initiated for provider: ${provider}`,
        { provider, loginMethod: 'oauth' }
      );

      // Get authorization URL from backend
      const authUrl = await this.getAuthorizationUrl(provider);

      // Open popup and wait for callback
      const callbackData = await this.openOAuthPopup(authUrl, provider);

      // Exchange code for tokens
      const response = await this.handleCallback(provider, callbackData);

      auditLogger.logAuthEvent(
        'oauth_login_success',
        `OAuth login successful for provider: ${provider}`,
        {
          provider,
          scenario: response.scenario,
          loginMethod: 'oauth'
        }
      );

      return response;
    } catch (error) {
      auditLogger.logAuthEvent(
        'oauth_login_failed',
        `OAuth login failed for provider: ${provider}`,
        {
          provider,
          failureReason: error instanceof Error ? error.message : 'Unknown error',
          loginMethod: 'oauth'
        },
        'error'
      );
      throw error;
    }
  }

  /**
   * Get OAuth authorization URL from backend
   * Backend generates state token and PKCE challenge
   * @param provider OAuth provider
   * @param linking Whether this is for account linking (default: false)
   */
  private async getAuthorizationUrl(provider: OAuthProvider, linking: boolean = false): Promise<string> {
    try {
      const response = await httpClient.get<OAuthLoginResponse>(
        `/api/v1/auth/oauth/${provider}`,
        {
          params: {
            response_type: 'json',
            ...(linking && { linking: 'true' })
          }
        }
      );

      if (!response.data.authorization_url) {
        throw new Error('No authorization URL received from server');
      }

      return response.data.authorization_url;
    } catch (error) {
      console.error(`[OAuth] Failed to get authorization URL for ${provider}:`, error);
      throw new Error(`Failed to initialize ${provider} ${linking ? 'linking' : 'login'}. Please try again.`);
    }
  }

  /**
   * Open OAuth popup window and wait for callback
   * @param authUrl Authorization URL to open
   * @param provider OAuth provider
   * @returns Promise that resolves with callback parameters
   */
  private openOAuthPopup(
    authUrl: string,
    provider: OAuthProvider
  ): Promise<OAuthCallbackParams> {
    return new Promise((resolve, reject) => {
      // Calculate popup dimensions (centered on screen)
      const width = 600;
      const height = 700;
      const left = window.screenX + (window.outerWidth - width) / 2;
      const top = window.screenY + (window.outerHeight - height) / 2;

      // Open popup window
      this.popupWindow = window.open(
        authUrl,
        `oauth_${provider}`,
        `width=${width},height=${height},left=${left},top=${top},toolbar=no,location=no,status=no,menubar=no,scrollbars=yes,resizable=yes`
      );

      if (!this.popupWindow) {
        reject(new Error('Failed to open popup window. Please check your popup blocker settings.'));
        return;
      }

      // Check if popup was closed manually
      this.popupCheckInterval = window.setInterval(() => {
        if (this.popupWindow && this.popupWindow.closed) {
          this.cleanup();
          reject(new Error('Authentication cancelled. Please try again.'));
        }
      }, 500);

      // Listen for OAuth callback message
      const messageHandler = (event: MessageEvent) => {
        // Verify origin for security
        if (event.origin !== window.location.origin) {
          console.warn('[OAuth] Ignoring message from untrusted origin:', event.origin);
          return;
        }

        const { type, platform, code, state, error, error_description } = event.data;

        // Only handle messages for our OAuth flow
        if (type === 'oauth-callback' && platform === provider) {
          this.cleanup();
          window.removeEventListener('message', messageHandler);

          if (code && state) {
            resolve({ code, state });
          } else {
            reject(new Error('Missing authorization code or state parameter'));
          }
        } else if (type === 'oauth-error' && platform === provider) {
          this.cleanup();
          window.removeEventListener('message', messageHandler);

          const errorMessage = error_description || error || 'Authentication failed';
          reject(new Error(errorMessage));
        }
      };

      window.addEventListener('message', messageHandler);

      // Timeout after 5 minutes
      setTimeout(() => {
        if (this.popupWindow && !this.popupWindow.closed) {
          this.cleanup();
          window.removeEventListener('message', messageHandler);
          reject(new Error('Authentication timed out. Please try again.'));
        }
      }, 5 * 60 * 1000);
    });
  }

  /**
   * Exchange authorization code for access token
   * @param provider OAuth provider
   * @param params OAuth callback parameters (code and state)
   * @returns OAuth callback response with tokens and user data
   */
  private async handleCallback(
    provider: OAuthProvider,
    params: OAuthCallbackParams
  ): Promise<OAuthCallbackResponse> {
    try {
      const response = await httpClient.get<OAuthCallbackResponse>(
        `/api/v1/auth/oauth/${provider}/callback`,
        {
          params: {
            code: params.code,
            state: params.state,
          },
        }
      );

      // Store access token (refresh token is in HttpOnly cookie)
      if (response.data.access_token) {
        localStorage.setItem('access_token', response.data.access_token);
      }

      return response.data;
    } catch (error) {
      console.error(`[OAuth] Callback failed for ${provider}:`, error);

      // Provide user-friendly error messages
      if (error instanceof Error) {
        if (error.message.includes('account_conflict')) {
          throw new Error(
            'This email is already registered with a password. Please login with your password first to link your social account.'
          );
        } else if (error.message.includes('state')) {
          throw new Error('Security validation failed. Please try again.');
        }
      }

      throw new Error(`Failed to complete ${provider} authentication. Please try again.`);
    }
  }

  /**
   * Link OAuth provider to existing authenticated account
   * User must be already logged in
   * @param provider OAuth provider to link
   * @returns Promise that resolves with success message
   */
  async linkAccount(provider: OAuthProvider): Promise<{ message: string; connection: SocialConnection }> {
    try {
      auditLogger.logAuthEvent(
        'oauth_link_initiated',
        `OAuth account linking initiated for provider: ${provider}`,
        { provider }
      );

      // Get authorization URL for linking (linking=true)
      const authUrl = await this.getAuthorizationUrl(provider, true);

      // Open popup and wait for callback
      const callbackData = await this.openOAuthPopup(authUrl, provider);

      // Exchange code for linking
      const response = await httpClient.get<{ message: string; connection: SocialConnection }>(
        `/api/v1/auth/oauth/${provider}/callback`,
        {
          params: {
            code: callbackData.code,
            state: callbackData.state,
          },
        }
      );

      auditLogger.logAuthEvent(
        'oauth_link_success',
        `OAuth account linked successfully for provider: ${provider}`,
        { provider }
      );

      return response.data;
    } catch (error) {
      auditLogger.logAuthEvent(
        'oauth_link_failed',
        `OAuth account linking failed for provider: ${provider}`,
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
   * Cleanup popup window and interval
   */
  private cleanup(): void {
    if (this.popupWindow && !this.popupWindow.closed) {
      this.popupWindow.close();
    }
    this.popupWindow = null;

    if (this.popupCheckInterval) {
      clearInterval(this.popupCheckInterval);
      this.popupCheckInterval = null;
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
