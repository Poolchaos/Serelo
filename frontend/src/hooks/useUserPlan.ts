/**
 * React hook for managing user plan and usage information.
 * Provides real-time access to subscription status, usage limits, and billing data.
 */
import { useState, useEffect, useCallback } from 'react';
import { useAuth } from './useAuth';

export interface PlanInfo {
  plan_type: 'free' | 'starter' | 'pro';
  name: string;
  price: number;
  post_limit: number;
  features: string[];
  is_popular?: boolean;
}

export interface SubscriptionInfo {
  plan_type: 'free' | 'starter' | 'pro';
  status: 'active' | 'cancelled' | 'expired' | 'pending';
  posts_used: number;
  posts_limit: number;
  billing_cycle_start?: string;
  billing_cycle_end?: string;
  next_billing_date?: string;
  amount?: number;
}

export interface UsageInfo {
  posts_used: number;
  posts_limit: number;
  posts_remaining: number;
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
  const { user, token } = useAuth();
  const [subscription, setSubscription] = useState<SubscriptionInfo | null>(null);
  const [usage, setUsage] = useState<UsageInfo | null>(null);
  const [plans, setPlans] = useState<PlanInfo[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const getAuthHeaders = useCallback(() => {
    return {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json',
    };
  }, [token]);

  const fetchPlans = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE}/billing/plans`);
      if (!response.ok) {
        throw new Error('Failed to fetch plans');
      }
      const plansData = await response.json();
      setPlans(plansData);
    } catch (err) {
      console.error('Error fetching plans:', err);
      setError(err instanceof Error ? err.message : 'Failed to load plans');
    }
  }, []);

  const fetchSubscription = useCallback(async () => {
    if (!token) return;

    try {
      const response = await fetch(`${API_BASE}/billing/subscription`, {
        headers: getAuthHeaders(),
      });

      if (!response.ok) {
        throw new Error('Failed to fetch subscription');
      }

      const subscriptionData = await response.json();
      setSubscription(subscriptionData);
    } catch (err) {
      console.error('Error fetching subscription:', err);
      setError(err instanceof Error ? err.message : 'Failed to load subscription');
    }
  }, [token, getAuthHeaders]);

  const fetchUsage = useCallback(async () => {
    if (!token) return;

    try {
      const response = await fetch(`${API_BASE}/billing/usage`, {
        headers: getAuthHeaders(),
      });

      if (!response.ok) {
        throw new Error('Failed to fetch usage');
      }

      const usageData = await response.json();
      setUsage(usageData);
    } catch (err) {
      console.error('Error fetching usage:', err);
      setError(err instanceof Error ? err.message : 'Failed to load usage');
    }
  }, [token, getAuthHeaders]);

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
      console.error('Error refetching plan data:', err);
    } finally {
      setIsLoading(false);
    }
  }, [fetchPlans, fetchSubscription, fetchUsage]);

  const checkUsageLimit = useCallback(async (): Promise<boolean> => {
    if (!token) return false;

    try {
      // This would typically be called before performing an action
      // For now, we'll just check current usage vs limits
      if (!usage) return false;

      return usage.posts_remaining > 0;
    } catch (err) {
      console.error('Error checking usage limit:', err);
      return false;
    }
  }, [token, usage]);

  const getUsageWarningMessage = useCallback((): string | null => {
    if (!usage) return null;

    const { usage_percentage, posts_remaining } = usage;

    if (posts_remaining === 0) {
      return 'You have reached your monthly post limit. Please upgrade your plan to continue.';
    }

    if (usage_percentage >= 90) {
      return `You have used ${usage_percentage.toFixed(0)}% of your monthly posts. Consider upgrading to avoid interruption.`;
    }

    if (usage_percentage >= 75) {
      return `You have ${posts_remaining} posts remaining this month.`;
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