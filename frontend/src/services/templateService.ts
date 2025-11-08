/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Template Service
 *
 * Handles all template-related API calls with authentication
 */

import apiClient from './apiClient';
import type {
  Template,
  CreateTemplateData,
  UpdateTemplateData,
  TemplateListResponse,
  TemplateFilters,
} from '../types/template';

/**
 * Map API response (id) to frontend interface (_id)
 */
function mapApiResponse(data: any): any {
  if (Array.isArray(data)) {
    return data.map(item => ({ ...item, _id: item.id }));
  }
  if (data && typeof data === 'object' && data.id) {
    return { ...data, _id: data.id };
  }
  return data;
}

class TemplateService {
  /**
   * Get all templates (system + personal) with optional filters
   */
  async getTemplates(filters?: TemplateFilters): Promise<TemplateListResponse> {
    const params = new URLSearchParams();

    if (filters?.category) {
      params.append('category', filters.category);
    }

    if (filters?.tags && filters.tags.length > 0) {
      params.append('tags', filters.tags.join(','));
    }

    if (filters?.page) {
      params.append('page', filters.page.toString());
    }

    if (filters?.pageSize) {
      params.append('page_size', filters.pageSize.toString());
    }

    const response = await apiClient.get<TemplateListResponse>(
      `/templates${params.toString() ? `?${params.toString()}` : ''}`
    );

    // Map id to _id for all items
    if (response.data.items) {
      response.data.items = mapApiResponse(response.data.items);
    }

    return response.data;
  }

  /**
   * Get a single template by ID
   */
  async getTemplate(id: string): Promise<Template> {
    const response = await apiClient.get<Template>(`/templates/${id}`);
    return mapApiResponse(response.data);
  }

  /**
   * Create a new custom template (STARTER+ only)
   */
  async createTemplate(data: CreateTemplateData): Promise<Template> {
    const response = await apiClient.post<any>('/templates', data);
    return mapApiResponse(response.data);
  }

  /**
   * Update an existing template (owner only)
   */
  async updateTemplate(id: string, data: UpdateTemplateData): Promise<Template> {
    const response = await apiClient.patch<any>(`/templates/${id}`, data);
    return mapApiResponse(response.data);
  }

  /**
   * Delete a template (owner only, soft delete)
   */
  async deleteTemplate(id: string): Promise<void> {
    await apiClient.delete(`/templates/${id}`);
  }

  /**
   * Get templates by category
   */
  async getTemplatesByCategory(category: string): Promise<Template[]> {
    const response = await this.getTemplates({
      category: category as Template['category']
    });
    return response.items || [];
  }

  /**
   * Search templates by tags
   */
  async searchByTags(tags: string[]): Promise<Template[]> {
    const response = await this.getTemplates({ tags });
    return response.items || [];
  }
}

// Export singleton instance
export const templateService = new TemplateService();
export default templateService;
