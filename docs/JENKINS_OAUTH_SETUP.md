# Jenkins OAuth Credentials Setup

## Overview
This guide shows how to add OAuth credentials to Jenkins for production deployment of Serelo.

## Required Jenkins Credentials

You need to create **6 new credentials** in Jenkins with the following **exact IDs**:

### Credential Format
All credentials should be created as **Secret text** type with these specifications:

| Credential ID | Value from Your .env | Description |
|--------------|---------------------|-------------|
| `SERELO_GOOGLE_AUTH_CLIENT_ID` | `956627067620-lkuphhbufsmvfk016tet4shu12cjso09.apps.googleusercontent.com` | Google OAuth Client ID |
| `SERELO_GOOGLE_AUTH_CLIENT_SECRET` | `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` | Google OAuth Client Secret |
| `SERELO_GITHUB_AUTH_CLIENT_ID` | `Ov23li7O0rKBMnrSs4he` | GitHub OAuth App Client ID |
| `SERELO_GITHUB_AUTH_CLIENT_SECRET` | `f787d1a2452efd554204ef73656cb589a9d82903` | GitHub OAuth App Client Secret |
| `SERELO_OAUTH_STATE_SECRET` | `Sk2nh8Z33yOcpEqql2Y9aZhNYhi9UEn6l0vMnmdD-5s` | HMAC signing key for OAuth state |
| `SERELO_FRONTEND_URL` | `https://app.serelo.artemisinnovations.co.za` | Production frontend URL |

## Step-by-Step Instructions

### 1. Access Jenkins Credentials
1. Navigate to your Jenkins instance
2. Go to **Manage Jenkins** → **Manage Credentials**
3. Select your credentials domain (usually "Global")
4. Click **Add Credentials**

### 2. Create Each Credential

For **each** of the 6 credentials above:

1. **Kind**: Select `Secret text`
2. **Scope**: `Global`
3. **Secret**: Copy the value from the table above
4. **ID**: Enter the exact Credential ID from the table (e.g., `SERELO_GOOGLE_AUTH_CLIENT_ID`)
5. **Description**: Enter the description from the table
6. Click **OK**

### Example: Creating Google Client ID
```
Kind: Secret text
Scope: Global
Secret: 956627067620-lkuphhbufsmvfk016tet4shu12cjso09.apps.googleusercontent.com
ID: SERELO_GOOGLE_AUTH_CLIENT_ID
Description: Google OAuth Client ID
```

## Verification

After creating all 6 credentials, you should see them listed in Jenkins:
- ✅ SERELO_GOOGLE_AUTH_CLIENT_ID
- ✅ SERELO_GOOGLE_AUTH_CLIENT_SECRET
- ✅ SERELO_GITHUB_AUTH_CLIENT_ID
- ✅ SERELO_GITHUB_AUTH_CLIENT_SECRET
- ✅ SERELO_OAUTH_STATE_SECRET
- ✅ SERELO_FRONTEND_URL

## Jenkinsfile Integration

The credentials are already configured in `Jenkinsfile.api.prod`:

### withCredentials Block (Lines 326-345)
```groovy
withCredentials([
    // ... existing credentials ...
    string(credentialsId: 'SERELO_GOOGLE_AUTH_CLIENT_ID', variable: 'SERELO_GOOGLE_AUTH_CLIENT_ID'),
    string(credentialsId: 'SERELO_GOOGLE_AUTH_CLIENT_SECRET', variable: 'SERELO_GOOGLE_AUTH_CLIENT_SECRET'),
    string(credentialsId: 'SERELO_GITHUB_AUTH_CLIENT_ID', variable: 'SERELO_GITHUB_AUTH_CLIENT_ID'),
    string(credentialsId: 'SERELO_GITHUB_AUTH_CLIENT_SECRET', variable: 'SERELO_GITHUB_AUTH_CLIENT_SECRET'),
    string(credentialsId: 'SERELO_OAUTH_STATE_SECRET', variable: 'SERELO_OAUTH_STATE_SECRET'),
    string(credentialsId: 'SERELO_FRONTEND_URL', variable: 'SERELO_FRONTEND_URL')
]) {
```

### Docker Environment Variables (Lines 385-390)
```groovy
-e GOOGLE_AUTH_CLIENT_ID='${SERELO_GOOGLE_AUTH_CLIENT_ID}' \
-e GOOGLE_AUTH_CLIENT_SECRET='${SERELO_GOOGLE_AUTH_CLIENT_SECRET}' \
-e GITHUB_AUTH_CLIENT_ID='${SERELO_GITHUB_AUTH_CLIENT_ID}' \
-e GITHUB_AUTH_CLIENT_SECRET='${SERELO_GITHUB_AUTH_CLIENT_SECRET}' \
-e OAUTH_STATE_SECRET='${SERELO_OAUTH_STATE_SECRET}' \
-e FRONTEND_URL='${SERELO_FRONTEND_URL}' \
```

## Security Notes

⚠️ **Important Security Considerations:**

1. **Credential IDs vs Values**: Jenkins credential IDs (e.g., `SERELO_GOOGLE_AUTH_CLIENT_ID`) are public identifiers. The actual secrets are stored securely by Jenkins.

2. **Access Control**: Ensure only authorized personnel can view/edit Jenkins credentials

3. **Rotation**: OAuth secrets should be rotated periodically. Update both:
   - OAuth provider console (Google Cloud/GitHub)
   - Jenkins credentials
   - Development `.env` files

4. **Never Commit**: The values shown here are from your existing configuration. Never commit them to git.

## Troubleshooting

### Build Fails with "Credentials not found"
- Verify credential ID exactly matches (case-sensitive)
- Check credential scope is "Global"
- Ensure you're in the correct Jenkins credentials domain

### OAuth Login Fails in Production
1. Check Jenkins build logs for credential injection
2. Verify frontend URL matches production domain
3. Check OAuth provider redirect URI configuration
4. Review Redis connectivity (state storage)

### Testing After Setup
1. Push code to trigger Jenkins build
2. Check build logs for credential injection (values will be masked as `****`)
3. Access production API: `https://api.serelo.artemisinnovations.co.za/docs`
4. Test OAuth endpoints:
   - GET `/api/v1/auth/oauth/google/login`
   - GET `/api/v1/auth/oauth/github/login`

## Next Steps

After adding Jenkins credentials:

1. ✅ **Commit Jenkinsfile changes**: `git commit -m "Add OAuth credentials to production pipeline"`
2. ✅ **Push to trigger build**: `git push origin main`
3. ✅ **Monitor deployment**: Watch Jenkins build logs
4. ✅ **Test OAuth flows**: Try Google and GitHub login on production frontend
5. ✅ **Verify Redis state**: Check OAuth state tokens are created/validated

## Related Documentation

- [OAuth Quick Start](./OAUTH_QUICK_START.md) - 15-minute setup guide
- [OAuth Production Config](./OAUTH_PRODUCTION_CONFIG.md) - Environment variables reference
- [OAuth Deployment Readiness](./OAUTH_DEPLOYMENT_READINESS.md) - Pre-deployment checklist
- [Google OAuth Setup](./guides/GOOGLE_OAUTH_SETUP.md) - Detailed OAuth provider setup

## Credential ID Naming Convention

**Pattern**: `SERELO_<ENV_VAR_NAME>`

This follows the existing Jenkins pattern for Serelo:
- `SERELO_JWT_SECRET`
- `SERELO_MONGODB_URL`
- `SERELO_REDIS_URL`
- etc.

The `SERELO_` prefix helps organize and identify project-specific credentials in multi-project Jenkins instances.
