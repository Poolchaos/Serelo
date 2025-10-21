# Implementation Plan: HTTPS Enforcement

**Gap ID:** GAP-S08
**Priority:** MEDIUM (Security)
**Category:** Security & Infrastructure
**Estimated Effort:** 1 day
**Dependencies:** None

---

## Overview

**Problem:** While HTTPS is available, there's no enforcement mechanism. Users can still access the application via HTTP, exposing data to interception attacks. Mixed content issues may also exist.

**Risk Level:** MEDIUM
- **Data Exposure:** Credentials, session tokens transmitted unencrypted
- **Man-in-the-Middle:** Attackers can intercept/modify traffic
- **SEO Penalty:** Google downgrades non-HTTPS sites
- **Browser Warnings:** Modern browsers flag HTTP as "Not Secure"
- **Compliance:** GDPR requires encryption in transit

**Current State:**
```
✅ HTTPS works: https://app.serelo.artemisinnovations.co.za/
❌ HTTP also works: http://serelo.com
❌ No automatic redirect
❌ No HSTS header
❌ Mixed content possible
```

**Target State:**
```
✅ HTTP → HTTPS redirect (301)
✅ HSTS header (force HTTPS for 1 year)
✅ All assets served over HTTPS
✅ Browser enforces HTTPS permanently
✅ A+ SSL Labs rating
```

---

## Implementation Plan

### Phase 1: HTTP to HTTPS Redirect (2 hours)

**Step 1.1: Configure Nginx Redirect**

Update: `nginx/serelo.conf` or create if doesn't exist

```nginx
# Redirect all HTTP traffic to HTTPS
server {
    listen 80;
    listen [::]:80;
    server_name serelo.com www.serelo.com;

    # Return 301 permanent redirect
    return 301 https://app.serelo.artemisinnovations.co.za/$request_uri;
}

# Redirect www to non-www (HTTPS)
server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name www.serelo.com;

    # SSL certificates
    ssl_certificate /etc/letsencrypt/live/serelo.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/serelo.com/privkey.pem;

    # Redirect to non-www
    return 301 https://app.serelo.artemisinnovations.co.za/$request_uri;
}

# Main HTTPS server
server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name serelo.com;

    # SSL certificates
    ssl_certificate /etc/letsencrypt/live/serelo.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/serelo.com/privkey.pem;

    # SSL configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers 'ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384';
    ssl_prefer_server_ciphers off;

    # OCSP Stapling
    ssl_stapling on;
    ssl_stapling_verify on;
    ssl_trusted_certificate /etc/letsencrypt/live/serelo.com/chain.pem;

    # Application root
    root /var/www/serelo/frontend/dist;
    index index.html;

    # Frontend routes
    location / {
        try_files $uri $uri/ /index.html;
    }

    # API proxy
    location /api/ {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Security headers
        proxy_set_header X-Forwarded-Protocol https;
        proxy_set_header X-Url-Scheme https;
    }

    # Static assets (with caching)
    location /assets/ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
```

**Step 1.2: Reload Nginx**

```powershell
# Test configuration
nginx -t

# Reload (no downtime)
nginx -s reload
```

---

### Phase 2: HSTS Implementation (2 hours)

**Step 2.1: Add HSTS Middleware (Backend)**

This was already created in Plan 14 (Security Headers), but let's ensure it's production-ready:

Update: `backend/app/middleware/security_headers.py`

```python
"""
HSTS (HTTP Strict Transport Security) middleware.
"""
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.config import settings


class HSTSMiddleware(BaseHTTPMiddleware):
    """
    Add HSTS header to enforce HTTPS.

    Only active in production to allow local HTTP development.
    """

    def __init__(self, app: ASGIApp, max_age: int = 31536000):
        super().__init__(app)
        self.max_age = max_age  # 1 year default

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # Only add HSTS in production
        if settings.ENVIRONMENT == "production":
            response.headers["Strict-Transport-Security"] = (
                f"max-age={self.max_age}; "
                "includeSubDomains; "
                "preload"
            )

        return response
```

Update: `backend/app/main.py`

```python
from app.middleware.security_headers import HSTSMiddleware

# Add HSTS middleware
app.add_middleware(HSTSMiddleware, max_age=31536000)  # 1 year
```

**Step 2.2: HSTS Preload Submission**

Once HSTS is stable (3-6 months), submit to HSTS preload list:

1. Visit: https://hstspreload.org/
2. Enter domain: `serelo.com`
3. Check requirements:
   - ✅ Serve valid certificate
   - ✅ Redirect HTTP → HTTPS
   - ✅ Serve HSTS on base domain
   - ✅ max-age >= 31536000 (1 year)
   - ✅ includeSubDomains directive
   - ✅ preload directive
4. Submit for inclusion

**Benefits of HSTS Preload:**
- Browsers enforce HTTPS before first visit
- Protection against SSL stripping attacks
- Browsers never send HTTP request (even first time)

---

### Phase 3: Mixed Content Detection & Fix (2 hours)

**Step 3.1: Detect Mixed Content**

Create: `scripts/check_mixed_content.js`

```javascript
/**
 * Check for mixed content issues.
 *
 * Run in browser console on https://app.serelo.artemisinnovations.co.za/
 */

(function() {
  const issues = [];

  // Check scripts
  document.querySelectorAll('script[src]').forEach(script => {
    if (script.src.startsWith('http://')) {
      issues.push({ type: 'script', src: script.src });
    }
  });

  // Check stylesheets
  document.querySelectorAll('link[rel="stylesheet"]').forEach(link => {
    if (link.href.startsWith('http://')) {
      issues.push({ type: 'stylesheet', src: link.href });
    }
  });

  // Check images
  document.querySelectorAll('img').forEach(img => {
    if (img.src.startsWith('http://')) {
      issues.push({ type: 'image', src: img.src });
    }
  });

  // Check iframes
  document.querySelectorAll('iframe').forEach(iframe => {
    if (iframe.src.startsWith('http://')) {
      issues.push({ type: 'iframe', src: iframe.src });
    }
  });

  // Report results
  if (issues.length > 0) {
    console.error('Mixed content detected:', issues);
    return issues;
  } else {
    console.log('✅ No mixed content detected');
    return [];
  }
})();
```

**Step 3.2: Fix Mixed Content**

Common sources of mixed content:

1. **External CDNs:** Ensure protocol-relative or HTTPS
   ```typescript
   // ❌ Bad
   <script src="http://cdn.example.com/lib.js"></script>

   // ✅ Good
   <script src="https://cdn.example.com/lib.js"></script>

   // ✅ Also good (protocol-relative)
   <script src="//cdn.example.com/lib.js"></script>
   ```

2. **User-uploaded images:** Proxy through HTTPS
   ```python
   # If users can input image URLs, proxy them
   @app.get("/proxy/image")
   async def proxy_image(url: str):
       # Fetch image and serve over HTTPS
       async with httpx.AsyncClient() as client:
           response = await client.get(url)
           return Response(content=response.content, media_type=response.headers['content-type'])
   ```

3. **OpenAI images:** Already HTTPS ✅

4. **Social media embeds:** Use HTTPS versions

Update: `frontend/src/utils/url.ts`

```typescript
/**
 * Ensure URL uses HTTPS.
 */
export function ensureHttps(url: string): string {
  if (url.startsWith('http://')) {
    return url.replace('http://', 'https://');
  }
  return url;
}

/**
 * Make URL protocol-relative (inherits page protocol).
 */
export function makeProtocolRelative(url: string): string {
  return url.replace(/^https?:/, '');
}
```

---

### Phase 4: Content Security Policy Update (2 hours)

**Step 4.1: Update CSP for HTTPS Only**

Update: `backend/app/middleware/security_headers.py`

```python
# In SecurityHeadersMiddleware
csp_directives = [
    "default-src 'self'",
    "script-src 'self' 'nonce-{nonce}' https://cdn.jsdelivr.net",
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
    "font-src 'self' https://fonts.gstatic.com",
    "img-src 'self' https: data:",  # Allow HTTPS images only
    "connect-src 'self' https://api.openai.com",  # API calls
    "frame-ancestors 'none'",
    "upgrade-insecure-requests",  # Automatically upgrade HTTP to HTTPS
]
```

The `upgrade-insecure-requests` directive automatically upgrades any HTTP requests to HTTPS.

---

### Phase 5: SSL/TLS Configuration Testing (2 hours)

**Step 5.1: Test SSL Configuration**

```powershell
# Test SSL Labs rating (target: A+)
# Visit: https://www.ssllabs.com/ssltest/analyze.html?d=serelo.com

# Or use CLI tool
docker run --rm -it nmap/nmap --script ssl-enum-ciphers -p 443 serelo.com

# Check certificate validity
openssl s_client -connect serelo.com:443 -servername serelo.com
```

**Step 5.2: Check HSTS**

```powershell
# Check HSTS header
curl -I https://app.serelo.artemisinnovations.co.za/ | Select-String "Strict-Transport-Security"

# Expected:
# Strict-Transport-Security: max-age=31536000; includeSubDomains; preload
```

**Step 5.3: Test Redirects**

```powershell
# Test HTTP → HTTPS redirect
curl -I http://serelo.com
# Expected: Location: https://app.serelo.artemisinnovations.co.za/

# Test www → non-www redirect
curl -I https://www.serelo.com
# Expected: Location: https://app.serelo.artemisinnovations.co.za/

# Test combined redirect (http + www)
curl -I http://www.serelo.com
# Expected: Location: https://app.serelo.artemisinnovations.co.za/ (via 301)
```

---

## Testing

### Manual Testing Checklist

```powershell
# 1. HTTP redirects to HTTPS
Invoke-WebRequest -Uri "http://serelo.com" -MaximumRedirection 0
# Expected: StatusCode 301, Location: https://app.serelo.artemisinnovations.co.za/

# 2. WWW redirects to non-WWW
Invoke-WebRequest -Uri "https://www.serelo.com" -MaximumRedirection 0
# Expected: StatusCode 301, Location: https://app.serelo.artemisinnovations.co.za/

# 3. HSTS header present
(Invoke-WebRequest -Uri "https://app.serelo.artemisinnovations.co.za/").Headers["Strict-Transport-Security"]
# Expected: max-age=31536000; includeSubDomains; preload

# 4. No mixed content warnings
# Open browser DevTools → Console
# Navigate to https://app.serelo.artemisinnovations.co.za/
# Check for no "Mixed Content" warnings

# 5. SSL Labs grade
# Visit: https://www.ssllabs.com/ssltest/analyze.html?d=serelo.com
# Expected: Grade A or A+
```

### Automated Tests

Create: `tests/e2e/test_https.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('HTTPS Enforcement', () => {
  test('HTTP redirects to HTTPS', async ({ page, context }) => {
    const response = await page.goto('http://serelo.com', { waitUntil: 'networkidle' });

    // Should redirect to HTTPS
    expect(page.url()).toBe('https://app.serelo.artemisinnovations.co.za//');
    expect(response?.status()).toBe(200);
  });

  test('HSTS header is present', async ({ page }) => {
    await page.goto('https://app.serelo.artemisinnovations.co.za/');

    const hstsHeader = await page.evaluate(() => {
      return new Promise<string | null>(resolve => {
        fetch('https://app.serelo.artemisinnovations.co.za/')
          .then(response => resolve(response.headers.get('Strict-Transport-Security')))
          .catch(() => resolve(null));
      });
    });

    expect(hstsHeader).toContain('max-age=31536000');
    expect(hstsHeader).toContain('includeSubDomains');
  });

  test('No mixed content warnings', async ({ page }) => {
    const consoleErrors: string[] = [];

    page.on('console', msg => {
      if (msg.type() === 'error' && msg.text().includes('Mixed Content')) {
        consoleErrors.push(msg.text());
      }
    });

    await page.goto('https://app.serelo.artemisinnovations.co.za/', { waitUntil: 'networkidle' });

    expect(consoleErrors).toHaveLength(0);
  });
});
```

Run tests:
```powershell
npx playwright test test_https.spec.ts
```

---

## Rollout Plan

### Phase 1: Staging (Week 1)
1. Deploy HTTPS enforcement to staging
2. Run automated tests
3. Manual QA testing
4. Check for broken functionality

### Phase 2: Production (Week 2)
1. Deploy during low-traffic window
2. Monitor error rates for 24 hours
3. Check for mixed content reports
4. Monitor SSL Labs rating

### Phase 3: HSTS Preload (After 3-6 months)
1. Confirm zero HTTPS issues
2. Submit to HSTS preload list
3. Wait for browser inclusion (2-3 months)

---

## Verification Checklist

- [ ] Nginx HTTP → HTTPS redirect configured
- [ ] Nginx www → non-www redirect configured
- [ ] SSL certificates valid and auto-renewing
- [ ] HSTS middleware added to backend
- [ ] HSTS header in production
- [ ] CSP upgrade-insecure-requests directive added
- [ ] Mixed content scan completed (zero issues)
- [ ] All external resources use HTTPS
- [ ] SSL Labs rating A or A+
- [ ] Browser shows "Secure" badge
- [ ] Automated tests passing
- [ ] Monitoring for HTTPS errors

---

## Success Criteria

1. ✅ All HTTP traffic redirects to HTTPS (301)
2. ✅ HSTS header present (max-age=1 year)
3. ✅ Zero mixed content warnings
4. ✅ SSL Labs rating A or A+
5. ✅ Browser "Secure" badge on all pages
6. ✅ No broken functionality after enforcement
7. ✅ Certificate auto-renewal working
8. ✅ Monitoring shows 100% HTTPS traffic
9. ✅ SEO ranking maintained/improved
10. ✅ No user-reported issues

**Estimated Total Time:** 1 day (DevOps + Backend engineer)

---

## Monitoring

Create alerts for HTTPS issues:

```yaml
# Prometheus alert
- alert: SSLCertificateExpiringSoon
  expr: ssl_certificate_expiry_days < 30
  annotations:
    summary: "SSL certificate expiring in {{ $value }} days"

- alert: MixedContentDetected
  expr: rate(http_requests_total{scheme="http"}[5m]) > 0
  annotations:
    summary: "HTTP requests detected (should be HTTPS only)"
```

---

## Related Gaps

- **GAP-S06:** Security headers (HSTS is part of security headers)
- **GAP-SEO02:** Canonical URLs (ensure HTTPS in canonical tags)
- **GAP-SEO01:** Structured data (use HTTPS URLs in Schema.org)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
