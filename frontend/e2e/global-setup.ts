import { chromium, FullConfig } from '@playwright/test';

/**
 * Global setup for Playwright tests
 *
 * Prepares test environment and creates authenticated user sessions
 */
async function globalSetup(config: FullConfig) {
  console.log('🚀 Starting Playwright global setup...');

  const browser = await chromium.launch();
  const page = await browser.newPage();

  try {
    // Wait for dev server to be ready
    console.log('⏳ Waiting for dev server...');
    await page.goto(config.projects[0].use.baseURL || 'http://localhost:3000');
    await page.waitForLoadState('domcontentloaded');

    // Give the page a moment to settle
    await page.waitForTimeout(2000);

    console.log('✅ Dev server is ready');

    // Pre-create test user sessions for faster test execution
    // This will be implemented after we have the auth endpoints working

  } catch (error) {
    console.error('❌ Global setup failed:', error);
    throw error;
  } finally {
    await browser.close();
  }

  console.log('✅ Global setup completed');
}

export default globalSetup;