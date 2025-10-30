// Quick test to verify seed endpoint works
const BASE_URL = 'http://localhost:3000';
const TEST_EMAIL = 'test@example.com';
const TEST_PASSWORD = 'password123';

async function testSeed() {
  try {
    // Login
    console.log('Logging in...');
    const loginRes = await fetch(`${BASE_URL}/api/v1/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: TEST_EMAIL, password: TEST_PASSWORD }),
    });

    if (!loginRes.ok) {
      throw new Error(`Login failed: ${loginRes.status}`);
    }

    const { access_token } = await loginRes.json();
    console.log('✓ Logged in successfully');

    // Get projects
    console.log('Fetching projects...');
    const projectsRes = await fetch(`${BASE_URL}/api/v1/projects`, {
      headers: { Authorization: `Bearer ${access_token}` },
    });

    const projectsData = await projectsRes.json();
    console.log(`✓ Found ${projectsData.projects?.length || 0} projects`);

    if (!projectsData.projects || projectsData.projects.length === 0) {
      throw new Error('No projects found - create one first');
    }

    const projectId = projectsData.projects[0].id;
    console.log(`Using project: ${projectId}`);

    // Seed a test post
    console.log('Seeding test post...');
    const seedRes = await fetch(`${BASE_URL}/api/v1/test/seed-post`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${access_token}`,
      },
      body: JSON.stringify({
        projectId,
        content: '# Test Post\\n\\nThis is a test post with some content for testing.',
      }),
    });

    if (!seedRes.ok) {
      const error = await seedRes.text();
      throw new Error(`Seed failed: ${seedRes.status} - ${error}`);
    }

    const seedData = await seedRes.json();
    console.log(`✓ Created test post: ${seedData.postId}`);

    // Try to fetch the post
    console.log('Fetching created post...');
    const postRes = await fetch(`${BASE_URL}/api/v1/posts/${seedData.postId}`, {
      headers: { Authorization: `Bearer ${access_token}` },
    });

    if (!postRes.ok) {
      throw new Error(`Failed to fetch post: ${postRes.status}`);
    }

    const postData = await postRes.json();
    console.log(`✓ Successfully fetched post: ${postData.title || 'No title'}`);
    console.log(`  Content preview: ${postData.content?.substring(0, 50)}...`);

  } catch (error) {
    console.error('✗ Error:', error.message);
    process.exit(1);
  }
}

testSeed();
