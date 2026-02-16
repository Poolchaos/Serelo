/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Post Service
 *
 * Handles all post generation and management API calls
 */

import apiClient from './apiClient';

export interface LinkMetadata {
  internalLinksInserted: number;
  externalLinksInserted: number;
  densityPerK: number;
  internalDensityPerK: number;
  externalDensityPerK: number;
  opportunitiesFound: number;
  opportunitiesMatched: number;
  warnings: string[];
}

export interface NeedsInputMarker {
  section: string | null;
  reason: string;
  location: number;
  markerText: string;
  detectedAt: string;
  resolved: boolean;
  resolvedAt: string | null;
  resolvedBy: string | null;
}

export interface SEOMetadata {
  seoTitle?: string;
  metaDescription?: string;
  urlSlug?: string;
  focusKeyword?: string;
  canonicalUrl?: string;                 // Full canonical URL
  ogJson?: Record<string, string>;      // Open Graph metadata
  twitterJson?: Record<string, string>; // Twitter Card metadata
  schemaJson?: Record<string, unknown>; // Schema.org JSON-LD
}

export interface Post {
  id: string;
  projectId: string;
  title: string | null;
  bodyMd: string | null;  // Changed from 'content' to match backend
  slug?: string;
  wordCount: number;
  status: string;
  seoMetadata?: SEOMetadata;  // Nested SEO metadata
  metaDescription?: string;   // Legacy flat field for backwards compatibility
  keywords?: string[];
  voice: string;  // Updated to support all 11 voice presets
  generationConfig?: GenerationConfig;  // Complete generation parameters for regeneration
  linkMetadata?: LinkMetadata;  // Optional: Linking metadata from generation
  needsInput?: NeedsInputMarker[];  // Sprint 2: Source-grounded generation markers
  sourceTokensUsed?: number;  // Sprint 2: Tokens from source context
  sourceTruncated?: boolean;  // Sprint 2: Whether sources were truncated
  sourceGrounded?: boolean;  // S3-01: True if generated from sources, false if brief-first (AI knowledge)
  createdAt: string;
  updatedAt: string;
}

export interface GenerationConfig {
  topic: string;
  sourceIds: string[];
  voice: string;
  targetLength: string;
  customInstructions?: string;
  targetWordCount?: number;
  channel?: string;
  includeImagePlaceholder?: boolean;
  linkAttachment?: string;
  linkingConfig?: LinkingConfig;
}

export interface LinkingConfig {
  enableInternalLinking: boolean;
  enableExternalLinking: boolean;
  internalLinksPerK: { min: number; max: number };
  externalLinksPerK: { min: number; max: number };
}

export interface GeneratePostRequest {
  projectId: string;
  topic: string;  // Required: Main text brief
  sourceIds?: string[];  // Optional: Grounding sources
  voice: string;  // Updated to support all 11 voice presets
  customInstructions?: string;  // Optional: Additional guidance
  targetLength?: 'snippet' | 'feature' | 'deep-dive' | 'pillar';  // Optional: Target word count range
  linkingConfig?: LinkingConfig;  // Optional: Automatic linking configuration
  channel?: 'blog' | 'linkedin' | 'facebook';  // Optional: Content channel (default: blog)
  includeImagePlaceholder?: boolean;  // Optional: Add [IMAGE: description] tags for social posts
  linkAttachment?: string;  // Optional: URL to attach as link preview (social only)
}

export interface GeneratePostResponse {
  jobId: string;
  message: string;
}

export interface JobStatus {
  id: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  result?: Post;
  error?: string;
  progress?: number;
}

class PostService {
  /**
   * Generate a new post from sources
   */
  async generatePost(data: GeneratePostRequest): Promise<GeneratePostResponse> {
    const response = await apiClient.post<GeneratePostResponse>(
      '/posts/generate',
      data
    );
    return response.data;
  }

  /**
   * Get job status for post generation
   * Uses silent auth failure mode to prevent logout during polling
   */
  async getJobStatus(jobId: string): Promise<JobStatus> {
    const response = await apiClient.get<JobStatus>(`/jobs/${jobId}`, {
      silentAuthFailure: true, // Don't logout if auth fails during polling
    });
    return response.data;
  }

  /**
   * Get a post by ID
   */
  async getPost(postId: string): Promise<Post> {
    const response = await apiClient.get<Post>(`/posts/${postId}`);
    return response.data;
  }

  /**
   * Get all posts for a project
   */
  async getPosts(projectId: string): Promise<Post[]> {
    const response = await apiClient.get<{ posts: Post[] }>(
      `/posts/projects/${projectId}/posts`
    );
    return response.data.posts;
  }

  /**
   * Poll job status until completion
   * Handles authentication failures gracefully without logging user out
   */
  async pollJobStatus(
    jobId: string,
    onProgress?: (progress: number) => void,
    maxAttempts: number = 60,
    intervalMs: number = 2000
  ): Promise<Post> {
    let attempts = 0;

    return new Promise((resolve, reject) => {
      const interval = setInterval(async () => {
        attempts++;

        try {
          const status = await this.getJobStatus(jobId);

          if (onProgress && status.progress !== undefined) {
            console.log(`Job ${jobId} progress:`, status.progress, 'status:', status.status);
            onProgress(status.progress);
          }

          if (status.status === 'completed' && status.result) {
            clearInterval(interval);
            resolve(status.result);
          } else if (status.status === 'failed') {
            clearInterval(interval);
            reject(new Error(status.error || 'Post generation failed'));
          } else if (attempts >= maxAttempts) {
            clearInterval(interval);
            reject(new Error('Post generation timed out'));
          }
        } catch (error) {
          clearInterval(interval);

          // Check if this is an authentication error
          const errorMessage = error instanceof Error ? error.message : String(error);
          if (errorMessage.includes('Authentication failed') || errorMessage.includes('401')) {
            reject(new Error('Your session expired during generation. Please refresh the page and try again.'));
          } else {
            reject(error);
          }
        }
      }, intervalMs);
    });
  }

  /**
   * Delete a post
   */
  async deletePost(postId: string): Promise<void> {
    await apiClient.delete(`/posts/${postId}`);
  }

  /**
   * Regenerate a post with optional configuration modifications
   */
  async regeneratePost(
    postId: string,
    modifiedConfig?: Partial<GenerationConfig>
  ): Promise<{ jobId: string; postId: string; message: string }> {
    const response = await apiClient.post<{ jobId: string; postId: string; message: string }>(
      `/posts/${postId}/regenerate`,
      modifiedConfig || {}
    );
    return response.data;
  }

  /**
   * Resolve a needs-input marker
   * Sprint 2: Source-grounded generation
   */
  async resolveNeedsInputMarker(postId: string, markerIndex: number): Promise<Post> {
    const response = await apiClient.patch<Post>(
      `/posts/${postId}/markers/${markerIndex}/resolve`
    );
    return response.data;
  }

  /**
   * Update post content and/or SEO metadata
   */
  async updatePost(
    postId: string,
    updates: {
      title?: string;
      bodyMd?: string;
      seoMetadata?: {
        seoTitle?: string;
        metaDescription?: string;
        urlSlug?: string;
        focusKeyword?: string;
      };
    }
  ): Promise<Post> {
    const response = await apiClient.put<Post>(`/posts/${postId}`, updates);
    return response.data;
  }
}

// Export singleton instance
export const postService = new PostService();
