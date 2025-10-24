/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * Project Setup Fixture
 *
 * Ensures test projects and data exist for E2E tests
 * Uses API mocking to provide deterministic test environments
 */

import { Page } from '@playwright/test';
import { ApiMockUtils } from '../utils/api-mock';
import { createTestProject, createTestSources, TEST_DATA } from '../utils/test-data';
import type { Project } from '../../src/services/projectService';
import type { Source } from '../../src/services/sourceService';

export interface ProjectSetupOptions {
  /**
   * Custom project data (defaults to standard test project)
   */
  project?: Partial<Project>;

  /**
   * Number of sources to create (defaults to 0)
   */
  sourcesCount?: number;

  /**
   * Custom sources data
   */
  sources?: Source[];

  /**
   * Whether to mock the post generation flow (defaults to false)
   */
  mockPostGeneration?: boolean;
}

/**
 * Project setup utilities for E2E tests
 */
export class ProjectSetup {
  private apiMockUtils: ApiMockUtils;
  public project: Project;
  public sources: Source[];

  constructor(private page: Page) {
    this.apiMockUtils = new ApiMockUtils(page);
    this.project = createTestProject();
    this.sources = [];
  }

  /**
   * Initialize test project with optional sources
   */
  async initialize(options: ProjectSetupOptions = {}) {
    // Create project with overrides
    this.project = createTestProject(options.project);

    // Create sources if specified
    if (options.sources) {
      this.sources = options.sources;
    } else if (options.sourcesCount && options.sourcesCount > 0) {
      this.sources = createTestSources(options.sourcesCount);
    }

    // Set up API mocks
    await this.setupMocks(options);

    console.log(`✅ Test project initialized: ${this.project.name} (ID: ${this.project.id})`);
    if (this.sources.length > 0) {
      console.log(`   └─ ${this.sources.length} sources created`);
    }
  }

  /**
   * Set up API mocks for project and sources
   */
  private async setupMocks(options: ProjectSetupOptions) {
    // Mock projects list to always include our test project
    await this.apiMockUtils.mockProjectsList([this.project]);

    // Mock get single project
    await this.apiMockUtils.mockGetProject(this.project);

    // Mock sources list if sources exist
    if (this.sources.length > 0) {
      await this.apiMockUtils.mockSourcesList(this.project.id, this.sources);
    }

    // Mock posts list (empty initially)
    await this.apiMockUtils.mockPostsList(this.project.id, []);

    // Mock full post generation flow if requested
    if (options.mockPostGeneration) {
      await this.apiMockUtils.mockPostGenerationFlow({
        project: this.project,
        sources: this.sources,
      });
    }
  }

  /**
   * Navigate to the project's post generation page
   */
  async navigateToGeneratePage() {
    await this.page.goto(`/projects/${this.project.id}/generate`);
    // Use domcontentloaded instead of networkidle - networkidle can timeout
    await this.page.waitForLoadState('domcontentloaded');
  }

  /**
   * Navigate to the project detail page
   */
  async navigateToProjectPage() {
    await this.page.goto(`/projects/${this.project.id}`);
    // Use domcontentloaded instead of networkidle
    await this.page.waitForLoadState('domcontentloaded');
  }

  /**
   * Get test data constants
   */
  getTestData() {
    return TEST_DATA;
  }

  /**
   * Clean up (called automatically by fixture)
   */
  async cleanup() {
    await this.apiMockUtils.clearAllMocks();
  }
}
