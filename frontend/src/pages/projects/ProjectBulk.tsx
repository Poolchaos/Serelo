/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useOutletContext, useParams, Navigate, Link } from 'react-router-dom';
import { useUserPlan } from '../../hooks/useUserPlan';
import { BulkGenerationComponent } from '../../components/BulkGenerationComponent';
import { ProjectContextType } from './ProjectLayout';
import { CreditCard, Zap, AlertTriangle, Loader2, CheckCircle } from 'lucide-react';
import { logger } from '../../utils/logger';

const log = logger.child({ component: 'ProjectBulk' });

/**
 * ProjectBulk Component
 *
 * Bulk CSV generation page (nested in ProjectLayout).
 * Requires Starter or Pro plan AND active (non-cancelled) subscription.
 * Route: /projects/:id/bulk
 */
export function ProjectBulk() {
  const { projectId } = useParams<{ projectId: string }>();
  useOutletContext<ProjectContextType>(); // Access shared project context
  const { subscription, isLoading } = useUserPlan();

  // Check if user has access to bulk generation (Starter+)
  const hasPaidPlan = subscription && ['starter', 'pro', 'business', 'enterprise'].includes(subscription.plan_type);
  const isCancelled = subscription?.status === 'cancelled';
  const hasAccess = hasPaidPlan && !isCancelled;
  const currentPlan = subscription?.plan_type || 'free';

  // Show loading state while checking subscription
  if (isLoading) {
    return (
      <div className="max-w-4xl mx-auto">
        <div className="card">
          <div className="flex items-center justify-center py-12">
            <div className="text-center">
              <Loader2 className="w-8 h-8 animate-spin text-blue-600 mx-auto mb-4" />
              <p className="text-gray-600">Checking subscription...</p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Calculate days until downgrade for cancelled subscriptions
  const calculateDaysUntilDowngrade = () => {
    if (!subscription?.next_billing_date) return null;
    const now = new Date();
    const downgradeDate = new Date(subscription.next_billing_date);
    const diffTime = downgradeDate.getTime() - now.getTime();
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    return diffDays > 0 ? diffDays : 0;
  };

  const daysUntilDowngrade = isCancelled ? calculateDaysUntilDowngrade() : null;

  // If cancelled subscription with paid plan, show warning
  if (hasPaidPlan && isCancelled) {
    return (
      <div className="max-w-4xl mx-auto">
        <div className="card border-2 border-yellow-300 bg-gradient-to-br from-yellow-50 to-orange-50">
          {/* Warning Icon */}
          <div className="text-center mb-6">
            <div className="inline-flex items-center justify-center w-16 h-16 bg-yellow-100 rounded-full mb-4">
              <AlertTriangle className="w-8 h-8 text-yellow-600" />
            </div>
            <h2 className="text-2xl font-bold text-gray-900 mb-2">
              Subscription Ending - Bulk Generation Closing
            </h2>
            <p className="text-gray-600 max-w-2xl mx-auto">
              Your subscription is cancelled. Bulk generation access will end when your subscription expires.
            </p>
          </div>

          {/* Warning Notice */}
          <div className="bg-yellow-100 border-2 border-yellow-400 rounded-lg p-5 mb-6">
            <div className="flex items-start gap-3">
              <AlertTriangle className="w-6 h-6 text-yellow-700 mt-0.5 flex-shrink-0" />
              <div>
                <h3 className="font-semibold text-yellow-900 mb-2 text-lg">
                  Access Ends in {daysUntilDowngrade} {daysUntilDowngrade === 1 ? 'Day' : 'Days'}
                </h3>
                <p className="text-sm text-yellow-800 mb-3">
                  Your subscription ends on{' '}
                  <strong>
                    {subscription.next_billing_date
                      ? new Date(subscription.next_billing_date).toLocaleDateString('en-ZA', {
                          year: 'numeric',
                          month: 'long',
                          day: 'numeric',
                        })
                      : 'N/A'}
                  </strong>
                  . After this date, you'll lose access to:
                </p>
                <ul className="text-sm text-yellow-800 space-y-1 ml-4">
                  <li>• Bulk generation (CSV uploads)</li>
                  <li>• Higher post limits (will revert to 50 posts/month)</li>
                  <li>• Advanced AI features</li>
                </ul>
              </div>
            </div>
          </div>

          {/* Reactivation Benefits */}
          <div className="mb-6">
            <h3 className="font-semibold text-gray-900 mb-3">Reactivate to Keep:</h3>
            <ul className="space-y-2">
              <li className="flex items-start gap-2">
                <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                <span className="text-gray-700">Unlimited bulk generation batches</span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                <span className="text-gray-700">Your current word limit ({subscription.words_limit.toLocaleString()}/month)</span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                <span className="text-gray-700">All premium AI features</span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                <span className="text-gray-700">No interruption to your workflow</span>
              </li>
            </ul>
          </div>

          {/* CTA Buttons */}
          <div className="flex gap-3 justify-center">
            <Link to="/billing" className="btn btn-primary flex items-center gap-2">
              <CreditCard className="w-4 h-4" />
              Reactivate Subscription
            </Link>
            <Link to={`/projects/${projectId}`} className="btn btn-secondary">
              Back to Overview
            </Link>
          </div>
        </div>
      </div>
    );
  }

  // If free plan, show upgrade prompt
  if (!hasAccess) {

    return (
      <div className="max-w-4xl mx-auto">
        <div className="card border-2 border-purple-200 bg-gradient-to-br from-purple-50 to-blue-50">
          {/* Lock Icon */}
          <div className="text-center mb-6">
            <div className="inline-flex items-center justify-center w-16 h-16 bg-purple-100 rounded-full mb-4">
              <Zap className="w-8 h-8 text-purple-600" />
            </div>
            <h2 className="text-2xl font-bold text-gray-900 mb-2">
              Bulk Generation - Pro Feature
            </h2>
            <p className="text-gray-600 max-w-2xl mx-auto">
              Generate multiple posts at once by uploading a CSV file. Save time and scale your content creation effortlessly.
            </p>
          </div>

          {/* Current Plan Notice */}
          <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 mb-6">
            <div className="flex items-start gap-3">
              <CreditCard className="w-5 h-5 text-yellow-600 mt-0.5 flex-shrink-0" />
              <div>
                <h3 className="font-semibold text-gray-900 mb-1">
                  Current Plan: <span className="capitalize">{currentPlan}</span>
                </h3>
                <p className="text-sm text-gray-700">
                  Bulk generation is available on Starter and Pro plans. Upgrade to unlock this feature.
                </p>
              </div>
            </div>
          </div>

          {/* Features Included */}
          <div className="mb-6">
            <h3 className="font-semibold text-gray-900 mb-3">What you'll get:</h3>
            <ul className="space-y-2">
              <li className="flex items-start gap-2">
                <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                <span className="text-gray-700">Upload CSV files with multiple topics and settings</span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                <span className="text-gray-700">Generate 10, 50, or 100+ posts in one batch</span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                <span className="text-gray-700">Customize voice, length, and instructions per post</span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                <span className="text-gray-700">Track progress with real-time batch monitoring</span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                <span className="text-gray-700">Export results in bulk (CSV, ZIP)</span>
              </li>
            </ul>
          </div>

          {/* Plan Options - REMOVED: Redirect to billing instead */}


          {/* CTA Buttons */}
          <div className="flex gap-3 justify-center">
            <Link
              to="/billing"
              className="btn btn-primary flex items-center gap-2"
            >
              <Zap className="w-4 h-4" />
              View Plans & Upgrade
            </Link>
            <Link
              to={`/projects/${projectId}`}
              className="btn btn-secondary"
            >
              Back to Overview
            </Link>
          </div>
        </div>
      </div>
    );
  }

  // User has access - show bulk generator
  if (!projectId) return <Navigate to="/dashboard" replace />;

  return (
    <div className="max-w-6xl mx-auto">
      <BulkGenerationComponent
        projectId={projectId}
        onJobCreated={(jobResponse) => {
          log.debug('Bulk job created', { jobResponse });
        }}
      />
    </div>
  );
}
