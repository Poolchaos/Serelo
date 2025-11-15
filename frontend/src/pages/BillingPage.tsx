/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Billing and Subscription Management Page
 * Handles plan selection, payment processing, and subscription management
 */
import { useState, useEffect } from 'react';
import { Layout } from '../components/layout/Layout';
import { useUserPlan } from '../hooks/useUserPlan';
import { httpClient } from '../services/httpClient';
import { toast } from 'react-hot-toast';
import { CancelSubscriptionModal } from '../components/billing/CancelSubscriptionModal';
import { Skeleton } from '../components/common/Skeleton';
import { userService } from '../services/userService';
import { AlertTriangle, ArrowRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Card } from '../components/common';
import { AccessibleButton } from '../components/AccessibleButton';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'BillingPage' });

interface PlanTier {
  id: string;
  name: string;
  price: number | null;
  currency: string;
  words_limit: number;
  words_limit_display: string;
  max_users_display: string;
  features: string[];
  popular?: boolean;
  contact_sales?: boolean;
}

interface ApiPlan {
  plan_type: string;
  name: string;
  price: string | null;
  currency: string;
  post_limit: number;  // API returns post_limit (which is actually word limit)
  post_limit_display: string;
  max_users: number;
  max_users_display: string;
  features: string[];
  is_popular?: boolean;
  contact_sales?: boolean;
}

export function BillingPage() {
  const { usage, subscription, refetch } = useUserPlan();
  const [isLoading, setIsLoading] = useState(false);
  const [isLoadingPlans, setIsLoadingPlans] = useState(true);
  const [plans, setPlans] = useState<PlanTier[]>([]);
  const [isCancelModalOpen, setIsCancelModalOpen] = useState(false);
  const [isPendingDeletion, setIsPendingDeletion] = useState(false);
  const [deletionScheduledAt, setDeletionScheduledAt] = useState<string | null>(null);

  useEffect(() => {
    document.title = 'Billing - Serelo';
    loadPlans();
    checkDeletionStatus();
  }, []);

  const checkDeletionStatus = async () => {
    try {
      const profile = await userService.getProfile();
      if (profile.status === 'pending_deletion') {
        setIsPendingDeletion(true);
        setDeletionScheduledAt(profile.deletionScheduledAt || profile.deletion_scheduled_at || null);
      }
    } catch (error) {
      log.debug('Could not fetch user profile for deletion status', { error });
    }
  };

  useEffect(() => {
    document.title = 'Billing - Serelo';
    loadPlans();
  }, []);

  const loadPlans = async () => {
    try {
      setIsLoadingPlans(true);

      // Check if user has explicitly set a currency preference
      const savedCurrency = localStorage.getItem('user_currency_preference');

      // Build URL - only pass currency if user explicitly set it
      // Otherwise, let backend detect from IP address
      let url = '/api/v1/billing/plans';
      if (savedCurrency) {
        url += `?currency=${savedCurrency}`;
        log.debug('Using saved currency preference', { currency: savedCurrency });
      } else {
        log.debug('No saved preference, backend will auto-detect currency from IP');
      }

      log.debug('Loading plans', { url });

      const response = await httpClient.get<ApiPlan[]>(url);
      log.debug('Plans response received', { planCount: response.data.length });

      // Map plan_type to id for frontend consistency
      const mappedPlans = response.data.map((plan: ApiPlan) => ({
        id: plan.plan_type,
        name: plan.name,
        price: plan.price ? parseFloat(plan.price) : null,
        currency: plan.currency, // Use currency from API
        words_limit: plan.post_limit !== undefined ? plan.post_limit : 0,  // API returns post_limit for word limits
        words_limit_display: plan.post_limit_display || '',
        max_users_display: plan.max_users_display || '',
        features: Array.isArray(plan.features) ? plan.features : [],
        popular: plan.is_popular || false,
        contact_sales: plan.contact_sales || false
      }));
      log.debug('Mapped plans', { planCount: mappedPlans.length, plans: mappedPlans });
      setPlans(mappedPlans);
    } catch (error) {
      log.error('Error loading plans', {
        error,
        message: error instanceof Error ? error.message : 'Unknown error'
      });
      toast.error('Failed to load pricing plans. Please refresh the page.');
    } finally {
      setIsLoadingPlans(false);
    }
  };

  const handleUpgrade = async (planId: string) => {
    // Prevent upgrades if account is pending deletion
    if (isPendingDeletion) {
      toast.error('Cannot upgrade while account is scheduled for deletion. Please cancel the deletion request first.');
      return;
    }

    setIsLoading(true);
    try {
      const response = await fetch('/api/v1/billing/checkout', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
        },
        body: JSON.stringify({ plan_type: planId }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        // Handle both string and object detail formats
        let errorMessage = 'Failed to create checkout session';
        if (typeof errorData.detail === 'string') {
          errorMessage = errorData.detail;
        } else if (errorData.detail?.message) {
          errorMessage = errorData.detail.message;
        }
        toast.error(errorMessage);
        return;
      }

      const data = await response.json();

      // Handle downgrade response (no payment required)
      if (data.downgrade_scheduled) {
        toast.success(data.message || 'Downgrade scheduled successfully');

        // Refresh subscription data to show downgrade_to field
        await refetch();
        await loadPlans();

        // Small delay then reload to show updated UI
        setTimeout(() => {
          window.location.reload();
        }, 1000);
      }
      // Handle upgrade/new subscription (payment required)
      else if (data.checkout_url) {
        window.location.href = data.checkout_url;
      } else {
        toast.error('Unexpected response. Please try again.');
      }
    } catch (error) {
      log.error('Error creating checkout', { error, planId });
      toast.error('Unable to connect to payment service. Please check your connection and try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleCancelSubscription = async (reason?: string) => {
    try {
      const response = await httpClient.post('/api/v1/billing/cancel-subscription', {
        reason,
      });

      if (response.data) {
        toast.success('Subscription cancelled successfully');

        // Close modal immediately
        setIsCancelModalOpen(false);

        // Force complete refresh of plan data
        await refetch();

        // Also refresh plans list to show updated current plan
        await loadPlans();

        // Small delay then reload page to ensure all state is fresh
        setTimeout(() => {
          window.location.reload();
        }, 1000);
      }
    } catch (error: unknown) {
      log.error('Error cancelling subscription', { error });
      const errorMessage =
        (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        'Failed to cancel subscription. Please try again.';
      toast.error(errorMessage);
      throw error; // Re-throw so modal can handle it
    }
  };

  const handleReactivateSubscription = async () => {
    try {
      const response = await httpClient.post('/api/v1/billing/reactivate-subscription');

      if (response.data) {
        toast.success('Subscription reactivated successfully! Auto-renewal is back on.');

        // Force complete refresh
        await refetch();
        await loadPlans();

        setTimeout(() => {
          window.location.reload();
        }, 1000);
      }
    } catch (error: unknown) {
      log.error('Error reactivating subscription', { error });
      const errorMessage =
        (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        'Failed to reactivate subscription. Please try again.';
      toast.error(errorMessage);
    }
  };

  const handleCancelDowngrade = async () => {
    try {
      const response = await httpClient.post('/api/v1/billing/cancel-downgrade');

      if (response.data) {
        toast.success('Downgrade cancelled! You\'ll stay on your current plan.');

        // Force complete refresh
        await refetch();
        await loadPlans();

        setTimeout(() => {
          window.location.reload();
        }, 1000);
      }
    } catch (error: unknown) {
      log.error('Error cancelling downgrade', { error });
      const errorMessage =
        (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        'Failed to reactivate subscription. Please try again.';
      toast.error(errorMessage);
    }
  };

  const formatCurrency = (amount: number, currency: string = 'ZAR') => {
    // Map currency to appropriate locale
    const localeMap: Record<string, string> = {
      'USD': 'en-US',
      'ZAR': 'en-ZA',
      'EUR': 'en-GB',
      'GBP': 'en-GB',
      'NGN': 'en-NG',
    };

    const locale = localeMap[currency] || 'en-US';

    return new Intl.NumberFormat(locale, {
      style: 'currency',
      currency: currency,
      minimumFractionDigits: 0,
    }).format(amount);
  };

  return (
    <Layout>
      <div className="space-y-8">
        {/* Account Deletion Warning Banner */}
        {isPendingDeletion && deletionScheduledAt && (
          <div className="bg-red-50 border-2 border-red-500 rounded-lg p-6">
            <div className="flex items-start">
              <AlertTriangle className="h-6 w-6 text-red-600 mr-3 mt-0.5 flex-shrink-0" />
              <div className="flex-1">
                <h3 className="text-lg font-semibold text-red-900 mb-2">
                  Account Deletion Scheduled
                </h3>
                <p className="text-red-800 mb-3">
                  Your account is scheduled for permanent deletion on{' '}
                  <strong>
                    {new Date(deletionScheduledAt).toLocaleDateString('en-US', {
                      year: 'numeric',
                      month: 'long',
                      day: 'numeric',
                    })}
                  </strong>
                  . Billing changes and upgrades are not available while your account is pending deletion.
                </p>
                <Link
                  to="/profile"
                  className="inline-flex items-center px-4 py-2 bg-red-600 text-white font-semibold rounded-lg hover:bg-red-700 transition-colors"
                >
                  Cancel Deletion Request
                  <ArrowRight className="h-4 w-4 ml-2" />
                </Link>
              </div>
            </div>
          </div>
        )}

        {/* Header */}
        <div className="text-center">
          <h1 className="text-3xl font-bold text-gray-900">Billing & Plans</h1>
          <p className="text-gray-600 mt-2">
            Choose the perfect plan for your content generation needs
          </p>
        </div>

        {/* Current Plan Status */}
        {subscription && (
          <div className={`rounded-lg border p-4 sm:p-6 ${
            subscription.status === 'cancelled' || subscription.cancel_at_period_end || subscription.downgrade_to
              ? 'bg-warning-50 border-warning-200'
              : 'bg-primary-50 border-primary-200'
          }`}>
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
              <div className="flex-1">
                <h3 className={`text-base sm:text-lg font-semibold ${
                  subscription.status === 'cancelled' || subscription.cancel_at_period_end || subscription.downgrade_to ? 'text-warning-900' : 'text-primary-900'
                }`}>
                  Current Plan: {subscription.plan_type.charAt(0).toUpperCase() + subscription.plan_type.slice(1)}
                  {subscription.downgrade_to && subscription.status === 'active' && (
                    <span className="ml-2 text-sm font-normal">
                      (Downgrades to {subscription.downgrade_to.charAt(0).toUpperCase() + subscription.downgrade_to.slice(1)} at period end)
                    </span>
                  )}
                  {subscription.cancel_at_period_end && subscription.status === 'active' && !subscription.downgrade_to && (
                    <span className="ml-2 text-sm font-normal">(Cancels at period end)</span>
                  )}
                  {subscription.status === 'cancelled' && (
                    <span className="ml-2 text-sm font-normal">(Cancelled)</span>
                  )}
                </h3>
                <p className={`text-sm ${subscription.status === 'cancelled' || subscription.cancel_at_period_end || subscription.downgrade_to ? 'text-warning-700' : 'text-primary-700'}`}>
                  {usage && usage.words_used !== undefined && usage.words_limit !== undefined ? (
                    <>
                      {usage.words_used.toLocaleString()}/{usage.words_limit === -1 ? 'Unlimited' : usage.words_limit.toLocaleString()} words used this month
                      {usage.words_limit === -1 || usage.words_remaining === undefined ? '' : ` (${usage.words_remaining.toLocaleString()} remaining)`}
                    </>
                  ) : (
                    <span className="text-gray-500">Loading usage...</span>
                  )}
                </p>
                {subscription.downgrade_to && subscription.billing_cycle_end && (
                  <p className="text-sm text-warning-700 mt-2">
                    <strong>Scheduled Downgrade:</strong> Your plan will change to <strong>{subscription.downgrade_to.charAt(0).toUpperCase() + subscription.downgrade_to.slice(1)}</strong> on{' '}
                    {new Date(subscription.billing_cycle_end).toLocaleDateString('en-ZA', {
                      year: 'numeric',
                      month: 'long',
                      day: 'numeric',
                    })}. You'll keep your current {subscription.plan_type.charAt(0).toUpperCase() + subscription.plan_type.slice(1)} features until then.
                  </p>
                )}
                {subscription.cancel_at_period_end && subscription.billing_cycle_end && !subscription.downgrade_to && (
                  <p className="text-sm text-warning-700 mt-2">
                    Your subscription will remain active until: {new Date(subscription.billing_cycle_end).toLocaleDateString('en-ZA', {
                      year: 'numeric',
                      month: 'long',
                      day: 'numeric',
                    })}
                  </p>
                )}
                {subscription.status === 'cancelled' && subscription.next_billing_date && !subscription.cancel_at_period_end && !subscription.downgrade_to && (
                  <p className="text-sm text-warning-700 mt-2">
                    Access until: {new Date(subscription.next_billing_date).toLocaleDateString('en-ZA', {
                      year: 'numeric',
                      month: 'long',
                      day: 'numeric',
                    })}
                  </p>
                )}
              </div>
              {subscription.plan_type !== 'free' && subscription.next_billing_date && (
                <div className="text-sm sm:text-right">
                  {subscription.status === 'cancelled' || subscription.cancel_at_period_end || subscription.downgrade_to ? (
                    <div className="text-warning-700">
                      <p className="font-medium">
                        {subscription.downgrade_to
                          ? 'Downgrade Scheduled'
                          : subscription.cancel_at_period_end
                          ? 'Subscription Ending Soon'
                          : 'Subscription Cancelled'}
                      </p>
                      <p className="text-xs mt-1">
                        {subscription.downgrade_to
                          ? `Changing to ${subscription.downgrade_to.charAt(0).toUpperCase() + subscription.downgrade_to.slice(1)} plan at period end`
                          : subscription.cancel_at_period_end
                          ? 'Auto-renewal disabled. Access continues until period end.'
                          : 'You can resubscribe anytime'}
                      </p>
                      {subscription.downgrade_to && (
                        <button
                          onClick={handleCancelDowngrade}
                          className="mt-2 text-sm text-primary-600 hover:text-primary-700 underline focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 rounded py-2 px-1"
                        >
                          Cancel Downgrade
                        </button>
                      )}
                      {subscription.cancel_at_period_end && !subscription.downgrade_to && (
                        <button
                          onClick={handleReactivateSubscription}
                          className="mt-2 text-sm text-success-600 hover:text-success-700 underline focus:outline-none focus:ring-2 focus:ring-success-500 focus:ring-offset-2 rounded py-2 px-1"
                        >
                          Reactivate Subscription
                        </button>
                      )}
                    </div>
                  ) : (
                    <>
                      <p className="text-primary-700">
                        Next billing: {new Date(subscription.next_billing_date).toLocaleDateString('en-ZA', {
                          month: 'short',
                          day: 'numeric',
                          year: 'numeric'
                        })}
                      </p>
                      <p className="text-primary-700">Status: {subscription.status}</p>
                      <button
                        onClick={() => setIsCancelModalOpen(true)}
                        className="mt-2 text-sm text-error-600 hover:text-error-700 underline focus:outline-none focus:ring-2 focus:ring-error-500 focus:ring-offset-2 rounded py-2 px-1"
                      >
                        Cancel Subscription
                      </button>
                    </>
                  )}
                </div>
              )}
            </div>
          </div>
        )}

        {/* Usage Stats */}
        {usage && usage.words_used !== undefined && usage.words_limit !== undefined && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <Card variant="default" padding="default">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <svg className="h-8 w-8 text-success-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-500">Words Used</p>
                  <p className="text-2xl font-bold text-gray-900">{usage.words_used.toLocaleString()}</p>
                  <p className="text-xs text-gray-500 mt-1">~{Math.floor(usage.words_used / 1500)} posts</p>
                </div>
              </div>
            </Card>

            <Card variant="default" padding="default">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <svg className="h-8 w-8 text-primary-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
                  </svg>
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-500">Words Limit</p>
                  <p className="text-2xl font-bold text-gray-900">
                    {usage.words_limit === -1 ? 'Unlimited' : usage.words_limit.toLocaleString()}
                  </p>
                  <p className="text-xs text-gray-500 mt-1">
                    {usage.words_limit === -1 ? '' : `~${Math.floor(usage.words_limit / 1500)} posts`}
                  </p>
                </div>
              </div>
            </Card>

            <Card variant="default" padding="default">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <svg className="h-8 w-8 text-warning-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-500">Words Remaining</p>
                  <p className="text-2xl font-bold text-gray-900">
                    {usage.words_limit === -1 || usage.words_remaining === undefined ? '∞' : usage.words_remaining.toLocaleString()}
                  </p>
                </div>
              </div>
            </Card>
          </div>
        )}

        {/* Plans Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {isLoadingPlans ? (
            /* Skeleton loaders for plans */
            Array.from({ length: 3 }).map((_, i) => (
              <div key={i} className="relative bg-white rounded-lg border-2 border-gray-200 shadow-sm p-8">
                {/* Popular badge skeleton (only for middle card) */}
                {i === 1 && (
                  <div className="absolute top-0 left-1/2 transform -translate-x-1/2 -translate-y-1/2">
                    <Skeleton className="h-7 w-28 rounded-full" />
                  </div>
                )}

                <div className="text-center">
                  {/* Plan name */}
                  <Skeleton className="h-8 w-32 mx-auto" />

                  {/* Price */}
                  <div className="mt-4 flex items-center justify-center gap-1">
                    <Skeleton className="h-12 w-24" />
                    <Skeleton className="h-6 w-16" />
                  </div>

                  {/* Posts limit */}
                  <Skeleton className="h-4 w-40 mx-auto mt-2" />
                </div>

                {/* Features list */}
                <div className="mt-8 space-y-4">
                  {Array.from({ length: 5 }).map((_, j) => (
                    <div key={j} className="flex items-start">
                      <Skeleton className="h-5 w-5 rounded-full flex-shrink-0 mt-0.5" />
                      <Skeleton className="h-5 flex-1 ml-3" />
                    </div>
                  ))}
                </div>

                {/* Button */}
                <div className="mt-8">
                  <Skeleton className="h-12 w-full rounded-md" />
                </div>
              </div>
            ))
          ) : (
            plans.map((plan) => (
              <div
                key={plan.id}
                className={`relative bg-white rounded-lg border-2 p-8 ${
                  plan.popular
                    ? 'border-primary-500 shadow-lg transform scale-105'
                    : 'border-gray-200 shadow-sm'
                }`}
              >
              {plan.popular && (
                <div className="absolute top-0 left-1/2 transform -translate-x-1/2 -translate-y-1/2">
                  <span className="bg-primary-700 text-white px-4 py-1 text-sm font-medium rounded-full">
                    Most Popular
                  </span>
                </div>
              )}

              <div className="text-center">
                <h3 className="text-2xl font-bold text-gray-900">{plan.name}</h3>
                <div className="mt-4">
                  {plan.contact_sales ? (
                    <>
                      <span className="text-3xl font-bold text-gray-900">Contact Sales</span>
                      <p className="text-sm text-gray-600 mt-2">Custom pricing for your needs</p>
                    </>
                  ) : (
                    <>
                      <span className="text-4xl font-bold text-gray-900">
                        {plan.price !== null ? formatCurrency(plan.price) : 'N/A'}
                      </span>
                      <span className="text-gray-500">/month</span>
                    </>
                  )}
                </div>
                <p className="mt-2 text-sm text-gray-600">
                  {plan.words_limit_display || (
                    plan.words_limit === -1 ? 'Unlimited words' :
                    plan.words_limit !== undefined ? `${plan.words_limit.toLocaleString()} words per month` :
                    'Loading...'
                  )}
                </p>
                <p className="text-xs text-gray-500">
                  {plan.words_limit === -1 || plan.words_limit === undefined ? '' : `(~${Math.floor(plan.words_limit / 1500)} posts estimated)`}
                </p>
              </div>

              <ul className="mt-8 space-y-4">
                {plan.features && Array.isArray(plan.features) && plan.features.map((feature, index) => (
                  <li key={index} className="flex items-start">
                    <svg className="flex-shrink-0 h-5 w-5 text-success-500 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                    <span className="ml-3 text-sm text-gray-700">{feature}</span>
                  </li>
                ))}
              </ul>

              <div className="mt-8">
                {subscription?.plan_type === plan.id ? (
                  <AccessibleButton
                    disabled
                    variant="ghost"
                    size="lg"
                    className="w-full"
                  >
                    Current Plan
                  </AccessibleButton>
                ) : plan.id === 'free' ? (
                  <AccessibleButton
                    disabled
                    variant="ghost"
                    size="lg"
                    className="w-full"
                  >
                    Free Plan
                  </AccessibleButton>
                ) : plan.contact_sales ? (
                  // Enterprise plan - Contact Sales
                  <a
                    href="mailto:sales@artemisinnovations.co.za?subject=Enterprise Plan Inquiry"
                    className="block w-full"
                  >
                    <AccessibleButton
                      variant="primary"
                      size="lg"
                      className="w-full bg-purple-600 hover:bg-purple-700"
                    >
                      Contact Sales
                    </AccessibleButton>
                  </a>
                ) : subscription?.cancel_at_period_end && subscription?.status === 'active' ? (
                  // User has cancelled but still in grace period - prevent resubscription
                  <div className="space-y-2">
                    <AccessibleButton
                      disabled
                      variant="ghost"
                      size="lg"
                      className="w-full bg-warning-100 text-warning-700"
                    >
                      Available After Current Period Ends
                    </AccessibleButton>
                    <p className="text-xs text-center text-gray-600">
                      You can subscribe after {subscription.billing_cycle_end ? new Date(subscription.billing_cycle_end).toLocaleDateString('en-ZA', { month: 'short', day: 'numeric' }) : 'your current period ends'}
                    </p>
                  </div>
                ) : (
                  <AccessibleButton
                    onClick={() => handleUpgrade(plan.id)}
                    disabled={isLoading}
                    variant="primary"
                    size="lg"
                    className={`w-full ${plan.popular ? '' : 'bg-gray-900 hover:bg-gray-800'}`}
                  >
                    {isLoading ? 'Processing...' : `Select ${plan.name}`}
                  </AccessibleButton>
                )}
              </div>
            </div>
            ))
          )}
        </div>

        {/* Payment Info */}
        <div className="bg-gray-50 rounded-lg p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Payment Information</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-sm text-gray-600">
            <div>
              <h4 className="font-medium text-gray-900 mb-2">Secure Payments</h4>
              <ul className="space-y-1">
                <li>• Powered by Paystack</li>
                <li>• PCI DSS compliant</li>
                <li>• 256-bit SSL encryption</li>
                <li>• Support for all major cards</li>
              </ul>
            </div>
            <div>
              <h4 className="font-medium text-gray-900 mb-2">Billing Details</h4>
              <ul className="space-y-1">
                <li>• Monthly billing cycle</li>
                <li>• Cancel anytime</li>
                <li>• Automatic renewal</li>
                <li>• Invoices via email</li>
              </ul>
            </div>
          </div>
        </div>
      </div>

      {/* Cancel Subscription Modal */}
      <CancelSubscriptionModal
        isOpen={isCancelModalOpen}
        onClose={() => setIsCancelModalOpen(false)}
        onConfirm={handleCancelSubscription}
        nextBillingDate={subscription?.next_billing_date}
        planName={subscription?.plan_type ?
          subscription.plan_type.charAt(0).toUpperCase() + subscription.plan_type.slice(1)
          : undefined
        }
      />
    </Layout>
  );
}