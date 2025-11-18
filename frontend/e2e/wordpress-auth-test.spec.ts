import { test, expect } from './fixtures';

/**
 * MINIMAL TEST - Auth Navigation Issue
 * Testing if navigateAuthenticated() preserves auth during page reload
 */
test.describe('WordPress Auth Navigation Test', () => {
  test.beforeEach(async ({ authUtils, projectSetup }) => {
    await projectSetup.initialize({ sourcesCount: 1, mockPostGeneration: false });
    await authUtils.login('test@example.com', 'password123');
  });

  test('should navigate to WordPress connections without redirect to login', async ({ authUtils, page }) => {
    // This is the core issue: navigating to protected route after login
    await authUtils.navigateAuthenticated('/wordpress-connections');
    
    // Should stay on wordpress-connections, NOT redirect to /login
    await expect(page).toHaveURL(/\/wordpress-connections/);
    
    // Verify we actually see the WordPress page content
    await expect(page.locator('h1')).toContainText('WordPress', { timeout: 10000 });
  });
});
