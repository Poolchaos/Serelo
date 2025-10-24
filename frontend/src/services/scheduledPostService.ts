/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Scheduled Post Service
 *
 * API client for managing scheduled social media posts.
 */

import apiClient from './apiClient';
import { ConnectedAccount } from './socialMediaService';

export interface ScheduledPost {
  id: string;
  content: string;
  postId?: string;
  profileId?: string;
  accountIds: string[];
  accounts: ConnectedAccount[];
  scheduledFor: string; // ISO datetime
  status: 'scheduled' | 'publishing' | 'published' | 'partial' | 'failed' | 'cancelled' | 'cancelled_by_downgrade';
  publishResults: PublishResult[];
  createdAt: string;
  updatedAt: string;
  publishedAt?: string;
  cancelledAt?: string;
  cancellationReason?: string;
  errorMessage?: string;
}

export interface PublishResult {
  accountId: string;
  platform: string;
  success: boolean;
  platformPostId?: string;
  error?: string;
  publishedAt?: string;
}

export interface ScheduledPostCreate {
  content: string;
  postId?: string;
  profileId?: string;
  accountIds: string[];
  scheduledFor: string; // ISO datetime
}

export interface ScheduledPostUpdate {
  content?: string;
  accountIds?: string[];
  scheduledFor?: string; // ISO datetime
}

export interface ScheduledPostFilters {
  status?: string;
  platform?: string;
  dateFrom?: string; // ISO datetime
  dateTo?: string; // ISO datetime
}

/**
 * Create a new scheduled post
 */
export async function createScheduledPost(data: ScheduledPostCreate): Promise<ScheduledPost> {
  const response = await apiClient.post('/social/schedule', data);
  return response.data;
}

/**
 * List scheduled posts with optional filters
 */
export async function listScheduledPosts(filters?: ScheduledPostFilters): Promise<ScheduledPost[]> {
  try {
    const params = new URLSearchParams();

    if (filters?.status) params.append('status', filters.status);
    if (filters?.platform) params.append('platform', filters.platform);
    if (filters?.dateFrom) params.append('dateFrom', filters.dateFrom);
    if (filters?.dateTo) params.append('dateTo', filters.dateTo);

    const response = await apiClient.get(`/social/schedule?${params.toString()}`);
    return response.data;
  } catch (error) {
    // Return empty array for new users with no scheduled posts (404)
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    if ((error as any)?.response?.status === 404) {
      return [];
    }
    throw error;
  }
}

/**
 * Get a specific scheduled post by ID
 */
export async function getScheduledPost(id: string): Promise<ScheduledPost> {
  const response = await apiClient.get(`/social/schedule/${id}`);
  return response.data;
}

/**
 * Update a scheduled post (reschedule or modify content)
 * Only allowed if status is 'scheduled'
 */
export async function updateScheduledPost(id: string, data: ScheduledPostUpdate): Promise<ScheduledPost> {
  const response = await apiClient.put(`/social/schedule/${id}`, data);
  return response.data;
}

/**
 * Cancel a scheduled post
 * Only allowed if status is 'scheduled'
 */
export async function cancelScheduledPost(id: string): Promise<{ success: boolean; message: string }> {
  const response = await apiClient.delete(`/social/schedule/${id}`);
  return response.data;
}

/**
 * Get scheduled posts for a specific date
 */
export async function getScheduledPostsForDate(date: Date): Promise<ScheduledPost[]> {
  const startOfDay = new Date(date);
  startOfDay.setHours(0, 0, 0, 0);

  const endOfDay = new Date(date);
  endOfDay.setHours(23, 59, 59, 999);

  return listScheduledPosts({
    dateFrom: startOfDay.toISOString(),
    dateTo: endOfDay.toISOString(),
  });
}

/**
 * Get scheduled posts for a date range
 */
export async function getScheduledPostsForDateRange(startDate: Date, endDate: Date): Promise<ScheduledPost[]> {
  return listScheduledPosts({
    dateFrom: startDate.toISOString(),
    dateTo: endDate.toISOString(),
  });
}

/**
 * Get count of scheduled posts by status
 */
export async function getScheduledPostsCountByStatus(): Promise<Record<string, number>> {
  const posts = await listScheduledPosts();

  const counts: Record<string, number> = {
    scheduled: 0,
    publishing: 0,
    published: 0,
    partial: 0,
    failed: 0,
    cancelled: 0,
  };

  posts.forEach(post => {
    counts[post.status] = (counts[post.status] || 0) + 1;
  });

  return counts;
}
