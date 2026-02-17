/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Usage Analytics Service
 * Fetches real usage data from the backend analytics API.
 */

import apiClient from './apiClient';

// ========== Types ==========

export interface UsageDataPoint {
  date: string;
  posts_generated: number;
  words_generated: number;
}

export interface CurrentPeriodUsage {
  posts_generated: number;
  posts_limit: number;
  words_generated: number;
  billing_cycle_start: string | null;
  billing_cycle_end: string | null;
  days_remaining: number | null;
  daily_average: number;
}

export interface UsageProjections {
  projected_posts_end_of_cycle: number;
  projected_cost: number | null;
  on_track_for_limit: boolean | null;
}

export interface FairUseInfo {
  status: 'normal' | 'elevated' | 'warning' | 'restricted';
  posts_generated: number;
  median_for_tier: number;
  percentile: number;
  multiplier: number;
  is_throttled: boolean;
  message: string | null;
}

export interface UsageAnalytics {
  current_period: CurrentPeriodUsage;
  historical: UsageDataPoint[];
  projections: UsageProjections;
  fair_use: FairUseInfo;
}

export interface TierStatistics {
  plan_type: string;
  median: number;
  mean: number;
  p75: number;
  p90: number;
  p95: number;
  sample_size: number;
}

export interface UsageSpikeCheck {
  is_spike: boolean;
  message: string;
  details: Record<string, unknown>;
}

// ========== API Calls ==========

/**
 * Fetch comprehensive usage analytics for the current user.
 */
export async function getUsageAnalytics(organizationId?: string): Promise<UsageAnalytics> {
  const params: Record<string, string> = {};
  if (organizationId) {
    params.organization_id = organizationId;
  }

  const response = await apiClient.get<UsageAnalytics>('/api/v1/analytics/usage', { params });
  return response.data;
}

/**
 * Fetch tier-level usage statistics.
 */
export async function getTierStatistics(planType?: string): Promise<TierStatistics> {
  const params: Record<string, string> = {};
  if (planType) {
    params.plan_type = planType;
  }

  const response = await apiClient.get<TierStatistics>('/api/v1/analytics/tier-statistics', { params });
  return response.data;
}

/**
 * Check for unusual usage spikes.
 */
export async function checkUsageSpike(hours: number = 24, organizationId?: string): Promise<UsageSpikeCheck> {
  const params: Record<string, string | number> = { hours };
  if (organizationId) {
    params.organization_id = organizationId;
  }

  const response = await apiClient.get<UsageSpikeCheck>('/api/v1/analytics/usage-spike-check', { params });
  return response.data;
}
