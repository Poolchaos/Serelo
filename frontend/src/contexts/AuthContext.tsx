/**
 * Authentication Context and Provider
 * Manages global authentication state with automatic token refresh
 */
import React, { createContext, useState, useEffect, useCallback } from 'react';
import { authService } from '../services/authService';
import { oauthService, OAuthCallbackResponse, OAuthProvider } from '../services/oauthService';
import { httpClient, HttpError } from '../services/httpClient';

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
  login: (email: string, password: string) => Promise<void>;
  loginWithOAuth: (provider: OAuthProvider) => Promise<OAuthCallbackResponse>;
  logout: () => Promise<void>;
  refetchUser: () => Promise<void>;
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
      console.error('Logout error:', error);
    } finally {
      setToken(null);
      setUser(null);
    }
  }, []);

  const refetchUser = useCallback(async () => {
    const currentToken = token || authService.getAccessToken();
    if (!currentToken) return;

    try {
      const response = await httpClient.get<User>('/api/v1/users/me');
      setUser(response.data);
    } catch (error) {
      console.error('Error fetching user:', error);

      if (error instanceof HttpError && error.status === 401) {
        // Token expired, logout user
        await logout();
      }
    }
  }, [token, logout]);

  const login = useCallback(async (email: string, password: string) => {
    setIsLoading(true);
    try {
      const response = await authService.login({ email, password });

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
          console.error('Error fetching user after login:', fetchError);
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

  const loginWithOAuth = useCallback(async (provider: OAuthProvider): Promise<OAuthCallbackResponse> => {
    setIsLoading(true);
    try {
      const response = await oauthService.initiateLogin(provider);

      // Set token first
      const newToken = response.access_token;
      setToken(newToken);

      // Set user data from OAuth response
      setUser({
        id: response.user.id,
        email: response.user.email,
        first_name: response.user.first_name || '',
        last_name: response.user.last_name || '',
        is_verified: response.user.is_verified,
        plan: 'free', // Default plan
        created_at: response.user.created_at,
        social_connections: response.user.social_connections,
      });

      return response;
    } catch (error) {
      setToken(null);
      setUser(null);
      throw error;
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Initialize auth state on mount
  useEffect(() => {
    const initializeAuth = async () => {
      const existingToken = authService.getAccessToken();
      if (existingToken) {
        setToken(existingToken);
        // Fetch user immediately if token exists
        try {
          const response = await httpClient.get<User>('/api/v1/users/me');
          setUser(response.data);
        } catch (error) {
          console.error('Error fetching user during init:', error);
          if (error instanceof HttpError && error.status === 401) {
            // Token expired, try refresh
            try {
              const refreshSuccess = await authService.refreshAccessToken();
              if (refreshSuccess) {
                const newToken = authService.getAccessToken();
                setToken(newToken);
                const userResponse = await httpClient.get<User>('/api/v1/users/me');
                setUser(userResponse.data);
              }
            } catch (refreshError) {
              console.log('Refresh token failed, user needs to login');
              setToken(null);
              setUser(null);
            }
          }
        }
      } else {
        // Try to refresh token on app start
        try {
          const refreshSuccess = await authService.refreshAccessToken();
          if (refreshSuccess) {
            const newToken = authService.getAccessToken();
            setToken(newToken);
            const userResponse = await httpClient.get<User>('/api/v1/users/me');
            setUser(userResponse.data);
          }
        } catch (error) {
          console.log('No valid refresh token found');
        }
      }
      setIsLoading(false);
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

  const value: AuthContextType = {
    user,
    token,
    isLoading,
    isAuthenticated,
    login,
    loginWithOAuth,
    logout,
    refetchUser,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

export { AuthContext };