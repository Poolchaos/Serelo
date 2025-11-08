/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useEffect, useRef, useState } from 'react';
import { authService } from '../services/authService';

/**
 * SSE Event structure from backend
 */
export interface SSEEvent {
  type: 'connected' | 'job_update' | 'job_complete' | 'job_failed' | 'queued_for_processing';
  jobId?: string;
  status?: string;
  progress?: number;
  message?: string;
  postId?: string;
  error?: string;
  timestamp?: string;
}

/**
 * React hook for managing Server-Sent Events (SSE) connection.
 *
 * Establishes a long-lived connection to /api/v1/events and receives
 * real-time updates for job progress, completion, and failures.
 *
 * Features:
 * - Automatic authentication with access token
 * - Connection state tracking
 * - Auto-reconnection (handled by browser EventSource)
 * - Cleanup on unmount
 * - Error handling and logging
 *
 * @returns {Object} Connection state and latest event
 * @returns {boolean} connected - Whether SSE connection is established
 * @returns {SSEEvent | null} lastEvent - Most recent event received
 * @returns {Error | null} error - Connection error if any
 *
 * @example
 * ```tsx
 * const { connected, lastEvent, error } = useEventSource();
 *
 * useEffect(() => {
 *   if (lastEvent?.type === 'job_complete') {
 *     console.log('Job finished!', lastEvent.postId);
 *   }
 * }, [lastEvent]);
 * ```
 */
export function useEventSource() {
  const [connected, setConnected] = useState(false);
  const [lastEvent, setLastEvent] = useState<SSEEvent | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const eventSourceRef = useRef<EventSource | null>(null);
  const [isReady, setIsReady] = useState(false);

  // Wait a moment for token refresh to complete before establishing SSE connection
  useEffect(() => {
    const timer = setTimeout(() => {
      setIsReady(true);
    }, 500); // 500ms delay to allow initial token refresh

    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (!isReady) return;

    // Get access token from auth service
    const token = authService.getAccessToken();

    if (!token) {
      console.warn('[SSE] No access token available, skipping SSE connection');
      setError(new Error('Not authenticated'));
      return;
    }

    // Construct SSE endpoint URL with token as query parameter
    // (EventSource doesn't support custom headers)
    const url = `http://localhost:8000/api/v1/events?token=${token}`;

    console.log('[SSE] Establishing connection...');

    // Create EventSource connection
    const eventSource = new EventSource(url, {
      withCredentials: true, // Include cookies in requests
    });

    // Connection opened
    eventSource.onopen = () => {
      console.log('[SSE] Connection established');
      setConnected(true);
      setError(null);
    };

    // Message received
    eventSource.onmessage = (event) => {
      try {
        const data: SSEEvent = JSON.parse(event.data);
        console.log('[SSE] Event received:', data.type, data);
        setLastEvent(data);
      } catch (err) {
        console.error('[SSE] Failed to parse event data:', err, event.data);
      }
    };

    // Connection error
    eventSource.onerror = (err) => {
      console.error('[SSE] Connection error:', err);
      setConnected(false);

      // Check if connection is in CLOSED state (won't reconnect)
      if (eventSource.readyState === EventSource.CLOSED) {
        console.log('[SSE] Connection closed permanently');
        setError(new Error('SSE connection closed'));
      } else {
        // EventSource will automatically attempt to reconnect
        console.log('[SSE] Connection lost, will attempt to reconnect...');
        setError(new Error('SSE connection error (reconnecting...)'));
      }
    };

    // Store reference for cleanup
    eventSourceRef.current = eventSource;

    // Cleanup function
    return () => {
      console.log('[SSE] Closing connection');

      if (eventSourceRef.current) {
        eventSourceRef.current.close();
        eventSourceRef.current = null;
      }

      setConnected(false);
    };
  }, [isReady]); // Re-run when isReady changes

  return {
    connected,
    lastEvent,
    error,
  };
}
