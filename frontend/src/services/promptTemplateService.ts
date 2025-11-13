/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Prompt Template Service
 *
 * Handles all prompt template API calls for multi-LLM content generation
 */

import apiClient from './apiClient';
import type {
  PromptTemplate,
  CreatePromptTemplateData,
  UpdatePromptTemplateData,
  PromptTemplateListResponse,
  RenderTemplateRequest,
  RenderTemplateResponse,
  PromptTemplateScope,
  LLMProvider,
} from '../types/promptTemplate';
import { logger } from '../utils/logger';

const log = logger.child({ service: 'promptTemplateService' });

/**
 * Map API response (id) to frontend interface (_id)
 */
function mapApiResponse<T>(data: T): T {
  if (Array.isArray(data)) {
    return data.map((item: Record<string, unknown>) => ({ ...item, _id: item.id || item._id })) as T;
  }
  if (typeof data === 'object' && data !== null) {
    return { ...data, _id: (data as Record<string, unknown>).id || (data as Record<string, unknown>)._id } as T;
  }
  return data;
}

export interface ListPromptTemplatesParams {
  scope?: PromptTemplateScope;
  llm_provider?: LLMProvider;
  tags?: string[];
  include_system?: boolean;
  skip?: number;
  limit?: number;
}

class PromptTemplateService {
  private basePath = '/api/v1/prompt-templates';

  /**
   * List prompt templates with optional filters
   */
  async list(params?: ListPromptTemplatesParams): Promise<PromptTemplateListResponse> {
    try {
      log.debug('Fetching prompt templates', { params });
      
      const queryParams = new URLSearchParams();
      if (params?.scope) queryParams.append('scope', params.scope);
      if (params?.llm_provider) queryParams.append('llm_provider', params.llm_provider);
      if (params?.tags) params.tags.forEach(tag => queryParams.append('tags', tag));
      if (params?.include_system !== undefined) queryParams.append('include_system', String(params.include_system));
      if (params?.skip !== undefined) queryParams.append('skip', String(params.skip));
      if (params?.limit !== undefined) queryParams.append('limit', String(params.limit));

      const url = queryParams.toString() ? `${this.basePath}?${queryParams}` : this.basePath;
      const response = await apiClient.get<PromptTemplateListResponse>(url);
      
      // Map template IDs
      if (response.data.templates) {
        response.data.templates = mapApiResponse(response.data.templates);
      }
      
      log.debug('Fetched prompt templates successfully', { count: response.data.templates.length });
      return response.data;
    } catch (error) {
      log.error('Failed to fetch prompt templates', { error, params });
      throw error;
    }
  }

  /**
   * Get a single prompt template by ID
   */
  async getById(id: string): Promise<PromptTemplate> {
    try {
      log.debug('Fetching prompt template', { id });
      const response = await apiClient.get<PromptTemplate>(`${this.basePath}/${id}`);
      const mapped = mapApiResponse(response.data);
      log.debug('Fetched prompt template successfully', { id });
      return mapped;
    } catch (error) {
      log.error('Failed to fetch prompt template', { error, id });
      throw error;
    }
  }

  /**
   * Create a new prompt template
   */
  async create(data: CreatePromptTemplateData): Promise<PromptTemplate> {
    try {
      log.debug('Creating prompt template', { name: data.name, scope: data.scope });
      const response = await apiClient.post<PromptTemplate>(this.basePath, data);
      const mapped = mapApiResponse(response.data);
      log.info('Created prompt template successfully', { id: mapped._id, name: data.name });
      return mapped;
    } catch (error) {
      log.error('Failed to create prompt template', { error, data });
      throw error;
    }
  }

  /**
   * Update an existing prompt template
   */
  async update(id: string, data: UpdatePromptTemplateData): Promise<PromptTemplate> {
    try {
      log.debug('Updating prompt template', { id, updates: Object.keys(data) });
      const response = await apiClient.put<PromptTemplate>(`${this.basePath}/${id}`, data);
      const mapped = mapApiResponse(response.data);
      log.info('Updated prompt template successfully', { id });
      return mapped;
    } catch (error) {
      log.error('Failed to update prompt template', { error, id });
      throw error;
    }
  }

  /**
   * Delete a prompt template (soft delete)
   */
  async delete(id: string): Promise<void> {
    try {
      log.debug('Deleting prompt template', { id });
      await apiClient.delete(`${this.basePath}/${id}`);
      log.info('Deleted prompt template successfully', { id });
    } catch (error) {
      log.error('Failed to delete prompt template', { error, id });
      throw error;
    }
  }

  /**
   * Render a prompt template with variable values
   */
  async render(id: string, request: RenderTemplateRequest): Promise<RenderTemplateResponse> {
    try {
      log.debug('Rendering prompt template', { id, variableCount: Object.keys(request.variable_values).length });
      const response = await apiClient.post<RenderTemplateResponse>(`${this.basePath}/${id}/render`, request);
      log.debug('Rendered prompt template successfully', { id });
      return response.data;
    } catch (error) {
      log.error('Failed to render prompt template', { error, id });
      throw error;
    }
  }
}

export const promptTemplateService = new PromptTemplateService();
