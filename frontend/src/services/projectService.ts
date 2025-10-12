/**
 * Project Service
 *
 * Handles all project-related API calls with authentication
 */

import apiClient from './apiClient';

export interface Project {
  id: string;
  name: string;
  description?: string;
  userId: string;
  createdAt: string;
  updatedAt: string;
  sources_count?: number;
  posts_count?: number;
  published_count?: number;
}

export interface CreateProjectData {
  name: string;
  description?: string;
}

export interface UpdateProjectData {
  name?: string;
  description?: string;
}

class ProjectService {
  /**
   * Get all projects for the current user
   */
  async getProjects(): Promise<Project[]> {
    const response = await apiClient.get<{ projects: Project[] }>('/api/v1/projects');
    return response.data.projects;
  }

  /**
   * Get a single project by ID
   */
  async getProject(id: string): Promise<Project> {
    const response = await apiClient.get<Project>(`/api/v1/projects/${id}`);
    return response.data;
  }

  /**
   * Create a new project
   */
  async createProject(data: CreateProjectData): Promise<Project> {
    const response = await apiClient.post<Project>('/api/v1/projects', data);
    return response.data;
  }

  /**
   * Update an existing project
   */
  async updateProject(id: string, data: UpdateProjectData): Promise<Project> {
    const response = await apiClient.put<Project>(`/api/v1/projects/${id}`, data);
    return response.data;
  }

  /**
   * Delete a project
   */
  async deleteProject(id: string): Promise<void> {
    await apiClient.delete(`/api/v1/projects/${id}`);
  }
}

// Export singleton instance
export const projectService = new ProjectService();
