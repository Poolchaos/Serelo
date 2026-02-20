/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Authentication Context and Provider
 * Manages global authentication state with automatic token refresh
 */
import React, { createContext, useState, useEffect, useCallback } from 'react';
import { authService } from '../services/authService';
import { oauthService, OAuthProvider } from '../services/oauthService';
import { httpClient, HttpError } from '../services/httpClient';
import { logger } from '../utils/logger';
import { setUserContext, clearUserContext } from '../services/sentry';
import { identifyUser, resetUser } from '../services/analytics';

const log = logger.child({ component: 'AuthContext' });

export interface SocialConnection {
  provider: OAuthProvider;
  provider_user_id: string;
  email: string;
  connected_at: string;
}

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  is_verified: boolean;
  plan: string;
  created_at: string;
  social_connections?: SocialConnection[];
}

export interface AuthContextType {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string, captchaToken?: string) => Promise<void>;
  loginWithOAuth: (provider: OAuthProvider) => void;
  logout: () => Promise<void>;
  refetchUser: () => Promise<void>;
  setToken: (token: string | null) => void;
  setUser: (user: User | null) => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export interface AuthProviderProps {
  children: React.ReactNode;
}

export function AuthProvider({ children }: AuthProviderProps) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const isAuthenticated = !!user && !!token;

  const logout = useCallback(async () => {
    try {
      await authService.logout();
    } catch (error) {
      log.error('Logout failed', { error });
    } finally {
      setToken(null);
      setUser(null);
      // Clear Sentry user context on logout
      clearUserContext();
      // Reset PostHog user on logout
      resetUser();
    }
  }, []);

  const refetchUser = useCallback(async () => {
    const currentToken = token || authService.getAccessToken();
    if (!currentToken) return;

    try {
      const response = await httpClient.get<User>('/api/v1/users/me');
      setUser(response.data);
    } catch (error) {
      log.error('Failed to fetch user profile', { error });

      if (error instanceof HttpError && error.status === 401) {
        // Token expired, logout user
        await logout();
      }
    }
  }, [token, logout]);

  const login = useCallback(async (email: string, password: string, captchaToken?: string) => {
    setIsLoading(true);
    try {
      const response = await authService.login({
        email,
        password,
        captcha_token: captchaToken
      });

      // Set token first
      const newToken = response.access_token;
      setToken(newToken);

      // The token response should include user data based on our updated schema
      if (response.user) {
        // Convert the authService User to our User type
        setUser({
          id: response.user.id,
          email: response.user.email,
          first_name: response.user.first_name || '',
          last_name: response.user.last_name || '',
          is_verified: response.user.is_verified || false,
          plan: 'free', // Default plan
          created_at: response.user.created_at || new Date().toISOString(),
        });
      } else {
        // Fetch user data separately if not included - use the new token directly
        try {
          const userResponse = await httpClient.get<User>('/api/v1/users/me');
          setUser(userResponse.data);
        } catch (fetchError) {
          log.error('Failed to fetch user after login', { error: fetchError });
          // Still throw so the login page knows there was an issue
          throw fetchError;
        }
      }
    } catch (error) {
      setToken(null);
      setUser(null);
      throw error;
    } finally {
      setIsLoading(false);
    }
  }, []);

  const loginWithOAuth = useCallback((provider: OAuthProvider): void => {
    // This will redirect to OAuth provider (synchronous navigation)
    oauthService.initiateLogin(provider);
    // User will be redirected immediately, code after this won't execute
  }, []);

  // Initialize auth state on mount
  useEffect(() => {
    const initializeAuth = async () => {
      // ALPHA-07: Use modern Performance Navigation Timing API instead of deprecated performance.navigation
      const navEntries = performance.getEntriesByType('navigation') as PerformanceNavigationTiming[];
      const isReload = navEntries.length > 0 ? navEntries[0].type === 'reload' : false;
      const pageLoadType = isReload ? 'reload' : 'initial load';

      log.info('Initializing auth state', {
        pageLoadType,
        timestamp: new Date().toISOString(),
        userAgent: navigator.userAgent
      });

      // Log initial token status
      authService.logTokenStatus();

      const existingToken = authService.getAccessToken();
      if (existingToken) {
        log.info('Found existing access token', {
          tokenLength: existingToken.length,
          isExpired: authService.isTokenExpired(0),
          timeUntilExpirationSeconds: authService.getTimeUntilExpiration()
        });

        setToken(existingToken);
        // Fetch user immediately if token exists
        try {
          const response = await httpClient.get<User>('/api/v1/users/me');
          setUser(response.data);
          log.info('User profile fetched successfully during initialization');
          // Only set loading to false after successful user fetch
          setIsLoading(false);
        } catch (error) {
          log.error('Failed to fetch user during initialization', { error });
          if (error instanceof HttpError && error.status === 401) {
            log.warn('Access token returned 401, attempting refresh');
            // Token expired, try refresh
            try {
              const refreshSuccess = await authService.refreshAccessToken();
              if (refreshSuccess) {
                log.info('Token refresh successful during initialization');
                const newToken = authService.getAccessToken();
                setToken(newToken);
                const userResponse = await httpClient.get<User>('/api/v1/users/me');
                setUser(userResponse.data);
                log.info('User profile fetched after refresh');
                setIsLoading(false);
              } else {
                log.warn('Token refresh returned false');
                setToken(null);
                setUser(null);
                setIsLoading(false);
              }
            } catch (refreshError) {
              log.info('Refresh token failed, user needs to login', { error: refreshError });
              setToken(null);
              setUser(null);
              setIsLoading(false);
            }
          } else {
            // Non-401 error, still set loading false
            setToken(null);
            setUser(null);
            setIsLoading(false);
          }
        }
      } else {
        log.info('No existing access token found, checking for refresh token');
        // Try to refresh token on app start
        try {
          const refreshSuccess = await authService.refreshAccessToken();
          if (refreshSuccess) {
            const newToken = authService.getAccessToken();
            setToken(newToken);
            const userResponse = await httpClient.get<User>('/api/v1/users/me');
            setUser(userResponse.data);
            setIsLoading(false);
          } else {
            setIsLoading(false);
          }
        } catch (error) {
          log.info('No valid refresh token found');
          setIsLoading(false);
        }
      }
    };

    initializeAuth();
  }, []);

  // Fetch user when token changes (for login flow)
  useEffect(() => {
    if (token && !user && !isLoading) {
      refetchUser();
    }
  }, [token, user, isLoading, refetchUser]);

  // Start automatic token refresh when authenticated
  useEffect(() => {
    if (token) {
      authService.startTokenRefresh();
    } else {
      authService.stopTokenRefresh();
    }

    return () => {
      authService.stopTokenRefresh();
    };
  }, [token]);

  // Handle tab visibility changes - refresh token when tab becomes visible
  useEffect(() => {
    const handleVisibilityChange = async () => {
      if (document.visibilityState === 'visible' && token) {
        log.info('Tab became visible, checking token validity');

        // Check if token is expired or about to expire (within 2 minutes)
        const timeUntilExpiration = authService.getTimeUntilExpiration();
        if (timeUntilExpiration !== null && timeUntilExpiration < 120) {
          log.info('Token expired or expiring soon, attempting refresh', {
            timeUntilExpiration
          });
          try {
            const success = await authService.refreshAccessToken();
            if (success) {
              const newToken = authService.getAccessToken();
              setToken(newToken);
              log.info('Token refreshed successfully after tab became visible');
            } else {
              log.warn('Token refresh failed after tab visibility');
              // Don't immediately logout - let user try again
            }
          } catch (error) {
            log.error('Token refresh error after tab visibility', { error });
          }
        }
      }
    };

    document.addEventListener('visibilitychange', handleVisibilityChange);
    return () => {
      document.removeEventListener('visibilitychange', handleVisibilityChange);
    };
  }, [token]);

  // Attach user context to Sentry when user changes
  useEffect(() => {
    if (user) {
      setUserContext(user.id, user.email, user.plan);
    } else {
      clearUserContext();
    }
  }, [user]);

  // Identify user in PostHog when user changes
  useEffect(() => {
    if (user) {
      identifyUser(user.id, {
        email: user.email,
        plan: user.plan,
        first_name: user.first_name,
        last_name: user.last_name,
        is_verified: user.is_verified,
        created_at: user.created_at,
      });
    }
  }, [user]);

  const value: AuthContextType = {
    user,
    token,
    isLoading,
    isAuthenticated,
    login,
    loginWithOAuth,
    logout,
    refetchUser,
    setToken,
    setUser,
  };

  return (
    <AuthContext.Provider value={value}>
      {isLoading ? (
        <div className="min-h-screen flex items-center justify-center bg-gray-50">
          <div className="text-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto mb-4"></div>
            <p className="text-gray-600">Loading...</p>
          </div>
        </div>
      ) : (
        children
      )}
    </AuthContext.Provider>
  );
}

export { AuthContext };