/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, useEffect, useRef } from 'react';
import toast from 'react-hot-toast';
import { logger } from '../utils/logger';
import { authService } from '../services/authService';

const log = logger.child({ component: 'useSseJobProgress' });

interface BulkPostStatus {
  rowIndex: number;
  topic: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  postId?: string;
  jobId: string;
  errorMessage?: string;
  progressMessage?: string;

  // Retry support fields
  errorType?: 'retriable' | 'permanent';
  retryCount?: number;
  lastRetryAt?: string;
}

interface BulkJobProgress {
  bulkJobId: string;
  totalPosts: number;
  completedPosts: number;
  failedPosts: number;
  runningPosts: number;
  pendingPosts: number;
  postsStatus: BulkPostStatus[];
  overallStatus: 'pending' | 'running' | 'completed' | 'failed';
}

interface UseSseJobProgressReturn {
  progress: BulkJobProgress | null;
  isLoading: boolean;
  error: string | null;
  isConnected: boolean;
}

/**
 * Custom hook for managing SSE connection to bulk job progress
 *
 * Single source of truth for real-time progress updates
 * Handles connection, state management, and cleanup automatically
 */
export function useSseJobProgress(bulkJobId: string | null): UseSseJobProgressReturn {
  const [progress, setProgress] = useState<BulkJobProgress | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isConnected, setIsConnected] = useState(false);

  const eventSourceRef = useRef<EventSource | null>(null);

  useEffect(() => {
    if (!bulkJobId) {
      setIsLoading(false);
      setProgress(null);
      setIsConnected(false);
      return;
    }

    const token = authService.getAccessToken();
    if (!token) {
      setError('Authentication token not found');
      setIsLoading(false);
      return;
    }

    // Fetch initial progress
    const fetchInitialProgress = async () => {
      try {
        const response = await fetch(`/api/v1/posts/bulk-jobs/${bulkJobId}/progress`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });

        if (!response.ok) {
          throw new Error('Failed to fetch initial progress');
        }

        const progressData: BulkJobProgress = await response.json();

        log.debug('Initial bulk job progress loaded', {
          bulkJobId,
          totalPosts: progressData.totalPosts,
          postsStatusCount: progressData.postsStatus?.length,
          overallStatus: progressData.overallStatus
        });

        setProgress(progressData);
        setIsLoading(false);

        // Don't connect to SSE if job is already completed/failed
        if (progressData.overallStatus === 'completed' || progressData.overallStatus === 'failed') {
          return;
        }

      } catch (err) {
        log.error('Failed to fetch initial bulk job progress', { error: err, bulkJobId });
        setError(err instanceof Error ? err.message : 'Failed to load progress');
        setIsLoading(false);
        return;
      }
    };

    // Establish SSE connection
    const connectToSSE = () => {
      const eventSource = new EventSource(
        `/api/v1/posts/bulk-jobs/${bulkJobId}/progress/stream?token=${encodeURIComponent(token)}`
      );

      eventSource.onopen = () => {
        log.info('SSE connection established for bulk job progress', { bulkJobId });
        setIsConnected(true);
        setError(null);
      };

      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);

          if (data.type === 'progress') {
            log.debug('Bulk job progress update received', {
              totalPosts: data.totalPosts,
              postsStatusCount: data.postsStatus?.length,
              completedPosts: data.completedPosts,
              overallStatus: data.overallStatus
            });

            // Update progress state with preservation logic for postsStatus
            setProgress((prev) => {
              // If new data has posts, use it
              if (data.postsStatus?.length > 0) {
                return data;
              }

              // If new data is empty but we had posts before, preserve them
              if (prev && prev.postsStatus && prev.postsStatus.length > 0) {
                return {
                  ...data,
                  postsStatus: prev.postsStatus
                };
              }

              // Otherwise just use the new data
              return data;
            });

            // Check if job is completed
            if (data.overallStatus === 'completed') {
              toast.success('Bulk generation completed!');
              eventSource.close();
              setIsConnected(false);
            } else if (data.overallStatus === 'failed') {
              toast.error('Bulk generation failed');
              eventSource.close();
              setIsConnected(false);
            }
          } else if (data.type === 'error') {
            toast.error(`Progress tracking error: ${data.message}`);
            eventSource.close();
            setIsConnected(false);
          }
        } catch (err) {
          log.error('Failed to parse SSE progress data', { error: err });
        }
      };

      eventSource.onerror = (err) => {
        log.error('SSE connection error for bulk job progress', { error: err, bulkJobId });
        setError('Lost connection to progress updates');
        setIsConnected(false);
        eventSource.close();
      };

      eventSourceRef.current = eventSource;
    };

    // Execute initialization
    fetchInitialProgress().then(() => {
      connectToSSE();
    });

    // Cleanup on unmount or jobId change
    return () => {
      if (eventSourceRef.current) {
        log.debug('Cleaning up SSE connection for bulk job', { bulkJobId });
        eventSourceRef.current.close();
        eventSourceRef.current = null;
        setIsConnected(false);
      }
    };
  }, [bulkJobId]);

  return {
    progress,
    isLoading,
    error,
    isConnected
  };
}
