# Jenkins Credentials - Quick Copy-Paste Reference

## 🚀 Quick Setup (5 Minutes)

⚠️ **SECURITY NOTE**: Use the values from your local `.env` file. Never commit credentials to git.

---

### 1️⃣ SERELO_GOOGLE_AUTH_CLIENT_ID
```
Kind: Secret text
ID: SERELO_GOOGLE_AUTH_CLIENT_ID
Secret: <YOUR_GOOGLE_CLIENT_ID_FROM_.ENV>
Description: Google OAuth Client ID
```

---

### 2️⃣ SERELO_GOOGLE_AUTH_CLIENT_SECRET
```
Kind: Secret text
ID: SERELO_GOOGLE_AUTH_CLIENT_SECRET
Secret: <YOUR_GOOGLE_CLIENT_SECRET_FROM_.ENV>
Description: Google OAuth Client Secret
```

---

### 3️⃣ SERELO_GITHUB_AUTH_CLIENT_ID
```
Kind: Secret text
ID: SERELO_GITHUB_AUTH_CLIENT_ID
Secret: <YOUR_GITHUB_CLIENT_ID_FROM_.ENV>
Description: GitHub OAuth App Client ID
```

---

### 4️⃣ SERELO_GITHUB_AUTH_CLIENT_SECRET
```
Kind: Secret text
ID: SERELO_GITHUB_AUTH_CLIENT_SECRET
Secret: <YOUR_GITHUB_CLIENT_SECRET_FROM_.ENV>
Description: GitHub OAuth App Client Secret
```

---

### 5️⃣ SERELO_OAUTH_STATE_SECRET
```
Kind: Secret text
ID: SERELO_OAUTH_STATE_SECRET
Secret: <YOUR_OAUTH_STATE_SECRET_FROM_.ENV>
Description: HMAC signing key for OAuth state tokens
```

**Generate a new secret if needed:**
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

---

### 6️⃣ SERELO_FRONTEND_URL
```
Kind: Secret text
ID: SERELO_FRONTEND_URL
Secret: https://app.serelo.artemisinnovations.co.za
Description: Production frontend URL for OAuth redirects
```

---

## ✅ Checklist

After creating all 6 credentials in Jenkins, verify:

- [ ] SERELO_GOOGLE_AUTH_CLIENT_ID created
- [ ] SERELO_GOOGLE_AUTH_CLIENT_SECRET created
- [ ] SERELO_GITHUB_AUTH_CLIENT_ID created
- [ ] SERELO_GITHUB_AUTH_CLIENT_SECRET created
- [ ] SERELO_OAUTH_STATE_SECRET created
- [ ] SERELO_FRONTEND_URL created
- [ ] All credential IDs match exactly (case-sensitive)
- [ ] All credentials set to "Global" scope
- [ ] Jenkinsfile.api.prod has been updated (already done ✅)

## 🚢 Deploy

Once credentials are added:

```bash
git add Jenkinsfile.api.prod
git commit -m "Add OAuth credentials to production pipeline"
git push origin main
```

Jenkins will automatically:
1. Pull the 6 credentials
2. Inject them as environment variables into the Docker container
3. Deploy the OAuth-enabled API

## 🧪 Test

After deployment:
1. Visit `https://app.serelo.artemisinnovations.co.za`
2. Click "Sign in with Google" or "Sign in with GitHub"
3. Complete OAuth flow
4. Verify successful authentication

---

**Note**: These values are from your existing `.env` file and OAuth provider configurations. Keep them secure and never commit to git.
