/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { Navigate } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';

interface PublicRouteProps {
  children: React.ReactNode;
}

/**
 * PublicRoute component for login/register pages
 * Redirects to dashboard if already authenticated
 */
export function PublicRoute({ children }: PublicRouteProps) {
  const { isAuthenticated, isLoading } = useAuth();

  // Don't show loading state - let children render and handle their own loading
  // But still wait for initial auth check to complete before redirecting
  // This allows error messages to display after failed login attempts

  if (!isLoading && isAuthenticated) {
    // Only redirect after loading is complete and user is authenticated
    return <Navigate to="/dashboard" replace />;
  }

  // Always render children - they handle their own loading states
  return <>{children}</>;
}
