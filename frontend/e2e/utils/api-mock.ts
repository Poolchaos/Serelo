/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { Page, Request } from '@playwright/test';
import {
  createTestProject,
  createTestSources,
  createTestPost,
  createGeneratePostResponse,
  createJobStatus,
} from './test-data';
import type { Project } from '../../src/services/projectService';
import type { Source } from '../../src/services/sourceService';
import type { Post, JobStatus } from '../../src/services/postService';

/**
 * Social account types for mocking
 */
interface SocialAccount {
  id: string;
  platform: string;
  account_name: string;  // snake_case to match backend
  account_id: string;
  account_type: string;
  profile_image_url?: string;
  status: string;
  connected_at: string;
  last_verified_at?: string;
  posts_published?: number;
  last_published_at?: string;
  token_expires_at?: string;
  scopes?: string[];
  error_message?: string;
}

// QuotaInfo is used in the accounts list response
interface _QuotaInfo {
  connected_accounts: number;
  max_connected_accounts: number | 'unlimited';
  can_connect_more: boolean;
}

interface QuotaStatus {
  plan: string;
  current_usage: {
    connected_accounts: number;
    posts_scheduled_this_month: number;
    posts_published_this_month: number;
    ai_images_generated_this_month: number;
  };
  limits: {
    max_connected_accounts: number | 'unlimited';
    max_posts_per_month: number | 'unlimited';
    max_ai_images_per_month: number | 'unlimited';
  };
  within_limits: {
    accounts: boolean;
    posts: boolean;
    images: boolean;
  };
  quota_period: {
    start: string;
    end: string;
  };
}

/**
 * API mocking utilities for E2E tests
 *
 * Provides tools to mock backend API responses for testing various scenarios
 */
export class ApiMockUtils {
  constructor(private page: Page) {}

  /**
   * Mock successful login response
   */
  async mockSuccessfulLogin() {
    await this.page.route('**/api/v1/auth/login', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          message: 'Login successful',
          user: {
            id: 'test-user-123',
            email: 'test@example.com',
            name: 'Test User',
            role: 'user'
          }
        })
      });
    });
  }

  /**
   * Mock failed login response
   */
  async mockFailedLogin(errorMessage = 'Invalid credentials') {
    await this.page.route('**/api/v1/auth/login', async (route) => {
      await route.fulfill({
        status: 401,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: {
            code: 'INVALID_CREDENTIALS',
            message: errorMessage
          }
        })
      });
    });
  }

  /**
   * Mock successful registration response
   */
  async mockSuccessfulRegistration() {
    await this.page.route('**/api/v1/auth/register', async (route) => {
      await route.fulfill({
        status: 201,
        contentType: 'application/json',
        body: JSON.stringify({
          message: 'Registration successful',
          user: {
            id: 'new-user-123',
            email: 'newuser@example.com',
            name: 'New User'
          }
        })
      });
    });
  }

  /**
   * Mock failed registration response
   */
  async mockFailedRegistration(errorMessage = 'Email already exists') {
    await this.page.route('**/api/v1/auth/register', async (route) => {
      await route.fulfill({
        status: 400,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: {
            code: 'EMAIL_ALREADY_EXISTS',
            message: errorMessage
          }
        })
      });
    });
  }

  /**
   * Mock token refresh response
   */
  async mockTokenRefresh(success = true) {
    await this.page.route('**/api/v1/auth/refresh', async (route) => {
      if (success) {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            message: 'Token refreshed successfully'
          })
        });
      } else {
        await route.fulfill({
          status: 401,
          contentType: 'application/json',
          body: JSON.stringify({
            detail: {
              code: 'INVALID_REFRESH_TOKEN',
              message: 'Refresh token expired'
            }
          })
        });
      }
    });
  }

  /**
   * Mock password reset request
   */
  async mockPasswordResetRequest() {
    await this.page.route('**/api/v1/auth/password-reset/request', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          message: 'Password reset email sent'
        })
      });
    });
  }

  /**
   * Mock password reset confirmation
   */
  async mockPasswordResetConfirm(success = true) {
    await this.page.route('**/api/v1/auth/password-reset-confirm', async (route) => {
      if (success) {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            message: 'Password reset successful'
          })
        });
      } else {
        await route.fulfill({
          status: 400,
          contentType: 'application/json',
          body: JSON.stringify({
            detail: {
              code: 'INVALID_RESET_TOKEN',
              message: 'Reset token expired or invalid'
            }
          })
        });
      }
    });
  }

  /**
   * Mock user profile data
   */
  async mockUserProfile() {
    await this.page.route('**/api/v1/users/me', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: 'test-user-123',
          email: 'test@example.com',
          name: 'Test User',
          role: 'user',
          plan: 'free',
          createdAt: '2024-01-01T00:00:00Z',
          lastLoginAt: '2024-01-15T10:30:00Z'
        })
      });
    });
  }

  /**
   * Mock CSRF token endpoint
   */
  async mockCSRFToken() {
    await this.page.route('**/api/v1/auth/csrf-token', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          csrf_token: 'mock-csrf-token-123'
        })
      });
    });
  }

  /**
   * Mock network errors (500, timeout, etc.)
   */
  async mockNetworkError(pattern: string, errorType: 'timeout' | 'server_error' | 'network_error' = 'server_error') {
    await this.page.route(pattern, async (route) => {
      if (errorType === 'timeout') {
        // Simulate timeout by delaying response
        await new Promise(resolve => setTimeout(resolve, 30000));
      } else if (errorType === 'server_error') {
        await route.fulfill({
          status: 500,
          contentType: 'application/json',
          body: JSON.stringify({
            detail: {
              code: 'INTERNAL_SERVER_ERROR',
              message: 'Internal server error'
            }
          })
        });
      } else {
        await route.abort('failed');
      }
    });
  }

  /**
   * Capture API requests for verification
   */
  async captureApiRequests(pattern: string): Promise<Request[]> {
    const requests: Request[] = [];

    await this.page.route(pattern, async (route, request) => {
      requests.push(request);
      await route.continue();
    });

    return requests;
  }

  // ==================== POST GENERATION MOCKS ====================

  /**
   * Mock projects list endpoint
   */
  async mockProjectsList(projects: Project[] = [createTestProject()]) {
    await this.page.route('**/api/v1/projects', async (route, request) => {
      if (request.method() === 'GET') {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({ projects }),
        });
      } else {
        // Let other methods (POST) continue
        await route.continue();
      }
    });
  }

  /**
   * Mock create project endpoint
   */
  async mockCreateProject(project: Project = createTestProject()) {
    await this.page.route('**/api/v1/projects', async (route, request) => {
      if (request.method() === 'POST') {
        await route.fulfill({
          status: 201,
          contentType: 'application/json',
          body: JSON.stringify(project),
        });
      } else {
        // Let other methods (GET) continue
        await route.continue();
      }
    });
  }

  /**
   * Mock get single project endpoint
   */
  async mockGetProject(project: Project = createTestProject()) {
    await this.page.route(`**/api/v1/projects/${project.id}`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(project),
      });
    });
  }

  /**
   * Mock sources list endpoint
   */
  async mockSourcesList(projectId: string, sources: Source[] = createTestSources(3)) {
    await this.page.route(`**/api/v1/sources/projects/${projectId}/sources`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ sources }),
      });
    });
  }

  /**
   * Mock post generation endpoint
   */
  async mockPostGeneration(success = true) {
    await this.page.route('**/api/v1/posts/generate', async (route) => {
      if (success) {
        const response = createGeneratePostResponse();
        await route.fulfill({
          status: 202,
          contentType: 'application/json',
          body: JSON.stringify(response),
        });
      } else {
        await route.fulfill({
          status: 400,
          contentType: 'application/json',
          body: JSON.stringify({
            detail: {
              code: 'GENERATION_FAILED',
              message: 'Failed to generate post',
            },
          }),
        });
      }
    });
  }

  /**
   * Mock job status endpoint - simulates async job completion
   */
  async mockJobStatus(
    jobId: string,
    status: JobStatus['status'] = 'completed',
    post: Post = createTestPost()
  ) {
    await this.page.route(`**/api/v1/jobs/${jobId}`, async (route) => {
      const jobStatus = createJobStatus(status, {
        id: jobId,
        result: status === 'completed' ? post : undefined,
      });

      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(jobStatus),
      });
    });
  }

  /**
   * Mock get post endpoint
   */
  async mockGetPost(post: Post = createTestPost()) {
    await this.page.route(`**/api/v1/posts/${post.id}`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(post),
      });
    });
  }

  /**
   * Mock posts list endpoint
   */
  async mockPostsList(projectId: string, posts: Post[] = []) {
    await this.page.route(`**/api/v1/posts/projects/${projectId}/posts`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ posts }),
      });
    });
  }

  /**
   * Mock complete post generation flow
   * Sets up all necessary mocks for a successful post generation journey
   */
  async mockPostGenerationFlow(options: {
    project?: Project;
    sources?: Source[];
    post?: Post;
  } = {}) {
    const project = options.project || createTestProject();
    const sources = options.sources || createTestSources(3);
    const post = options.post || createTestPost();

    // Mock all required endpoints
    await this.mockProjectsList([project]);
    await this.mockGetProject(project);
    await this.mockSourcesList(project.id, sources);
    await this.mockPostsList(project.id, []); // Start with empty posts list
    await this.mockPostGeneration(true);
    await this.mockJobStatus(createGeneratePostResponse().jobId, 'completed', post);
    await this.mockGetPost(post);
  }

  /**
   * Mock social accounts list endpoint
   */
  async mockSocialAccountsList(accounts: SocialAccount[] = []) {
    await this.page.route('**/api/v1/social/accounts**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          accounts,
          quota: {
            connected_accounts: accounts.length,
            max_connected_accounts: 2,
            can_connect_more: accounts.length < 2,
          },
        }),
      });
    });
  }

  /**
   * Mock social accounts list error
   */
  async mockSocialAccountsListError(statusCode: number, message: string) {
    await this.page.route('**/api/v1/social/accounts**', async (route) => {
      await route.fulfill({
        status: statusCode,
        contentType: 'application/json',
        body: JSON.stringify({ detail: message }),
      });
    });
  }

  /**
   * Mock quota status endpoint
   */
  async mockQuotaStatus(quota: QuotaStatus) {
    await this.page.route('**/api/v1/social/quota', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(quota),
      });
    });
  }

  /**
   * Mock OAuth initiate endpoint
   */
  async mockOAuthInitiate(platform: 'facebook' | 'linkedin', response: { authorization_url: string }) {
    await this.page.route(`**/api/v1/social/auth/${platform}/initiate`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(response),
      });
    });
  }

  /**
   * Mock OAuth initiate error
   */
  async mockOAuthInitiateError(platform: 'facebook' | 'linkedin', statusCode: number, message: string) {
    await this.page.route(`**/api/v1/social/auth/${platform}/initiate`, async (route) => {
      await route.fulfill({
        status: statusCode,
        contentType: 'application/json',
        body: JSON.stringify({ detail: message }),
      });
    });
  }

  /**
   * Mock disconnect account endpoint
   */
  async mockDisconnectAccount(accountId: string, response: { success: boolean; message: string }) {
    await this.page.route(`**/api/v1/social/accounts/${accountId}`, async (route) => {
      if (route.request().method() === 'DELETE') {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify(response),
        });
      } else {
        await route.continue();
      }
    });
  }

  /**
   * Mock disconnect account error
   */
  async mockDisconnectAccountError(accountId: string, statusCode: number, message: string) {
    await this.page.route(`**/api/v1/social/accounts/${accountId}`, async (route) => {
      if (route.request().method() === 'DELETE') {
        await route.fulfill({
          status: statusCode,
          contentType: 'application/json',
          body: JSON.stringify({ detail: message }),
        });
      } else {
        await route.continue();
      }
    });
  }

  /**
   * Mock verify account endpoint
   */
  async mockVerifyAccount(
    accountId: string,
    response: { success: boolean; message: string; verified_at: string }
  ) {
    await this.page.route(`**/api/v1/social/accounts/${accountId}/verify`, async (route) => {
      if (route.request().method() === 'POST') {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify(response),
        });
      } else {
        await route.continue();
      }
    });
  }

  /**
   * Mock subscription info endpoint
   */
  async mockSubscriptionInfo(subscription: {
    plan_type: string;
    status: string;
    words_used: number;
    words_limit: number;
    billing_cycle_start?: string;
    billing_cycle_end?: string;
    next_billing_date?: string;
    amount?: number;
  }) {
    await this.page.route('**/api/v1/billing/subscription', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(subscription),
      });
    });
  }

  /**
   * Mock usage info endpoint
   */
  async mockUsageInfo(usage: {
    words_used: number;
    words_limit: number;
    words_remaining: number;
    usage_percentage: number;
  }) {
    await this.page.route('**/api/v1/billing/usage', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(usage),
      });
    });
  }

  /**
   * Mock billing plans endpoint
   */
  async mockBillingPlans() {
    await this.page.route('**/api/v1/billing/plans**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify([
          {
            plan_type: 'free',
            name: 'Free',
            price: 0,
            currency: 'ZAR',
            interval: 'month',
            word_limit: 5000,
            features: ['Basic features'],
            is_popular: false,
          },
          {
            plan_type: 'starter',
            name: 'Starter',
            price: 199,
            currency: 'ZAR',
            interval: 'month',
            word_limit: 20000,
            features: ['Bulk generation', 'More words'],
            is_popular: true,
          },
          {
            plan_type: 'pro',
            name: 'Pro',
            price: 499,
            currency: 'ZAR',
            interval: 'month',
            word_limit: -1,
            features: ['Unlimited words', 'Priority support'],
            is_popular: false,
          },
        ]),
      });
    });
  }

  /**
   * Mock cancel subscription endpoint
   */
  async mockCancelSubscription(response: { message: string; cancellation_date: string; access_until: string }) {
    await this.page.route('**/api/v1/billing/cancel-subscription', async (route) => {
      if (route.request().method() === 'POST') {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify(response),
        });
      } else {
        await route.continue();
      }
    });
  }

  /**
   * Mock cancel subscription error
   */
  async mockCancelSubscriptionError(statusCode: number, message: string) {
    await this.page.route('**/api/v1/billing/cancel-subscription', async (route) => {
      if (route.request().method() === 'POST') {
        await route.fulfill({
          status: statusCode,
          contentType: 'application/json',
          body: JSON.stringify({ detail: message }),
        });
      } else {
        await route.continue();
      }
    });
  }

  /**
   * Mock cancel subscription with delay (for testing loading states)
   */
  async mockCancelSubscriptionSlow(
    response: { message: string; cancellation_date: string; access_until: string },
    delayMs: number
  ) {
    await this.page.route('**/api/v1/billing/cancel-subscription', async (route) => {
      if (route.request().method() === 'POST') {
        // Add artificial delay
        await new Promise(resolve => setTimeout(resolve, delayMs));
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify(response),
        });
      } else {
        await route.continue();
      }
    });
  }

  /**
   * Mock active bulk job check endpoint (returns no active job by default)
   */
  async mockNoActiveBulkJob(projectId: string) {
    await this.page.route(`**/api/v1/posts/projects/${projectId}/active-bulk-job`, async (route) => {
      await route.fulfill({
        status: 404,
        contentType: 'application/json',
        body: JSON.stringify({ message: 'No active bulk job found' }),
      });
    });
  }

  /**
   * Mock bulk generation start endpoint
   */
  async mockBulkGenerationStart(projectId: string, response?: {
    bulkJobId?: string;
    totalPosts?: number;
    individualJobs?: string[];
  }) {
    const bulkJobId = response?.bulkJobId || 'bulk-job-123';
    const totalPosts = response?.totalPosts || 3;
    const individualJobs = response?.individualJobs || Array.from({ length: totalPosts }, (_, i) => `job-${i + 1}`);

    await this.page.route(`**/api/v1/posts/projects/${projectId}/generate-bulk`, async (route) => {
      if (route.request().method() === 'POST') {
        await route.fulfill({
          status: 202,
          contentType: 'application/json',
          body: JSON.stringify({
            bulkJobId,
            totalPosts,
            individualJobs,
            postsStatus: individualJobs.map((jobId, i) => ({
              jobId,
              topic: `Topic ${i + 1}`,
              status: 'pending',
            })),
          }),
        });
      } else {
        await route.continue();
      }
    });
  }

  /**
   * Mock bulk job progress endpoint
   */
  async mockBulkJobProgress(bulkJobId: string, progress: {
    totalPosts: number;
    completedPosts: number;
    failedPosts: number;
    runningPosts: number;
    pendingPosts: number;
    overallStatus: 'pending' | 'running' | 'completed' | 'failed';
    postsStatus?: Array<{
      jobId: string;
      topic: string;
      status: 'pending' | 'running' | 'completed' | 'failed';
      error?: string;
    }>;
  }) {
    // Mock both the regular progress endpoint and the SSE stream endpoint
    await this.page.route(new RegExp(`\\/api\\/v1\\/posts\\/bulk-jobs\\/${bulkJobId}\\/progress(?:\\/stream)?`), async (route) => {
      const url = route.request().url();

      // For SSE stream requests, return a simple message then close
      if (url.includes('/stream')) {
        await route.fulfill({
          status: 200,
          contentType: 'text/event-stream',
          body: `data: ${JSON.stringify({ type: 'progress', ...progress, bulkJobId })}\n\n`,
        });
      } else {
        // Regular progress request
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            bulkJobId,
            totalPosts: progress.totalPosts,
            completedPosts: progress.completedPosts,
            failedPosts: progress.failedPosts,
            runningPosts: progress.runningPosts,
            pendingPosts: progress.pendingPosts,
            overallStatus: progress.overallStatus,
            postsStatus: progress.postsStatus || [],
          }),
        });
      }
    });
  }

  /**
   * Mock bulk job cancellation endpoint
   */
  async mockBulkJobCancel(bulkJobId: string) {
    await this.page.route(`**/api/v1/posts/bulk-jobs/${bulkJobId}/cancel`, async (route) => {
      if (route.request().method() === 'POST') {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            message: 'Bulk job cancelled successfully',
            bulkJobId,
            cancelledAt: new Date().toISOString(),
          }),
        });
      } else {
        await route.continue();
      }
    });
  }

  /**
   * Clear all mocked routes
   */
  async clearAllMocks() {
    await this.page.unrouteAll();
  }
}