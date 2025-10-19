# Jenkins Credentials Reference - Serelo Production

## 📋 Required Credentials for Serelo

All credentials use the `SERELO_` prefix for clarity and to avoid confusion with other projects (TM-Sanity, etc.).

Configure these in Jenkins: **Manage Jenkins → Credentials → System → Global credentials**

---

## ✅ Credentials You Already Have (Reuse These)

| What You Have | Description |
|--------------|-------------|
| `GHCR_USERNAME` | ✅ Already configured - GitHub Container Registry username |
| `GHCR_TOKEN` | ✅ Already configured - GitHub Container Registry PAT |
| `github-repo-access` | ✅ Already configured - GitHub repo access |

---

## 🆕 New Serelo-Specific Credentials to Add

### 🗄️ MongoDB (5 credentials)

| Credential ID | Type | Example Value | Description |
|--------------|------|---------------|-------------|
| `SERELO_ROOT_USERNAME` | Secret text | `serelo_admin` | MongoDB admin username |
| `SERELO_ROOT_PASSWORD` | Secret text | `<your_mongodb_password>` | MongoDB admin password |
| `SERELO_MONGODB_URL` | Secret text | `mongodb://serelo_admin:<password>@serelo-mongo:27017/serelo_prod?authSource=admin` | Full MongoDB connection string |
| `SERELO_MONGODB_DB_NAME` | Secret text | `serelo_prod` | Database name |
| `SERELO_REDIS_URL` | Secret text | `redis://serelo-redis:6379` | Redis connection URL |

**Your MongoDB Connection String:**
```
mongodb://serelo_admin:YOUR_PASSWORD@serelo-mongo:27017/serelo_prod?authSource=admin
```

---

### 📦 MinIO/S3 Storage (3 credentials)

| Credential ID | Type | Example Value | Description |
|--------------|------|---------------|-------------|
| `SERELO_S3_ENDPOINT` | Secret text | `http://serelo-minio:9000` | MinIO endpoint (internal Docker) |
| `SERELO_S3_ACCESS_KEY` | Secret text | `<generate_32_char>` | MinIO access key (16+ chars) |
| `SERELO_S3_SECRET_KEY` | Secret text | `<generate_32_char>` | MinIO secret key (32+ chars) |

**Generate secure S3 keys:**
```powershell
# Run in PowerShell to generate secure keys
Add-Type -AssemblyName 'System.Web'
[System.Web.Security.Membership]::GeneratePassword(32, 8)
```

---

### � Security & Authentication (2 credentials)

| Credential ID | Type | Example Value | Description |
|--------------|------|---------------|-------------|
| `SERELO_JWT_SECRET` | Secret text | `<generate_64_char>` | JWT signing key (64+ characters recommended) |
| `SERELO_SOCIAL_ENCRYPTION_KEY` | Secret text | `<generate_32_char>` | Encryption key for social OAuth tokens |

**Generate JWT secret:**
```powershell
# Run twice for JWT and Social Encryption Key
Add-Type -AssemblyName 'System.Web'
[System.Web.Security.Membership]::GeneratePassword(64, 12)
```

---

### 🤖 AI Service (1 credential)

| Credential ID | Type | Example Value | Description |
|--------------|------|---------------|-------------|
| `SERELO_OPENAI_KEY` | Secret text | `sk-proj-...` | OpenAI API key for GPT-4 |

Get from: https://platform.openai.com/api-keys

---

### 💳 Payment Gateway (2 credentials)

| Credential ID | Type | Example Value | Description |
|--------------|------|---------------|-------------|
| `SERELO_PAYSTACK_SECRET` | Secret text | `sk_live_...` | Paystack secret key |
| `SERELO_PAYSTACK_PUBLIC` | Secret text | `pk_live_...` | Paystack public key |

Get from: https://dashboard.paystack.com/#/settings/developer

---

### 🌐 Frontend Configuration (1 credential)

| Credential ID | Type | Example Value | Description |
|--------------|------|---------------|-------------|
| `SERELO_VITE_API_URL` | Secret text | `https://api.serelo.artemisinnovations.co.za` | Production API URL for frontend |

**Important:** Use the full public URL (https), not internal Docker URL

---

### 📱 Social Media OAuth - OPTIONAL (4 credentials)

Only add these if you're enabling social media publishing:

| Credential ID | Type | Example Value | Description |
|--------------|------|---------------|-------------|
| `SERELO_FACEBOOK_APP_ID` | Secret text | `123456789` | Facebook App ID |
| `SERELO_FACEBOOK_APP_SECRET` | Secret text | `abc123...` | Facebook App Secret |
| `SERELO_LINKEDIN_CLIENT_ID` | Secret text | `86xxx...` | LinkedIn Client ID |
| `SERELO_LINKEDIN_CLIENT_SECRET` | Secret text | `abc123...` | LinkedIn Client Secret |

---

## 📊 Credentials Summary

### Total Credentials Needed: **18**

- ✅ **Already have**: 3 (GHCR_USERNAME, GHCR_TOKEN, github-repo-access)
- 🆕 **Must add**: 15 Serelo-specific credentials
  - MongoDB: 5
  - S3/MinIO: 3
  - Security: 2
  - AI: 1
  - Payments: 2
  - Frontend: 1
  - Social (optional): 4

---

## 🚀 Quick Setup Checklist

### Step 1: MongoDB Credentials (You Have MongoDB Running!)
```
Container: serelo-mongo
Username: serelo_admin
Password: <you have this>
```

- [ ] Add `SERELO_ROOT_USERNAME` = `serelo_admin`
- [ ] Add `SERELO_ROOT_PASSWORD` = `<your_password>`
- [ ] Add `SERELO_MONGODB_URL` = `mongodb://serelo_admin:<password>@serelo-mongo:27017/serelo_prod?authSource=admin`
- [ ] Add `SERELO_MONGODB_DB_NAME` = `serelo_prod`
- [ ] Add `SERELO_REDIS_URL` = `redis://serelo-redis:6379`

### Step 2: Generate Storage & Security Keys
```powershell
# Run this 4 times in PowerShell for:
# - SERELO_S3_ACCESS_KEY
# - SERELO_S3_SECRET_KEY
# - SERELO_JWT_SECRET (use 64 chars)
# - SERELO_SOCIAL_ENCRYPTION_KEY

Add-Type -AssemblyName 'System.Web'
[System.Web.Security.Membership]::GeneratePassword(32, 8)
```

- [ ] Add `SERELO_S3_ENDPOINT` = `http://serelo-minio:9000`
- [ ] Add `SERELO_S3_ACCESS_KEY` = `<generated>`
- [ ] Add `SERELO_S3_SECRET_KEY` = `<generated>`
- [ ] Add `SERELO_JWT_SECRET` = `<generated 64 chars>`
- [ ] Add `SERELO_SOCIAL_ENCRYPTION_KEY` = `<generated>`

### Step 3: External Services
- [ ] Add `SERELO_OPENAI_KEY` = Get from OpenAI Platform
- [ ] Add `SERELO_PAYSTACK_SECRET` = Get from Paystack Dashboard
- [ ] Add `SERELO_PAYSTACK_PUBLIC` = Get from Paystack Dashboard

### Step 4: Optional Social OAuth
- [ ] Add Facebook credentials (if using Facebook publishing)
- [ ] Add LinkedIn credentials (if using LinkedIn publishing)

---

## 🔍 How to Add Credentials in Jenkins

1. Go to: **https://jenkins.artemisinnovations.co.za**
2. Navigate: **Dashboard → Manage Jenkins → Credentials**
3. Click: **System → Global credentials (unrestricted)**
4. Click: **Add Credentials**
5. For each credential:
   - **Kind**: Secret text
   - **Scope**: Global
   - **Secret**: Paste the value
   - **ID**: Use exact ID from table above (e.g., `SERELO_MONGODB_URL`)
   - **Description**: Copy from "Description" column
6. Click **Create**

---

## 🎯 Naming Convention Benefits

### Why `SERELO_` prefix?

1. **Clarity**: Instantly identify Serelo credentials
2. **No Conflicts**: Won't mix with TM-Sanity credentials (`PROD_MONGO_USER` vs `SERELO_ROOT_USERNAME`)
3. **Organization**: Easy to filter in Jenkins (search "SERELO")
4. **Safety**: Can't accidentally use wrong project's database
5. **Future-Proof**: Can add more projects without confusion

### Comparison

| ❌ Old (Confusing) | ✅ New (Clear) |
|-------------------|----------------|
| `PROD_MONGODB_URL` | `SERELO_MONGODB_URL` |
| `MONGO_ROOT_USERNAME` | `SERELO_ROOT_USERNAME` |
| `PROD_JWT_SECRET_KEY` | `SERELO_JWT_SECRET` |
| `PROD_OPENAI_API_KEY` | `SERELO_OPENAI_KEY` |

---

## 🚨 Security Best Practices

1. **Never commit secrets to Git** ✅
2. **Use strong passwords** (32+ characters) ✅
3. **Rotate secrets quarterly** 📅
4. **Limit access** (only Jenkins needs these) 🔒
5. **Audit regularly** (review credentials monthly) 📊

---

## 📞 Troubleshooting

### "Credential not found" Error
- ✅ Check credential ID matches exactly (case-sensitive)
- ✅ Verify credential is in "Global" scope
- ✅ Reload Jenkins configuration

### MongoDB Connection Fails
```bash
# On your server (165.73.87.59), verify MongoDB is running:
docker ps | grep serelo-mongo

# Test connection:
docker exec serelo-mongo mongosh --eval "db.adminCommand('ping')"

# Check network:
docker network inspect serelo-net
```

### MinIO/S3 Not Working
- MinIO is deployed automatically by API pipeline
- Wait 15-20 seconds after deployment for MinIO to be ready
- Access keys must be 16+ characters
- Secret keys must be 32+ characters

---

## 🌐 Your Serelo URLs

**Production Endpoints:**
- Frontend: `https://app.serelo.artemisinnovations.co.za`
- API: `https://api.serelo.artemisinnovations.co.za`
- Jenkins: `https://jenkins.artemisinnovations.co.za`

**Internal Docker Services:**
- MongoDB: `serelo-mongo:27017`
- Redis: `serelo-redis:6379`
- MinIO: `serelo-minio:9000`
- API: `serelo-api:8000`

---

**Last Updated**: October 19, 2025
**Serelo Version**: Production Deployment v1.0
**All credentials use `SERELO_` prefix for clarity**
