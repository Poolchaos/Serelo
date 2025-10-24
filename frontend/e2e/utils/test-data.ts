/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Test Data Factory
 *
 * Generates deterministic test data for E2E tests
 * All data follows the same interfaces as the frontend services
 */

import type { Project } from '../../src/services/projectService';
import type { Source } from '../../src/services/sourceService';
import type { Post, GeneratePostResponse, JobStatus } from '../../src/services/postService';

/**
 * Test data constants for deterministic testing
 */
export const TEST_DATA = {
  user: {
    id: 'test-user-123',
    email: 'test@example.com',
    name: 'Test User',
  },
  project: {
    id: 'test-project-123',
    name: 'E2E Test Project',
    description: 'Project for E2E testing',
  },
  source: {
    id: 'test-source-123',
    filename: 'test-source.pdf',
    fileSize: 1024000,
  },
  post: {
    id: 'test-post-123',
    topic: 'Test Post Topic',
    title: 'Generated Test Post',
  },
  job: {
    id: 'test-job-123',
  },
} as const;

/**
 * Generate a test project
 */
export function createTestProject(overrides: Partial<Project> = {}): Project {
  return {
    id: TEST_DATA.project.id,
    name: TEST_DATA.project.name,
    description: TEST_DATA.project.description,
    userId: TEST_DATA.user.id,
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
    sourcesCount: 0,
    postsCount: 0,
    publishedCount: 0,
    ...overrides,
  };
}

/**
 * Generate a test source
 */
export function createTestSource(overrides: Partial<Source> = {}): Source {
  return {
    id: TEST_DATA.source.id,
    projectId: TEST_DATA.project.id,
    filename: TEST_DATA.source.filename,
    fileSize: TEST_DATA.source.fileSize,
    contentType: 'application/pdf',
    s3Key: `sources/${TEST_DATA.source.id}/test-source.pdf`,
    uploadedAt: new Date().toISOString(),
    parsedAt: new Date().toISOString(),
    parseStatus: 'completed',
    wordCount: 5000,
    ...overrides,
  };
}

/**
 * Generate multiple test sources
 */
export function createTestSources(count: number): Source[] {
  return Array.from({ length: count }, (_, i) =>
    createTestSource({
      id: `test-source-${i + 1}`,
      filename: `test-source-${i + 1}.pdf`,
    })
  );
}

/**
 * Generate a test post
 */
export function createTestPost(overrides: Partial<Post> = {}): Post {
  return {
    id: TEST_DATA.post.id,
    projectId: TEST_DATA.project.id,
    title: TEST_DATA.post.title,
    bodyMd: '# Test Post\n\nThis is a generated test post with **markdown** content.\n\nIt has multiple paragraphs and demonstrates the post generation feature.',
    slug: 'generated-test-post',
    wordCount: 500,
    status: 'draft',
    voice: 'Professional',
    keywords: ['test', 'e2e', 'automation'],
    metaDescription: 'A test post generated for E2E testing purposes',
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
    ...overrides,
  };
}

/**
 * Generate a post generation response
 */
export function createGeneratePostResponse(
  overrides: Partial<GeneratePostResponse> = {}
): GeneratePostResponse {
  return {
    jobId: TEST_DATA.job.id,
    message: 'Post generation started',
    ...overrides,
  };
}

/**
 * Generate a job status response
 */
export function createJobStatus(
  status: JobStatus['status'] = 'completed',
  overrides: Partial<JobStatus> = {}
): JobStatus {
  const baseStatus: JobStatus = {
    id: TEST_DATA.job.id,
    status,
  };

  if (status === 'completed') {
    baseStatus.result = createTestPost();
    baseStatus.progress = 100;
  } else if (status === 'processing') {
    baseStatus.progress = 50;
  } else if (status === 'failed') {
    baseStatus.error = 'Post generation failed';
    baseStatus.progress = 0;
  } else if (status === 'pending') {
    baseStatus.progress = 0;
  }

  return {
    ...baseStatus,
    ...overrides,
  };
}

/**
 * Generate multiple test projects
 */
export function createTestProjects(count: number): Project[] {
  return Array.from({ length: count }, (_, i) =>
    createTestProject({
      id: `test-project-${i + 1}`,
      name: `Test Project ${i + 1}`,
      description: `Test project ${i + 1} for E2E testing`,
    })
  );
}
