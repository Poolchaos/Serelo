/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React, { useState, useEffect, useCallback } from 'react';
import { AccessibleButton } from './accessibility';
import {
  getUsageAnalytics,
  type UsageAnalytics,
  type UsageDataPoint,
} from '../services/usageAnalyticsService';

export interface AnalyticsDashboardProps {
  showRealTime?: boolean;
  maxEvents?: number;
}

type TabId = 'overview' | 'history' | 'fairuse';

/**
 * Format a number with commas for display.
 */
function formatNumber(n: number): string {
  return n.toLocaleString();
}

/**
 * Render a simple horizontal bar chart row.
 */
function BarRow({ label, value, maxValue }: { label: string; value: number; maxValue: number }) {
  const pct = maxValue > 0 ? Math.min(100, (value / maxValue) * 100) : 0;
  return (
    <div className="flex items-center gap-2 text-sm">
      <span className="w-20 text-gray-500 shrink-0">{label}</span>
      <div className="flex-1 bg-gray-100 rounded h-4 overflow-hidden">
        <div
          className="h-full bg-blue-500 rounded transition-all"
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="w-16 text-right font-medium">{formatNumber(value)}</span>
    </div>
  );
}

/**
 * Quota gauge component — shows usage progress against limit.
 */
function QuotaGauge({ used, limit, label }: { used: number; limit: number; label: string }) {
  const isUnlimited = limit === -1;
  const pct = isUnlimited ? 0 : limit > 0 ? Math.min(100, (used / limit) * 100) : 0;

  let colorClass = 'text-green-600';
  let bgClass = 'bg-green-500';
  if (pct > 90) { colorClass = 'text-red-600'; bgClass = 'bg-red-500'; }
  else if (pct > 70) { colorClass = 'text-yellow-600'; bgClass = 'bg-yellow-500'; }

  return (
    <div className="bg-white border rounded-lg p-4 text-center">
      <p className="text-xs text-gray-500 uppercase tracking-wide mb-2">{label}</p>
      <p className={`text-2xl font-bold ${colorClass}`}>
        {formatNumber(used)}
      </p>
      <p className="text-sm text-gray-400">
        {isUnlimited ? 'Unlimited' : `of ${formatNumber(limit)}`}
      </p>
      {!isUnlimited && (
        <div className="mt-2 w-full bg-gray-100 rounded h-2 overflow-hidden">
          <div className={`h-full rounded transition-all ${bgClass}`} style={{ width: `${pct}%` }} />
        </div>
      )}
    </div>
  );
}

export const AnalyticsDashboard: React.FC<AnalyticsDashboardProps> = () => {
  const [analytics, setAnalytics] = useState<UsageAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedTab, setSelectedTab] = useState<TabId>('overview');

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await getUsageAnalytics();
      setAnalytics(data);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to load analytics';
      setError(msg);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // ========== Loading / Error states ==========

  if (loading && !analytics) {
    return (
      <div className="bg-white rounded-lg shadow-lg p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-6 bg-gray-200 rounded w-1/3" />
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="h-24 bg-gray-200 rounded" />
            <div className="h-24 bg-gray-200 rounded" />
            <div className="h-24 bg-gray-200 rounded" />
          </div>
          <div className="h-48 bg-gray-200 rounded" />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h2 className="text-2xl font-bold text-gray-900 mb-2">Usage Analytics</h2>
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <p className="text-red-700">{error}</p>
          <AccessibleButton variant="outline" onClick={fetchData} className="mt-3">
            Retry
          </AccessibleButton>
        </div>
      </div>
    );
  }

  if (!analytics) return null;

  const { current_period, historical, projections, fair_use } = analytics;

  // Calculate chart max for bar heights
  const maxPosts = Math.max(1, ...historical.map((d: UsageDataPoint) => d.posts_generated));

  // ========== Render ==========

  return (
    <div className="bg-white rounded-lg shadow-lg p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Usage Analytics</h2>
          <p className="text-gray-600">Your content generation usage and projections.</p>
        </div>
        <AccessibleButton variant="outline" size="sm" onClick={fetchData}>
          Refresh
        </AccessibleButton>
      </div>

      {/* Tab Navigation */}
      <div className="flex space-x-1 border-b border-gray-200 mb-6">
        {([
          { id: 'overview' as TabId, label: 'Overview' },
          { id: 'history' as TabId, label: '30-Day History' },
          { id: 'fairuse' as TabId, label: 'Fair Use' },
        ]).map((tab) => (
          <AccessibleButton
            key={tab.id}
            variant={selectedTab === tab.id ? 'primary' : 'ghost'}
            size="sm"
            onClick={() => setSelectedTab(tab.id)}
            className="rounded-t-md rounded-b-none border-b-0"
          >
            {tab.label}
          </AccessibleButton>
        ))}
      </div>

      {/* ========== Overview Tab ========== */}
      {selectedTab === 'overview' && (
        <div className="space-y-6">
          {/* Quota Gauges */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <QuotaGauge
              used={current_period.posts_generated}
              limit={current_period.posts_limit}
              label="Posts This Cycle"
            />
            <div className="bg-white border rounded-lg p-4 text-center">
              <p className="text-xs text-gray-500 uppercase tracking-wide mb-2">Daily Average</p>
              <p className="text-2xl font-bold text-blue-600">
                {current_period.daily_average.toFixed(1)}
              </p>
              <p className="text-sm text-gray-400">posts / day</p>
            </div>
            <div className="bg-white border rounded-lg p-4 text-center">
              <p className="text-xs text-gray-500 uppercase tracking-wide mb-2">Days Remaining</p>
              <p className="text-2xl font-bold text-gray-900">
                {current_period.days_remaining !== null ? current_period.days_remaining : '\u2014'}
              </p>
              <p className="text-sm text-gray-400">in billing cycle</p>
            </div>
          </div>

          {/* Projections */}
          <div className="bg-gray-50 rounded-lg p-4">
            <h3 className="text-lg font-semibold mb-3">End-of-Cycle Projections</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <p className="text-sm text-gray-500">Projected Posts</p>
                <p className="text-xl font-bold">
                  {formatNumber(projections.projected_posts_end_of_cycle)}
                </p>
              </div>
              <div>
                <p className="text-sm text-gray-500">On Track for Limit?</p>
                <p className="text-xl font-bold">
                  {projections.on_track_for_limit === null
                    ? '\u2014'
                    : projections.on_track_for_limit
                    ? <span className="text-green-600">Yes &mdash; within limit</span>
                    : <span className="text-red-600">No &mdash; exceeding limit</span>}
                </p>
              </div>
            </div>
          </div>

          {/* Billing Period */}
          {current_period.billing_cycle_start && (
            <p className="text-xs text-gray-400">
              Billing period: {new Date(current_period.billing_cycle_start).toLocaleDateString()} &mdash;{' '}
              {current_period.billing_cycle_end
                ? new Date(current_period.billing_cycle_end).toLocaleDateString()
                : 'Ongoing'}
            </p>
          )}
        </div>
      )}

      {/* ========== History Tab ========== */}
      {selectedTab === 'history' && (
        <div className="space-y-4">
          <h3 className="text-lg font-semibold">Posts Generated &mdash; Last 30 Days</h3>

          {historical.length === 0 ? (
            <p className="text-gray-500 text-center py-8">No usage data yet. Generate some content to see your history.</p>
          ) : (
            <div className="space-y-1">
              {historical.map((point: UsageDataPoint) => (
                <BarRow
                  key={point.date}
                  label={point.date.slice(5)}
                  value={point.posts_generated}
                  maxValue={maxPosts}
                />
              ))}
            </div>
          )}
        </div>
      )}

      {/* ========== Fair Use Tab ========== */}
      {selectedTab === 'fairuse' && (
        <div className="space-y-6">
          {/* Status Badge */}
          <div className={`rounded-lg p-4 ${
            fair_use.status === 'normal' ? 'bg-green-50 border border-green-200' :
            fair_use.status === 'elevated' ? 'bg-yellow-50 border border-yellow-200' :
            fair_use.status === 'warning' ? 'bg-orange-50 border border-orange-200' :
            'bg-red-50 border border-red-200'
          }`}>
            <div className="flex items-center gap-2 mb-1">
              <span className={`inline-block px-2 py-1 rounded text-xs font-bold uppercase ${
                fair_use.status === 'normal' ? 'bg-green-200 text-green-800' :
                fair_use.status === 'elevated' ? 'bg-yellow-200 text-yellow-800' :
                fair_use.status === 'warning' ? 'bg-orange-200 text-orange-800' :
                'bg-red-200 text-red-800'
              }`}>
                {fair_use.status}
              </span>
              {fair_use.is_throttled && (
                <span className="inline-block px-2 py-1 bg-red-600 text-white rounded text-xs font-bold uppercase">
                  Throttled
                </span>
              )}
            </div>
            {fair_use.message && (
              <p className="text-sm mt-1">{fair_use.message}</p>
            )}
          </div>

          {/* Statistics */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white border rounded-lg p-4">
              <p className="text-xs text-gray-500 uppercase">Your Posts</p>
              <p className="text-xl font-bold">{formatNumber(fair_use.posts_generated)}</p>
            </div>
            <div className="bg-white border rounded-lg p-4">
              <p className="text-xs text-gray-500 uppercase">Tier Median</p>
              <p className="text-xl font-bold">{fair_use.median_for_tier.toFixed(0)}</p>
            </div>
            <div className="bg-white border rounded-lg p-4">
              <p className="text-xs text-gray-500 uppercase">Your Percentile</p>
              <p className="text-xl font-bold">P{fair_use.percentile}</p>
            </div>
            <div className="bg-white border rounded-lg p-4">
              <p className="text-xs text-gray-500 uppercase">Usage Multiplier</p>
              <p className="text-xl font-bold">{fair_use.multiplier.toFixed(1)}x</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};