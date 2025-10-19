# Google reCAPTCHA v3 Setup Guide

This guide explains how to set up Google reCAPTCHA v3 for Serelo to protect against bot signups and attacks.

## Why reCAPTCHA v3?

reCAPTCHA v3 is **invisible** and provides:
- ✅ No user interaction required (no checkboxes!)
- ✅ Returns a risk score (0.0-1.0) instead of pass/fail
- ✅ Better user experience
- ✅ Free from Google
- ✅ Works on mobile without issues

## Setup Steps

### 1. Get reCAPTCHA Keys

1. Go to https://www.google.com/recaptcha/admin
2. Click **"Create"** (+ icon)
3. Fill in the form:
   - **Label**: `Serelo Production` (or `Serelo Dev` for testing)
   - **reCAPTCHA type**: Select **reCAPTCHA v3**
   - **Domains**: Add your domains:
     - Production: `serelo.artemisinnovations.co.za`, `tmsanity.artemisinnovations.co.za`
     - Development: `localhost`
   - **Owners**: Your email address
   - Accept the Terms of Service
4. Click **Submit**
5. You'll receive two keys:
   - **Site Key** (public) - Goes in frontend
   - **Secret Key** (private) - Goes in backend

### 2. Configure Backend

Add to your `.env` file or environment variables:

```bash
# Google reCAPTCHA v3
RECAPTCHA_SECRET_KEY=your_secret_key_here
RECAPTCHA_SCORE_THRESHOLD=0.5  # 0.0 = bot, 1.0 = human (default: 0.5)

# Feature flags
TANDS_CAPTCHA_ENABLED=true
TANDS_CAPTCHA_MONITOR_ONLY=false  # Set to true for testing
```

**For Docker:**
Update `docker-compose.yml`:
```yaml
environment:
  - RECAPTCHA_SECRET_KEY=${RECAPTCHA_SECRET_KEY}
  - RECAPTCHA_SCORE_THRESHOLD=0.5
  - TANDS_CAPTCHA_ENABLED=true
  - TANDS_CAPTCHA_MONITOR_ONLY=false
```

### 3. Configure Frontend

Add to `frontend/.env.development` or `frontend/.env.production`:

```bash
VITE_RECAPTCHA_SITE_KEY=your_site_key_here
```

**For production deployment:**
Make sure your hosting platform (Vercel, Netlify, etc.) has the environment variable set.

### 4. Testing

#### Development Mode (Monitor-Only)

To test without blocking users:
```bash
# Backend
TANDS_CAPTCHA_ENABLED=true
TANDS_CAPTCHA_MONITOR_ONLY=true  # Logs but doesn't block
RECAPTCHA_SECRET_KEY=your_secret_key

# Frontend
VITE_RECAPTCHA_SITE_KEY=your_site_key
```

This will:
- Execute reCAPTCHA on register/login
- Log scores to backend console
- **Not block** any users (even low scores)
- Perfect for testing and monitoring

#### Production Mode (Enforced)

When ready to enforce:
```bash
# Backend
TANDS_CAPTCHA_ENABLED=true
TANDS_CAPTCHA_MONITOR_ONLY=false  # Blocks low scores
RECAPTCHA_SECRET_KEY=your_secret_key
RECAPTCHA_SCORE_THRESHOLD=0.5  # Adjust based on your needs

# Frontend
VITE_RECAPTCHA_SITE_KEY=your_site_key
```

This will:
- Execute reCAPTCHA on register/login
- Block users with score < 0.5 (likely bots)
- Log all attempts to audit logs

### 5. Adjusting the Score Threshold

The score threshold determines how strict the bot detection is:

- **0.9** - Very strict (may block some humans)
- **0.7** - Strict (good for high-security apps)
- **0.5** - Balanced (recommended default)
- **0.3** - Lenient (allows more edge cases)
- **0.1** - Very lenient (only blocks obvious bots)

Start with **0.5** and adjust based on:
- False positives (humans being blocked)
- Bot signup patterns in your logs
- Your risk tolerance

### 6. Verification

After setup, verify it's working:

1. **Check frontend console** (DevTools):
   ```
   [reCAPTCHA] Loaded successfully
   [reCAPTCHA] Token obtained for action: register
   ```

2. **Check backend logs**:
   ```
   reCAPTCHA verification PASSED: hostname=localhost, score=0.9, action=register
   ```

3. **Test registration/login** - should work seamlessly without any visible CAPTCHA

### 7. Monitoring

View reCAPTCHA analytics:
1. Go to https://www.google.com/recaptcha/admin
2. Click on your site
3. View the **Analytics** tab to see:
   - Request volume
   - Score distribution
   - Suspicious activity

## Troubleshooting

### Frontend: reCAPTCHA script not loading

**Error**: `Failed to load reCAPTCHA`

**Solutions**:
- Check your site key is correct in `.env`
- Verify your domain is registered in reCAPTCHA admin
- Check browser console for CORS/CSP errors
- Ensure `localhost` is added for local development

### Backend: "Invalid site key"

**Solutions**:
- Verify `RECAPTCHA_SECRET_KEY` is set correctly
- Make sure you're using the **Secret Key**, not the Site Key
- Check for extra spaces in the environment variable

### Users being blocked incorrectly

**Solutions**:
- Lower the score threshold (try 0.3)
- Enable monitor-only mode temporarily
- Check reCAPTCHA analytics for score patterns
- Verify hostname matches expected domain

### No CAPTCHA validation happening

**Solutions**:
- Check `TANDS_CAPTCHA_ENABLED=true` in backend
- Verify `VITE_RECAPTCHA_SITE_KEY` is set in frontend
- Check frontend console for errors
- Restart backend service after env changes

## Disabling reCAPTCHA

To temporarily disable without removing code:

**Backend:**
```bash
TANDS_CAPTCHA_ENABLED=false
```

**Frontend:**
```bash
# Remove or leave empty
VITE_RECAPTCHA_SITE_KEY=
```

## OAuth Note

OAuth registration (Google, GitHub) **bypasses CAPTCHA** because OAuth providers already verify the user. CAPTCHA only applies to email/password registration and login.

## Next Steps

1. Get your reCAPTCHA keys from Google
2. Add keys to environment variables
3. Test in monitor-only mode first
4. Monitor scores for a week
5. Adjust threshold if needed
6. Enable enforcement mode

## Support

- Google reCAPTCHA docs: https://developers.google.com/recaptcha/docs/v3
- reCAPTCHA Admin Console: https://www.google.com/recaptcha/admin
