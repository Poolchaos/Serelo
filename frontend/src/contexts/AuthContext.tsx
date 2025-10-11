/**
 * Authentication Context and Provider
 * Manages global authentication state with automatic token refresh
 */
import React, { createContext, useState, useEffect, useCallback } from 'react';
import { authService } from '../services/authService';
import { httpClient, HttpError } from '../services/httpClient';

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  is_verified: boolean;
  plan: string;
  created_at: string;
}

export interface AuthContextType {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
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
      setToken(response.access_token);

      // The token response should include user data based on our updated schema
      if ('user' in response) {
        setUser((response as { access_token: string; user: User }).user);
      } else {
        // Fetch user data separately if not included
        await refetchUser();
      }
    } catch (error) {
      setToken(null);
      setUser(null);
      throw error;
    } finally {
      setIsLoading(false);
    }
  }, [refetchUser]);

  // Initialize auth state on mount
  useEffect(() => {
    const initializeAuth = async () => {
      const existingToken = authService.getAccessToken();
      if (existingToken) {
        setToken(existingToken);
        // Will trigger user fetch via useEffect below
      } else {
        // Try to refresh token on app start
        try {
          const refreshSuccess = await authService.refreshAccessToken();
          if (refreshSuccess) {
            const newToken = authService.getAccessToken();
            setToken(newToken);
          }
        } catch (error) {
          console.log('No valid refresh token found');
        }
      }
      setIsLoading(false);
    };

    initializeAuth();
  }, []);

  // Fetch user when token changes
  useEffect(() => {
    if (token && !user) {
      refetchUser();
    }
  }, [token, user, refetchUser]);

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