/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Organization Billing and Subscription Management Page
 * Handles organization plan selection, payment processing, and subscription management
 * Only accessible to organization OWNERS
 */
import { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { Layout } from '../components/layout/Layout';
import { httpClient } from '../services/httpClient';
import { toast } from 'react-hot-toast';
import { Skeleton } from '../components/common/Skeleton';
import { AlertTriangle, ArrowRight, Users, TrendingUp, Check } from 'lucide-react';
import { Card } from '../components/common';
import { AccessibleButton } from '../components/AccessibleButton';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'OrganizationBillingPage' });

interface PlanTier {
  id: string;
  name: string;
  price: number;
  currency: string;
  words_limit: number;
  words_limit_display: string;
  max_users_display: string;
  features: string[];
  popular?: boolean;
}

interface ApiPlan {
  plan_type: string;
  name: string;
  price: string;
  currency: string;
  word_limit: number;
  word_limit_display: string;
  max_users: number;
  max_users_display: string;
  features: string[];
  is_popular?: boolean;
}

interface SubscriptionInfo {
  plan_type: string;
  status: string;
  words_used: number;
  words_limit: number;
  billing_cycle_start?: string;
  billing_cycle_end?: string;
  next_billing_date?: string;
  amount?: number;
  currency?: string;
  cancel_at_period_end?: boolean;
  downgrade_to?: string;
}

interface UsageInfo {
  words_used: number;
  words_limit: number;
  words_remaining: number;
  usage_percentage: number;
}

interface BillingHistoryItem {
  id: string;
  date: string;
  amount: number;
  status: string;
  plan_type: string;
  reference: string;
  description: string;
}

interface CancelModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: (reason: string) => void;
  organizationName: string;
}

function CancelSubscriptionModal({ isOpen, onClose, onConfirm, organizationName }: CancelModalProps) {
  const [reason, setReason] = useState('');

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg p-6 max-w-md w-full mx-4">
        <h3 className="text-xl font-bold mb-4">Cancel {organizationName} Subscription</h3>
        <p className="text-gray-600 mb-4">
          Are you sure you want to cancel this organization's subscription? Your team will retain access until the end of the current billing period.
        </p>
        <label className="block mb-4">
          <span className="text-sm font-medium text-gray-700 mb-1 block">
            Reason for cancellation (optional)
          </span>
          <textarea
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            className="w-full border rounded p-2"
            rows={3}
            placeholder="Help us improve by sharing why you're canceling..."
          />
        </label>
        <div className="flex gap-2">
          <button
            onClick={onClose}
            className="flex-1 px-4 py-2 border rounded hover:bg-gray-50"
          >
            Keep Subscription
          </button>
          <button
            onClick={() => onConfirm(reason)}
            className="flex-1 px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700"
          >
            Cancel Subscription
          </button>
        </div>
      </div>
    </div>
  );
}

export function OrganizationBillingPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const [isLoading, setIsLoading] = useState(false);
  const [isLoadingPlans, setIsLoadingPlans] = useState(true);
  const [isLoadingSubscription, setIsLoadingSubscription] = useState(true);
  const [plans, setPlans] = useState<PlanTier[]>([]);
  const [subscription, setSubscription] = useState<SubscriptionInfo | null>(null);
  const [usage, setUsage] = useState<UsageInfo | null>(null);
  const [billingHistory, setBillingHistory] = useState<BillingHistoryItem[]>([]);
  const [isCancelModalOpen, setIsCancelModalOpen] = useState(false);
  const [organizationName, setOrganizationName] = useState('Organization');
  const [memberCount, setMemberCount] = useState(0);

  useEffect(() => {
    document.title = 'Organization Billing - Serelo';
    if (orgId) {
      loadOrganizationDetails();
      loadPlans();
      loadSubscription();
      loadUsage();
      loadBillingHistory();
    }
  }, [orgId]);

  const loadOrganizationDetails = async () => {
    try {
      const response = await httpClient.get<any>(`/api/v1/organizations/${orgId}`);
      setOrganizationName(response.data.name);
      setMemberCount(response.data.member_count || 0);
    } catch (error) {
      log.error('Error loading organization details', { error });
    }
  };

  const loadPlans = async () => {
    try {
      setIsLoadingPlans(true);
      const response = await httpClient.get<ApiPlan[]>('/api/v1/billing/plans');

      const mappedPlans = response.data.map((plan: ApiPlan) => ({
        id: plan.plan_type,
        name: plan.name,
        price: parseFloat(plan.price),
        currency: plan.currency,
        words_limit: plan.word_limit,
        words_limit_display: plan.word_limit_display,
        max_users_display: plan.max_users_display,
        features: plan.features,
        popular: plan.is_popular || false
      }));
      setPlans(mappedPlans);
    } catch (error) {
      log.error('Error loading plans', { error });
      toast.error('Failed to load pricing plans');
    } finally {
      setIsLoadingPlans(false);
    }
  };

  const loadSubscription = async () => {
    try {
      setIsLoadingSubscription(true);
      const response = await httpClient.get<SubscriptionInfo>(
        `/api/v1/billing/organizations/${orgId}/subscription`
      );
      setSubscription(response.data);
    } catch (error) {
      log.error('Error loading subscription', { error });
    } finally {
      setIsLoadingSubscription(false);
    }
  };

  const loadUsage = async () => {
    try {
      const response = await httpClient.get<UsageInfo>(
        `/api/v1/billing/organizations/${orgId}/usage`
      );
      setUsage(response.data);
    } catch (error) {
      log.error('Error loading usage', { error });
    }
  };

  const loadBillingHistory = async () => {
    try {
      const response = await httpClient.get<BillingHistoryItem[]>(
        `/api/v1/billing/organizations/${orgId}/history`
      );
      setBillingHistory(response.data);
    } catch (error) {
      log.error('Error loading billing history', { error });
    }
  };

  const handleUpgrade = async (planId: string) => {
    setIsLoading(true);
    try {
      const response = await httpClient.post<any>(
        `/api/v1/billing/organizations/${orgId}/checkout`,
        { plan_type: planId }
      );

      if (response.data.downgrade_scheduled) {
        toast.success(response.data.message);
        await loadSubscription();
      } else if (response.data.checkout_url) {
        window.location.href = response.data.checkout_url;
      }
    } catch (error: any) {
      log.error('Error creating checkout', { error });
      const message = error.response?.data?.detail || 'Failed to create checkout session';
      toast.error(message);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCancelSubscription = async (reason: string) => {
    try {
      await httpClient.post(`/api/v1/billing/organizations/${orgId}/cancel-subscription`, {
        reason: reason || 'No reason provided'
      });
      toast.success('Subscription will be cancelled at the end of the billing period');
      setIsCancelModalOpen(false);
      await loadSubscription();
    } catch (error: any) {
      log.error('Error cancelling subscription', { error });
      const message = error.response?.data?.detail || 'Failed to cancel subscription';
      toast.error(message);
    }
  };

  const formatDate = (date: string | undefined) => {
    if (!date) return 'N/A';
    return new Date(date).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    });
  };

  const formatCurrency = (amount: number | undefined, currency: string | undefined) => {
    if (amount === undefined) return 'N/A';
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: currency || 'ZAR'
    }).format(amount);
  };

  const currentPlan = subscription?.plan_type?.toUpperCase() || 'FREE';
  const isFreePlan = currentPlan === 'FREE';

  return (
    <Layout>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <div className="flex items-center gap-2 text-sm text-gray-600 mb-2">
            <Link to="/dashboard" className="hover:text-gray-900">Dashboard</Link>
            <span>→</span>
            <Link to={`/organizations/${orgId}/settings`} className="hover:text-gray-900">
              {organizationName}
            </Link>
            <span>→</span>
            <span className="text-gray-900">Billing</span>
          </div>
          <h1 className="text-3xl font-bold text-gray-900">{organizationName} Billing</h1>
          <p className="text-gray-600 mt-2">
            Manage your organization's subscription and billing settings
          </p>
        </div>

        {/* Current Plan & Usage */}
        <div className="grid md:grid-cols-3 gap-6 mb-8">
          <Card>
            <div className="p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-medium text-gray-500">Current Plan</h3>
                {subscription?.status === 'ACTIVE' && !subscription?.cancel_at_period_end && (
                  <span className="px-2 py-1 bg-green-100 text-green-800 text-xs rounded">
                    Active
                  </span>
                )}
              </div>
              {isLoadingSubscription ? (
                <Skeleton className="h-8 w-24" />
              ) : (
                <>
                  <p className="text-3xl font-bold text-gray-900">{currentPlan}</p>
                  {subscription?.amount && subscription?.currency && (
                    <p className="text-sm text-gray-600 mt-1">
                      {formatCurrency(subscription.amount, subscription.currency)}/month
                    </p>
                  )}
                  {subscription?.cancel_at_period_end && (
                    <div className="mt-4 p-3 bg-yellow-50 border border-yellow-200 rounded">
                      <div className="flex gap-2">
                        <AlertTriangle className="h-5 w-5 text-yellow-600 flex-shrink-0" />
                        <div>
                          <p className="text-sm font-medium text-yellow-800">
                            Cancellation Scheduled
                          </p>
                          <p className="text-xs text-yellow-700 mt-1">
                            Access until {formatDate(subscription.billing_cycle_end)}
                          </p>
                        </div>
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>
          </Card>

          <Card>
            <div className="p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-medium text-gray-500">Character Usage</h3>
                <TrendingUp className="h-5 w-5 text-blue-500" />
              </div>
              {usage ? (
                <>
                  <p className="text-3xl font-bold text-gray-900">
                    {usage.words_used.toLocaleString()}
                  </p>
                  <p className="text-sm text-gray-600 mt-1">
                    of {usage.words_limit === -1 ? 'unlimited' : usage.words_limit.toLocaleString()} characters
                  </p>
                  {usage.words_limit !== -1 && (
                    <div className="mt-4">
                      <div className="flex justify-between text-xs text-gray-600 mb-1">
                        <span>{usage.usage_percentage.toFixed(1)}% used</span>
                        <span>{usage.words_remaining.toLocaleString()} remaining</span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className={`h-2 rounded-full ${
                            usage.usage_percentage > 90 ? 'bg-red-500' :
                            usage.usage_percentage > 75 ? 'bg-yellow-500' : 'bg-blue-500'
                          }`}
                          style={{ width: `${Math.min(usage.usage_percentage, 100)}%` }}
                        />
                      </div>
                    </div>
                  )}
                </>
              ) : (
                <Skeleton className="h-8 w-32" />
              )}
            </div>
          </Card>

          <Card>
            <div className="p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-medium text-gray-500">Team Size</h3>
                <Users className="h-5 w-5 text-purple-500" />
              </div>
              <p className="text-3xl font-bold text-gray-900">{memberCount}</p>
              <p className="text-sm text-gray-600 mt-1">
                {memberCount === 1 ? 'member' : 'members'}
              </p>
              {subscription?.next_billing_date && (
                <p className="text-xs text-gray-500 mt-4">
                  Next billing: {formatDate(subscription.next_billing_date)}
                </p>
              )}
            </div>
          </Card>
        </div>

        {/* Plans */}
        <div className="mb-12">
          <h2 className="text-2xl font-bold text-gray-900 mb-6">Available Plans</h2>
          {isLoadingPlans ? (
            <div className="grid md:grid-cols-3 gap-6">
              {[1, 2, 3].map(i => (
                <Card key={i}>
                  <div className="p-6">
                    <Skeleton className="h-8 w-24 mb-4" />
                    <Skeleton className="h-12 w-32 mb-6" />
                    <Skeleton className="h-40 w-full" />
                  </div>
                </Card>
              ))}
            </div>
          ) : (
            <div className="grid md:grid-cols-3 gap-6">
              {plans.filter(p => p.id !== 'free').map((plan) => {
                const isCurrent = plan.id === subscription?.plan_type;
                const isDisabled = isLoading || isCurrent;

                return (
                  <Card key={plan.id} className={plan.popular ? 'ring-2 ring-blue-500' : ''}>
                    <div className="p-6">
                      {plan.popular && (
                        <span className="inline-block px-3 py-1 bg-blue-100 text-blue-800 text-xs font-semibold rounded-full mb-4">
                          Most Popular
                        </span>
                      )}
                      <h3 className="text-2xl font-bold text-gray-900 mb-2">{plan.name}</h3>
                      <div className="mb-6">
                        <span className="text-4xl font-bold text-gray-900">
                          {formatCurrency(plan.price, plan.currency)}
                        </span>
                        <span className="text-gray-600">/month</span>
                      </div>
                      <ul className="space-y-3 mb-6">
                        {plan.features.map((feature, idx) => (
                          <li key={idx} className="flex items-start gap-2 text-sm text-gray-600">
                            <Check className="h-5 w-5 text-green-500 flex-shrink-0" />
                            <span>{feature}</span>
                          </li>
                        ))}
                      </ul>
                      <AccessibleButton
                        onClick={() => handleUpgrade(plan.id)}
                        disabled={isDisabled}
                        className={`w-full py-3 rounded-lg font-semibold transition-colors ${
                          isCurrent
                            ? 'bg-gray-200 text-gray-600 cursor-not-allowed'
                            : 'bg-blue-600 text-white hover:bg-blue-700'
                        }`}
                      >
                        {isCurrent ? 'Current Plan' : 'Upgrade to ' + plan.name}
                        {!isCurrent && <ArrowRight className="inline ml-2 h-4 w-4" />}
                      </AccessibleButton>
                    </div>
                  </Card>
                );
              })}
            </div>
          )}
        </div>

        {/* Cancel Subscription */}
        {!isFreePlan && subscription && !subscription.cancel_at_period_end && (
          <Card className="mb-8">
            <div className="p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-2">Cancel Subscription</h3>
              <p className="text-gray-600 mb-4">
                If you cancel, your organization will retain access until the end of the current billing period
                ({formatDate(subscription.billing_cycle_end)}).
              </p>
              <AccessibleButton
                onClick={() => setIsCancelModalOpen(true)}
                className="px-4 py-2 border border-red-600 text-red-600 rounded hover:bg-red-50"
              >
                Cancel Subscription
              </AccessibleButton>
            </div>
          </Card>
        )}

        {/* Billing History */}
        {billingHistory.length > 0 && (
          <Card>
            <div className="p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Billing History</h3>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b">
                      <th className="text-left py-3 px-4 text-sm font-medium text-gray-700">Date</th>
                      <th className="text-left py-3 px-4 text-sm font-medium text-gray-700">Description</th>
                      <th className="text-left py-3 px-4 text-sm font-medium text-gray-700">Amount</th>
                      <th className="text-left py-3 px-4 text-sm font-medium text-gray-700">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {billingHistory.map((item) => (
                      <tr key={item.id} className="border-b last:border-0">
                        <td className="py-3 px-4 text-sm text-gray-900">
                          {formatDate(item.date)}
                        </td>
                        <td className="py-3 px-4 text-sm text-gray-900">{item.description}</td>
                        <td className="py-3 px-4 text-sm text-gray-900">
                          {formatCurrency(item.amount, subscription?.currency)}
                        </td>
                        <td className="py-3 px-4">
                          <span className={`px-2 py-1 text-xs rounded ${
                            item.status === 'success' ? 'bg-green-100 text-green-800' :
                            item.status === 'pending' ? 'bg-yellow-100 text-yellow-800' :
                            'bg-red-100 text-red-800'
                          }`}>
                            {item.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </Card>
        )}
      </div>

      <CancelSubscriptionModal
        isOpen={isCancelModalOpen}
        onClose={() => setIsCancelModalOpen(false)}
        onConfirm={handleCancelSubscription}
        organizationName={organizationName}
      />
    </Layout>
  );
}
