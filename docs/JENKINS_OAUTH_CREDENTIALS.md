# Jenkins Credentials Setup for OAuth

Quick guide to add OAuth credentials to Jenkins for production deployment.

---

## 🔑 New Credentials to Add

You need to add **4 new credentials** to Jenkins:

### 1. OAuth State Secret

**Navigate to:** Jenkins → Credentials → System → Global credentials → Add Credentials

| Field | Value |
|-------|-------|
| **Kind** | Secret text |
| **Scope** | Global |
| **Secret** | `<generate-with-python>` |
| **ID** | `oauth-state-secret` |
| **Description** | OAuth CSRF protection secret (HMAC signing) |

**Generate the secret:**
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Example output: `xK7vN2pQmR8sT9wA3bC5dE6fG1hJ4iL0mN8oP2qR5sT7uV9wX2yZ4aB6cD8eF1g`

---

### 2. Google OAuth Client ID

| Field | Value |
|-------|-------|
| **Kind** | Secret text |
| **Scope** | Global |
| **Secret** | `<COPY_FROM_YOUR_.ENV_FILE>` |
| **ID** | `google-auth-client-id` |
| **Description** | Google OAuth Client ID for user login/registration |

**⚠️ Get your value from:** `backend/.env` → `GOOGLE_AUTH_CLIENT_ID`

---

### 3. Google OAuth Client Secret

| Field | Value |
|-------|-------|
| **Kind** | Secret text |
| **Scope** | Global |
| **Secret** | `<COPY_FROM_YOUR_.ENV_FILE>` |
| **ID** | `google-auth-client-secret` |
| **Description** | Google OAuth Client Secret for user login/registration |

**⚠️ Get your value from:** `backend/.env` → `GOOGLE_AUTH_CLIENT_SECRET`

---

### 4. Frontend URL (Production)

| Field | Value |
|-------|-------|
| **Kind** | Secret text |
| **Scope** | Global |
| **Secret** | `https://app.serelo.artemisinnovations.co.za` |
| **ID** | `frontend-url` |
| **Description** | Frontend URL for OAuth redirects and CORS |

---

## 📝 Jenkinsfile Configuration

Ensure your `Jenkinsfile.api.prod` includes these credentials:

```groovy
pipeline {
    agent any

    environment {
        // Existing credentials
        JWT_SECRET_KEY = credentials('jwt-secret-key')
        OPENAI_API_KEY = credentials('openai-api-key')
        PAYSTACK_SECRET_KEY = credentials('paystack-secret-key')
        PAYSTACK_PUBLIC_KEY = credentials('paystack-public-key')
        MONGODB_URL = credentials('mongodb-url')
        REDIS_URL = credentials('redis-url')

        // NEW: OAuth credentials
        GOOGLE_AUTH_CLIENT_ID = credentials('google-auth-client-id')
        GOOGLE_AUTH_CLIENT_SECRET = credentials('google-auth-client-secret')
        OAUTH_STATE_SECRET = credentials('oauth-state-secret')
        FRONTEND_URL = credentials('frontend-url')
    }

    stages {
        stage('Build') {
            steps {
                // Your build steps
            }
        }

        stage('Deploy') {
            steps {
                // Your deploy steps
                // Environment variables will be injected automatically
            }
        }
    }
}
```

---

## ✅ Verification Steps

After adding credentials to Jenkins:

### 1. Verify Credentials Exist
Go to: **Jenkins → Credentials → System → Global credentials**

You should see:
- ✅ oauth-state-secret
- ✅ google-auth-client-id
- ✅ google-auth-client-secret
- ✅ frontend-url

### 2. Test Credentials in Pipeline
Run your pipeline and check the console output:
```bash
# Credentials should be masked in logs
GOOGLE_AUTH_CLIENT_ID = ****
GOOGLE_AUTH_CLIENT_SECRET = ****
OAUTH_STATE_SECRET = ****
```

### 3. Verify Environment Variables in Container
After deployment, check container:
```bash
docker exec serelo_api env | grep GOOGLE_AUTH
docker exec serelo_api env | grep OAUTH_STATE
docker exec serelo_api env | grep FRONTEND_URL
```

---

## 🔒 Security Best Practices

### Do's:
- ✅ Use unique IDs for each credential
- ✅ Add descriptive descriptions
- ✅ Use Secret text type (not String Parameter)
- ✅ Keep credentials at Global scope
- ✅ Generate new secrets for production (don't reuse dev)

### Don'ts:
- ❌ Don't store credentials in Jenkinsfile
- ❌ Don't commit credentials to Git
- ❌ Don't use the same secrets for dev/staging/production
- ❌ Don't share credentials via email/Slack

---

## 🔄 Credential Rotation

It's recommended to rotate OAuth secrets periodically:

### Quarterly Rotation:
1. Generate new OAUTH_STATE_SECRET
2. Update Jenkins credential
3. Redeploy application
4. Old tokens in Redis will expire (10 min TTL)

### Annual Rotation:
1. Generate new Google OAuth credentials in Google Cloud Console
2. Update Jenkins credentials
3. Redeploy application
4. Users may need to re-authenticate

---

## 🧪 Testing Credentials

### Test OAUTH_STATE_SECRET:
```bash
# SSH into Jenkins server or use Jenkins console
python -c "
import os
secret = os.environ.get('OAUTH_STATE_SECRET', '')
print('Length:', len(secret))
print('Valid:', 'Yes' if len(secret) >= 32 else 'No')
"
```

### Test Google OAuth Credentials:
```bash
# Check format
echo $GOOGLE_AUTH_CLIENT_ID | grep "apps.googleusercontent.com"
echo $GOOGLE_AUTH_CLIENT_SECRET | grep "GOCSPX-"
```

---

## 📊 Credentials Summary

| Credential ID | Type | Required | Phase |
|---------------|------|----------|-------|
| `oauth-state-secret` | Secret text | ✅ Required | 1 |
| `google-auth-client-id` | Secret text | ✅ Required | 1 |
| `google-auth-client-secret` | Secret text | ✅ Required | 1 |
| `frontend-url` | Secret text | ✅ Required | 1 |
| `github-auth-client-id` | Secret text | ⚪ Optional | 2 |
| `github-auth-client-secret` | Secret text | ⚪ Optional | 2 |
| `microsoft-auth-client-id` | Secret text | ⚪ Optional | 2 |
| `microsoft-auth-client-secret` | Secret text | ⚪ Optional | 2 |

---

## 🆘 Troubleshooting

### Issue: Credential not found in pipeline
**Solution:**
- Check credential ID matches exactly (case-sensitive)
- Verify credential is in "Global" scope
- Restart Jenkins if credential was just added

### Issue: Secret value is empty in container
**Solution:**
- Check Jenkinsfile environment block includes the credential
- Verify credential type is "Secret text" not "String Parameter"
- Check container environment: `docker exec serelo_api env`

### Issue: OAuth fails with "invalid_client"
**Solution:**
- Verify GOOGLE_AUTH_CLIENT_ID and SECRET are correct
- Check credentials aren't truncated or have extra spaces
- Test credentials directly in OAuth Playground

---

## 📞 Support

If you need help setting up Jenkins credentials:
1. Check Jenkins documentation: https://www.jenkins.io/doc/book/using/using-credentials/
2. Review existing credential setup patterns in your Jenkins
3. Contact DevOps team for Jenkins access

---

**Ready?** Add these 4 credentials to Jenkins and you're set! 🚀
