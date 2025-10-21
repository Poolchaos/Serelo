# Implementation Plan: Security Headers

**Gap ID:** GAP-S06
**Priority:** HIGH (Security)
**Category:** Security & Privacy
**Estimated Effort:** 2 days
**Dependencies:** None

---

## Overview

**Problem:** Application does not implement security headers to protect against common web vulnerabilities. Missing critical headers like Content Security Policy (CSP), X-Frame-Options, HSTS, X-Content-Type-Options, and Referrer-Policy.

**Risk Level:** HIGH
- **Clickjacking:** No X-Frame-Options allows site to be embedded in iframes
- **XSS Attacks:** No CSP allows inline scripts and arbitrary resource loading
- **MIME Sniffing:** No X-Content-Type-Options allows browser MIME-type attacks
- **Mixed Content:** No HSTS enforcement in production allows HTTP downgrade attacks
- **Information Leakage:** Permissive Referrer-Policy leaks sensitive URLs

**Security Grade:** F (securityheaders.com)
- Target after implementation: A+ rating

---

## OWASP Security Headers Requirements

### Required Headers (OWASP Top 10)

| Header | Purpose | OWASP Risk |
|--------|---------|------------|
| `Content-Security-Policy` | Prevent XSS, data injection | A03:2021 - Injection |
| `X-Frame-Options` | Prevent clickjacking | A03:2021 - Injection |
| `Strict-Transport-Security` | Enforce HTTPS | A02:2021 - Cryptographic Failures |
| `X-Content-Type-Options` | Prevent MIME sniffing | A08:2021 - Software/Data Integrity Failures |
| `Referrer-Policy` | Control referrer information | A01:2021 - Broken Access Control |
| `Permissions-Policy` | Control browser features | A04:2021 - Insecure Design |

---

## Implementation Plan

### Phase 1: Backend Security Headers (Day 1, 4 hours)

**Step 1.1: Create Security Headers Middleware**

Create: `backend/app/middleware/security_headers.py`

```python
"""
Security Headers Middleware
Adds security headers to all responses to protect against common attacks.
"""
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from typing import Callable
import hashlib
import secrets


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses."""

    def __init__(self, app: ASGIApp, nonce_generator: Callable = None):
        super().__init__(app)
        self.nonce_generator = nonce_generator or self._generate_nonce

    def _generate_nonce(self) -> str:
        """Generate cryptographic nonce for CSP."""
        return secrets.token_urlsafe(16)

    async def dispatch(self, request: Request, call_next):
        """Add security headers to response."""
        # Generate nonce for CSP
        nonce = self.nonce_generator()
        request.state.csp_nonce = nonce

        # Process request
        response: Response = await call_next(request)

        # Add security headers
        headers = self._get_security_headers(nonce)

        for header_name, header_value in headers.items():
            response.headers[header_name] = header_value

        return response

    def _get_security_headers(self, nonce: str) -> dict:
        """
        Get security headers to add to response.

        Args:
            nonce: CSP nonce for inline scripts

        Returns:
            Dictionary of header names to values
        """
        return {
            # Content Security Policy (CSP)
            # Prevents XSS, data injection, and unauthorized resource loading
            "Content-Security-Policy": self._build_csp_header(nonce),

            # X-Frame-Options
            # Prevents clickjacking by disallowing embedding in frames
            "X-Frame-Options": "DENY",

            # X-Content-Type-Options
            # Prevents MIME-sniffing attacks
            "X-Content-Type-Options": "nosniff",

            # Referrer-Policy
            # Controls how much referrer information is included
            "Referrer-Policy": "strict-origin-when-cross-origin",

            # Permissions-Policy (formerly Feature-Policy)
            # Restricts browser features and APIs
            "Permissions-Policy": self._build_permissions_policy(),

            # X-XSS-Protection (legacy, CSP is better)
            # Enable browser XSS filter
            "X-XSS-Protection": "1; mode=block",

            # X-Download-Options
            # Prevents Internet Explorer from executing downloads in site's context
            "X-Download-Options": "noopen",

            # X-Permitted-Cross-Domain-Policies
            # Controls Adobe Flash/PDF cross-domain requests
            "X-Permitted-Cross-Domain-Policies": "none",
        }

    def _build_csp_header(self, nonce: str) -> str:
        """
        Build Content Security Policy header.

        CSP Directives:
        - default-src: Fallback for all resource types
        - script-src: JavaScript sources
        - style-src: CSS sources
        - img-src: Image sources
        - font-src: Font sources
        - connect-src: AJAX, WebSocket, EventSource
        - frame-src: Nested browsing contexts (iframes)
        - object-src: Plugins (Flash, Java)
        - media-src: <audio>, <video> sources
        - worker-src: Web Workers, Service Workers

        Args:
            nonce: Nonce for inline scripts

        Returns:
            CSP header value
        """
        csp_directives = [
            # Default: Only same origin
            "default-src 'self'",

            # Scripts: Self + inline with nonce + specific CDNs
            f"script-src 'self' 'nonce-{nonce}' https://cdn.jsdelivr.net https://www.google.com/recaptcha/ https://www.gstatic.com/recaptcha/",

            # Styles: Self + inline styles (for styled-components) + Google Fonts
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",

            # Images: Self + data URIs + external services
            "img-src 'self' data: https: blob:",

            # Fonts: Self + Google Fonts
            "font-src 'self' data: https://fonts.gstatic.com",

            # AJAX/Fetch: Self + API endpoints + external APIs
            "connect-src 'self' https://api.openai.com https://graph.facebook.com https://api.linkedin.com https://api.paystack.co",

            # Frames: Restricted to specific services
            "frame-src 'self' https://www.google.com/recaptcha/ https://www.facebook.com https://www.linkedin.com",

            # Objects/Plugins: Block all (Flash, Java, etc.)
            "object-src 'none'",

            # Media: Self only
            "media-src 'self'",

            # Web Workers: Self only
            "worker-src 'self' blob:",

            # Form submission: Self only
            "form-action 'self'",

            # Frame ancestors: Deny (same as X-Frame-Options)
            "frame-ancestors 'none'",

            # Base URI: Restrict to prevent injection
            "base-uri 'self'",

            # Upgrade insecure requests (HTTP -> HTTPS)
            "upgrade-insecure-requests",

            # Block mixed content
            "block-all-mixed-content",
        ]

        return "; ".join(csp_directives)

    def _build_permissions_policy(self) -> str:
        """
        Build Permissions-Policy header.

        Controls browser features and APIs:
        - accelerometer: Motion sensors
        - camera: Camera access
        - geolocation: Location access
        - gyroscope: Gyroscope sensors
        - magnetometer: Magnetometer sensors
        - microphone: Microphone access
        - payment: Payment Request API
        - usb: USB access

        Returns:
            Permissions-Policy header value
        """
        policies = [
            "accelerometer=()",        # Disable
            "camera=()",                # Disable
            "geolocation=()",           # Disable
            "gyroscope=()",             # Disable
            "magnetometer=()",          # Disable
            "microphone=()",            # Disable
            "payment=()",               # Disable
            "usb=()",                   # Disable
            "interest-cohort=()",       # Disable FLoC tracking
        ]

        return ", ".join(policies)


def add_security_headers_to_app(app):
    """
    Add security headers middleware to FastAPI app.

    Args:
        app: FastAPI application instance
    """
    app.add_middleware(SecurityHeadersMiddleware)
```

**Step 1.2: Add HSTS Middleware (Production Only)**

Create: `backend/app/middleware/hsts.py`

```python
"""
HTTP Strict Transport Security (HSTS) Middleware
Enforces HTTPS in production.
"""
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.config import settings


class HSTSMiddleware(BaseHTTPMiddleware):
    """
    Add HSTS header to enforce HTTPS.

    Only enabled in production to avoid issues in local development.
    """

    def __init__(
        self,
        app: ASGIApp,
        max_age: int = 31536000,  # 1 year
        include_subdomains: bool = True,
        preload: bool = True
    ):
        super().__init__(app)
        self.max_age = max_age
        self.include_subdomains = include_subdomains
        self.preload = preload

    async def dispatch(self, request: Request, call_next):
        """Add HSTS header to response."""
        response: Response = await call_next(request)

        # Only add HSTS in production
        if settings.ENVIRONMENT == "production":
            hsts_value = f"max-age={self.max_age}"

            if self.include_subdomains:
                hsts_value += "; includeSubDomains"

            if self.preload:
                hsts_value += "; preload"

            response.headers["Strict-Transport-Security"] = hsts_value

        return response
```

**Step 1.3: Integrate Middleware into FastAPI App**

Update: `backend/app/main.py`

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.middleware.security_headers import add_security_headers_to_app
from app.middleware.hsts import HSTSMiddleware
from app.core.config import settings


# Create FastAPI app
app = FastAPI(
    title="Serelo API",
    version="1.0.0",
    docs_url="/api/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url="/api/redoc" if settings.ENVIRONMENT != "production" else None,
)

# Add security headers middleware (first, so it applies to all responses)
add_security_headers_to_app(app)

# Add HSTS middleware (production only)
app.add_middleware(
    HSTSMiddleware,
    max_age=31536000,  # 1 year
    include_subdomains=True,
    preload=True
)

# CORS middleware (after security headers)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    allow_headers=["*"],
    expose_headers=["X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset"]
)

# ... rest of app configuration
```

---

### Phase 2: Frontend CSP Compliance (Day 1, 4 hours)

**Step 2.1: Update Vite Configuration for CSP**

Update: `frontend/vite.config.ts`

```typescript
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { createHtmlPlugin } from 'vite-plugin-html';

export default defineConfig({
  plugins: [
    react(),
    createHtmlPlugin({
      minify: true,
      inject: {
        data: {
          // Inject nonce placeholder for CSP
          cspNonce: '%CSP_NONCE%',
        },
      },
    }),
  ],

  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },

  build: {
    // Generate inline script hashes for CSP
    rollupOptions: {
      output: {
        // Use content-based hashing for assets
        assetFileNames: 'assets/[name].[hash][extname]',
        chunkFileNames: 'assets/[name].[hash].js',
        entryFileNames: 'assets/[name].[hash].js',
      },
    },

    // Inline small assets as data URIs (CSP-compliant)
    assetsInlineLimit: 4096,
  },

  // Environment variables
  define: {
    'import.meta.env.VITE_CSP_NONCE': JSON.stringify('%CSP_NONCE%'),
  },
});
```

**Step 2.2: Update index.html for CSP Nonce**

Update: `frontend/index.html`

```html
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />

    <!-- CSP Meta Tag (development fallback) -->
    <meta http-equiv="Content-Security-Policy"
          content="default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline';">

    <title>Serelo - AI-Powered Content Generator</title>

    <!-- Preconnect to external domains -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>

    <!-- Google Fonts (CSP-compliant) -->
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
  </head>
  <body>
    <div id="root"></div>

    <!-- Main script with nonce (replaced by backend in production) -->
    <script type="module" src="/src/main.tsx" nonce="%CSP_NONCE%"></script>
  </body>
</html>
```

**Step 2.3: Remove Inline Styles and Scripts**

Create: `frontend/src/utils/csp.ts`

```typescript
/**
 * CSP-compliant script loading utilities.
 * Use these instead of inline scripts.
 */

/**
 * Load external script dynamically (CSP-compliant).
 *
 * @param src - Script URL
 * @param attributes - Additional script attributes
 * @returns Promise that resolves when script loads
 */
export function loadScript(
  src: string,
  attributes: Record<string, string> = {}
): Promise<void> {
  return new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = src;
    script.async = true;

    // Add CSP nonce if available
    const nonce = document.querySelector('script[nonce]')?.getAttribute('nonce');
    if (nonce) {
      script.setAttribute('nonce', nonce);
    }

    // Add custom attributes
    Object.entries(attributes).forEach(([key, value]) => {
      script.setAttribute(key, value);
    });

    script.onload = () => resolve();
    script.onerror = () => reject(new Error(`Failed to load script: ${src}`));

    document.head.appendChild(script);
  });
}

/**
 * Load Google Analytics (CSP-compliant).
 */
export async function loadGoogleAnalytics(measurementId: string): Promise<void> {
  if (!measurementId) return;

  try {
    // Load gtag.js script
    await loadScript(`https://www.googletagmanager.com/gtag/js?id=${measurementId}`);

    // Initialize dataLayer
    window.dataLayer = window.dataLayer || [];
    function gtag(...args: any[]) {
      window.dataLayer.push(arguments);
    }

    gtag('js', new Date());
    gtag('config', measurementId);
  } catch (error) {
    console.error('Failed to load Google Analytics:', error);
  }
}

/**
 * Load reCAPTCHA (CSP-compliant).
 */
export async function loadRecaptcha(siteKey: string): Promise<void> {
  if (!siteKey) return;

  try {
    await loadScript(
      `https://www.google.com/recaptcha/api.js?render=${siteKey}`
    );
  } catch (error) {
    console.error('Failed to load reCAPTCHA:', error);
  }
}
```

**Step 2.4: Update Analytics Initialization**

Update: `frontend/src/App.tsx`

```typescript
import { useEffect } from 'react';
import { loadGoogleAnalytics, loadRecaptcha } from './utils/csp';

function App() {
  useEffect(() => {
    // Load analytics after user consent
    const analyticsConsent = localStorage.getItem('cookie_consent_analytics');
    if (analyticsConsent === 'true') {
      loadGoogleAnalytics(import.meta.env.VITE_GA_MEASUREMENT_ID);
    }

    // Load reCAPTCHA
    loadRecaptcha(import.meta.env.VITE_RECAPTCHA_SITE_KEY);
  }, []);

  return (
    // ... app content
  );
}
```

---

### Phase 3: Testing & Verification (Day 2, 8 hours)

**Step 3.1: Test Security Headers Locally**

```powershell
# Start backend server
cd backend
python -m uvicorn app.main:app --reload

# Test security headers
$response = Invoke-WebRequest -Uri "http://localhost:8000/api/health" -Method GET
$response.Headers

# Expected headers:
# Content-Security-Policy: default-src 'self'; ...
# X-Frame-Options: DENY
# X-Content-Type-Options: nosniff
# Referrer-Policy: strict-origin-when-cross-origin
# Permissions-Policy: accelerometer=(), camera=(), ...
```

**Step 3.2: Test CSP Compliance**

Create: `backend/tests/test_security_headers.py`

```python
"""
Test security headers middleware.
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)


def test_csp_header_present():
    """Test that CSP header is present."""
    response = client.get("/api/health")
    assert "Content-Security-Policy" in response.headers

    csp = response.headers["Content-Security-Policy"]
    assert "default-src 'self'" in csp
    assert "script-src" in csp
    assert "nonce-" in csp


def test_x_frame_options():
    """Test X-Frame-Options header."""
    response = client.get("/api/health")
    assert response.headers["X-Frame-Options"] == "DENY"


def test_x_content_type_options():
    """Test X-Content-Type-Options header."""
    response = client.get("/api/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_referrer_policy():
    """Test Referrer-Policy header."""
    response = client.get("/api/health")
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"


def test_permissions_policy():
    """Test Permissions-Policy header."""
    response = client.get("/api/health")
    assert "Permissions-Policy" in response.headers

    policy = response.headers["Permissions-Policy"]
    assert "camera=()" in policy
    assert "microphone=()" in policy
    assert "geolocation=()" in policy


def test_hsts_not_in_dev():
    """Test that HSTS is not set in development."""
    response = client.get("/api/health")
    # Should not have HSTS in dev environment
    assert "Strict-Transport-Security" not in response.headers


def test_all_endpoints_have_security_headers():
    """Test that security headers are added to all endpoints."""
    endpoints = [
        "/api/health",
        "/api/v1/users/me",
        "/api/v1/posts",
    ]

    for endpoint in endpoints:
        response = client.get(endpoint, allow_redirects=False)
        # Should have CSP even on error responses
        assert "Content-Security-Policy" in response.headers or response.status_code == 401
```

Run tests:
```powershell
cd backend
pytest tests/test_security_headers.py -v
```

**Step 3.3: Test with securityheaders.com**

```markdown
1. Deploy to staging environment
2. Visit https://securityheaders.com
3. Enter staging URL: https://staging.serelo.com
4. Review security grade (target: A+)
5. Fix any missing/misconfigured headers
```

**Step 3.4: Test with Mozilla Observatory**

```markdown
1. Visit https://observatory.mozilla.org
2. Enter staging URL: https://staging.serelo.com
3. Run scan
4. Review score (target: A+)
5. Address any recommendations
```

**Step 3.5: Browser Console CSP Violation Testing**

```markdown
1. Open application in browser
2. Open Developer Tools (F12)
3. Check Console for CSP violations
4. Fix any violations:
   - Inline scripts → External files with nonce
   - Inline styles → External CSS or styled-components
   - Blocked resources → Add to CSP whitelist
```

---

## Documentation

Create: `docs/security/SECURITY_HEADERS.md`

```markdown
# Security Headers Configuration

## Overview

Serelo implements comprehensive security headers to protect against common web vulnerabilities.

## Security Headers

### Content-Security-Policy (CSP)

Prevents XSS attacks by controlling which resources can be loaded.

**Directives:**
- `default-src 'self'`: Only load resources from same origin
- `script-src 'self' 'nonce-xxx'`: Scripts from same origin + inline with nonce
- `style-src 'self' 'unsafe-inline'`: Styles from same origin + inline (for styled-components)
- `img-src 'self' data: https:`: Images from same origin, data URIs, HTTPS
- `connect-src 'self' <apis>`: AJAX to same origin + whitelisted APIs

### X-Frame-Options

Prevents clickjacking by blocking iframe embedding.

**Value:** `DENY`

### Strict-Transport-Security (HSTS)

Enforces HTTPS connections.

**Value:** `max-age=31536000; includeSubDomains; preload`

**Production Only:** Not set in development.

### X-Content-Type-Options

Prevents MIME-sniffing attacks.

**Value:** `nosniff`

### Referrer-Policy

Controls referrer information in requests.

**Value:** `strict-origin-when-cross-origin`

### Permissions-Policy

Restricts browser features and APIs.

**Disabled Features:**
- Camera
- Microphone
- Geolocation
- Payment
- USB

## CSP Nonce

Inline scripts require a nonce for CSP compliance:

```html
<script nonce="%CSP_NONCE%">
  // Inline JavaScript
</script>
```

Nonce is generated per-request and injected by backend.

## Testing

### Local Testing

```bash
curl -I http://localhost:8000/api/health
```

### Online Testing

- **Security Headers:** https://securityheaders.com
- **Mozilla Observatory:** https://observatory.mozilla.org

**Target Grade:** A+

## Troubleshooting

### CSP Violations

Check browser console for CSP violations:

```
Refused to load the script 'https://example.com/script.js' because it violates the following Content Security Policy directive: "script-src 'self'".
```

**Solution:** Add domain to CSP whitelist or use nonce.

### HSTS Issues in Development

If HSTS causes issues in local development:

```python
# Disable HSTS middleware
# app.add_middleware(HSTSMiddleware)  # Comment out
```
```

---

## Verification Checklist

- [ ] Security headers middleware implemented
- [ ] HSTS middleware added (production only)
- [ ] CSP configured with nonce support
- [ ] Frontend updated for CSP compliance
- [ ] Inline scripts removed or updated with nonce
- [ ] Tests pass (security headers present)
- [ ] securityheaders.com grade: A+
- [ ] Mozilla Observatory score: A+
- [ ] No CSP violations in browser console
- [ ] Documentation created

---

## Success Criteria

This task is complete when:

1. ✅ All security headers implemented
2. ✅ securityheaders.com grade: A+
3. ✅ Mozilla Observatory score: A+
4. ✅ CSP blocks unauthorized resources
5. ✅ HSTS enforced in production
6. ✅ No CSP violations in browser console
7. ✅ Tests pass with >90% coverage
8. ✅ Documentation complete
9. ✅ Verified in staging environment
10. ✅ No functional regressions

**Estimated Total Time:** 2 days (1 backend engineer + 1 frontend engineer)

---

## Related Gaps

- **GAP-S01:** XSS vulnerabilities (CSP provides additional XSS protection)
- **GAP-S08:** HTTPS enforcement (HSTS ensures HTTPS)
- **GAP-C04:** Cookie security (related to secure headers)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
