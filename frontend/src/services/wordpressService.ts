/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 */

/**
 * WordPress Service
 * Handles all WordPress integration API calls
 */

import apiClient from './apiClient';

export interface WordPressConnection {
  id: string;
  site_url: string;
  site_name?: string;
  username: string;
  status: 'connected' | 'disconnected' | 'error' | 'testing';
  last_tested_at?: string;
  last_sync_at?: string;
  error_message?: string;
  wp_version?: string;
  wp_user_id?: number;
  wp_user_roles?: string[];
  created_at: string;
  updated_at: string;
}

export interface CategoryTag {
  id: number;
  name: string;
  slug: string;
  count: number;
}

export interface WordPressSiteInfo {
  categories: CategoryTag[];
  tags: CategoryTag[];
}

export interface TestConnectionResult {
  status: string;
  message?: string;
  wp_version?: string;
  wp_user_name?: string;
  wp_user_roles?: string[];
}

export interface PublishRecord {
  id: string;
  wp_post_id: number;
  wp_post_url: string;
  status: string;
  published_at: string;
}

export interface PublishRequest {
  connection_id: string;
  status: 'draft' | 'publish';
  categories?: number[];
  tags?: number[];
  update_existing?: boolean;
}

export interface PublishResponse {
  success: boolean;
  message: string;
  wp_post_id?: number;
  wp_post_url?: string;
  wp_status?: string;
  published_at?: string;
  record_id?: string;
}

class WordPressService {
  async listConnections(organizationId?: string): Promise<WordPressConnection[]> {
    const params = organizationId ? { organization_id: organizationId } : {};
    const response = await apiClient.get('/wordpress/connections', { params });
    return response.data;
  }

  async createConnection(data: {
    site_url: string;
    site_name?: string;
    username: string;
    application_password: string;
    organization_id?: string;
  }): Promise<WordPressConnection> {
    const response = await apiClient.post('/wordpress/connections', data);
    return response.data;
  }

  async testConnection(connectionId: string): Promise<TestConnectionResult> {
    const response = await apiClient.post(`/wordpress/connections/${connectionId}/test`);
    return response.data;
  }

  async deleteConnection(connectionId: string): Promise<void> {
    await apiClient.delete(`/wordpress/connections/${connectionId}`);
  }

  async getSiteInfo(connectionId: string): Promise<WordPressSiteInfo> {
    const response = await apiClient.get(`/wordpress/connections/${connectionId}/site-info`);
    return response.data;
  }

  async publishPost(postId: string, data: PublishRequest): Promise<PublishResponse> {
    const response = await apiClient.post(`/wordpress/posts/${postId}/publish`, data);
    return response.data;
  }

  async getPublishRecords(postId: string): Promise<PublishRecord[]> {
    const response = await apiClient.get(`/wordpress/posts/${postId}/publish-records`);
    return response.data;
  }
}

export const wordpressService = new WordPressService();
