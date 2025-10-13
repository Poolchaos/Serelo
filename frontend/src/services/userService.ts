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

class UserService {
  /**
   * Get recent user activity
   */
  async getActivity(limit: number = 10): Promise<UserActivity[]> {
    const response = await apiClient.get<UserActivity[]>(`/api/v1/users/me/activity`, {
      params: { limit }
    });
    return response.data;
  }

  /**
   * Get user statistics for dashboard
   */
  async getStats(days: number = 30): Promise<UserStats> {
    const response = await apiClient.get<UserStats>(`/api/v1/users/me/stats`, {
      params: { days }
    });
    return response.data;
  }
}

export const userService = new UserService();
