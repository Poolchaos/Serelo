/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * User Service
 * Handles user profile and activity API calls
 */
import apiClient from './apiClient';

export interface UserActivity {
  id: string;
  type: 'project_created' | 'post_generated' | 'source_uploaded';
  title: string;
  subtitle: string;
  timestamp: string;
  project_id?: string;
  project_name?: string;
}

export interface UserStats {
  posts_timeline: { date: string; count: number }[];
  totals: {
    projects: number;
    sources: number;
    posts: number;
    storage_mb: number;
    word_count: number;
  };
  averages: {
    posts_per_project: number;
  };
}

export interface UserProfile {
  id: string;
  email: string;
  plan: string;
  isVerified?: boolean;  // Backend returns camelCase
  is_verified?: boolean; // Deprecated: keep for backward compat
  created_at: string;
  updated_at: string;
  total_projects: number;
  total_sources: number;
  total_posts: number;
  storage_used_mb: number;
  status?: 'active' | 'pending_deletion' | 'deleted' | 'suspended';
  deletionRequestedAt?: string;  // camelCase to match backend
  deletionScheduledAt?: string;  // camelCase to match backend
  deletionReason?: string;        // camelCase to match backend
  // Aliases for backward compatibility
  deletion_requested_at?: string;
  deletion_scheduled_at?: string;
  deletion_reason?: string;
}

export interface UpdateProfileRequest {
  email?: string;
}

export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
}

class UserService {
  /**
   * Get current user profile
   */
  async getProfile(): Promise<UserProfile> {
    const response = await apiClient.get<UserProfile>(`/users/me`);
    return response.data;
  }

  /**
   * Update user profile
   */
  async updateProfile(data: UpdateProfileRequest): Promise<UserProfile> {
    const response = await apiClient.put<UserProfile>(`/users/me`, data);
    return response.data;
  }

  /**
   * Change user password
   */
  async changePassword(data: ChangePasswordRequest): Promise<{ message: string }> {
    const response = await apiClient.post<{ message: string }>(`/users/me/password`, data);
    return response.data;
  }

  /**
   * Get recent user activity
   */
  async getActivity(limit: number = 10): Promise<UserActivity[]> {
    try {
      const response = await apiClient.get<UserActivity[]>(`/users/me/activity`, {
        params: { limit }
      });
      return response.data;
    } catch (error) {
      // Return empty array for new users with no activity (404)
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      if ((error as any)?.response?.status === 404) {
        return [];
      }
      throw error;
    }
  }

  /**
   * Get user statistics for dashboard
   */
  async getStats(days: number = 30): Promise<UserStats> {
    try {
      const response = await apiClient.get<UserStats>(`/users/me/stats`, {
        params: { days }
      });
      return response.data;
    } catch (error) {
      // Return empty stats for new users (404)
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      if ((error as any)?.response?.status === 404) {
        return {
          posts_timeline: [],
          totals: {
            projects: 0,
            sources: 0,
            posts: 0,
            storage_mb: 0,
            word_count: 0,
          },
          averages: {
            posts_per_project: 0,
          },
        };
      }
      throw error;
    }
  }

  /**
   * Request account deletion (30-day grace period)
   */
  async requestDeletion(reason?: string): Promise<{ message: string; scheduled_for: string }> {
    const response = await apiClient.post<{ message: string; scheduled_for: string }>(
      `/users/me/request-deletion`,
      { reason }
    );
    return response.data;
  }

  /**
   * Cancel pending account deletion
   */
  async cancelDeletion(): Promise<{ message: string }> {
    const response = await apiClient.post<{ message: string }>(`/users/me/cancel-deletion`);
    return response.data;
  }
}

export const userService = new UserService();
