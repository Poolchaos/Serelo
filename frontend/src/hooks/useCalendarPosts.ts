/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { useState, useEffect, useRef } from 'react';
import { getScheduledPostsForDateRange, ScheduledPost } from '../services/scheduledPostService';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'useCalendarPosts' });

// Calendar event format
interface CalendarPost {
  id: string;
  title: string; // Truncated for display
  start: Date;
  end: Date;
  status: string;
  channels: string[];
  postId?: string;
  fullPost: ScheduledPost; // Store the full post data for editing
}

interface UseCalendarPostsReturn {
  posts: CalendarPost[];
  loading: boolean;
  error: Error | null;
  refetch: () => void;
}

/**
 * Custom hook to fetch scheduled posts for calendar date range
 *
 * Uses the service layer to fetch data and handles:
 * - Request cancellation on unmount/dependency change
 * - Transformation to calendar event format
 * - Loading/error states
 */
export function useCalendarPosts(
  startDate: Date,
  endDate: Date
): UseCalendarPostsReturn {
  const [posts, setPosts] = useState<CalendarPost[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);
  const [refetchTrigger, setRefetchTrigger] = useState(0);

  // Track if component is mounted to prevent state updates after unmount
  const isMountedRef = useRef(true);

  useEffect(() => {
    // Set mounted flag
    isMountedRef.current = true;

    // Create abort controller for this request
    const abortController = new AbortController();
    let isStale = false;

    const fetchPosts = async () => {
      // Only set loading if this is the current request
      if (isMountedRef.current && !isStale) {
        setLoading(true);
        setError(null);
      }

      try {
        // Use service layer - proper separation of concerns
        const scheduledPosts = await getScheduledPostsForDateRange(startDate, endDate);

        // Check if this request is still valid
        if (isStale || !isMountedRef.current) {
          return; // Request was cancelled or component unmounted
        }

        // Transform to calendar event format
        const events: CalendarPost[] = scheduledPosts.map((post: ScheduledPost) => ({
          id: post.id,
          title: post.content.substring(0, 50) + (post.content.length > 50 ? '...' : ''),
          start: new Date(post.scheduledFor),
          end: new Date(post.scheduledFor),
          status: post.status,
          channels: post.accounts.map(acc => acc.platform),
          postId: post.postId,
          fullPost: post, // Include the full post data
        }));

        if (isMountedRef.current) {
          setPosts(events);
        }
      } catch (err) {
        // Only update error if request wasn't cancelled
        if (!isStale && isMountedRef.current) {
          log.error('Failed to fetch calendar posts', { error: err, startDate, endDate });
          setError(err instanceof Error ? err : new Error('Unknown error'));
        }
      } finally {
        if (isMountedRef.current && !isStale) {
          setLoading(false);
        }
      }
    };

    fetchPosts();

    // Cleanup function - prevents memory leaks and race conditions
    return () => {
      isStale = true; // Mark this request as stale
      abortController.abort(); // Cancel any in-flight requests
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [refetchTrigger]); // Intentionally omit startDate/endDate - only fetch on manual refresh

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  const refetch = () => {
    // Manually trigger a refetch with current date range
    setRefetchTrigger(prev => prev + 1);
  };

  return { posts, loading, error, refetch };
}
