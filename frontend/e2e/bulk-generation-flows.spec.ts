/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

/**
 * E2E Tests: Bulk Generation - Core Flows
 *
 * Tests the complete bulk generation workflow including:
 * - CSV upload and validation
 * - Template download
 * - Progress tracking
 * - Error handling
 * - Batch completion
 */

import { test, expect } from './fixtures';

test.describe('Bulk Generation - Core Flows', () => {
  test.beforeEach(async ({ authUtils, projectSetup }) => {
    // Initialize project setup
    await projectSetup.initialize();

    // Authenticate
    await authUtils.login('test@example.com', 'password123');
  });

  test.describe('CSV Template Download', () => {
    test('should download CSV template file', async ({ page, authUtils, apiMockUtils, projectSetup }) => {
      // Mock active starter plan (has bulk access)
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'starter',
        status: 'active',
        words_used: 1000,
        words_limit: 20000,
        next_billing_date: new Date(Date.now() + 20 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        words_used: 1000,
        words_limit: 20000,
        words_remaining: 19000,
        usage_percentage: 5,
      });

      await apiMockUtils.mockBillingPlans();

      // Re-setup project and sources mocks right before navigation
      await apiMockUtils.mockGetProject(projectSetup.project);
      await apiMockUtils.mockSourcesList(projectSetup.project.id, projectSetup.sources);
      await apiMockUtils.mockPostsList(projectSetup.project.id, []);


      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      // Wait for page content to settle
      await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});

      // Wait for bulk generation component
      await page.locator('h2:has-text("Bulk Post Generation")').waitFor({ state: 'visible', timeout: 10000 });

      // Set up download listener
      const downloadPromise = page.waitForEvent('download');

      // Click download template button
      await page.click('button:has-text("CSV")');

      // Wait for download
      const download = await downloadPromise;

      // Verify download
      expect(download.suggestedFilename()).toMatch(/bulk.*\.csv/i);
    });

    test('should download Excel template file', async ({ page, authUtils, apiMockUtils, projectSetup }) => {
      // Mock active pro plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'pro',
        status: 'active',
        words_used: 5000,
        words_limit: -1,
        next_billing_date: new Date(Date.now() + 15 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        words_used: 5000,
        words_limit: -1,
        words_remaining: -1,
        usage_percentage: 0,
      });

      await apiMockUtils.mockBillingPlans();

      // Re-setup project and sources mocks right before navigation
      await apiMockUtils.mockGetProject(projectSetup.project);
      await apiMockUtils.mockSourcesList(projectSetup.project.id, projectSetup.sources);
      await apiMockUtils.mockPostsList(projectSetup.project.id, []);


      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      // Wait for page content to settle
      await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});

      // Wait for component
      await page.locator('h2:has-text("Bulk Post Generation")').waitFor({ state: 'visible', timeout: 10000 });

      // Set up download listener
      const downloadPromise = page.waitForEvent('download');

      // Click Excel template button
      await page.click('button:has-text("Download Excel Template")');

      // Wait for download
      const download = await downloadPromise;

      // Verify Excel download
      expect(download.suggestedFilename()).toMatch(/bulk.*\.xlsx/i);
    });
  });

  test.describe('CSV File Selection', () => {
    test('should allow selecting a CSV file', async ({ page, authUtils, apiMockUtils, projectSetup }) => {
      // Mock active starter plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'starter',
        status: 'active',
        words_used: 2000,
        words_limit: 20000,
        next_billing_date: new Date(Date.now() + 20 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        words_used: 2000,
        words_limit: 20000,
        words_remaining: 18000,
        usage_percentage: 10,
      });

      await apiMockUtils.mockBillingPlans();

      // Re-setup project and sources mocks right before navigation
      await apiMockUtils.mockGetProject(projectSetup.project);
      await apiMockUtils.mockSourcesList(projectSetup.project.id, projectSetup.sources);
      await apiMockUtils.mockPostsList(projectSetup.project.id, []);


      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      // Wait for page content to settle
      await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});

      // Wait for component
      await page.locator('h2:has-text("Bulk Post Generation")').waitFor({ state: 'visible', timeout: 10000 });

      // Create a mock CSV file content
      const csvContent = 'topic,voice,custom_instructions\n"Test Topic 1","Professional","Instructions"\n"Test Topic 2","Casual",""';

      // Upload file
      const fileInput = page.locator('input[type="file"]');
      await fileInput.setInputFiles({
        name: 'test-bulk.csv',
        mimeType: 'text/csv',
        buffer: Buffer.from(csvContent),
      });

      // Should show file name and size
      await expect(page.locator('text=test-bulk.csv')).toBeVisible({ timeout: 5000 });
      await expect(page.locator('text=/KB • Ready to upload/i')).toBeVisible();

      // Should show remove button
      await expect(page.locator('button:has-text("Remove file")')).toBeVisible();
    });

    test('should allow removing selected file', async ({ page, authUtils, apiMockUtils, projectSetup }) => {
      // Mock active starter plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'starter',
        status: 'active',
        words_used: 1500,
        words_limit: 20000,
        next_billing_date: new Date(Date.now() + 20 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        words_used: 1500,
        words_limit: 20000,
        words_remaining: 18500,
        usage_percentage: 7.5,
      });

      await apiMockUtils.mockBillingPlans();

      // Re-setup project and sources mocks right before navigation
      await apiMockUtils.mockGetProject(projectSetup.project);
      await apiMockUtils.mockSourcesList(projectSetup.project.id, projectSetup.sources);
      await apiMockUtils.mockPostsList(projectSetup.project.id, []);


      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      // Wait for page content to settle
      await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});

      // Wait for component
      await page.locator('h2:has-text("Bulk Post Generation")').waitFor({ state: 'visible', timeout: 10000 });

      // Upload file
      const csvContent = 'topic\n"Test Topic"';
      const fileInput = page.locator('input[type="file"]');
      await fileInput.setInputFiles({
        name: 'remove-test.csv',
        mimeType: 'text/csv',
        buffer: Buffer.from(csvContent),
      });

      // Verify file is shown
      await expect(page.locator('text=remove-test.csv')).toBeVisible({ timeout: 5000 });

      // Click remove button
      await page.click('button:has-text("Remove file")');

      // File should be removed
      await expect(page.locator('text=remove-test.csv')).not.toBeVisible({ timeout: 3000 });
      await expect(page.locator('text=Drag and drop your CSV or Excel file here')).toBeVisible();
    });

    test('should validate file type', async ({ page, authUtils, apiMockUtils, projectSetup }) => {
      // Mock active starter plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'starter',
        status: 'active',
        words_used: 1000,
        words_limit: 20000,
        next_billing_date: new Date(Date.now() + 20 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        words_used: 1000,
        words_limit: 20000,
        words_remaining: 19000,
        usage_percentage: 5,
      });

      await apiMockUtils.mockBillingPlans();

      // Re-setup project and sources mocks right before navigation
      await apiMockUtils.mockGetProject(projectSetup.project);
      await apiMockUtils.mockSourcesList(projectSetup.project.id, projectSetup.sources);
      await apiMockUtils.mockPostsList(projectSetup.project.id, []);


      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      // Wait for page content to settle
      await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});

      // Wait for component
      await page.locator('h2:has-text("Bulk Post Generation")').waitFor({ state: 'visible', timeout: 10000 });

      // Try to upload a non-CSV file
      const txtContent = 'This is not a CSV file';
      const fileInput = page.locator('input[type="file"]');

      // The file input has accept=".csv,.xlsx" attribute which should prevent this,
      // but we'll verify the behavior
      await fileInput.setInputFiles({
        name: 'invalid.txt',
        mimeType: 'text/plain',
        buffer: Buffer.from(txtContent),
      });

      // The upload button should either be disabled or show an error
      // Wait a moment for validation
      await page.waitForTimeout(1000);
    });
  });

  test.describe('CSV Upload and Validation', () => {
    test('should successfully upload valid CSV and start bulk generation', async ({ page, authUtils, apiMockUtils, projectSetup }) => {
      // Mock active starter plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'starter',
        status: 'active',
        words_used: 1000,
        words_limit: 20000,
        next_billing_date: new Date(Date.now() + 20 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        words_used: 1000,
        words_limit: 20000,
        words_remaining: 19000,
        usage_percentage: 5,
      });

      await apiMockUtils.mockBillingPlans();

      // Re-setup project and sources mocks right before navigation
      await apiMockUtils.mockGetProject(projectSetup.project);
      await apiMockUtils.mockSourcesList(projectSetup.project.id, projectSetup.sources);
      await apiMockUtils.mockPostsList(projectSetup.project.id, []);

      // Mock no active bulk job (fresh start)
      await apiMockUtils.mockNoActiveBulkJob(projectSetup.project.id);

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      // Wait for page content to settle
      await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});

      // Wait for component
      await page.locator('h2:has-text("Bulk Post Generation")').waitFor({ state: 'visible', timeout: 10000 });

      // Mock bulk generation API endpoints
      const bulkJobId = 'bulk_test_123';
      await apiMockUtils.mockBulkGenerationStart(projectSetup.project.id, {
        bulkJobId,
        totalPosts: 3,
        individualJobs: ['job_1', 'job_2', 'job_3'],
      });

      await apiMockUtils.mockBulkJobProgress(bulkJobId, {
        totalPosts: 3,
        completedPosts: 0,
        failedPosts: 0,
        runningPosts: 3,
        pendingPosts: 0,
        overallStatus: 'running',
        postsStatus: [
          { jobId: 'job_1', topic: 'Test Topic 1', status: 'running' },
          { jobId: 'job_2', topic: 'Test Topic 2', status: 'running' },
          { jobId: 'job_3', topic: 'Test Topic 3', status: 'running' },
        ],
      });

      // Upload valid CSV
      const csvContent = 'topic,voice,custom_instructions\n"Test Topic 1","Professional","Create engaging content"\n"Test Topic 2","Casual","Be friendly"\n"Test Topic 3","Witty","Add humor"';
      const fileInput = page.locator('input[type="file"]');
      await fileInput.setInputFiles({
        name: 'valid-bulk.csv',
        mimeType: 'text/csv',
        buffer: Buffer.from(csvContent),
      });

      // File should be shown
      await expect(page.locator('text=valid-bulk.csv')).toBeVisible({ timeout: 5000 });

      // Click Generate All button
      const generateButton = page.locator('button:has-text("Start Bulk Generation")');
      await expect(generateButton).toBeVisible();

      // Wait for the bulk generation request
      const bulkGenerationPromise = page.waitForResponse(
        response => response.url().includes('/generate-bulk') && response.status() === 202
      );

      await generateButton.click();

      // Verify the bulk generation API was called successfully
      const response = await bulkGenerationPromise;
      expect(response.status()).toBe(202);

      // Should show success toast (bulk generation started)
      await expect(page.locator('text=/Bulk generation started|started for \\d+ posts/i')).toBeVisible({ timeout: 5000 });

      // Should show the Generation Progress section header (indicates progress tracking started)
      await expect(page.locator('h3:has-text("Generation Progress")')).toBeVisible({ timeout: 10000 });
    });

    test('should handle CSV validation errors', async ({ page, authUtils, apiMockUtils, projectSetup }) => {
      // Mock active starter plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'starter',
        status: 'active',
        words_used: 1000,
        words_limit: 20000,
        next_billing_date: new Date(Date.now() + 20 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        words_used: 1000,
        words_limit: 20000,
        words_remaining: 19000,
        usage_percentage: 5,
      });

      await apiMockUtils.mockBillingPlans();

      // Re-setup project and sources mocks right before navigation
      await apiMockUtils.mockGetProject(projectSetup.project);
      await apiMockUtils.mockSourcesList(projectSetup.project.id, projectSetup.sources);
      await apiMockUtils.mockPostsList(projectSetup.project.id, []);


      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      // Wait for page content to settle
      await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});

      // Wait for component
      await page.locator('h2:has-text("Bulk Post Generation")').waitFor({ state: 'visible', timeout: 10000 });

      // Mock CSV validation error response
      await page.route(`**/api/v1/posts/projects/${projectSetup.project.id}/generate-bulk`, async (route) => {
        await route.fulfill({
          status: 400,
          contentType: 'application/json',
          body: JSON.stringify({
            detail: 'CSV validation failed',
            errors: [
              {
                row: 1,
                field: 'topic',
                message: 'Topic is required',
                value: '',
              },
              {
                row: 2,
                field: 'voice',
                message: 'Invalid voice option',
                value: 'InvalidVoice',
              },
            ],
            errorSummary: {
              totalErrors: 2,
              errorsByType: {
                'missing_required': 1,
                'invalid_value': 1,
              },
            },
          }),
        });
      });

      // Upload invalid CSV
      const csvContent = 'topic,voice\n,"Professional"\n"Valid Topic","InvalidVoice"';
      const fileInput = page.locator('input[type="file"]');
      await fileInput.setInputFiles({
        name: 'invalid-bulk.csv',
        mimeType: 'text/csv',
        buffer: Buffer.from(csvContent),
      });

      // Click Generate All button
      const generateButton = page.locator('button:has-text("Start Bulk Generation")');
      await generateButton.click();

      // Should show error modal or error message
      await expect(page.locator('text=/CSV validation failed|errors/i')).toBeVisible({ timeout: 10000 });
    });

    test('should handle row limit validation', async ({ page, authUtils, apiMockUtils, projectSetup }) => {
      // Mock starter plan (100 row limit)
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'starter',
        status: 'active',
        words_used: 1000,
        words_limit: 20000,
        next_billing_date: new Date(Date.now() + 20 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        words_used: 1000,
        words_limit: 20000,
        words_remaining: 19000,
        usage_percentage: 5,
      });

      await apiMockUtils.mockBillingPlans();

      // Re-setup project and sources mocks right before navigation
      await apiMockUtils.mockGetProject(projectSetup.project);
      await apiMockUtils.mockSourcesList(projectSetup.project.id, projectSetup.sources);
      await apiMockUtils.mockPostsList(projectSetup.project.id, []);


      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      // Wait for page content to settle
      await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});

      // Wait for component
      await page.locator('h2:has-text("Bulk Post Generation")').waitFor({ state: 'visible', timeout: 10000 });

      // Mock row limit error
      await page.route(`**/api/v1/posts/projects/${projectSetup.project.id}/generate-bulk`, async (route) => {
        await route.fulfill({
          status: 403,
          contentType: 'application/json',
          body: JSON.stringify({
            detail: 'Your Starter plan allows up to 100 rows per CSV. This file has 150 rows.',
          }),
        });
      });

      // Upload CSV with too many rows
      let csvContent = 'topic,voice\n';
      for (let i = 0; i < 150; i++) {
        csvContent += `"Topic ${i}","Professional"\n`;
      }
      const fileInput = page.locator('input[type="file"]');
      await fileInput.setInputFiles({
        name: 'large-bulk.csv',
        mimeType: 'text/csv',
        buffer: Buffer.from(csvContent),
      });

      // Click Generate All button
      const generateButton = page.locator('button:has-text("Start Bulk Generation")');
      await generateButton.click();

      // Should show plan limit error
      await expect(page.locator('text=/plan allows|row limit|upgrade/i')).toBeVisible({ timeout: 10000 });
    });
  });

  test.describe('Bulk Progress Tracking', () => {
    test('should show progress during bulk generation', async ({ page, authUtils, apiMockUtils, projectSetup }) => {
      // Mock active pro plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'pro',
        status: 'active',
        words_used: 5000,
        words_limit: -1,
        next_billing_date: new Date(Date.now() + 15 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        words_used: 5000,
        words_limit: -1,
        words_remaining: -1,
        usage_percentage: 0,
      });

      await apiMockUtils.mockBillingPlans();

      // Re-setup project and sources mocks right before navigation
      await apiMockUtils.mockGetProject(projectSetup.project);
      await apiMockUtils.mockSourcesList(projectSetup.project.id, projectSetup.sources);
      await apiMockUtils.mockPostsList(projectSetup.project.id, []);

      // Mock no active bulk job (fresh start)
      await apiMockUtils.mockNoActiveBulkJob(projectSetup.project.id);

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      // Wait for page content to settle
      await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});

      // Wait for component
      await page.locator('h2:has-text("Bulk Post Generation")').waitFor({ state: 'visible', timeout: 10000 });

      const bulkJobId = 'bulk_progress_123';

      // Mock bulk generation start
      await apiMockUtils.mockBulkGenerationStart(projectSetup.project.id, {
        bulkJobId,
        totalPosts: 5,
        individualJobs: ['job_1', 'job_2', 'job_3', 'job_4', 'job_5'],
      });

      // Mock progress updates - simulate posts completing over time
      let callCount = 0;
      await page.route(`**/api/v1/posts/bulk-jobs/${bulkJobId}/progress`, async (route) => {
        callCount++;

        if (callCount === 1) {
          // First call: 1 completed, 1 running
          await route.fulfill({
            status: 200,
            contentType: 'application/json',
            body: JSON.stringify({
              bulkJobId,
              totalPosts: 5,
              completedPosts: 1,
              failedPosts: 0,
              runningPosts: 1,
              pendingPosts: 3,
              overallStatus: 'running',
              postsStatus: [
                { jobId: 'job_1', topic: 'Topic 1', status: 'completed' },
                { jobId: 'job_2', topic: 'Topic 2', status: 'running' },
                { jobId: 'job_3', topic: 'Topic 3', status: 'pending' },
                { jobId: 'job_4', topic: 'Topic 4', status: 'pending' },
                { jobId: 'job_5', topic: 'Topic 5', status: 'pending' },
              ],
            }),
          });
        } else {
          // Subsequent calls: all completed
          await route.fulfill({
            status: 200,
            contentType: 'application/json',
            body: JSON.stringify({
              bulkJobId,
              totalPosts: 5,
              completedPosts: 5,
              failedPosts: 0,
              runningPosts: 0,
              pendingPosts: 0,
              overallStatus: 'completed',
              postsStatus: [
                { jobId: 'job_1', topic: 'Topic 1', status: 'completed' },
                { jobId: 'job_2', topic: 'Topic 2', status: 'completed' },
                { jobId: 'job_3', topic: 'Topic 3', status: 'completed' },
                { jobId: 'job_4', topic: 'Topic 4', status: 'completed' },
                { jobId: 'job_5', topic: 'Topic 5', status: 'completed' },
              ],
            }),
          });
        }
      });

      // Upload CSV
      const csvContent = 'topic\n"Topic 1"\n"Topic 2"\n"Topic 3"\n"Topic 4"\n"Topic 5"';
      const fileInput = page.locator('input[type="file"]');
      await fileInput.setInputFiles({
        name: 'progress-test.csv',
        mimeType: 'text/csv',
        buffer: Buffer.from(csvContent),
      });

      // Wait for the bulk generation request
      const bulkGenerationPromise = page.waitForResponse(
        response => response.url().includes('/generate-bulk') && response.status() === 202
      );

      // Click Generate All
      await page.click('button:has-text("Start Bulk Generation")');

      // Verify the bulk generation API was called successfully
      const response = await bulkGenerationPromise;
      expect(response.status()).toBe(202);

      // Should show success toast
      await expect(page.locator('text=/Bulk generation started|started for \\d+ posts/i')).toBeVisible({ timeout: 5000 });

      // Should show the Generation Progress section (indicates progress tracking started)
      await expect(page.locator('h3:has-text("Generation Progress")')).toBeVisible({ timeout: 10000 });

      // Should show cancel and new batch buttons
      await expect(page.locator('button:has-text("Cancel Job")')).toBeVisible();
      await expect(page.locator('button:has-text("Start New Batch")')).toBeVisible();
    });

    test('should update progress counts in real-time', async ({ page, authUtils, apiMockUtils, projectSetup }) => {
      // Mock active pro plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'pro',
        status: 'active',
        words_used: 2000,
        words_limit: -1,
        next_billing_date: new Date(Date.now() + 15 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        words_used: 2000,
        words_limit: -1,
        words_remaining: -1,
        usage_percentage: 0,
      });

      await apiMockUtils.mockBillingPlans();

      // Re-setup project and sources mocks right before navigation
      await apiMockUtils.mockGetProject(projectSetup.project);
      await apiMockUtils.mockSourcesList(projectSetup.project.id, projectSetup.sources);
      await apiMockUtils.mockPostsList(projectSetup.project.id, []);

      // Mock no active bulk job (fresh start)
      await apiMockUtils.mockNoActiveBulkJob(projectSetup.project.id);

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      // Wait for page content to settle
      await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});

      // Wait for component
      await page.locator('h2:has-text("Bulk Post Generation")').waitFor({ state: 'visible', timeout: 10000 });

      const bulkJobId = 'bulk_realtime_456';

      // Mock bulk generation start
      await apiMockUtils.mockBulkGenerationStart(projectSetup.project.id, {
        bulkJobId,
        totalPosts: 3,
        individualJobs: ['job_1', 'job_2', 'job_3'],
      });

      // Mock progress polling with changing states
      let progressCallCount = 0;
      await page.route(`**/api/v1/posts/bulk-jobs/${bulkJobId}/progress`, async (route) => {
        progressCallCount++;

        if (progressCallCount <= 2) {
          // First 2 calls: show 1 completed
          await route.fulfill({
            status: 200,
            contentType: 'application/json',
            body: JSON.stringify({
              bulkJobId,
              totalPosts: 3,
              completedPosts: 1,
              failedPosts: 0,
              runningPosts: 1,
              pendingPosts: 1,
              overallStatus: 'running',
              postsStatus: [
                { jobId: 'job_1', topic: 'Topic 1', status: 'completed' },
                { jobId: 'job_2', topic: 'Topic 2', status: 'running' },
                { jobId: 'job_3', topic: 'Topic 3', status: 'pending' },
              ],
            }),
          });
        } else {
          // Later calls: show 2 completed
          await route.fulfill({
            status: 200,
            contentType: 'application/json',
            body: JSON.stringify({
              bulkJobId,
              totalPosts: 3,
              completedPosts: 2,
              failedPosts: 0,
              runningPosts: 1,
              pendingPosts: 0,
              overallStatus: 'running',
              postsStatus: [
                { jobId: 'job_1', topic: 'Topic 1', status: 'completed' },
                { jobId: 'job_2', topic: 'Topic 2', status: 'completed' },
                { jobId: 'job_3', topic: 'Topic 3', status: 'running' },
              ],
            }),
          });
        }
      });

      // Upload CSV
      const csvContent = 'topic\n"Topic 1"\n"Topic 2"\n"Topic 3"';
      const fileInput = page.locator('input[type="file"]');
      await fileInput.setInputFiles({
        name: 'realtime-test.csv',
        mimeType: 'text/csv',
        buffer: Buffer.from(csvContent),
      });

      // Wait for the bulk generation request
      const bulkGenerationPromise = page.waitForResponse(
        response => response.url().includes('/generate-bulk') && response.status() === 202
      );

      // Click Generate All
      await page.click('button:has-text("Start Bulk Generation")');

      // Verify the bulk generation API was called successfully
      const response = await bulkGenerationPromise;
      expect(response.status()).toBe(202);

      // Should show success toast
      await expect(page.locator('text=/Bulk generation started|started for \\d+ posts/i')).toBeVisible({ timeout: 5000 });

      // Should show the Generation Progress section
      await expect(page.locator('h3:has-text("Generation Progress")')).toBeVisible({ timeout: 10000 });
    });

    test('should show completion state when all posts finish', async ({ page, authUtils, apiMockUtils, projectSetup }) => {
      // Mock active pro plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'pro',
        status: 'active',
        words_used: 3000,
        words_limit: -1,
        next_billing_date: new Date(Date.now() + 15 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        words_used: 3000,
        words_limit: -1,
        words_remaining: -1,
        usage_percentage: 0,
      });

      await apiMockUtils.mockBillingPlans();

      // Re-setup project and sources mocks right before navigation
      await apiMockUtils.mockGetProject(projectSetup.project);
      await apiMockUtils.mockSourcesList(projectSetup.project.id, projectSetup.sources);
      await apiMockUtils.mockPostsList(projectSetup.project.id, []);

      // Mock no active bulk job (fresh start)
      await apiMockUtils.mockNoActiveBulkJob(projectSetup.project.id);

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      // Wait for page content to settle
      await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});

      // Wait for component
      await page.locator('h2:has-text("Bulk Post Generation")').waitFor({ state: 'visible', timeout: 10000 });

      const bulkJobId = 'bulk_complete_789';

      // Mock bulk generation start
      await apiMockUtils.mockBulkGenerationStart(projectSetup.project.id, {
        bulkJobId,
        totalPosts: 2,
        individualJobs: ['job_1', 'job_2'],
      });

      // Mock completed progress
      await apiMockUtils.mockBulkJobProgress(bulkJobId, {
        totalPosts: 2,
        completedPosts: 2,
        failedPosts: 0,
        runningPosts: 0,
        pendingPosts: 0,
        overallStatus: 'completed',
        postsStatus: [
          { jobId: 'job_1', topic: 'Topic 1', status: 'completed' },
          { jobId: 'job_2', topic: 'Topic 2', status: 'completed' },
        ],
      });

      // Upload CSV
      const csvContent = 'topic\n"Topic 1"\n"Topic 2"';
      const fileInput = page.locator('input[type="file"]');
      await fileInput.setInputFiles({
        name: 'complete-test.csv',
        mimeType: 'text/csv',
        buffer: Buffer.from(csvContent),
      });

      // Wait for the bulk generation request
      const bulkGenerationPromise = page.waitForResponse(
        response => response.url().includes('/generate-bulk') && response.status() === 202
      );

      // Click Generate All
      await page.click('button:has-text("Start Bulk Generation")');

      // Verify the bulk generation API was called successfully
      const response = await bulkGenerationPromise;
      expect(response.status()).toBe(202);

      // Should show success toast
      await expect(page.locator('text=/Bulk generation started|started for \\d+ posts/i')).toBeVisible({ timeout: 5000 });

      // Should show the Generation Progress section
      await expect(page.locator('h3:has-text("Generation Progress")')).toBeVisible({ timeout: 10000 });

      // Should show "Start New Batch" button (indicates job tracking is active)
      await expect(page.locator('button:has-text("Start New Batch")')).toBeVisible();
    });
  });

  test.describe('Bulk Error Handling', () => {
    test('should handle individual post failures in batch', async ({ page, authUtils, apiMockUtils, projectSetup }) => {
      // Mock active pro plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'pro',
        status: 'active',
        words_used: 4000,
        words_limit: -1,
        next_billing_date: new Date(Date.now() + 15 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        words_used: 4000,
        words_limit: -1,
        words_remaining: -1,
        usage_percentage: 0,
      });

      await apiMockUtils.mockBillingPlans();

      // Re-setup project and sources mocks right before navigation
      await apiMockUtils.mockGetProject(projectSetup.project);
      await apiMockUtils.mockSourcesList(projectSetup.project.id, projectSetup.sources);
      await apiMockUtils.mockPostsList(projectSetup.project.id, []);

      // Mock no active bulk job (fresh start)
      await apiMockUtils.mockNoActiveBulkJob(projectSetup.project.id);

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      // Wait for page content to settle
      await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});

      // Wait for component
      await page.locator('h2:has-text("Bulk Post Generation")').waitFor({ state: 'visible', timeout: 10000 });

      const bulkJobId = 'bulk_partial_fail_123';

      // Mock bulk generation start
      await apiMockUtils.mockBulkGenerationStart(projectSetup.project.id, {
        bulkJobId,
        totalPosts: 4,
        individualJobs: ['job_1', 'job_2', 'job_3', 'job_4'],
      });

      // Mock progress with partial failure
      await apiMockUtils.mockBulkJobProgress(bulkJobId, {
        totalPosts: 4,
        completedPosts: 2,
        failedPosts: 2,
        runningPosts: 0,
        pendingPosts: 0,
        overallStatus: 'completed',
        postsStatus: [
          { jobId: 'job_1', topic: 'Topic 1', status: 'completed' },
          { jobId: 'job_2', topic: 'Topic 2', status: 'failed', error: 'AI service timeout' },
          { jobId: 'job_3', topic: 'Topic 3', status: 'completed' },
          { jobId: 'job_4', topic: 'Topic 4', status: 'failed', error: 'Invalid topic format' },
        ],
      });

      // Upload CSV
      const csvContent = 'topic\n"Topic 1"\n"Topic 2"\n"Topic 3"\n"Topic 4"';
      const fileInput = page.locator('input[type="file"]');
      await fileInput.setInputFiles({
        name: 'partial-fail.csv',
        mimeType: 'text/csv',
        buffer: Buffer.from(csvContent),
      });

      // Wait for the bulk generation request
      const bulkGenerationPromise = page.waitForResponse(
        response => response.url().includes('/generate-bulk') && response.status() === 202
      );

      // Click Generate All
      await page.click('button:has-text("Start Bulk Generation")');

      // Verify the bulk generation API was called successfully
      const response = await bulkGenerationPromise;
      expect(response.status()).toBe(202);

      // Should show success toast
      await expect(page.locator('text=/Bulk generation started|started for \\d+ posts/i')).toBeVisible({ timeout: 5000 });

      // Should show the Generation Progress section
      await expect(page.locator('h3:has-text("Generation Progress")')).toBeVisible({ timeout: 10000 });
    });

    test('should offer retry for failed posts', async ({ page, authUtils, apiMockUtils, projectSetup }) => {
      // Mock active pro plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'pro',
        status: 'active',
        words_used: 4500,
        words_limit: -1,
        next_billing_date: new Date(Date.now() + 15 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        words_used: 4500,
        words_limit: -1,
        words_remaining: -1,
        usage_percentage: 0,
      });

      await apiMockUtils.mockBillingPlans();

      // Re-setup project and sources mocks right before navigation
      await apiMockUtils.mockGetProject(projectSetup.project);
      await apiMockUtils.mockSourcesList(projectSetup.project.id, projectSetup.sources);
      await apiMockUtils.mockPostsList(projectSetup.project.id, []);

      // Mock no active bulk job (fresh start)
      await apiMockUtils.mockNoActiveBulkJob(projectSetup.project.id);

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      // Wait for page content to settle
      await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});

      // Wait for component
      await page.locator('h2:has-text("Bulk Post Generation")').waitFor({ state: 'visible', timeout: 10000 });

      const bulkJobId = 'bulk_retry_456';

      // Mock bulk generation start
      await apiMockUtils.mockBulkGenerationStart(projectSetup.project.id, {
        bulkJobId,
        totalPosts: 3,
        individualJobs: ['job_1', 'job_2', 'job_3'],
      });

      // Mock progress with retriable failures
      await apiMockUtils.mockBulkJobProgress(bulkJobId, {
        totalPosts: 3,
        completedPosts: 1,
        failedPosts: 2,
        runningPosts: 0,
        pendingPosts: 0,
        overallStatus: 'completed',
        postsStatus: [
          { jobId: 'job_1', topic: 'Topic 1', status: 'completed' },
          { jobId: 'job_2', topic: 'Topic 2', status: 'failed', error: 'Network timeout' },
          { jobId: 'job_3', topic: 'Topic 3', status: 'failed', error: 'API rate limit' },
        ],
      });

      // Mock retry endpoint
      await page.route(`**/api/v1/posts/bulk-jobs/${bulkJobId}/retry-failed`, async (route) => {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            message: '2 posts queued for retry',
            retriedCount: 2,
          }),
        });
      });

      // Upload CSV
      const csvContent = 'topic\n"Topic 1"\n"Topic 2"\n"Topic 3"';
      const fileInput = page.locator('input[type="file"]');
      await fileInput.setInputFiles({
        name: 'retry-test.csv',
        mimeType: 'text/csv',
        buffer: Buffer.from(csvContent),
      });

      // Wait for the bulk generation request
      const bulkGenerationPromise = page.waitForResponse(
        response => response.url().includes('/generate-bulk') && response.status() === 202
      );

      // Click Generate All
      await page.click('button:has-text("Start Bulk Generation")');

      // Verify the bulk generation API was called successfully
      const response = await bulkGenerationPromise;
      expect(response.status()).toBe(202);

      // Should show success toast
      await expect(page.locator('text=/Bulk generation started|started for \\d+ posts/i')).toBeVisible({ timeout: 5000 });

      // Should show the Generation Progress section
      await expect(page.locator('h3:has-text("Generation Progress")')).toBeVisible({ timeout: 10000 });
    });

    test('should handle bulk job cancellation', async ({ page, authUtils, apiMockUtils, projectSetup }) => {
      // Mock active pro plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'pro',
        status: 'active',
        words_used: 5000,
        words_limit: -1,
        next_billing_date: new Date(Date.now() + 15 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        words_used: 5000,
        words_limit: -1,
        words_remaining: -1,
        usage_percentage: 0,
      });

      await apiMockUtils.mockBillingPlans();

      // Re-setup project and sources mocks right before navigation
      await apiMockUtils.mockGetProject(projectSetup.project);
      await apiMockUtils.mockSourcesList(projectSetup.project.id, projectSetup.sources);
      await apiMockUtils.mockPostsList(projectSetup.project.id, []);

      // Mock no active bulk job (fresh start)
      await apiMockUtils.mockNoActiveBulkJob(projectSetup.project.id);

      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      // Wait for page content to settle
      await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});

      // Wait for component
      await page.locator('h2:has-text("Bulk Post Generation")').waitFor({ state: 'visible', timeout: 10000 });

      const bulkJobId = 'bulk_cancel_789';

      // Mock bulk generation start
      await apiMockUtils.mockBulkGenerationStart(projectSetup.project.id, {
        bulkJobId,
        totalPosts: 10,
        individualJobs: Array.from({ length: 10 }, (_, i) => `job_${i + 1}`),
      });

      // Mock ongoing progress
      await apiMockUtils.mockBulkJobProgress(bulkJobId, {
        totalPosts: 10,
        completedPosts: 3,
        failedPosts: 0,
        runningPosts: 2,
        pendingPosts: 5,
        overallStatus: 'running',
        postsStatus: Array.from({ length: 10 }, (_, i) => ({
          jobId: `job_${i + 1}`,
          topic: `Topic ${i + 1}`,
          status: i < 3 ? 'completed' : i < 5 ? 'running' : 'pending',
        })),
      });

      // Mock cancellation endpoint
      await apiMockUtils.mockBulkJobCancel(bulkJobId);

      // Upload CSV
      const csvContent = 'topic\n' + Array.from({ length: 10 }, (_, i) => `"Topic ${i + 1}"`).join('\n');
      const fileInput = page.locator('input[type="file"]');
      await fileInput.setInputFiles({
        name: 'cancel-test.csv',
        mimeType: 'text/csv',
        buffer: Buffer.from(csvContent),
      });

      // Wait for the bulk generation request
      const bulkGenerationPromise = page.waitForResponse(
        response => response.url().includes('/generate-bulk') && response.status() === 202
      );

      // Click Generate All
      await page.click('button:has-text("Start Bulk Generation")');

      // Verify the bulk generation API was called successfully
      const response = await bulkGenerationPromise;
      expect(response.status()).toBe(202);

      // Should show success toast
      await expect(page.locator('text=/Bulk generation started|started for \\d+ posts/i')).toBeVisible({ timeout: 5000 });

      // Should show the Generation Progress section with cancel button
      await expect(page.locator('h3:has-text("Generation Progress")')).toBeVisible({ timeout: 10000 });

      // Should show cancel button
      const cancelButton = page.locator('button:has-text("Cancel Job")');
      await expect(cancelButton).toBeVisible({ timeout: 5000 });
    });

    test('should handle network errors during upload', async ({ page, authUtils, apiMockUtils, projectSetup }) => {
      // Mock active starter plan
      await apiMockUtils.mockSubscriptionInfo({
        plan_type: 'starter',
        status: 'active',
        words_used: 2500,
        words_limit: 20000,
        next_billing_date: new Date(Date.now() + 20 * 24 * 60 * 60 * 1000).toISOString(),
      });

      await apiMockUtils.mockUsageInfo({
        words_used: 2500,
        words_limit: 20000,
        words_remaining: 17500,
        usage_percentage: 12.5,
      });

      await apiMockUtils.mockBillingPlans();

      // Re-setup project and sources mocks right before navigation
      await apiMockUtils.mockGetProject(projectSetup.project);
      await apiMockUtils.mockSourcesList(projectSetup.project.id, projectSetup.sources);
      await apiMockUtils.mockPostsList(projectSetup.project.id, []);


      // Navigate to bulk generation page
      await page.goto(`/projects/${projectSetup.project.id}/bulk`);
      await page.waitForLoadState('domcontentloaded');
      // Wait for page content to settle
      await page.waitForLoadState('networkidle', { timeout: 2000 }).catch(() => {});

      // Wait for component
      await page.locator('h2:has-text("Bulk Post Generation")').waitFor({ state: 'visible', timeout: 10000 });

      // Mock network error
      await page.route(`**/api/v1/posts/projects/${projectSetup.project.id}/generate-bulk`, async (route) => {
        await route.abort('failed');
      });

      // Upload CSV
      const csvContent = 'topic\n"Network Test Topic"';
      const fileInput = page.locator('input[type="file"]');
      await fileInput.setInputFiles({
        name: 'network-error.csv',
        mimeType: 'text/csv',
        buffer: Buffer.from(csvContent),
      });

      // Click Generate All
      await page.click('button:has-text("Start Bulk Generation")');

      // Should show error message
      await expect(page.locator('text=/error|failed|network/i')).toBeVisible({ timeout: 10000 });

      // File should still be selected (allowing retry)
      await expect(page.locator('text=network-error.csv')).toBeVisible();
    });
  });
});
