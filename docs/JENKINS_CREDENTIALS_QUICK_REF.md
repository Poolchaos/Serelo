# Jenkins Credentials - Quick Copy-Paste Reference

## 🚀 Quick Setup (5 Minutes)

Copy-paste these **exact values** into Jenkins credentials:

---

### 1️⃣ SERELO_GOOGLE_AUTH_CLIENT_ID
```
Kind: Secret text
ID: SERELO_GOOGLE_AUTH_CLIENT_ID
Secret: 956627067620-lkuphhbufsmvfk016tet4shu12cjso09.apps.googleusercontent.com
Description: Google OAuth Client ID
```

---

### 2️⃣ SERELO_GOOGLE_AUTH_CLIENT_SECRET
```
Kind: Secret text
ID: SERELO_GOOGLE_AUTH_CLIENT_SECRET
Secret: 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
Description: Google OAuth Client Secret
```

---

### 3️⃣ SERELO_GITHUB_AUTH_CLIENT_ID
```
Kind: Secret text
ID: SERELO_GITHUB_AUTH_CLIENT_ID
Secret: Ov23li7O0rKBMnrSs4he
Description: GitHub OAuth App Client ID
```

---

### 4️⃣ SERELO_GITHUB_AUTH_CLIENT_SECRET
```
Kind: Secret text
ID: SERELO_GITHUB_AUTH_CLIENT_SECRET
Secret: f787d1a2452efd554204ef73656cb589a9d82903
Description: GitHub OAuth App Client Secret
```

---

### 5️⃣ SERELO_OAUTH_STATE_SECRET
```
Kind: Secret text
ID: SERELO_OAUTH_STATE_SECRET
Secret: Sk2nh8Z33yOcpEqql2Y9aZhNYhi9UEn6l0vMnmdD-5s
Description: HMAC signing key for OAuth state tokens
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
