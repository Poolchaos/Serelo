/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Source Service
 *
 * Handles all source file management API calls
 */

import apiClient from './apiClient';

export interface Source {
  id: string;
  projectId: string;
  filename: string;
  fileSize: number;
  contentType: string;
  s3Key: string;
  uploadedAt: string;
  parsedAt?: string;
  parseStatus?: 'pending' | 'processing' | 'completed' | 'failed';
  wordCount?: number;
}

class SourceService {
  /**
   * Upload a source file to a project
   */
  async uploadSource(projectId: string, file: File): Promise<Source> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await apiClient.post<Source>(
      `/sources/projects/${projectId}/sources`,
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    );
    return response.data;
  }

  /**
   * Get all sources for a project
   */
  async getSources(projectId: string): Promise<Source[]> {
    const response = await apiClient.get<{ sources: Source[] }>(
      `/sources/projects/${projectId}/sources`
    );
    return response.data.sources;
  }

  /**
   * Get a single source by ID
   */
  async getSource(sourceId: string): Promise<Source> {
    const response = await apiClient.get<Source>(`/sources/${sourceId}`);
    return response.data;
  }

  /**
   * Update source metadata
   */
  async updateSource(sourceId: string, data: { filename?: string }): Promise<Source> {
    const response = await apiClient.put<Source>(`/sources/${sourceId}`, data);
    return response.data;
  }

  /**
   * Download a source file
   */
  async downloadSource(sourceId: string): Promise<{ downloadUrl: string; filename: string }> {
    const response = await apiClient.get<{ downloadUrl: string; filename: string }>(
      `/sources/${sourceId}/download`
    );
    return response.data;
  }

  /**
   * Delete a source file
   */
  async deleteSource(sourceId: string): Promise<void> {
    await apiClient.delete(`/sources/${sourceId}`);
  }
}

// Export singleton instance
export const sourceService = new SourceService();
