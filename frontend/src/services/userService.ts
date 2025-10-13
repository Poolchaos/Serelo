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
}

export const userService = new UserService();
