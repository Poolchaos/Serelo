/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { useAccessibility } from '../hooks/useAccessibility';
import { AccessibleButton } from './AccessibleButton';
import { AccessibleSkipLink } from './AccessibleButton';
import { Home, Folder, Sparkles, CreditCard, User, Info, CheckCircle, AlertTriangle, XCircle } from 'lucide-react';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'AppLayout' });

export interface AppLayoutProps {
  children: React.ReactNode;
}

export const AppLayout: React.FC<AppLayoutProps> = ({ children }) => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const { announcePageChange } = useAccessibility();

  // Announce page changes for screen readers
  React.useEffect(() => {
    const pageName = getPageName(location.pathname);
    if (pageName) {
      announcePageChange(pageName);
    }
  }, [location.pathname, announcePageChange]);

  const getPageName = (pathname: string): string => {
    const routes: Record<string, string> = {
      '/dashboard': 'Dashboard',
      '/projects': 'Projects',
      '/generate': 'Generate Content',
      '/billing': 'Billing',
      '/profile': 'Profile',
    };

    // Handle dynamic routes
    if (pathname.includes('/projects/') && pathname.includes('/bulk')) {
      return 'Bulk Generation';
    }
    if (pathname.includes('/projects/') && !pathname.includes('/bulk')) {
      return 'Project Details';
    }
    if (pathname.includes('/posts/')) {
      return 'Post Details';
    }

    return routes[pathname] || 'Page';
  };

  const navigationItems = [
    { href: '/dashboard', label: 'Dashboard', icon: Home },
    { href: '/projects', label: 'Projects', icon: Folder },
    { href: '/generate', label: 'Generate', icon: Sparkles },
    { href: '/billing', label: 'Billing', icon: CreditCard },
    { href: '/profile', label: 'Profile', icon: User },
  ];

  const handleLogout = async () => {
    try {
      await logout();
    } catch (error) {
      log.error('Logout failed', { error });
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Skip Links */}
      <AccessibleSkipLink href="#main-content">
        Skip to main content
      </AccessibleSkipLink>
      <AccessibleSkipLink href="#navigation">
        Skip to navigation
      </AccessibleSkipLink>

      {/* Header */}
      <header role="banner" className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            {/* Logo */}
            <div className="flex items-center">
              <Link
                to="/dashboard"
                className="
                  flex items-center gap-2
                  text-xl font-bold text-teal-700 hover:text-teal-800
                  focus:outline-none focus:ring-2 focus:ring-teal-500 rounded-md
                "
                aria-label="Serelo - Go to dashboard"
              >
                <img src="/images/logo.svg" alt="" className="h-8 w-8" aria-hidden="true" />
                Serelo
              </Link>
            </div>

            {/* User Info and Logout */}
            <div className="flex items-center space-x-4">
              {user && (
                <>
                  <span className="text-sm text-gray-700" aria-label={`Logged in as ${user.email}`}>
                    Welcome, {user.email}
                  </span>
                  <AccessibleButton
                    variant="outline"
                    size="sm"
                    onClick={handleLogout}
                    aria-label="Logout of your account"
                  >
                    Logout
                  </AccessibleButton>
                </>
              )}
            </div>
          </div>
        </div>
      </header>

      <div className="flex">
        {/* Sidebar Navigation */}
        <nav
          id="navigation"
          role="navigation"
          aria-label="Main navigation"
          className="w-64 bg-white shadow-sm border-r border-gray-200 min-h-[calc(100vh-4rem)]"
        >
          <div className="p-4">
            <ul className="space-y-2" role="list">
              {navigationItems.map((item) => {
                const isActive = location.pathname === item.href ||
                  (item.href === '/projects' && location.pathname.startsWith('/projects'));

                return (
                  <li key={item.href}>
                    <Link
                      to={item.href}
                      className={`
                        flex items-center px-3 py-2 rounded-md text-sm font-medium
                        transition-colors duration-200
                        focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2
                        ${isActive
                          ? 'bg-blue-100 text-blue-700 border-l-4 border-blue-600'
                          : 'text-gray-700 hover:bg-gray-100 hover:text-gray-900'
                        }
                      `}
                      aria-current={isActive ? 'page' : undefined}
                    >
                      <span className="mr-3" aria-hidden="true">
                        <item.icon className="h-5 w-5" />
                      </span>
                      {item.label}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        </nav>

        {/* Main Content */}
        <main
          id="main-content"
          role="main"
          className="flex-1 p-6"
          tabIndex={-1}
        >
          <div className="max-w-7xl mx-auto">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
};

export interface PageHeaderProps {
  title: string;
  description?: string;
  actions?: React.ReactNode;
  breadcrumbs?: Array<{ label: string; href?: string }>;
}

export const PageHeader: React.FC<PageHeaderProps> = ({
  title,
  description,
  actions,
}) => {
  return (
    <div className="mb-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">
            {title}
          </h1>
          {description && (
            <p className="mt-1 text-sm text-gray-600">
              {description}
            </p>
          )}
        </div>
        {actions && (
          <div className="flex items-center space-x-3">
            {actions}
          </div>
        )}
      </div>
    </div>
  );
};

export interface StatusMessageProps {
  type: 'info' | 'success' | 'warning' | 'error';
  title: string;
  message?: string;
  onDismiss?: () => void;
}

export const StatusMessage: React.FC<StatusMessageProps> = ({
  type,
  title,
  message,
  onDismiss,
}) => {
  const typeConfig = {
    info: {
      bgColor: 'bg-blue-50',
      textColor: 'text-blue-800',
      borderColor: 'border-blue-200',
      icon: Info,
    },
    success: {
      bgColor: 'bg-green-50',
      textColor: 'text-green-800',
      borderColor: 'border-green-200',
      icon: CheckCircle,
    },
    warning: {
      bgColor: 'bg-yellow-50',
      textColor: 'text-yellow-800',
      borderColor: 'border-yellow-200',
      icon: AlertTriangle,
    },
    error: {
      bgColor: 'bg-red-50',
      textColor: 'text-red-800',
      borderColor: 'border-red-200',
      icon: XCircle,
    },
  };

  const config = typeConfig[type];

  return (
    <div
      className={`
        rounded-md border p-4 ${config.bgColor} ${config.borderColor}
      `}
      role={type === 'error' ? 'alert' : 'status'}
      aria-live={type === 'error' ? 'assertive' : 'polite'}
    >
      <div className="flex">
        <div className="flex-shrink-0">
          <span className="text-lg" aria-hidden="true">
            <config.icon className="h-5 w-5" />
          </span>
        </div>
        <div className="ml-3 flex-1">
          <h3 className={`text-sm font-medium ${config.textColor}`}>
            {title}
          </h3>
          {message && (
            <div className={`mt-2 text-sm ${config.textColor}`}>
              {message}
            </div>
          )}
        </div>
        {onDismiss && (
          <div className="ml-auto pl-3">
            <AccessibleButton
              variant="ghost"
              size="sm"
              onClick={onDismiss}
              aria-label={`Dismiss ${type} message`}
            >
              <span aria-hidden="true">×</span>
            </AccessibleButton>
          </div>
        )}
      </div>
    </div>
  );
};