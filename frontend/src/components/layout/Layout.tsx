/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Main Application Layout Component
 * Provides consistent layout structure with header, breadcrumbs, and content area
 */
import { ReactNode, useEffect, useState } from 'react';
import { Header } from './Header';
import { Footer } from './Footer';
import { Breadcrumb } from '../common/Breadcrumb';
import { BackToTopButton } from '../common/BackToTopButton';
import { StatusBanner } from '../StatusBanner';
import { AlertTriangle, X } from 'lucide-react';
import { userService } from '../../services/userService';
import { Link } from 'react-router-dom';
import { logger } from '../../utils/logger';

const log = logger.child({ component: 'Layout' });

interface LayoutProps {
  children: ReactNode;
  className?: string;
  showBreadcrumbs?: boolean;
  customBreadcrumbs?: Array<{
    label: string;
    path?: string;
    current?: boolean;
  }>;
}

export function Layout({
  children,
  className = '',
  showBreadcrumbs = true,
  customBreadcrumbs
}: LayoutProps) {
  const [userStatus, setUserStatus] = useState<{
    status?: string;
    deletionScheduledAt?: string;
    deletionRequestedAt?: string;
  } | null>(null);
  const [showBanner, setShowBanner] = useState(true);

  useEffect(() => {
    // Load user profile to check deletion status
    const checkDeletionStatus = async () => {
      try {
        const profile = await userService.getProfile();
        if (profile.status === 'pending_deletion') {
          setUserStatus({
            status: profile.status,
            deletionScheduledAt: profile.deletionScheduledAt || profile.deletion_scheduled_at,
            deletionRequestedAt: profile.deletionRequestedAt || profile.deletion_requested_at,
          });
        }
      } catch (error) {
        // User not logged in or error fetching profile
        log.debug('Could not fetch user profile for deletion status', { error });
      }
    };

    checkDeletionStatus();
  }, []);

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />

      {/* System Status Banner - Shows when services are degraded */}
      <StatusBanner />

      {/* Global Account Deletion Warning Banner */}
      {userStatus?.status === 'pending_deletion' && userStatus.deletionScheduledAt && showBanner && (
        <div className="bg-red-600 text-white">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-3">
                <AlertTriangle className="h-5 w-5 flex-shrink-0" />
                <div className="flex-1">
                  <p className="font-semibold">
                    Your account is scheduled for permanent deletion on{' '}
                    {new Date(userStatus.deletionScheduledAt).toLocaleDateString('en-US', {
                      year: 'numeric',
                      month: 'long',
                      day: 'numeric',
                    })}
                  </p>
                  <p className="text-sm text-red-100 mt-1">
                    All your data will be permanently deleted. You can still{' '}
                    <Link to="/profile" className="underline font-semibold hover:text-white">
                      cancel this request
                    </Link>{' '}
                    before the deletion date.
                  </p>
                </div>
              </div>
              <button
                onClick={() => setShowBanner(false)}
                className="ml-4 text-white hover:text-red-100 flex-shrink-0"
                aria-label="Dismiss banner"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
          </div>
        </div>
      )}

      {showBreadcrumbs && (
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <Breadcrumb customItems={customBreadcrumbs} />
        </div>
      )}

      <main className={`max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 ${showBreadcrumbs ? 'pb-8' : 'py-8'} ${className}`}>
        {children}
      </main>

      <Footer />

      <BackToTopButton />
    </div>
  );
}