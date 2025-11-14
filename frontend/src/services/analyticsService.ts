/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Analytics Service
 * Tracks user interactions and navigation patterns for data-driven UX decisions
 *
 * Integrates with PostHog for production analytics while maintaining
 * console logging for development and local event storage for debugging.
 */

import { logger } from '../utils/logger';
import { trackEvent as posthogTrackEvent, identifyUser as posthogIdentifyUser } from './analytics';

const log = logger.child({ component: 'AnalyticsService' });

interface AnalyticsEvent {
  event: string;
  properties?: Record<string, unknown>;
  timestamp: string;
}

class AnalyticsService {
  private isProduction: boolean;
  private userId: string | null = null;

  constructor() {
    this.isProduction = import.meta.env.PROD;
  }

  /**
   * Set the current user ID for event tracking
   */
  setUserId(userId: string | null) {
    this.userId = userId;
    
    // Identify user in PostHog
    if (userId) {
      posthogIdentifyUser(userId);
    }
  }

  /**
   * Track a navigation event
   */
  trackNavigation(eventName: string, properties?: Record<string, unknown>) {
    this.track(eventName, {
      ...properties,
      event_type: 'navigation',
    });
  }

  /**
   * Track a generic event
   */
  track(eventName: string, properties?: Record<string, unknown>) {
    const event: AnalyticsEvent = {
      event: eventName,
      properties: {
        ...properties,
        user_id: this.userId,
        url: window.location.href,
        path: window.location.pathname,
        referrer: document.referrer,
        user_agent: navigator.userAgent,
      },
      timestamp: new Date().toISOString(),
    };

    // In development, log to console
    if (!this.isProduction) {
      log.debug('Analytics event', {
        event: event.event,
        properties: event.properties
      });
    }

    // In production, send to analytics platform
    if (this.isProduction) {
      this.sendToAnalyticsPlatform(event);
    }

    // Store in localStorage for debugging (last 50 events)
    this.storeEventLocally(event);
  }

  /**
   * Send event to analytics platform
   */
  private sendToAnalyticsPlatform(event: AnalyticsEvent) {
    // Send to PostHog
    posthogTrackEvent(event.event, event.properties);

    // Also send to our backend for custom analytics if needed
    if (navigator.sendBeacon) {
      const blob = new Blob([JSON.stringify(event)], { type: 'application/json' });
      navigator.sendBeacon('/api/v1/analytics/events', blob);
    }
  }

  /**
   * Store event locally for debugging
   */
  private storeEventLocally(event: AnalyticsEvent) {
    try {
      const key = 'serelo_analytics_events';
      const stored = localStorage.getItem(key);
      const events: AnalyticsEvent[] = stored ? JSON.parse(stored) : [];

      // Keep only last 50 events
      events.push(event);
      if (events.length > 50) {
        events.shift();
      }

      localStorage.setItem(key, JSON.stringify(events));
    } catch (error) {
      // Ignore localStorage errors
      log.debug('Failed to store event locally', { error });
    }
  }

  /**
   * Get stored events for debugging
   */
  getStoredEvents(): AnalyticsEvent[] {
    try {
      const stored = localStorage.getItem('serelo_analytics_events');
      return stored ? JSON.parse(stored) : [];
    } catch {
      return [];
    }
  }

  /**
   * Clear stored events
   */
  clearStoredEvents() {
    localStorage.removeItem('serelo_analytics_events');
  }
}

// Export singleton instance
export const analyticsService = new AnalyticsService();

// Navigation-specific tracking helpers
export const trackNavigation = {
  /**
   * Track breadcrumb click
   */
  breadcrumbClick(targetPath: string, targetLabel: string) {
    analyticsService.trackNavigation('breadcrumb_clicked', {
      target_path: targetPath,
      target_label: targetLabel,
      current_path: window.location.pathname,
    });
  },

  /**
   * Track project card click from dashboard
   */
  projectCardClick(projectId: string, projectName: string) {
    analyticsService.trackNavigation('project_card_clicked', {
      project_id: projectId,
      project_name: projectName,
      source: 'dashboard',
    });
  },

  /**
   * Track tab navigation within project
   */
  projectTabClick(tabId: string, tabLabel: string, projectId: string) {
    analyticsService.trackNavigation('project_tab_clicked', {
      tab_id: tabId,
      tab_label: tabLabel,
      project_id: projectId,
    });
  },

  /**
   * Track header navigation link click
   */
  headerNavClick(targetPath: string, targetLabel: string) {
    analyticsService.trackNavigation('header_nav_clicked', {
      target_path: targetPath,
      target_label: targetLabel,
      current_path: window.location.pathname,
    });
  },

  /**
   * Track "Back to Dashboard" or similar back navigation
   */
  backNavigation(targetPath: string, reason: string = 'manual') {
    analyticsService.trackNavigation('back_navigation', {
      target_path: targetPath,
      reason, // 'manual', 'breadcrumb', 'error', etc.
      current_path: window.location.pathname,
    });
  },
};
