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

export interface Post {
  id: string;
  projectId: string;
  title: string | null;
  bodyMd: string | null;  // Changed from 'content' to match backend
  slug?: string;
  wordCount: number;
  status: string;
  metaDescription?: string;
  keywords?: string[];
  voice: 'Professional' | 'Casual' | 'Witty' | 'Technical';
  linkMetadata?: LinkMetadata;  // Optional: Linking metadata from generation
  createdAt: string;
  updatedAt: string;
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
  voice: 'Professional' | 'Casual' | 'Witty' | 'Technical';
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
      '/api/v1/posts/generate',
      data
    );
    return response.data;
  }

  /**
   * Get job status for post generation
   */
  async getJobStatus(jobId: string): Promise<JobStatus> {
    const response = await apiClient.get<JobStatus>(`/api/v1/jobs/${jobId}`);
    return response.data;
  }

  /**
   * Get a post by ID
   */
  async getPost(postId: string): Promise<Post> {
    const response = await apiClient.get<Post>(`/api/v1/posts/${postId}`);
    return response.data;
  }

  /**
   * Get all posts for a project
   */
  async getPosts(projectId: string): Promise<Post[]> {
    const response = await apiClient.get<{ posts: Post[] }>(
      `/api/v1/posts/projects/${projectId}/posts`
    );
    return response.data.posts;
  }

  /**
   * Poll job status until completion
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

          if (onProgress && status.progress) {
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
          reject(error);
        }
      }, intervalMs);
    });
  }

  /**
   * Delete a post
   */
  async deletePost(postId: string): Promise<void> {
    await apiClient.delete(`/api/v1/posts/${postId}`);
  }
}

// Export singleton instance
export const postService = new PostService();
