import { chromium, firefox, webkit, FullConfig } from '@playwright/test';

/**
 * Global setup for Playwright tests
 *
 * Prepares test environment and creates authenticated user sessions
 */
async function globalSetup(config: FullConfig) {
  console.log('🚀 Starting Playwright global setup...');

  // Use the first project's browser type, or default to chromium
  const projectName = config.projects[0]?.name || 'chromium';
  const browserType = projectName.includes('firefox') 
    ? firefox 
    : projectName.includes('webkit') || projectName.includes('Safari')
    ? webkit 
    : chromium;

  console.log(`📦 Using browser: ${projectName}`);

  const browser = await browserType.launch();
  const page = await browser.newPage();

  try {
    // Wait for dev server to be ready
    console.log('⏳ Waiting for dev server...');
    const baseURL = config.projects[0].use.baseURL || 'http://localhost:3000';
    
    // Retry logic for dev server readiness
    let retries = 10;
    let lastError;
    
    while (retries > 0) {
      try {
        await page.goto(baseURL, { timeout: 5000 });
        await page.waitForLoadState('domcontentloaded');
        break;
      } catch (error) {
        lastError = error;
        retries--;
        if (retries > 0) {
          console.log(`⏳ Dev server not ready yet, retrying... (${retries} attempts left)`);
          await page.waitForTimeout(2000);
        }
      }
    }
    
    if (retries === 0) {
      throw lastError;
    }

    console.log('✅ Dev server is ready');

  } catch (error) {
    console.error('❌ Global setup failed:', error);
    throw error;
  } finally {
    await browser.close();
  }

  console.log('✅ Global setup completed');
}

export default globalSetup;