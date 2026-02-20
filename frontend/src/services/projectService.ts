/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Project Service
 *
 * Handles all project-related API calls with authentication
 */

import apiClient from './apiClient';
import { logger } from '../utils/logger';

const log = logger.child({ component: 'ProjectService' });

export interface Project {
  id: string;
  name: string;
  description?: string;
  userId: string;
  createdAt: string;
  updatedAt: string;
  sourcesCount?: number;
  postsCount?: number;
  publishedCount?: number;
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
    try {
      const response = await apiClient.get<{ projects: Project[] }>('/projects');
      return response.data.projects;
    } catch (error) {
      // Return empty array for new users with no projects (404)
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      if ((error as any)?.response?.status === 404) {
        return [];
      }
      throw error;
    }
  }

  /**
   * Get a single project by ID
   */
  async getProject(id: string): Promise<Project> {
    const response = await apiClient.get<Project>(`/projects/${id}`);
    return response.data;
  }

  /**
   * Create a new project
   */
  async createProject(data: CreateProjectData): Promise<Project> {
    log.debug('Creating project', { data });
    try {
      const response = await apiClient.post<Project>('/projects', data);
      log.info('Project created successfully', { project: response.data });
      return response.data;
    } catch (error) {
      console.error('[ProjectService] Failed to create project:', error);
      if (error instanceof Error) {
        console.error('[ProjectService] Error message:', error.message);
        console.error('[ProjectService] Error stack:', error.stack);
      }
      throw error;
    }
  }

  /**
   * Update an existing project
   */
  async updateProject(id: string, data: UpdateProjectData): Promise<Project> {
    const response = await apiClient.put<Project>(`/projects/${id}`, data);
    return response.data;
  }

  /**
   * Delete a project
   */
  async deleteProject(id: string): Promise<void> {
    await apiClient.delete(`/projects/${id}`);
  }
}

// Export singleton instance
export const projectService = new ProjectService();
