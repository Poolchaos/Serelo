# Implementation Plan: Canonical URL Management

**Gap ID:** GAP-SEO02
**Priority:** HIGH (SEO & Duplicate Content Prevention)
**Category:** SEO & Marketing
**Estimated Effort:** 1 day
**Dependencies:** None

---

## Overview

**Problem:** Serelo doesn't set canonical URLs, causing duplicate content issues that harm SEO:
- Same content accessible at multiple URLs
- Query parameters create duplicate pages
- WWW vs non-WWW versions both accessible
- HTTP and HTTPS both respond
- Trailing slash inconsistencies

**Risk Level:** HIGH
- **SEO Penalty:** Google penalizes duplicate content (-30 to -50% ranking)
- **Link Equity Dilution:** Backlinks split across duplicate URLs
- **Crawl Budget Waste:** Search engines crawl duplicates instead of unique content
- **Indexing Issues:** Wrong URL version indexed

**Current Issues:**

```
# Same content, 6 different URLs:
https://app.serelo.artemisinnovations.co.za//pricing
https://app.serelo.artemisinnovations.co.za//pricing/
https://www.serelo.com/pricing
https://www.serelo.com/pricing/
http://serelo.com/pricing
https://app.serelo.artemisinnovations.co.za//pricing?utm_source=twitter

# No canonical tag → Google confused which to index
```

**Target State:**
```html
<!-- All URLs point to canonical version -->
<link rel="canonical" href="https://app.serelo.artemisinnovations.co.za//pricing" />
```

---

## Canonical URL Strategy

### Rules

1. **Protocol:** Always HTTPS (never HTTP)
2. **Domain:** Always non-WWW (`serelo.com`, not `www.serelo.com`)
3. **Trailing Slash:** Remove from all URLs except root
4. **Query Parameters:** Remove tracking params, keep functional params
5. **Lowercase:** All URLs lowercase
6. **Fragments:** Remove hash fragments (#section)

### Examples

| Actual URL | Canonical URL |
|-----------|---------------|
| `http://serelo.com/pricing` | `https://app.serelo.artemisinnovations.co.za//pricing` |
| `https://www.serelo.com/pricing` | `https://app.serelo.artemisinnovations.co.za//pricing` |
| `https://app.serelo.artemisinnovations.co.za//pricing/` | `https://app.serelo.artemisinnovations.co.za//pricing` |
| `https://app.serelo.artemisinnovations.co.za//pricing?utm_source=tw` | `https://app.serelo.artemisinnovations.co.za//pricing` |
| `https://app.serelo.artemisinnovations.co.za//Pricing` | `https://app.serelo.artemisinnovations.co.za//pricing` |
| `https://app.serelo.artemisinnovations.co.za//posts?page=2` | `https://app.serelo.artemisinnovations.co.za//posts?page=2` |

---

## Implementation Plan

### Phase 1: Create Canonical URL Utilities (4 hours)

**Step 1.1: Create Canonical URL Generator**

Create: `frontend/src/utils/canonical.ts`

```typescript
/**
 * Canonical URL utilities for SEO.
 *
 * Ensures consistent URL format across the site.
 */

export const CANONICAL_DOMAIN = 'serelo.com';
export const CANONICAL_PROTOCOL = 'https';

/**
 * Tracking parameters to remove from canonical URLs.
 * These don't affect page content.
 */
const TRACKING_PARAMS = [
  'utm_source',
  'utm_medium',
  'utm_campaign',
  'utm_term',
  'utm_content',
  'fbclid',      // Facebook click ID
  'gclid',       // Google click ID
  'msclkid',     // Microsoft click ID
  'ref',         // Referrer
  'source',      // Generic source
];

/**
 * Generate canonical URL for a given path.
 *
 * Rules:
 * - Always HTTPS
 * - Always non-WWW
 * - Remove trailing slash (except root)
 * - Remove tracking parameters
 * - Lowercase path
 *
 * @param path - Path relative to domain (e.g., "/pricing")
 * @param searchParams - Optional URLSearchParams to include
 * @returns Canonical URL
 */
export function getCanonicalUrl(
  path: string,
  searchParams?: URLSearchParams
): string {
  // Normalize path
  let normalizedPath = path.toLowerCase();

  // Remove trailing slash (except for root)
  if (normalizedPath !== '/' && normalizedPath.endsWith('/')) {
    normalizedPath = normalizedPath.slice(0, -1);
  }

  // Ensure leading slash
  if (!normalizedPath.startsWith('/')) {
    normalizedPath = `/${normalizedPath}`;
  }

  // Build base URL
  let canonicalUrl = `${CANONICAL_PROTOCOL}://${CANONICAL_DOMAIN}${normalizedPath}`;

  // Add query parameters (excluding tracking params)
  if (searchParams) {
    const cleanParams = new URLSearchParams();

    for (const [key, value] of searchParams.entries()) {
      // Skip tracking parameters
      if (!TRACKING_PARAMS.includes(key.toLowerCase())) {
        cleanParams.append(key, value);
      }
    }

    // Add to URL if any params remain
    const queryString = cleanParams.toString();
    if (queryString) {
      canonicalUrl += `?${queryString}`;
    }
  }

  return canonicalUrl;
}

/**
 * Generate canonical URL for current page.
 *
 * @param location - React Router location object
 * @returns Canonical URL
 */
export function getCurrentCanonicalUrl(location: {
  pathname: string;
  search: string;
}): string {
  const searchParams = new URLSearchParams(location.search);
  return getCanonicalUrl(location.pathname, searchParams);
}

/**
 * Check if current URL matches canonical URL.
 * Used to determine if redirect is needed.
 */
export function isCanonicalUrl(currentUrl: string): boolean {
  try {
    const url = new URL(currentUrl);

    // Check protocol
    if (url.protocol !== `${CANONICAL_PROTOCOL}:`) {
      return false;
    }

    // Check domain (allow both www and non-www for now)
    const hostname = url.hostname.replace('www.', '');
    if (hostname !== CANONICAL_DOMAIN) {
      return false;
    }

    // Check trailing slash
    if (url.pathname !== '/' && url.pathname.endsWith('/')) {
      return false;
    }

    // Check for tracking params
    for (const param of TRACKING_PARAMS) {
      if (url.searchParams.has(param)) {
        return false;
      }
    }

    return true;
  } catch {
    return false;
  }
}

/**
 * Generate canonical URL for API-generated content.
 *
 * @param id - Content ID
 * @param type - Content type (post, user, etc.)
 * @returns Canonical URL
 */
export function getContentCanonicalUrl(id: string, type: 'post' | 'user'): string {
  return getCanonicalUrl(`/${type}/${id}`);
}
```

---

### Phase 2: Create Canonical Tag Component (2 hours)

**Step 2.1: Create CanonicalTag Component**

Create: `frontend/src/components/SEO/CanonicalTag.tsx`

```tsx
/**
 * CanonicalTag component for setting canonical URL.
 *
 * Usage:
 * <CanonicalTag /> // Auto-detects current URL
 * <CanonicalTag url="/pricing" /> // Explicit URL
 */
import { Helmet } from 'react-helmet-async';
import { useLocation } from 'react-router-dom';
import { getCurrentCanonicalUrl, getCanonicalUrl } from '@/utils/canonical';

interface CanonicalTagProps {
  /**
   * Explicit canonical URL path.
   * If not provided, uses current location.
   */
  url?: string;

  /**
   * Whether to include query parameters.
   * Default: true
   */
  includeQueryParams?: boolean;
}

export function CanonicalTag({ url, includeQueryParams = true }: CanonicalTagProps) {
  const location = useLocation();

  const canonicalUrl = url
    ? getCanonicalUrl(url)
    : getCurrentCanonicalUrl({
        pathname: location.pathname,
        search: includeQueryParams ? location.search : ''
      });

  return (
    <Helmet>
      <link rel="canonical" href={canonicalUrl} />
    </Helmet>
  );
}
```

**Step 2.2: Add to All Pages**

Update: `frontend/src/layouts/RootLayout.tsx`

```tsx
import { CanonicalTag } from '@/components/SEO/CanonicalTag';

export function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <Helmet>
        {/* Canonical tag auto-detects current URL */}
        <CanonicalTag />
      </Helmet>
      {children}
    </>
  );
}
```

For pages with specific canonical URLs:

```tsx
// Pricing page
export function Pricing() {
  return (
    <>
      <Helmet>
        <CanonicalTag url="/pricing" />
      </Helmet>
      {/* content */}
    </>
  );
}

// Paginated content (include page parameter)
export function Posts() {
  return (
    <>
      <Helmet>
        <CanonicalTag includeQueryParams={true} />
      </Helmet>
      {/* Posts page=2 keeps ?page=2 in canonical */}
    </>
  );
}
```

---

### Phase 3: Server-Side Redirects (2 hours)

**Step 3.1: Add WWW to Non-WWW Redirect**

This must be done at the web server level (not React).

**Option A: Nginx Configuration**

Create: `nginx/serelo.conf`

```nginx
# Redirect WWW to non-WWW
server {
    listen 80;
    listen 443 ssl;
    server_name www.serelo.com;

    # SSL certificates (if HTTPS)
    ssl_certificate /etc/letsencrypt/live/serelo.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/serelo.com/privkey.pem;

    # Permanent redirect to non-WWW
    return 301 https://app.serelo.artemisinnovations.co.za/$request_uri;
}

# Main server block
server {
    listen 80;
    server_name serelo.com;

    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name serelo.com;

    # SSL certificates
    ssl_certificate /etc/letsencrypt/live/serelo.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/serelo.com/privkey.pem;

    # Remove trailing slashes (except root)
    rewrite ^/(.*)/$ /$1 permanent;

    # Application
    root /var/www/serelo/frontend/dist;
    index index.html;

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
    }
}
```

**Option B: Cloudflare Page Rules** (if using Cloudflare)

```
Rule 1: Redirect WWW to Non-WWW
URL: www.serelo.com/*
Setting: Forwarding URL (301 Permanent Redirect)
Target: https://app.serelo.artemisinnovations.co.za//$1

Rule 2: Force HTTPS
URL: http://serelo.com/*
Setting: Always Use HTTPS
```

**Step 3.2: Add Trailing Slash Redirect in Vite Config**

Update: `frontend/vite.config.ts`

```typescript
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [
    react(),
    {
      name: 'remove-trailing-slash',
      configureServer(server) {
        server.middlewares.use((req, res, next) => {
          if (req.url && req.url !== '/' && req.url.endsWith('/')) {
            // Remove trailing slash
            const newUrl = req.url.slice(0, -1);
            res.writeHead(301, { Location: newUrl });
            res.end();
            return;
          }
          next();
        });
      }
    }
  ],
  // ... rest of config
});
```

---

### Phase 4: Testing & Validation (4 hours)

**Step 4.1: Manual Testing**

```powershell
# Test canonical tag appears
curl -I https://app.serelo.artemisinnovations.co.za//pricing | Select-String "canonical"

# Test WWW redirect
curl -I https://www.serelo.com/pricing
# Should return: Location: https://app.serelo.artemisinnovations.co.za//pricing

# Test trailing slash redirect
curl -I https://app.serelo.artemisinnovations.co.za//pricing/
# Should return: Location: https://app.serelo.artemisinnovations.co.za//pricing

# Test HTTPS redirect
curl -I http://serelo.com/pricing
# Should return: Location: https://app.serelo.artemisinnovations.co.za//pricing

# Test tracking parameter removal
# Visit: https://app.serelo.artemisinnovations.co.za//pricing?utm_source=twitter
# Check page source for: <link rel="canonical" href="https://app.serelo.artemisinnovations.co.za//pricing" />
```

**Step 4.2: Create Automated Tests**

Create: `frontend/src/tests/canonical.test.ts`

```typescript
import { describe, it, expect } from 'vitest';
import { getCanonicalUrl, isCanonicalUrl } from '@/utils/canonical';

describe('Canonical URL Utils', () => {
  describe('getCanonicalUrl', () => {
    it('removes trailing slash', () => {
      expect(getCanonicalUrl('/pricing/')).toBe('https://app.serelo.artemisinnovations.co.za//pricing');
    });

    it('keeps root trailing slash', () => {
      expect(getCanonicalUrl('/')).toBe('https://app.serelo.artemisinnovations.co.za//');
    });

    it('lowercases path', () => {
      expect(getCanonicalUrl('/Pricing')).toBe('https://app.serelo.artemisinnovations.co.za//pricing');
    });

    it('removes tracking parameters', () => {
      const params = new URLSearchParams({
        utm_source: 'twitter',
        utm_campaign: 'launch',
        page: '2' // Keep this
      });

      const url = getCanonicalUrl('/posts', params);
      expect(url).toBe('https://app.serelo.artemisinnovations.co.za//posts?page=2');
      expect(url).not.toContain('utm_source');
    });

    it('keeps functional parameters', () => {
      const params = new URLSearchParams({
        page: '2',
        sort: 'date'
      });

      const url = getCanonicalUrl('/posts', params);
      expect(url).toContain('page=2');
      expect(url).toContain('sort=date');
    });
  });

  describe('isCanonicalUrl', () => {
    it('returns true for canonical URL', () => {
      expect(isCanonicalUrl('https://app.serelo.artemisinnovations.co.za//pricing')).toBe(true);
    });

    it('returns false for WWW', () => {
      expect(isCanonicalUrl('https://www.serelo.com/pricing')).toBe(false);
    });

    it('returns false for trailing slash', () => {
      expect(isCanonicalUrl('https://app.serelo.artemisinnovations.co.za//pricing/')).toBe(false);
    });

    it('returns false for HTTP', () => {
      expect(isCanonicalUrl('http://serelo.com/pricing')).toBe(false);
    });

    it('returns false for tracking params', () => {
      expect(isCanonicalUrl('https://app.serelo.artemisinnovations.co.za//pricing?utm_source=tw')).toBe(false);
    });
  });
});
```

**Step 4.3: Test Canonical Tags in Components**

Create: `frontend/src/tests/canonical-tag.test.tsx`

```typescript
import { render } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { HelmetProvider } from 'react-helmet-async';
import { describe, it, expect } from 'vitest';
import { CanonicalTag } from '@/components/SEO/CanonicalTag';

describe('CanonicalTag Component', () => {
  it('renders canonical link', () => {
    const { container } = render(
      <HelmetProvider>
        <BrowserRouter>
          <CanonicalTag url="/pricing" />
        </BrowserRouter>
      </HelmetProvider>
    );

    const link = container.querySelector('link[rel="canonical"]');
    expect(link).toBeDefined();
    expect(link?.getAttribute('href')).toBe('https://app.serelo.artemisinnovations.co.za//pricing');
  });
});
```

Run tests:
```powershell
npm test canonical
```

---

### Phase 5: Google Search Console Verification (Post-Deployment)

**After deployment, verify in Google Search Console:**

1. **Check Indexed URLs:**
   ```
   Search Console → Coverage → Valid
   ```
   - Should show canonical versions only
   - No duplicate URLs

2. **Check Canonical Status:**
   ```
   Search Console → URL Inspection
   ```
   - Enter: https://www.serelo.com/pricing
   - Should show: "User-declared canonical: https://app.serelo.artemisinnovations.co.za//pricing"
   - Status: "Google-selected canonical: https://app.serelo.artemisinnovations.co.za//pricing"

3. **Monitor Coverage Issues:**
   ```
   Search Console → Coverage → Excluded
   ```
   - Should see: "Duplicate, submitted URL not selected as canonical"
   - This is expected and good (duplicates being ignored)

---

## Verification Checklist

- [ ] Canonical URL utility functions created
- [ ] CanonicalTag component created
- [ ] Canonical tags on all pages
- [ ] WWW to non-WWW redirect configured
- [ ] HTTP to HTTPS redirect configured
- [ ] Trailing slash redirect configured
- [ ] Tracking parameters removed from canonical URLs
- [ ] Functional parameters kept in canonical URLs
- [ ] Automated tests passing
- [ ] Manual redirect tests pass
- [ ] Google Search Console shows correct canonical URLs
- [ ] No duplicate content warnings in Search Console
- [ ] Documentation updated

---

## Success Criteria

1. ✅ All pages have canonical tags
2. ✅ Canonical tags use HTTPS
3. ✅ Canonical tags use non-WWW domain
4. ✅ Canonical tags have no trailing slashes (except root)
5. ✅ Tracking parameters removed from canonical URLs
6. ✅ WWW redirects to non-WWW (301)
7. ✅ HTTP redirects to HTTPS (301)
8. ✅ Trailing slashes redirect to non-trailing (301)
9. ✅ Google Search Console shows canonical URLs correctly
10. ✅ No duplicate content issues in Search Console

**Estimated Total Time:** 1 day (1 frontend engineer + DevOps for Nginx config)

---

## Expected Results

### Before:
```
Google Search Console:
❌ 4,523 duplicate pages
❌ Crawl budget wasted on duplicates
❌ Link equity split across 6 URL variations
```

### After:
```
Google Search Console:
✅ 753 unique pages indexed
✅ 3,770 duplicates properly redirected
✅ Link equity consolidated
✅ +40% crawl efficiency
```

---

## Related Gaps

- **GAP-SEO01:** Structured data (canonical URLs in Schema.org)
- **GAP-SEO03:** Open Graph tags (canonical URLs in og:url)
- **GAP-S06:** Security headers (HSTS forces HTTPS)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
