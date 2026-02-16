/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * React hook for managing user plan and usage information.
 * Provides real-time access to subscription status, usage limits, and billing data.
 */
import { useState, useEffect, useCallback } from 'react';
import { useAuth } from './useAuth';
import { httpClient } from '../services/httpClient';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'useUserPlan' });

export interface PlanInfo {
  plan_type: 'free' | 'starter' | 'pro';
  name: string;
  price: number;
  word_limit: number;
  features: string[];
  is_popular?: boolean;
}

export interface SubscriptionInfo {
  plan_type: 'free' | 'starter' | 'pro';
  status: 'active' | 'cancelled' | 'expired' | 'pending';
  words_used: number;
  words_limit: number;
  billing_cycle_start?: string;
  billing_cycle_end?: string;
  next_billing_date?: string;
  amount?: number;
  cancel_at_period_end?: boolean;  // If true, subscription will cancel at period end
  downgrade_to?: 'free' | 'starter' | 'pro';  // If set, subscription will downgrade to this plan at period end
}

export interface UsageInfo {
  words_used: number;
  words_limit: number;
  words_remaining: number;
  usage_percentage: number;
}

export interface UserPlanData {
  subscription: SubscriptionInfo | null;
  usage: UsageInfo | null;
  plans: PlanInfo[];
  isLoading: boolean;
  error: string | null;
  refetch: () => Promise<void>;
  checkUsageLimit: () => Promise<boolean>;
  getUsageWarningMessage: () => string | null;
  shouldShowUpgradePrompt: () => boolean;
  getUpgradeRecommendation: () => PlanInfo | null;
}

const API_BASE = '/api/v1';

export function useUserPlan(): UserPlanData {
  const { user } = useAuth();
  const [subscription, setSubscription] = useState<SubscriptionInfo | null>(null);
  const [usage, setUsage] = useState<UsageInfo | null>(null);
  const [plans, setPlans] = useState<PlanInfo[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchPlans = useCallback(async () => {
    try {
      // Check if user has explicitly set a currency preference
      const savedCurrency = localStorage.getItem('user_currency_preference');

      // Build URL - only pass currency if user explicitly set it
      // Otherwise, let backend detect from IP address
      let url = `${API_BASE}/billing/plans`;
      if (savedCurrency) {
        url += `?currency=${savedCurrency}`;
      }
      // If no saved preference, backend will auto-detect from IP

      const response = await httpClient.get<PlanInfo[]>(url);
      setPlans(response.data);
    } catch (err) {
      log.error('Failed to fetch billing plans', { error: err });
      setError(err instanceof Error ? err.message : 'Failed to load plans');
    }
  }, []);

  const fetchSubscription = useCallback(async () => {
    try {
      const response = await httpClient.get<SubscriptionInfo>(`${API_BASE}/billing/subscription`);
      setSubscription(response.data);
    } catch (err) {
      log.error('Failed to fetch subscription', { error: err });
      setError(err instanceof Error ? err.message : 'Failed to load subscription');
    }
  }, []);

  const fetchUsage = useCallback(async () => {
    try {
      const response = await httpClient.get<UsageInfo>(`${API_BASE}/billing/usage`);
      setUsage(response.data);
    } catch (err) {
      log.error('Failed to fetch usage data', { error: err });
      setError(err instanceof Error ? err.message : 'Failed to load usage');
    }
  }, []);

  const refetch = useCallback(async () => {
    setIsLoading(true);
    setError(null);

    try {
      await Promise.all([
        fetchPlans(),
        fetchSubscription(),
        fetchUsage(),
      ]);
    } catch (err) {
      log.error('Failed to refetch plan data', { error: err });
    } finally {
      setIsLoading(false);
    }
  }, [fetchPlans, fetchSubscription, fetchUsage]);

  const checkUsageLimit = useCallback(async (): Promise<boolean> => {
    try {
      // This would typically be called before performing an action
      // For now, we'll just check current usage vs limits
      if (!usage) return false;

      // Unlimited plans always have usage available
      if (usage.words_limit === -1 || usage.words_remaining === -1) {
        return true;
      }

      return usage.words_remaining > 0;
    } catch (err) {
      log.error('Failed to check usage limit', { error: err });
      return false;
    }
  }, [usage]);

  const getUsageWarningMessage = useCallback((): string | null => {
    if (!usage) return null;

    const { usage_percentage, words_remaining, words_used, words_limit } = usage;

    // Skip warnings for unlimited plans
    if (words_limit === -1) {
      return null;
    }

    // If user has exceeded limit (after downgrade/cancellation)
    if (words_used > words_limit) {
      return `You have exceeded your monthly limit (${words_used.toLocaleString()}/${words_limit.toLocaleString()} words used). Please wait for your billing cycle to reset or upgrade your plan.`;
    }

    // Critical warning: 90% or more used
    if (usage_percentage >= 90 && words_remaining < 5000) {
      return `Critical: Only ${words_remaining.toLocaleString()} words remaining this month!`;
    }

    // High usage warning: 75-89% used
    if (usage_percentage >= 75 && words_remaining < 15000) {
      return `Warning: ${words_remaining.toLocaleString()} words remaining. Consider upgrading to avoid interruptions.`;
    }

    if (words_remaining === 0) {
      return 'You have reached your monthly word limit. Please upgrade your plan to continue.';
    }

    if (usage_percentage >= 90) {
      return `You have used ${Math.min(usage_percentage, 100).toFixed(0)}% of your monthly words. Consider upgrading to avoid interruption.`;
    }

    if (usage_percentage >= 75) {
      return `You have ${words_remaining.toLocaleString()} words remaining this month.`;
    }

    return null;
  }, [usage]);

  const shouldShowUpgradePrompt = useCallback((): boolean => {
    if (!usage || !subscription) return false;

    // Show upgrade prompt when approaching limits or on free plan with high usage
    return (
      usage.usage_percentage >= 75 ||
      (subscription.plan_type === 'free' && usage.usage_percentage >= 50)
    );
  }, [usage, subscription]);

  const getUpgradeRecommendation = useCallback((): PlanInfo | null => {
    if (!subscription || !plans.length) return null;

    const currentPlan = subscription.plan_type;

    // Recommend next tier up
    if (currentPlan === 'free') {
      return plans.find(p => p.plan_type === 'starter') || null;
    }

    if (currentPlan === 'starter') {
      return plans.find(p => p.plan_type === 'pro') || null;
    }

    return null; // Already on highest plan
  }, [subscription, plans]);

  // Initial data fetch
  useEffect(() => {
    if (user) {
      refetch();
    } else {
      setIsLoading(false);
      setSubscription(null);
      setUsage(null);
    }
  }, [user, refetch]);

  // Periodic usage refresh (every 5 minutes)
  useEffect(() => {
    if (!user) return;

    const interval = setInterval(() => {
      fetchUsage();
    }, 5 * 60 * 1000); // 5 minutes

    return () => clearInterval(interval);
  }, [user, fetchUsage]);

  // Listen for subscription changes (e.g. after payment verification)
  useEffect(() => {
    const handleSubscriptionUpdate = () => {
      log.info('Subscription updated event received, refetching plan data');
      refetch();
    };
    window.addEventListener('subscription-updated', handleSubscriptionUpdate);
    return () => window.removeEventListener('subscription-updated', handleSubscriptionUpdate);
  }, [refetch]);

  return {
    subscription,
    usage,
    plans,
    isLoading,
    error,
    refetch,
    checkUsageLimit,
    getUsageWarningMessage,
    shouldShowUpgradePrompt,
    getUpgradeRecommendation,
  };
}