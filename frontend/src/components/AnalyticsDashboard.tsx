/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import React, { useState, useEffect, useMemo } from 'react';
import { auditLogger, LogEvent, LogFilter, LogMetrics, LogLevel, EventCategory } from '../services/auditLogger';
import { AccessibleButton, AccessibleSelect, AccessibleInput } from './accessibility';

export interface AnalyticsDashboardProps {
  showRealTime?: boolean;
  maxEvents?: number;
}

export const AnalyticsDashboard: React.FC<AnalyticsDashboardProps> = ({
  showRealTime = true,
  maxEvents = 1000,
}) => {
  const [logs, setLogs] = useState<LogEvent[]>([]);
  const [metrics, setMetrics] = useState<LogMetrics | null>(null);
  const [filter, setFilter] = useState<LogFilter>({});
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedTab, setSelectedTab] = useState<'overview' | 'logs' | 'metrics' | 'export'>('overview');
  const [refreshInterval, setRefreshInterval] = useState<number>(5000);

  // Load and refresh logs
  useEffect(() => {
    const loadLogs = () => {
      const filteredLogs = auditLogger.getLogs(filter);
      setLogs(filteredLogs.slice(0, maxEvents));
      setMetrics(auditLogger.getMetrics(filter));
    };

    loadLogs();

    let interval: NodeJS.Timeout | undefined;
    if (showRealTime && refreshInterval > 0) {
      interval = setInterval(loadLogs, refreshInterval);
    }

    return () => {
      if (interval) {
        clearInterval(interval);
      }
    };
  }, [filter, maxEvents, showRealTime, refreshInterval]);

  // Memoized filtered logs for search
  const searchFilteredLogs = useMemo(() => {
    if (!searchTerm) return logs;

    const searchLower = searchTerm.toLowerCase();
    return logs.filter(log =>
      log.message.toLowerCase().includes(searchLower) ||
      log.action.toLowerCase().includes(searchLower) ||
      log.category.toLowerCase().includes(searchLower) ||
      JSON.stringify(log.metadata || {}).toLowerCase().includes(searchLower)
    );
  }, [logs, searchTerm]);

  const handleFilterChange = (key: keyof LogFilter, value: unknown) => {
    setFilter(prev => ({
      ...prev,
      [key]: value,
    }));
  };

  const clearFilters = () => {
    setFilter({});
    setSearchTerm('');
  };

  const exportLogs = (format: 'json' | 'csv') => {
    const data = format === 'json'
      ? auditLogger.exportLogs(filter)
      : auditLogger.exportLogsAsCSV(filter);

    const blob = new Blob([data], {
      type: format === 'json' ? 'application/json' : 'text/csv'
    });

    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `audit-logs-${new Date().toISOString().split('T')[0]}.${format}`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const clearAllLogs = () => {
    if (confirm('Are you sure you want to clear all logs? This action cannot be undone.')) {
      auditLogger.clearLogs();
      setLogs([]);
      setMetrics(null);
    }
  };

  return (
    <div className="bg-white rounded-lg shadow-lg p-6">
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 mb-2">Analytics Dashboard</h2>
        <p className="text-gray-600">Monitor system activity, user interactions, and performance metrics.</p>
      </div>

      {/* Tab Navigation */}
      <div className="flex space-x-1 border-b border-gray-200 mb-6">
        {[
          { id: 'overview', label: 'Overview' },
          { id: 'logs', label: 'Event Logs' },
          { id: 'metrics', label: 'Metrics' },
          { id: 'export', label: 'Export' },
        ].map((tab) => (
          <AccessibleButton
            key={tab.id}
            variant={selectedTab === tab.id ? 'primary' : 'ghost'}
            size="sm"
            onClick={() => setSelectedTab(tab.id as typeof selectedTab)}
            className="rounded-t-md rounded-b-none border-b-0"
          >
            {tab.label}
          </AccessibleButton>
        ))}
      </div>

      {/* Overview Tab */}
      {selectedTab === 'overview' && (
        <div className="space-y-6">
          {/* Quick Stats */}
          {metrics && (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="bg-blue-50 p-4 rounded-lg">
                <h3 className="text-sm font-medium text-blue-700">Total Events</h3>
                <p className="text-2xl font-bold text-blue-900">{metrics.totalEvents.toLocaleString()}</p>
              </div>
              <div className="bg-red-50 p-4 rounded-lg">
                <h3 className="text-sm font-medium text-red-700">Error Rate</h3>
                <p className="text-2xl font-bold text-red-900">{metrics.errorRate.toFixed(1)}%</p>
              </div>
              <div className="bg-green-50 p-4 rounded-lg">
                <h3 className="text-sm font-medium text-green-700">Avg Response Time</h3>
                <p className="text-2xl font-bold text-green-900">{metrics.avgResponseTime.toFixed(0)}ms</p>
              </div>
              <div className="bg-purple-50 p-4 rounded-lg">
                <h3 className="text-sm font-medium text-purple-700">Unique Users</h3>
                <p className="text-2xl font-bold text-purple-900">{metrics.uniqueUsers}</p>
              </div>
            </div>
          )}

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Events by Level */}
            {metrics && (
              <div className="bg-gray-50 p-4 rounded-lg">
                <h3 className="text-lg font-semibold mb-4">Events by Level</h3>
                <div className="space-y-2">
                  {Object.entries(metrics.eventsByLevel).map(([level, count]) => (
                    <div key={level} className="flex justify-between items-center">
                      <span className={`px-2 py-1 rounded text-xs font-medium ${
                        level === 'error' || level === 'critical' ? 'bg-red-100 text-red-800' :
                        level === 'warn' ? 'bg-yellow-100 text-yellow-800' :
                        level === 'info' ? 'bg-blue-100 text-blue-800' :
                        'bg-gray-100 text-gray-800'
                      }`}>
                        {level.toUpperCase()}
                      </span>
                      <span className="font-medium">{count}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Top Actions */}
            {metrics && (
              <div className="bg-gray-50 p-4 rounded-lg">
                <h3 className="text-lg font-semibold mb-4">Top Actions</h3>
                <div className="space-y-2">
                  {metrics.topActions.slice(0, 8).map((action, index) => (
                    <div key={action.action} className="flex justify-between items-center">
                      <span className="text-sm text-gray-700 truncate">
                        {index + 1}. {action.action.replace(/_/g, ' ')}
                      </span>
                      <span className="font-medium">{action.count}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Recent Events */}
          <div>
            <h3 className="text-lg font-semibold mb-4">Recent Events</h3>
            <div className="space-y-2">
              {logs.slice(0, 10).map((log) => (
                <div
                  key={log.id}
                  className={`p-3 rounded border-l-4 ${
                    log.level === 'error' || log.level === 'critical' ? 'border-red-500 bg-red-50' :
                    log.level === 'warn' ? 'border-yellow-500 bg-yellow-50' :
                    log.level === 'info' ? 'border-blue-500 bg-blue-50' :
                    'border-gray-500 bg-gray-50'
                  }`}
                >
                  <div className="flex justify-between items-start">
                    <div className="flex-1">
                      <div className="flex items-center space-x-2">
                        <span className={`px-2 py-1 rounded text-xs font-medium ${
                          log.level === 'error' || log.level === 'critical' ? 'bg-red-100 text-red-800' :
                          log.level === 'warn' ? 'bg-yellow-100 text-yellow-800' :
                          log.level === 'info' ? 'bg-blue-100 text-blue-800' :
                          'bg-gray-100 text-gray-800'
                        }`}>
                          {log.level.toUpperCase()}
                        </span>
                        <span className="text-xs text-gray-500">{log.category}</span>
                        <span className="text-xs text-gray-500">{log.action}</span>
                      </div>
                      <p className="mt-1 text-sm text-gray-800">{log.message}</p>
                    </div>
                    <span className="text-xs text-gray-500">
                      {new Date(log.timestamp).toLocaleTimeString()}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Logs Tab */}
      {selectedTab === 'logs' && (
        <div className="space-y-4">
          {/* Filters */}
          <div className="bg-gray-50 p-4 rounded-lg">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-4">
              <AccessibleSelect
                label="Level"
                hideLabel
                options={[
                  { value: '', label: 'All Levels' },
                  { value: 'debug', label: 'Debug' },
                  { value: 'info', label: 'Info' },
                  { value: 'warn', label: 'Warning' },
                  { value: 'error', label: 'Error' },
                  { value: 'critical', label: 'Critical' },
                ]}
                value={filter.level?.[0] || ''}
                onChange={(e) => handleFilterChange('level', e.target.value ? [e.target.value as LogLevel] : undefined)}
              />

              <AccessibleSelect
                label="Category"
                hideLabel
                options={[
                  { value: '', label: 'All Categories' },
                  { value: 'auth', label: 'Authentication' },
                  { value: 'content_generation', label: 'Content Generation' },
                  { value: 'project_management', label: 'Projects' },
                  { value: 'billing', label: 'Billing' },
                  { value: 'system', label: 'System' },
                  { value: 'security', label: 'Security' },
                  { value: 'performance', label: 'Performance' },
                  { value: 'user_interaction', label: 'User Interaction' },
                  { value: 'api', label: 'API' },
                  { value: 'error', label: 'Errors' },
                ]}
                value={filter.category?.[0] || ''}
                onChange={(e) => handleFilterChange('category', e.target.value ? [e.target.value as EventCategory] : undefined)}
              />

              <AccessibleInput
                label="Date From"
                hideLabel
                type="date"
                value={filter.dateFrom?.split('T')[0] || ''}
                onChange={(e) => handleFilterChange('dateFrom', e.target.value ? `${e.target.value}T00:00:00.000Z` : undefined)}
              />

              <AccessibleInput
                label="Date To"
                hideLabel
                type="date"
                value={filter.dateTo?.split('T')[0] || ''}
                onChange={(e) => handleFilterChange('dateTo', e.target.value ? `${e.target.value}T23:59:59.999Z` : undefined)}
              />
            </div>

            <div className="flex items-center justify-between">
              <AccessibleInput
                label="Search logs"
                hideLabel
                placeholder="Search logs..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="flex-1 mr-4"
              />
              <AccessibleButton variant="outline" onClick={clearFilters}>
                Clear Filters
              </AccessibleButton>
            </div>
          </div>

          {/* Logs Table */}
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Time
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Level
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Category
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Action
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Message
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    User
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {searchFilteredLogs.map((log) => (
                  <tr
                    key={log.id}
                    className={
                      log.level === 'error' || log.level === 'critical' ? 'bg-red-50' :
                      log.level === 'warn' ? 'bg-yellow-50' :
                      ''
                    }
                  >
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {new Date(log.timestamp).toLocaleString()}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={`px-2 py-1 rounded text-xs font-medium ${
                        log.level === 'error' || log.level === 'critical' ? 'bg-red-100 text-red-800' :
                        log.level === 'warn' ? 'bg-yellow-100 text-yellow-800' :
                        log.level === 'info' ? 'bg-blue-100 text-blue-800' :
                        'bg-gray-100 text-gray-800'
                      }`}>
                        {log.level.toUpperCase()}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {log.category.replace(/_/g, ' ')}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                      {log.action.replace(/_/g, ' ')}
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-900 max-w-md truncate">
                      {log.message}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {log.userId || '-'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            {searchFilteredLogs.length === 0 && (
              <div className="text-center py-8 text-gray-500">
                No logs found matching the current filters.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Metrics Tab */}
      {selectedTab === 'metrics' && metrics && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Events by Category */}
            <div className="bg-gray-50 p-4 rounded-lg">
              <h3 className="text-lg font-semibold mb-4">Events by Category</h3>
              <div className="space-y-3">
                {Object.entries(metrics.eventsByCategory).map(([category, count]) => (
                  <div key={category} className="flex justify-between items-center">
                    <span className="text-sm text-gray-700">{category.replace(/_/g, ' ')}</span>
                    <div className="flex items-center space-x-2">
                      <div
                        className="h-2 bg-blue-500 rounded"
                        style={{ width: `${Math.max(20, (count / metrics.totalEvents) * 200)}px` }}
                      />
                      <span className="text-sm font-medium w-12 text-right">{count}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* System Health */}
            <div className="bg-gray-50 p-4 rounded-lg">
              <h3 className="text-lg font-semibold mb-4">System Health</h3>
              <div className="space-y-4">
                <div className="flex justify-between">
                  <span className="text-sm text-gray-700">Error Rate</span>
                  <span className={`font-medium ${
                    metrics.errorRate > 5 ? 'text-red-600' :
                    metrics.errorRate > 2 ? 'text-yellow-600' :
                    'text-green-600'
                  }`}>
                    {metrics.errorRate.toFixed(2)}%
                  </span>
                </div>

                <div className="flex justify-between">
                  <span className="text-sm text-gray-700">Avg Response Time</span>
                  <span className={`font-medium ${
                    metrics.avgResponseTime > 1000 ? 'text-red-600' :
                    metrics.avgResponseTime > 500 ? 'text-yellow-600' :
                    'text-green-600'
                  }`}>
                    {metrics.avgResponseTime.toFixed(0)}ms
                  </span>
                </div>

                <div className="flex justify-between">
                  <span className="text-sm text-gray-700">Total Events</span>
                  <span className="font-medium">{metrics.totalEvents.toLocaleString()}</span>
                </div>

                <div className="flex justify-between">
                  <span className="text-sm text-gray-700">Unique Users</span>
                  <span className="font-medium">{metrics.uniqueUsers}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Export Tab */}
      {selectedTab === 'export' && (
        <div className="space-y-6">
          <div className="bg-gray-50 p-4 rounded-lg">
            <h3 className="text-lg font-semibold mb-4">Export Options</h3>
            <div className="space-y-4">
              <div className="flex items-center space-x-4">
                <AccessibleButton
                  variant="outline"
                  onClick={() => exportLogs('json')}
                >
                  Export as JSON
                </AccessibleButton>
                <AccessibleButton
                  variant="outline"
                  onClick={() => exportLogs('csv')}
                >
                  Export as CSV
                </AccessibleButton>
              </div>

              <div className="border-t pt-4">
                <h4 className="font-medium text-gray-900 mb-2">Refresh Settings</h4>
                <AccessibleSelect
                  label="Auto-refresh interval"
                  options={[
                    { value: '0', label: 'Disabled' },
                    { value: '1000', label: '1 second' },
                    { value: '5000', label: '5 seconds' },
                    { value: '10000', label: '10 seconds' },
                    { value: '30000', label: '30 seconds' },
                  ]}
                  value={refreshInterval.toString()}
                  onChange={(e) => setRefreshInterval(parseInt(e.target.value))}
                />
              </div>

              <div className="border-t pt-4">
                <h4 className="font-medium text-gray-900 mb-2">Danger Zone</h4>
                <AccessibleButton
                  variant="danger"
                  onClick={clearAllLogs}
                >
                  Clear All Logs
                </AccessibleButton>
                <p className="text-sm text-gray-600 mt-2">
                  This will permanently delete all audit logs. This action cannot be undone.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};