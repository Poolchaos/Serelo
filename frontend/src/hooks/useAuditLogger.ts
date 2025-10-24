/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useCallback, useEffect, useRef } from 'react';
import { auditLogger } from '../services/auditLogger';
import type {
  AuthEvent,
  ContentGenerationEvent,
  ProjectEvent,
  BillingEvent,
  SystemEvent,
  SecurityEvent,
  PerformanceEvent,
  UserInteractionEvent,
  APIEvent,
  ErrorEvent,
  LogLevel,
} from '../services/auditLogger';

export interface UseAuditLoggerConfig {
  autoLogPageViews?: boolean;
  autoLogUserInteractions?: boolean;
  autoLogAPIRequests?: boolean;
  autoLogErrors?: boolean;
}

export interface AuditLoggerMethods {
  // Specific event loggers
  logAuth: (action: AuthEvent['action'], message: string, metadata?: AuthEvent['metadata'], level?: LogLevel) => void;
  logContentGeneration: (action: ContentGenerationEvent['action'], message: string, metadata?: ContentGenerationEvent['metadata'], level?: LogLevel) => void;
  logProject: (action: ProjectEvent['action'], message: string, metadata?: ProjectEvent['metadata'], level?: LogLevel) => void;
  logBilling: (action: BillingEvent['action'], message: string, metadata?: BillingEvent['metadata'], level?: LogLevel) => void;
  logSystem: (action: SystemEvent['action'], message: string, metadata?: SystemEvent['metadata'], level?: LogLevel) => void;
  logSecurity: (action: SecurityEvent['action'], message: string, metadata?: SecurityEvent['metadata'], level?: LogLevel) => void;
  logPerformance: (action: PerformanceEvent['action'], message: string, metadata?: PerformanceEvent['metadata'], level?: LogLevel) => void;
  logUserInteraction: (action: UserInteractionEvent['action'], message: string, metadata?: UserInteractionEvent['metadata'], level?: LogLevel) => void;
  logAPI: (action: APIEvent['action'], message: string, metadata?: APIEvent['metadata'], level?: LogLevel) => void;
  logError: (action: ErrorEvent['action'], message: string, metadata?: ErrorEvent['metadata'], level?: LogLevel) => void;

  // Convenience methods
  logPageView: (pageUrl?: string) => void;
  logButtonClick: (buttonId: string, context?: string) => void;
  logFormSubmit: (formName: string, success: boolean, errorMessage?: string) => void;
  logAPICall: (endpoint: string, method: string, startTime: number, success: boolean, statusCode?: number, errorMessage?: string) => void;
  logComponentError: (componentName: string, error: Error) => void;

  // Performance helpers
  startTimer: (label: string) => () => void;
  measurePerformance: <T>(label: string, fn: () => T) => T;
  measurePerformanceAsync: <T>(label: string, fn: () => Promise<T>) => Promise<T>;
}

/**
 * Hook for comprehensive audit logging throughout the application
 */
export function useAuditLogger(config: UseAuditLoggerConfig = {}): AuditLoggerMethods {
  const {
    autoLogPageViews = true,
    autoLogErrors = true,
  } = config;

  const timers = useRef<Record<string, number>>({});

  // Auto-log page views
  useEffect(() => {
    if (autoLogPageViews) {
      auditLogger.logUserInteractionEvent(
        'page_view',
        `Page viewed: ${window.location.pathname}`,
        {
          pageUrl: window.location.href,
        }
      );
    }
  }, [autoLogPageViews]);

  // Auto-log errors
  useEffect(() => {
    if (!autoLogErrors) return;

    const handleError = (event: globalThis.ErrorEvent) => {
      auditLogger.logErrorEvent(
        'javascript_error',
        `Unhandled error: ${event.message}`,
        {
          errorType: 'JavaScript Error',
          errorMessage: event.message,
          filename: event.filename,
          lineno: event.lineno,
          colno: event.colno,
          stack: event.error?.stack,
          recoverable: false,
        }
      );
    };

    const handleRejection = (event: PromiseRejectionEvent) => {
      auditLogger.logErrorEvent(
        'javascript_error',
        `Unhandled promise rejection: ${event.reason}`,
        {
          errorType: 'Promise Rejection',
          errorMessage: String(event.reason),
          stack: event.reason?.stack,
          recoverable: false,
        }
      );
    };

    window.addEventListener('error', handleError);
    window.addEventListener('unhandledrejection', handleRejection);

    return () => {
      window.removeEventListener('error', handleError);
      window.removeEventListener('unhandledrejection', handleRejection);
    };
  }, [autoLogErrors]);

  // Specific event loggers
  const logAuth = useCallback((
    action: AuthEvent['action'],
    message: string,
    metadata?: AuthEvent['metadata'],
    level: LogLevel = 'info'
  ) => {
    auditLogger.logAuthEvent(action, message, metadata, level);
  }, []);

  const logContentGeneration = useCallback((
    action: ContentGenerationEvent['action'],
    message: string,
    metadata?: ContentGenerationEvent['metadata'],
    level: LogLevel = 'info'
  ) => {
    auditLogger.logContentGenerationEvent(action, message, metadata, level);
  }, []);

  const logProject = useCallback((
    action: ProjectEvent['action'],
    message: string,
    metadata?: ProjectEvent['metadata'],
    level: LogLevel = 'info'
  ) => {
    auditLogger.logProjectEvent(action, message, metadata, level);
  }, []);

  const logBilling = useCallback((
    action: BillingEvent['action'],
    message: string,
    metadata?: BillingEvent['metadata'],
    level: LogLevel = 'info'
  ) => {
    auditLogger.logBillingEvent(action, message, metadata, level);
  }, []);

  const logSystem = useCallback((
    action: SystemEvent['action'],
    message: string,
    metadata?: SystemEvent['metadata'],
    level: LogLevel = 'info'
  ) => {
    auditLogger.logSystemEvent(action, message, metadata, level);
  }, []);

  const logSecurity = useCallback((
    action: SecurityEvent['action'],
    message: string,
    metadata?: SecurityEvent['metadata'],
    level: LogLevel = 'warn'
  ) => {
    auditLogger.logSecurityEvent(action, message, metadata, level);
  }, []);

  const logPerformance = useCallback((
    action: PerformanceEvent['action'],
    message: string,
    metadata?: PerformanceEvent['metadata'],
    level: LogLevel = 'debug'
  ) => {
    auditLogger.logPerformanceEvent(action, message, metadata, level);
  }, []);

  const logUserInteraction = useCallback((
    action: UserInteractionEvent['action'],
    message: string,
    metadata?: UserInteractionEvent['metadata'],
    level: LogLevel = 'debug'
  ) => {
    auditLogger.logUserInteractionEvent(action, message, metadata, level);
  }, []);

  const logAPI = useCallback((
    action: APIEvent['action'],
    message: string,
    metadata?: APIEvent['metadata'],
    level: LogLevel = 'debug'
  ) => {
    auditLogger.logAPIEvent(action, message, metadata, level);
  }, []);

  const logError = useCallback((
    action: ErrorEvent['action'],
    message: string,
    metadata?: ErrorEvent['metadata'],
    level: LogLevel = 'error'
  ) => {
    auditLogger.logErrorEvent(action, message, metadata, level);
  }, []);

  // Convenience methods
  const logPageView = useCallback((pageUrl?: string) => {
    logUserInteraction(
      'page_view',
      `Page viewed: ${pageUrl || window.location.pathname}`,
      {
        pageUrl: pageUrl || window.location.href,
      }
    );
  }, [logUserInteraction]);

  const logButtonClick = useCallback((buttonId: string, context?: string) => {
    logUserInteraction(
      'button_click',
      `Button clicked: ${buttonId}${context ? ` (${context})` : ''}`,
      {
        buttonId,
        pageUrl: window.location.href,
      }
    );
  }, [logUserInteraction]);

  const logFormSubmit = useCallback((formName: string, success: boolean, errorMessage?: string) => {
    logUserInteraction(
      'form_submit',
      `Form ${success ? 'submitted successfully' : 'submission failed'}: ${formName}`,
      {
        formName,
        success,
        errorMessage,
        pageUrl: window.location.href,
      },
      success ? 'info' : 'warn'
    );
  }, [logUserInteraction]);

  const logAPICall = useCallback((
    endpoint: string,
    method: string,
    startTime: number,
    success: boolean,
    statusCode?: number,
    errorMessage?: string
  ) => {
    const responseTime = Date.now() - startTime;

    logAPI(
      success ? 'request_completed' : 'request_failed',
      `API ${method} ${endpoint} ${success ? 'completed' : 'failed'}`,
      {
        endpoint,
        method,
        statusCode,
        responseTime,
        errorCode: errorMessage,
      },
      success ? 'debug' : 'warn'
    );
  }, [logAPI]);

  const logComponentError = useCallback((componentName: string, error: Error) => {
    logError(
      'javascript_error',
      `Component error in ${componentName}: ${error.message}`,
      {
        errorType: 'Component Error',
        errorMessage: error.message,
        stack: error.stack,
        componentName,
        recoverable: true,
      }
    );
  }, [logError]);

  // Performance helpers
  const startTimer = useCallback((label: string) => {
    const startTime = Date.now();
    timers.current[label] = startTime;

    return () => {
      const endTime = Date.now();
      const duration = endTime - startTime;

      logPerformance(
        'api_response',
        `Performance timer: ${label}`,
        {
          duration,
          endpoint: label,
        }
      );

      delete timers.current[label];
      return duration;
    };
  }, [logPerformance]);

  const measurePerformance = useCallback(<T>(label: string, fn: () => T): T => {
    const startTime = Date.now();

    try {
      const result = fn();
      const duration = Date.now() - startTime;

      logPerformance(
        'api_response',
        `Performance measurement: ${label}`,
        {
          duration,
          endpoint: label,
        }
      );

      return result;
    } catch (error) {
      const duration = Date.now() - startTime;

      logPerformance(
        'api_response',
        `Performance measurement failed: ${label}`,
        {
          duration,
          endpoint: label,
        },
        'warn'
      );

      throw error;
    }
  }, [logPerformance]);

  const measurePerformanceAsync = useCallback(async <T>(label: string, fn: () => Promise<T>): Promise<T> => {
    const startTime = Date.now();

    try {
      const result = await fn();
      const duration = Date.now() - startTime;

      logPerformance(
        'api_response',
        `Async performance measurement: ${label}`,
        {
          duration,
          endpoint: label,
        }
      );

      return result;
    } catch (error) {
      const duration = Date.now() - startTime;

      logPerformance(
        'api_response',
        `Async performance measurement failed: ${label}`,
        {
          duration,
          endpoint: label,
        },
        'warn'
      );

      throw error;
    }
  }, [logPerformance]);

  return {
    logAuth,
    logContentGeneration,
    logProject,
    logBilling,
    logSystem,
    logSecurity,
    logPerformance,
    logUserInteraction,
    logAPI,
    logError,
    logPageView,
    logButtonClick,
    logFormSubmit,
    logAPICall,
    logComponentError,
    startTimer,
    measurePerformance,
    measurePerformanceAsync,
  };
}