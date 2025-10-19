# Serelo Production Credentials - Final List

## 🎯 All Serelo Credentials Use `SERELO_` Prefix

No confusion with TM-Sanity or other projects!

---

## ✅ What You Already Have (3 credentials)

| Credential ID | Status |
|--------------|--------|
| `GHCR_USERNAME` | ✅ Already in Jenkins |
| `GHCR_TOKEN` | ✅ Already in Jenkins |
| `github-repo-access` | ✅ Already in Jenkins |

---

## 🆕 What You Need to Add (14 credentials)

### MongoDB & Redis (5 credentials)

```
SERELO_ROOT_USERNAME          = serelo_admin
SERELO_ROOT_PASSWORD          = <your_mongodb_password>
SERELO_MONGODB_URL            = mongodb://serelo_admin:<password>@serelo-mongo:27017/serelo_prod?authSource=admin
SERELO_MONGODB_DB_NAME        = serelo_prod
SERELO_REDIS_URL              = redis://serelo-redis:6379
```

### Storage (3 credentials)

```
SERELO_S3_ENDPOINT            = http://serelo-minio:9000
SERELO_S3_ACCESS_KEY          = <generate 32-char password>
SERELO_S3_SECRET_KEY          = <generate 32-char password>
```

### Security (2 credentials)

```
SERELO_JWT_SECRET             = <generate 64-char password>
SERELO_SOCIAL_ENCRYPTION_KEY  = <generate 32-char password>
```

### External Services (2 credentials)

```
SERELO_OPENAI_KEY             = sk-proj-... (from OpenAI)
SERELO_PAYSTACK_SECRET        = sk_live_... (from Paystack)
SERELO_PAYSTACK_PUBLIC        = pk_live_... (from Paystack)
```

### Optional Social OAuth (4 credentials)

```
SERELO_FACEBOOK_APP_ID        = <from Facebook Developer>
SERELO_FACEBOOK_APP_SECRET    = <from Facebook Developer>
SERELO_LINKEDIN_CLIENT_ID     = <from LinkedIn Developer>
SERELO_LINKEDIN_CLIENT_SECRET = <from LinkedIn Developer>
```

---

## 🔧 Generate Passwords

Run this in PowerShell to generate secure passwords:

```powershell
Add-Type -AssemblyName 'System.Web'
[System.Web.Security.Membership]::GeneratePassword(32, 8)
```

**Run it 4 times for:**
1. `SERELO_S3_ACCESS_KEY`
2. `SERELO_S3_SECRET_KEY`
3. `SERELO_JWT_SECRET` (or 64 chars)
4. `SERELO_SOCIAL_ENCRYPTION_KEY`

---

## 📊 Total Count

- **Total Needed**: 17 credentials
- **Already Have**: 3 (GitHub/GHCR)
- **Must Add**: 14 (all with `SERELO_` prefix)

---

## 🚀 Next Steps

1. **Add the 14 credentials** to Jenkins
2. **Follow**: `docs/deployment/JENKINS_CREDENTIALS.md` for detailed setup
3. **Create** the 3 Jenkins pipelines
4. **Deploy** Serelo to production!

---

**All credentials now use clear `SERELO_` naming - no more confusion!**
