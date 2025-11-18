/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { Navigate } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { Skeleton } from './common/Skeleton';

interface ProtectedRouteProps {
  children: React.ReactNode;
}

export function ProtectedRoute({ children }: ProtectedRouteProps) {
  const { isAuthenticated, isLoading, token } = useAuth();

  // Show loading indicator while checking auth status
  // This prevents the catch-all route from triggering during auth check
  // ALSO show loading if we have a token but user hasn't loaded yet (during rehydration)
  if (isLoading || (token && !isAuthenticated)) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="w-full max-w-md mx-auto px-4">
          {/* Auth checking skeleton */}
          <div className="bg-white rounded-lg shadow-md p-8 space-y-6">
            {/* Logo area */}
            <div className="flex justify-center mb-6">
              <Skeleton className="h-12 w-12 rounded-full" />
            </div>

            {/* Title */}
            <Skeleton className="h-8 w-48 mx-auto" />

            {/* Message */}
            <Skeleton className="h-4 w-32 mx-auto" />

            {/* Progress indicator */}
            <div className="flex justify-center pt-4">
              <Skeleton className="h-2 w-full max-w-xs rounded-full" />
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    // Redirect to login if not authenticated
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
}
