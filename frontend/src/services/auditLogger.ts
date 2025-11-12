/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Audit Logging Service
 * Comprehensive logging system for user actions, system events, and performance metrics
 */

import { logger } from '../utils/logger';

const log = logger.child({ component: 'AuditLogger' });

export type LogLevel = 'debug' | 'info' | 'warn' | 'error' | 'critical';

export type EventCategory =
  | 'auth'
  | 'content_generation'
  | 'project_management'
  | 'billing'
  | 'system'
  | 'security'
  | 'performance'
  | 'user_interaction'
  | 'api'
  | 'error';

export interface BaseLogEvent {
  id: string;
  timestamp: string;
  level: LogLevel;
  category: EventCategory;
  action: string;
  message: string;
  userId?: string;
  sessionId: string;
  userAgent: string;
  ipAddress?: string;
  metadata?: Record<string, unknown>;
}

export interface AuthEvent extends BaseLogEvent {
  category: 'auth';
  action:
    | 'login'
    | 'logout'
    | 'register'
    | 'password_reset'
    | 'token_refresh'
    | 'failed_login'
    | 'oauth_login_initiated'
    | 'oauth_login_success'
    | 'oauth_login_failed'
    | 'oauth_link_initiated'
    | 'oauth_link_success'
    | 'oauth_link_failed'
    | 'oauth_unlink_initiated'
    | 'oauth_unlink_success'
    | 'oauth_unlink_failed';
  metadata?: {
    email?: string;
    loginMethod?: string;
    failureReason?: string;
    tokenType?: string;
    provider?: string;
    accountLinked?: boolean;
    scenario?: string;
  };
}

export interface ContentGenerationEvent extends BaseLogEvent {
  category: 'content_generation';
  action: 'generate_started' | 'generate_completed' | 'generate_failed' | 'content_exported';
  metadata?: {
    projectId?: string;
    contentType?: string;
    promptLength?: number;
    generationTime?: number;
    creditsUsed?: number;
    outputLength?: number;
    model?: string;
  };
}

export interface ProjectEvent extends BaseLogEvent {
  category: 'project_management';
  action: 'project_created' | 'project_updated' | 'project_deleted' | 'project_exported';
  metadata?: {
    projectId?: string;
    projectName?: string;
    postCount?: number;
    exportFormat?: string;
  };
}

export interface BillingEvent extends BaseLogEvent {
  category: 'billing';
  action: 'subscription_created' | 'subscription_updated' | 'payment_success' | 'payment_failed' | 'usage_limit_reached';
  metadata?: {
    plan?: string;
    amount?: number;
    currency?: string;
    stripeSessionId?: string;
    creditsRemaining?: number;
  };
}

export interface SystemEvent extends BaseLogEvent {
  category: 'system';
  action: 'startup' | 'shutdown' | 'config_updated' | 'health_check' | 'backup_created';
  metadata?: {
    version?: string;
    environment?: string;
    configChanges?: string[];
    healthStatus?: string;
  };
}

export interface SecurityEvent extends BaseLogEvent {
  category: 'security';
  action: 'csrf_token_generated' | 'suspicious_activity' | 'rate_limit_exceeded' | 'unauthorized_access' | 'data_breach_detected';
  metadata?: {
    endpoint?: string;
    requestCount?: number;
    blockDuration?: number;
    threatLevel?: 'low' | 'medium' | 'high' | 'critical';
  };
}

export interface PerformanceEvent extends BaseLogEvent {
  category: 'performance';
  action: 'page_load' | 'api_response' | 'slow_query' | 'memory_usage' | 'cache_hit' | 'cache_miss';
  metadata?: {
    duration?: number;
    endpoint?: string;
    queryTime?: number;
    memoryUsage?: number;
    cacheKey?: string;
    pageUrl?: string;
    domContentLoaded?: number;
    firstContentfulPaint?: number;
  };
}

export interface UserInteractionEvent extends BaseLogEvent {
  category: 'user_interaction';
  action: 'page_view' | 'button_click' | 'form_submit' | 'download' | 'search' | 'filter_applied';
  metadata?: {
    pageUrl?: string;
    buttonId?: string;
    formName?: string;
    downloadType?: string;
    searchQuery?: string;
    filterCriteria?: Record<string, unknown>;
    success?: boolean;
    errorMessage?: string;
  };
}

export interface APIEvent extends BaseLogEvent {
  category: 'api';
  action: 'request_started' | 'request_completed' | 'request_failed' | 'rate_limited';
  metadata?: {
    endpoint?: string;
    method?: string;
    statusCode?: number;
    responseTime?: number;
    requestSize?: number;
    responseSize?: number;
    errorCode?: string;
  };
}

export interface ErrorEvent extends BaseLogEvent {
  category: 'error';
  action: 'javascript_error' | 'api_error' | 'validation_error' | 'network_error' | 'timeout_error';
  metadata?: {
    errorType?: string;
    errorMessage?: string;
    stack?: string;
    componentName?: string;
    endpoint?: string;
    recoverable?: boolean;
    filename?: string;
    lineno?: number;
    colno?: number;
  };
}

export type LogEvent =
  | AuthEvent
  | ContentGenerationEvent
  | ProjectEvent
  | BillingEvent
  | SystemEvent
  | SecurityEvent
  | PerformanceEvent
  | UserInteractionEvent
  | APIEvent
  | ErrorEvent;

export interface LogFilter {
  level?: LogLevel[];
  category?: EventCategory[];
  action?: string[];
  userId?: string;
  dateFrom?: string;
  dateTo?: string;
  search?: string;
}

export interface LogMetrics {
  totalEvents: number;
  eventsByLevel: Record<LogLevel, number>;
  eventsByCategory: Record<EventCategory, number>;
  topActions: Array<{ action: string; count: number }>;
  errorRate: number;
  avgResponseTime: number;
  uniqueUsers: number;
}

class AuditLoggingService {
  private logs: LogEvent[] = [];
  private sessionId: string;
  private maxLogsInMemory = 1000;
  private flushInterval = 30000; // 30 seconds
  private isInitialized = false;

  constructor() {
    this.sessionId = this.generateSessionId();
    this.initialize();
  }

  /**
   * Initialize the logging service
   */
  private initialize(): void {
    if (this.isInitialized) return;

    // Load logs from localStorage
    this.loadLogsFromStorage();

    // Set up periodic flushing to storage
    setInterval(() => {
      this.flushToStorage();
    }, this.flushInterval);

    // Log service startup
    this.logSystemEvent('startup', 'Audit logging service initialized', {
      version: '1.0.0',
      environment: import.meta.env.MODE,
    });

    // Set up global error handlers
    this.setupGlobalErrorHandling();

    // Set up performance monitoring
    this.setupPerformanceMonitoring();

    // Set up unload handler
    window.addEventListener('beforeunload', () => {
      this.flushToStorage();
    });

    this.isInitialized = true;
  }

  /**
   * Generate unique session ID
   */
  private generateSessionId(): string {
    return `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * Create base log event structure
   */
  private createBaseEvent(
    level: LogLevel,
    category: EventCategory,
    action: string,
    message: string,
    metadata?: Record<string, unknown>
  ): BaseLogEvent {
    return {
      id: `log_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      timestamp: new Date().toISOString(),
      level,
      category,
      action,
      message,
      sessionId: this.sessionId,
      userAgent: navigator.userAgent,
      metadata,
    };
  }

  /**
   * Log authentication events
   */
  logAuthEvent(
    action: AuthEvent['action'],
    message: string,
    metadata?: AuthEvent['metadata'],
    level: LogLevel = 'info'
  ): void {
    const event: AuthEvent = {
      ...this.createBaseEvent(level, 'auth', action, message, metadata),
      category: 'auth',
      action,
    };
    this.addLog(event);
  }

  /**
   * Log content generation events
   */
  logContentGenerationEvent(
    action: ContentGenerationEvent['action'],
    message: string,
    metadata?: ContentGenerationEvent['metadata'],
    level: LogLevel = 'info'
  ): void {
    const event: ContentGenerationEvent = {
      ...this.createBaseEvent(level, 'content_generation', action, message, metadata),
      category: 'content_generation',
      action,
    };
    this.addLog(event);
  }

  /**
   * Log project management events
   */
  logProjectEvent(
    action: ProjectEvent['action'],
    message: string,
    metadata?: ProjectEvent['metadata'],
    level: LogLevel = 'info'
  ): void {
    const event: ProjectEvent = {
      ...this.createBaseEvent(level, 'project_management', action, message, metadata),
      category: 'project_management',
      action,
    };
    this.addLog(event);
  }

  /**
   * Log billing events
   */
  logBillingEvent(
    action: BillingEvent['action'],
    message: string,
    metadata?: BillingEvent['metadata'],
    level: LogLevel = 'info'
  ): void {
    const event: BillingEvent = {
      ...this.createBaseEvent(level, 'billing', action, message, metadata),
      category: 'billing',
      action,
    };
    this.addLog(event);
  }

  /**
   * Log system events
   */
  logSystemEvent(
    action: SystemEvent['action'],
    message: string,
    metadata?: SystemEvent['metadata'],
    level: LogLevel = 'info'
  ): void {
    const event: SystemEvent = {
      ...this.createBaseEvent(level, 'system', action, message, metadata),
      category: 'system',
      action,
    };
    this.addLog(event);
  }

  /**
   * Log security events
   */
  logSecurityEvent(
    action: SecurityEvent['action'],
    message: string,
    metadata?: SecurityEvent['metadata'],
    level: LogLevel = 'warn'
  ): void {
    const event: SecurityEvent = {
      ...this.createBaseEvent(level, 'security', action, message, metadata),
      category: 'security',
      action,
    };
    this.addLog(event);
  }

  /**
   * Log performance events
   */
  logPerformanceEvent(
    action: PerformanceEvent['action'],
    message: string,
    metadata?: PerformanceEvent['metadata'],
    level: LogLevel = 'debug'
  ): void {
    const event: PerformanceEvent = {
      ...this.createBaseEvent(level, 'performance', action, message, metadata),
      category: 'performance',
      action,
    };
    this.addLog(event);
  }

  /**
   * Log user interaction events
   */
  logUserInteractionEvent(
    action: UserInteractionEvent['action'],
    message: string,
    metadata?: UserInteractionEvent['metadata'],
    level: LogLevel = 'debug'
  ): void {
    const event: UserInteractionEvent = {
      ...this.createBaseEvent(level, 'user_interaction', action, message, metadata),
      category: 'user_interaction',
      action,
    };
    this.addLog(event);
  }

  /**
   * Log API events
   */
  logAPIEvent(
    action: APIEvent['action'],
    message: string,
    metadata?: APIEvent['metadata'],
    level: LogLevel = 'debug'
  ): void {
    const event: APIEvent = {
      ...this.createBaseEvent(level, 'api', action, message, metadata),
      category: 'api',
      action,
    };
    this.addLog(event);
  }

  /**
   * Log error events
   */
  logErrorEvent(
    action: ErrorEvent['action'],
    message: string,
    metadata?: ErrorEvent['metadata'],
    level: LogLevel = 'error'
  ): void {
    const event: ErrorEvent = {
      ...this.createBaseEvent(level, 'error', action, message, metadata),
      category: 'error',
      action,
    };
    this.addLog(event);
  }

  /**
   * Add log to collection
   */
  private addLog(event: LogEvent): void {
    // Add user ID if available
    const userId = this.getCurrentUserId();
    if (userId) {
      event.userId = userId;
    }

    this.logs.push(event);

    // Keep only recent logs in memory
    if (this.logs.length > this.maxLogsInMemory) {
      this.logs = this.logs.slice(-this.maxLogsInMemory);
    }

    // Console log for development
    if (import.meta.env.DEV) {
      this.consoleLog(event);
    }

    // Immediate flush for critical events
    if (event.level === 'critical' || event.level === 'error') {
      this.flushToStorage();
    }
  }

  /**
   * Get current user ID from auth context
   */
  private getCurrentUserId(): string | undefined {
    // This would typically come from your auth service
    try {
      const authData = localStorage.getItem('authData');
      if (authData) {
        const parsed = JSON.parse(authData);
        return parsed.user?.id;
      }
    } catch (error) {
      // Ignore parsing errors
    }
    return undefined;
  }

  /**
   * Console log for development
   */
  private consoleLog(event: LogEvent): void {
    const style = this.getConsoleStyle(event.level);
    const prefix = `[${event.category.toUpperCase()}:${event.action}]`;

    console.log(
      `%c${prefix} ${event.message}`,
      style,
      event.metadata || ''
    );
  }

  /**
   * Get console style for log level
   */
  private getConsoleStyle(level: LogLevel): string {
    const styles = {
      debug: 'color: #6b7280',
      info: 'color: #3b82f6',
      warn: 'color: #f59e0b',
      error: 'color: #ef4444',
      critical: 'color: #dc2626; font-weight: bold',
    };
    return styles[level];
  }

  /**
   * Set up global error handling
   */
  private setupGlobalErrorHandling(): void {
    // JavaScript errors
    window.addEventListener('error', (event) => {
      this.logErrorEvent('javascript_error', `JavaScript error: ${event.message}`, {
        errorType: 'JavaScript Error',
        errorMessage: event.message,
        filename: event.filename,
        lineno: event.lineno,
        colno: event.colno,
        stack: event.error?.stack,
        recoverable: false,
      });
    });

    // Promise rejections
    window.addEventListener('unhandledrejection', (event) => {
      this.logErrorEvent('javascript_error', `Unhandled promise rejection: ${event.reason}`, {
        errorType: 'Promise Rejection',
        errorMessage: String(event.reason),
        stack: event.reason?.stack,
        recoverable: false,
      });
    });
  }

  /**
   * Set up performance monitoring
   */
  private setupPerformanceMonitoring(): void {
    // Page load performance
    window.addEventListener('load', () => {
      setTimeout(() => {
        const navigation = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming;
        if (navigation) {
          this.logPerformanceEvent('page_load', 'Page loaded', {
            duration: navigation.loadEventEnd - navigation.fetchStart,
            pageUrl: window.location.href,
            domContentLoaded: navigation.domContentLoadedEventEnd - navigation.fetchStart,
            firstContentfulPaint: this.getFirstContentfulPaint(),
          });
        }
      }, 0);
    });
  }

  /**
   * Get First Contentful Paint timing
   */
  private getFirstContentfulPaint(): number | undefined {
    const paintEntries = performance.getEntriesByType('paint');
    const fcp = paintEntries.find(entry => entry.name === 'first-contentful-paint');
    return fcp?.startTime;
  }

  /**
   * Get filtered logs
   */
  getLogs(filter?: LogFilter): LogEvent[] {
    let filteredLogs = [...this.logs];

    if (filter) {
      if (filter.level) {
        filteredLogs = filteredLogs.filter(log => filter.level!.includes(log.level));
      }
      if (filter.category) {
        filteredLogs = filteredLogs.filter(log => filter.category!.includes(log.category));
      }
      if (filter.action) {
        filteredLogs = filteredLogs.filter(log => filter.action!.includes(log.action));
      }
      if (filter.userId) {
        filteredLogs = filteredLogs.filter(log => log.userId === filter.userId);
      }
      if (filter.dateFrom) {
        filteredLogs = filteredLogs.filter(log => log.timestamp >= filter.dateFrom!);
      }
      if (filter.dateTo) {
        filteredLogs = filteredLogs.filter(log => log.timestamp <= filter.dateTo!);
      }
      if (filter.search) {
        const searchLower = filter.search.toLowerCase();
        filteredLogs = filteredLogs.filter(log =>
          log.message.toLowerCase().includes(searchLower) ||
          log.action.toLowerCase().includes(searchLower) ||
          JSON.stringify(log.metadata || {}).toLowerCase().includes(searchLower)
        );
      }
    }

    return filteredLogs.sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime());
  }

  /**
   * Get log metrics
   */
  getMetrics(filter?: LogFilter): LogMetrics {
    const logs = this.getLogs(filter);

    const eventsByLevel: Record<LogLevel, number> = {
      debug: 0,
      info: 0,
      warn: 0,
      error: 0,
      critical: 0,
    };

    const eventsByCategory: Record<EventCategory, number> = {
      auth: 0,
      content_generation: 0,
      project_management: 0,
      billing: 0,
      system: 0,
      security: 0,
      performance: 0,
      user_interaction: 0,
      api: 0,
      error: 0,
    };

    const actionCounts: Record<string, number> = {};
    const uniqueUsers = new Set<string>();
    let totalResponseTime = 0;
    let responseTimeCount = 0;

    logs.forEach(log => {
      eventsByLevel[log.level]++;
      eventsByCategory[log.category]++;

      actionCounts[log.action] = (actionCounts[log.action] || 0) + 1;

      if (log.userId) {
        uniqueUsers.add(log.userId);
      }

      // Calculate average response time from API events
      if (log.category === 'api' && log.metadata?.responseTime) {
        totalResponseTime += log.metadata.responseTime as number;
        responseTimeCount++;
      }
    });

    const topActions = Object.entries(actionCounts)
      .sort(([, a], [, b]) => b - a)
      .slice(0, 10)
      .map(([action, count]) => ({ action, count }));

    const errorCount = eventsByLevel.error + eventsByLevel.critical;
    const errorRate = logs.length > 0 ? (errorCount / logs.length) * 100 : 0;
    const avgResponseTime = responseTimeCount > 0 ? totalResponseTime / responseTimeCount : 0;

    return {
      totalEvents: logs.length,
      eventsByLevel,
      eventsByCategory,
      topActions,
      errorRate,
      avgResponseTime,
      uniqueUsers: uniqueUsers.size,
    };
  }

  /**
   * Export logs as JSON
   */
  exportLogs(filter?: LogFilter): string {
    const logs = this.getLogs(filter);
    return JSON.stringify(logs, null, 2);
  }

  /**
   * Export logs as CSV
   */
  exportLogsAsCSV(filter?: LogFilter): string {
    const logs = this.getLogs(filter);
    if (logs.length === 0) return '';

    const headers = ['timestamp', 'level', 'category', 'action', 'message', 'userId', 'sessionId'];
    const csvRows = [headers.join(',')];

    logs.forEach(log => {
      const row = [
        log.timestamp,
        log.level,
        log.category,
        log.action,
        `"${log.message.replace(/"/g, '""')}"`,
        log.userId || '',
        log.sessionId,
      ];
      csvRows.push(row.join(','));
    });

    return csvRows.join('\n');
  }

  /**
   * Clear logs from memory
   */
  clearLogs(): void {
    this.logs = [];
    localStorage.removeItem('auditLogs');
    this.logSystemEvent('startup', 'Audit logs cleared');
  }

  /**
   * Save logs to localStorage
   */
  private flushToStorage(): void {
    try {
      const logsToStore = this.logs.slice(-500); // Store only recent logs
      localStorage.setItem('auditLogs', JSON.stringify(logsToStore));
    } catch (error) {
      log.error('Failed to save logs to storage', { error });
    }
  }

  /**
   * Load logs from localStorage
   */
  private loadLogsFromStorage(): void {
    try {
      const storedLogs = localStorage.getItem('auditLogs');
      if (storedLogs) {
        const parsed = JSON.parse(storedLogs) as LogEvent[];
        this.logs = Array.isArray(parsed) ? parsed : [];
      }
    } catch (error) {
      log.error('Failed to load logs from storage', { error });
      this.logs = [];
    }
  }
}

export const auditLogger = new AuditLoggingService();