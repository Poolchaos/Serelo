/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Structured Logger Utility
 *
 * Provides consistent, structured logging across the application.
 * Automatically suppresses debug/info logs in production.
 *
 * Usage:
 *   import { logger } from './utils/logger';
 *   logger.debug('User action', { userId: '123', action: 'click' });
 *   logger.info('Operation completed', { duration: 1234 });
 *   logger.warn('Unexpected condition', { details: '...' });
 *   logger.error('Operation failed', { error: err, context: '...' });
 */

export enum LogLevel {
  DEBUG = 0,
  INFO = 1,
  WARN = 2,
  ERROR = 3,
}

interface LogContext {
  [key: string]: unknown;
}

interface LogEntry {
  timestamp: string;
  level: string;
  component?: string;
  message: string;
  context?: LogContext;
  correlationId?: string;
}

class Logger {
  private isDevelopment: boolean;
  private minLevel: LogLevel;

  constructor() {
    this.isDevelopment = import.meta.env.DEV;
    // In production, only show warnings and errors
    this.minLevel = this.isDevelopment ? LogLevel.DEBUG : LogLevel.WARN;
  }

  /**
   * Set minimum log level (useful for testing or debugging)
   */
  setMinLevel(level: LogLevel): void {
    this.minLevel = level;
  }

  /**
   * Format log entry as structured JSON
   */
  private formatEntry(level: string, message: string, context?: LogContext): LogEntry {
    const entry: LogEntry = {
      timestamp: new Date().toISOString(),
      level,
      message,
    };

    // Add context if provided
    if (context) {
      entry.context = context;

      // Extract component name if provided
      if (context.component && typeof context.component === 'string') {
        entry.component = context.component;
      }

      // Extract correlation ID if provided
      if (context.correlationId && typeof context.correlationId === 'string') {
        entry.correlationId = context.correlationId;
      }
    }

    return entry;
  }

  /**
   * Output log entry to console with appropriate method
   */
  private output(level: LogLevel, levelName: string, message: string, context?: LogContext): void {
    if (level < this.minLevel) {
      return; // Skip logs below minimum level
    }

    const entry = this.formatEntry(levelName, message, context);

    // In development, use pretty formatting
    if (this.isDevelopment) {
      const prefix = `[${entry.timestamp}] [${levelName}]${entry.component ? ` [${entry.component}]` : ''}`;

      switch (level) {
        case LogLevel.DEBUG:
          // eslint-disable-next-line no-console
          console.debug(prefix, message, context || '');
          break;
        case LogLevel.INFO:
          // eslint-disable-next-line no-console
          console.info(prefix, message, context || '');
          break;
        case LogLevel.WARN:
          // eslint-disable-next-line no-console
          console.warn(prefix, message, context || '');
          break;
        case LogLevel.ERROR:
          // eslint-disable-next-line no-console
          console.error(prefix, message, context || '');
          break;
      }
    } else {
      // In production, use structured JSON
      const output = JSON.stringify(entry);

      switch (level) {
        case LogLevel.WARN:
          // eslint-disable-next-line no-console
          console.warn(output);
          break;
        case LogLevel.ERROR:
          // eslint-disable-next-line no-console
          console.error(output);
          break;
        // Debug and Info are suppressed in production (minLevel check above)
      }
    }
  }

  /**
   * Log debug information (development only)
   */
  debug(message: string, context?: LogContext): void {
    this.output(LogLevel.DEBUG, 'DEBUG', message, context);
  }

  /**
   * Log informational messages (development only)
   */
  info(message: string, context?: LogContext): void {
    this.output(LogLevel.INFO, 'INFO', message, context);
  }

  /**
   * Log warnings (shown in production)
   */
  warn(message: string, context?: LogContext): void {
    this.output(LogLevel.WARN, 'WARN', message, context);
  }

  /**
   * Log errors (shown in production)
   */
  error(message: string, context?: LogContext): void {
    this.output(LogLevel.ERROR, 'ERROR', message, context);
  }

  /**
   * Create a child logger with preset context (e.g., component name)
   */
  child(presetContext: LogContext): Logger {
    const childLogger = new Logger();
    childLogger.minLevel = this.minLevel;

    // Override methods to include preset context
    const originalDebug = childLogger.debug.bind(childLogger);
    const originalInfo = childLogger.info.bind(childLogger);
    const originalWarn = childLogger.warn.bind(childLogger);
    const originalError = childLogger.error.bind(childLogger);

    childLogger.debug = (message: string, context?: LogContext) => {
      originalDebug(message, { ...presetContext, ...context });
    };

    childLogger.info = (message: string, context?: LogContext) => {
      originalInfo(message, { ...presetContext, ...context });
    };

    childLogger.warn = (message: string, context?: LogContext) => {
      originalWarn(message, { ...presetContext, ...context });
    };

    childLogger.error = (message: string, context?: LogContext) => {
      originalError(message, { ...presetContext, ...context });
    };

    return childLogger;
  }
}

// Export singleton instance
export const logger = new Logger();

// Export for testing or custom configurations
export { Logger };
