/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 */

const { exec } = require('child_process');
const { promisify } = require('util');

const execAsync = promisify(exec);

const TEST_USER_EMAIL = process.argv[2] || 'test@example.com';

/**
 * Reset quota for test user via Docker
 */
async function resetQuota() {
  try {
    console.log(`🔄 Resetting quota for ${TEST_USER_EMAIL}...`);

    // Use mongosh directly - $set and $unset operators
    // PowerShell requires ` to escape $ characters
    const mongoCommand = `db.subscriptions.updateOne({user_id: db.users.findOne({email: '${TEST_USER_EMAIL}'})._id}, {\`$set: {posts_used: 0, status: 'active'}, \`$unset: {cancelled_at: ''}})`;
    const command = `docker exec serelo_mongodb mongosh serelo_db --quiet --eval "${mongoCommand}"`;

    const { stdout, stderr } = await execAsync(command, { shell: 'powershell.exe' });

    // Check if it worked
    if (stdout.includes('modifiedCount: 1') || stdout.includes('"modifiedCount":1')) {
      console.log('✅ Subscription reactivated and quota reset');
    } else if (stdout.includes('modifiedCount: 0')) {
      console.log('⚠️  No changes made (already active?)');
    } else {
      console.log(stdout.trim());
    }

    if (stderr) console.error(stderr.trim());
  } catch (error) {
    console.error('❌ Failed to reset quota:', error.message);
    process.exit(1);
  }
}

resetQuota();
