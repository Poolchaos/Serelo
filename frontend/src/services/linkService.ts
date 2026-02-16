/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Link Service
 *
 * Handles all link library API calls with authentication
 */

import apiClient from './apiClient';

export interface InternalLink {
  _id: string;
  projectId: string;
  sourcePage: string;
  targetUrl: string;
  anchorTexts: string[];
  priority: 'low' | 'medium' | 'high';
  createdAt: string;
  updatedAt: string;
}

export interface CreateLinkData {
  sourcePage: string;
  targetUrl: string;
  anchorTexts: string[];
  priority: 'low' | 'medium' | 'high';
}

export interface UpdateLinkData {
  sourcePage?: string;
  targetUrl?: string;
  anchorTexts?: string[];
  priority?: 'low' | 'medium' | 'high';
}

export interface LinkListResponse {
  links: InternalLink[];
  total: number;
  page: number;
  pageSize: number;
}

export interface CSVImportResponse {
  success: number;
  skipped: number;
  failed: number;
  errors: string[];
}

class LinkService {
  /**
   * Get all links for a project with optional filters
   */
  async getLinks(
    projectId: string,
    options?: {
      page?: number;
      pageSize?: number;
      priority?: 'low' | 'medium' | 'high';
      search?: string;
    }
  ): Promise<LinkListResponse> {
    const params = new URLSearchParams();

    if (options?.page) params.append('page', options.page.toString());
    if (options?.pageSize) params.append('page_size', options.pageSize.toString());
    if (options?.priority) params.append('priority', options.priority);
    if (options?.search) params.append('search', options.search);

    const queryString = params.toString();
    const url = `/projects/${projectId}/links${queryString ? `?${queryString}` : ''}`;

    const response = await apiClient.get<LinkListResponse>(url);
    return response.data;
  }

  /**
   * Get a single link by ID
   */
  async getLink(projectId: string, linkId: string): Promise<InternalLink> {
    const response = await apiClient.get<InternalLink>(
      `/projects/${projectId}/links/${linkId}`
    );
    return response.data;
  }

  /**
   * Create a new link
   */
  async createLink(projectId: string, data: CreateLinkData): Promise<InternalLink> {
    const response = await apiClient.post<InternalLink>(
      `/projects/${projectId}/links`,
      data
    );
    return response.data;
  }

  /**
   * Update an existing link
   */
  async updateLink(
    projectId: string,
    linkId: string,
    data: UpdateLinkData
  ): Promise<InternalLink> {
    const response = await apiClient.put<InternalLink>(
      `/projects/${projectId}/links/${linkId}`,
      data
    );
    return response.data;
  }

  /**
   * Delete a link
   */
  async deleteLink(projectId: string, linkId: string): Promise<void> {
    await apiClient.delete(`/projects/${projectId}/links/${linkId}`);
  }

  /**
   * Import links from CSV file
   */
  async importCSV(
    projectId: string,
    file: File,
    skipDuplicates: boolean = true
  ): Promise<CSVImportResponse> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('skip_duplicates', skipDuplicates.toString());

    const response = await apiClient.post<CSVImportResponse>(
      `/projects/${projectId}/links/import-csv`,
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
   * Validate all links in a post's content
   */
  async validatePostLinks(
    postId: string,
    forceRecheck: boolean = false
  ): Promise<PostLinkHealth> {
    const params = forceRecheck ? '?force_recheck=true' : '';
    const response = await apiClient.post<PostLinkHealth>(
      `/posts/${postId}/validate-links${params}`
    );
    return response.data;
  }

  /**
   * Get cached link health for a post
   */
  async getPostLinkHealth(postId: string): Promise<PostLinkHealth> {
    const response = await apiClient.get<PostLinkHealth>(
      `/posts/${postId}/link-health`
    );
    return response.data;
  }
}

// Link validation result interface
export interface LinkValidationResult {
  url: string;
  anchorText: string;
  position: number;
  valid: boolean;
  statusCode?: number;
  effectiveUrl?: string;
  errorMessage?: string;
  validatedAt: string;
  isExternal: boolean;
}

// Post link health summary interface
export interface PostLinkHealth {
  totalLinks: number;
  validLinks: number;
  brokenLinks: number;
  uncheckedLinks: number;
  lastValidated: string | null;
  validationResults: LinkValidationResult[];
  notValidatedYet?: boolean;
}

// Export singleton instance
export const linkService = new LinkService();
