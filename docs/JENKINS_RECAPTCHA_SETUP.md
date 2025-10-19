# Jenkins Credentials Setup for reCAPTCHA v3

## Environment Variables to Add to Jenkins

You need to add the following credentials to your Jenkins configuration:

### 1. Backend Secret Key

**Credential ID**: `RECAPTCHA_SECRET_KEY`
- **Type**: Secret text
- **Value**: Your reCAPTCHA v3 Secret Key (from Google reCAPTCHA admin)
- **Used by**: Backend API container

### 2. Frontend Site Key

**Credential ID**: `VITE_RECAPTCHA_SITE_KEY`
- **Type**: Secret text
- **Value**: Your reCAPTCHA v3 Site Key (from Google reCAPTCHA admin)
- **Used by**: Frontend application

### 3. Optional Configuration

**Credential ID**: `RECAPTCHA_SCORE_THRESHOLD`
- **Type**: Secret text (or add directly to docker-compose.yml)
- **Value**: `0.5` (recommended default)
- **Description**: Minimum score (0.0-1.0) to pass verification

## How to Add in Jenkins

### Option 1: Jenkins Credentials Manager (Recommended)

1. Go to: `Jenkins Dashboard` → `Manage Jenkins` → `Manage Credentials`
2. Select your credential domain (usually "Global")
3. Click "Add Credentials"
4. For each credential:
   - **Kind**: Secret text
   - **Scope**: Global
   - **Secret**: [paste your key]
   - **ID**: [use exact ID from above]
   - **Description**: [e.g., "reCAPTCHA v3 Secret Key for backend"]

### Option 2: Jenkinsfile Environment Variables

If you use a Jenkinsfile, add:

```groovy
environment {
    RECAPTCHA_SECRET_KEY = credentials('RECAPTCHA_SECRET_KEY')
    VITE_RECAPTCHA_SITE_KEY = credentials('VITE_RECAPTCHA_SITE_KEY')
}
```

### Option 3: Docker Compose Override

Create `docker-compose.override.yml` for production:

```yaml
version: '3.8'

services:
  api:
    environment:
      - RECAPTCHA_SECRET_KEY=${RECAPTCHA_SECRET_KEY}
      - RECAPTCHA_SCORE_THRESHOLD=0.5
      - TANDS_CAPTCHA_ENABLED=true
      - TANDS_CAPTCHA_MONITOR_ONLY=false  # Enforce in production

  frontend:
    environment:
      - VITE_RECAPTCHA_SITE_KEY=${VITE_RECAPTCHA_SITE_KEY}
```

## Testing Before Production

### 1. Local Development (Already Done)

Your `.env` file now has:
```bash
RECAPTCHA_SECRET_KEY=6LcE0-8rAAAAACG2yXZrUHTKTLwYYc2bXShqrqf_
RECAPTCHA_SCORE_THRESHOLD=0.5
TANDS_CAPTCHA_ENABLED=true
TANDS_CAPTCHA_MONITOR_ONLY=true
```

Your `frontend/.env.development` needs:
```bash
VITE_RECAPTCHA_SITE_KEY=your_site_key_here
```

### 2. Update frontend/.env.development

Replace `your_site_key_here` with your actual reCAPTCHA Site Key:
```bash
VITE_RECAPTCHA_SITE_KEY=6LcE0-8rAAAAAxxxxxxxxxxxxxxxxxxxxxxxx
```

### 3. Test Locally

```bash
# Start backend
docker-compose up -d

# Start frontend
cd frontend
npm run dev
```

Then:
1. Go to http://localhost:3000/register
2. Open browser DevTools Console
3. Look for: `[reCAPTCHA] Loaded successfully`
4. Try registering - should work seamlessly
5. Check backend logs for: `reCAPTCHA verification PASSED`

### 4. Move to Production

Once tested locally:

1. **Add Jenkins credentials** (see above)
2. **Update Jenkins deployment script** to use the credentials
3. **Deploy to production**
4. **Monitor for a week** with `TANDS_CAPTCHA_MONITOR_ONLY=true`
5. **Review scores** in Google reCAPTCHA admin console
6. **Enable enforcement** by setting `TANDS_CAPTCHA_MONITOR_ONLY=false`

## Verification Checklist

- [ ] Backend `.env` has `RECAPTCHA_SECRET_KEY`
- [ ] Frontend `.env.development` has `VITE_RECAPTCHA_SITE_KEY`
- [ ] Jenkins has both credentials added
- [ ] Docker Compose updated with reCAPTCHA env vars
- [ ] Local testing shows reCAPTCHA loading
- [ ] Backend logs show verification attempts
- [ ] Production deployment includes new env vars
- [ ] Monitor-only mode enabled for initial rollout
- [ ] Google reCAPTCHA analytics show requests

## Current Status

✅ Backend service updated to use reCAPTCHA v3
✅ Frontend service created with invisible reCAPTCHA
✅ Monitor-only mode enabled for safe rollout
✅ Local `.env` configured
⏳ Need to add Site Key to `frontend/.env.development`
⏳ Need to add credentials to Jenkins
⏳ Need to deploy to production

## Next Steps

1. **You**: Add your reCAPTCHA Site Key to `frontend/.env.development`
2. **You**: Add both keys to Jenkins credentials
3. **Test**: Run locally to verify it works
4. **Deploy**: Push to production via Jenkins
5. **Monitor**: Watch reCAPTCHA analytics for a week
6. **Enforce**: Switch from monitor-only to enforcement mode
