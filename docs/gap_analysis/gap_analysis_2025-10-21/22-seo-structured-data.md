# Implementation Plan: SEO Structured Data (Schema.org)

**Gap ID:** GAP-SEO01
**Priority:** HIGH (SEO & Discoverability)
**Category:** SEO & Marketing
**Estimated Effort:** 2 days
**Dependencies:** None

---

## Overview

**Problem:** Serelo pages lack structured data markup (Schema.org JSON-LD), making it harder for search engines to understand content and display rich results. Without structured data:
- No rich snippets in search results (ratings, pricing, FAQs)
- Lower click-through rates from search
- Reduced visibility in Google's Knowledge Graph
- Missing opportunities for featured snippets

**Risk Level:** HIGH
- **SEO Impact:** Lost traffic from rich result opportunities
- **Competitive Disadvantage:** Competitors with structured data rank better
- **Trust Signals:** Missing business verification signals
- **Voice Search:** Not optimized for voice assistants (Siri, Alexa, Google)

**Current State:**
```html
<!-- No structured data in pages -->
<html>
  <head>
    <title>Serelo - AI Social Media Manager</title>
  </head>
  <body>...</body>
</html>
```

**Target State:**
```html
<html>
  <head>
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@type": "SoftwareApplication",
      "name": "Serelo",
      "applicationCategory": "BusinessApplication",
      "offers": {
        "@type": "Offer",
        "price": "99",
        "priceCurrency": "ZAR"
      }
    }
    </script>
  </head>
</html>
```

---

## Schema.org Types for Serelo

### Priority Schema Types

| Schema Type | Pages | Purpose | Rich Result Type |
|------------|-------|---------|------------------|
| **SoftwareApplication** | Home, Pricing | App metadata | App name, rating, price |
| **WebApplication** | Dashboard | Web app details | Quick actions |
| **Organization** | All pages | Business info | Knowledge panel |
| **BreadcrumbList** | All pages | Navigation path | Breadcrumb trail |
| **FAQPage** | FAQ, Help | Common questions | FAQ rich snippet |
| **HowTo** | Tutorials | Step-by-step guides | How-to rich snippet |
| **Article** | Blog posts | Content metadata | Article snippet |
| **AggregateRating** | Pricing, Home | User reviews | Star ratings |
| **Offer** | Pricing | Subscription plans | Price comparison |

---

## Implementation Plan

### Phase 1: Create Structured Data Components (Day 1, 4 hours)

**Step 1.1: Create Schema.org Type Definitions**

Create: `frontend/src/utils/schema.ts`

```typescript
/**
 * Schema.org structured data utilities.
 *
 * References:
 * - https://schema.org/
 * - https://developers.google.com/search/docs/appearance/structured-data
 */

export interface SchemaOrgBase {
  "@context": "https://schema.org";
  "@type": string;
}

export interface Organization extends SchemaOrgBase {
  "@type": "Organization";
  name: string;
  url: string;
  logo: string;
  sameAs: string[]; // Social media profiles
  contactPoint?: ContactPoint[];
  address?: PostalAddress;
}

export interface ContactPoint {
  "@type": "ContactPoint";
  contactType: string;
  email?: string;
  telephone?: string;
}

export interface PostalAddress {
  "@type": "PostalAddress";
  streetAddress: string;
  addressLocality: string;
  addressRegion: string;
  postalCode: string;
  addressCountry: string;
}

export interface SoftwareApplication extends SchemaOrgBase {
  "@type": "SoftwareApplication";
  name: string;
  applicationCategory: string;
  operatingSystem?: string;
  offers?: Offer | Offer[];
  aggregateRating?: AggregateRating;
  description?: string;
  screenshot?: string[];
  featureList?: string[];
  softwareVersion?: string;
  releaseNotes?: string;
}

export interface WebApplication extends SchemaOrgBase {
  "@type": "WebApplication";
  name: string;
  url: string;
  applicationCategory: string;
  browserRequirements?: string;
  offers?: Offer | Offer[];
}

export interface Offer {
  "@type": "Offer";
  price: string | number;
  priceCurrency: string;
  name?: string;
  description?: string;
  url?: string;
  priceValidUntil?: string;
  availability?: string; // "https://schema.org/InStock"
  seller?: Organization;
}

export interface AggregateRating {
  "@type": "AggregateRating";
  ratingValue: number;
  reviewCount: number;
  bestRating?: number;
  worstRating?: number;
}

export interface BreadcrumbList extends SchemaOrgBase {
  "@type": "BreadcrumbList";
  itemListElement: ListItem[];
}

export interface ListItem {
  "@type": "ListItem";
  position: number;
  name: string;
  item: string;
}

export interface FAQPage extends SchemaOrgBase {
  "@type": "FAQPage";
  mainEntity: Question[];
}

export interface Question {
  "@type": "Question";
  name: string;
  acceptedAnswer: Answer;
}

export interface Answer {
  "@type": "Answer";
  text: string;
}

export interface HowTo extends SchemaOrgBase {
  "@type": "HowTo";
  name: string;
  description?: string;
  image?: string;
  totalTime?: string; // ISO 8601 duration (PT30M = 30 minutes)
  step: HowToStep[];
}

export interface HowToStep {
  "@type": "HowToStep";
  name: string;
  text: string;
  image?: string;
  url?: string;
}

export interface Article extends SchemaOrgBase {
  "@type": "Article";
  headline: string;
  description?: string;
  image?: string[];
  datePublished: string; // ISO 8601
  dateModified?: string;
  author: Person | Organization;
  publisher?: Organization;
  articleBody?: string;
}

export interface Person {
  "@type": "Person";
  name: string;
  url?: string;
}

/**
 * Generate JSON-LD script tag.
 */
export function generateJsonLd(schema: SchemaOrgBase | SchemaOrgBase[]): string {
  return JSON.stringify(schema, null, 2);
}

/**
 * Validate structured data (basic checks).
 */
export function validateSchema(schema: SchemaOrgBase): boolean {
  if (!schema["@context"] || !schema["@type"]) {
    console.error("Schema missing @context or @type");
    return false;
  }

  if (schema["@context"] !== "https://schema.org") {
    console.error("Invalid @context");
    return false;
  }

  return true;
}
```

**Step 1.2: Create React Component for Structured Data**

Create: `frontend/src/components/SEO/StructuredData.tsx`

```tsx
/**
 * StructuredData component for injecting Schema.org JSON-LD.
 *
 * Usage:
 * <StructuredData schema={organizationSchema} />
 */
import { useEffect } from 'react';
import { SchemaOrgBase, generateJsonLd, validateSchema } from '@/utils/schema';

interface StructuredDataProps {
  schema: SchemaOrgBase | SchemaOrgBase[];
  validate?: boolean;
}

export function StructuredData({ schema, validate = true }: StructuredDataProps) {
  useEffect(() => {
    // Validate in development
    if (validate && import.meta.env.DEV) {
      const schemas = Array.isArray(schema) ? schema : [schema];
      schemas.forEach((s, idx) => {
        if (!validateSchema(s)) {
          console.error(`Invalid schema at index ${idx}:`, s);
        }
      });
    }
  }, [schema, validate]);

  const jsonLd = generateJsonLd(schema);

  return (
    <script
      type="application/ld+json"
      dangerouslySetInnerHTML={{ __html: jsonLd }}
    />
  );
}
```

---

### Phase 2: Implement Organization Schema (Day 1, 2 hours)

**Step 2.1: Create Organization Schema Factory**

Create: `frontend/src/schemas/organization.ts`

```typescript
import { Organization } from '@/utils/schema';

/**
 * Generate Serelo organization schema.
 *
 * This should appear on every page for brand consistency.
 */
export function getOrganizationSchema(): Organization {
  return {
    "@context": "https://schema.org",
    "@type": "Organization",
    "name": "Serelo",
    "url": "https://app.serelo.artemisinnovations.co.za/",
    "logo": "https://app.serelo.artemisinnovations.co.za//logo.png",
    "sameAs": [
      "https://twitter.com/serelo",
      "https://www.linkedin.com/company/serelo",
      "https://www.facebook.com/serelo"
    ],
    "contactPoint": [
      {
        "@type": "ContactPoint",
        "contactType": "customer support",
        "email": "support@artemisinnovations.co.za"
      },
      {
        "@type": "ContactPoint",
        "contactType": "sales",
        "email": "sales@artemisinnovations.co.za"
      }
    ],
    "address": {
      "@type": "PostalAddress",
      "streetAddress": "123 Business Street",
      "addressLocality": "Cape Town",
      "addressRegion": "Western Cape",
      "postalCode": "8001",
      "addressCountry": "ZA"
    }
  };
}
```

**Step 2.2: Add to Root Layout**

Update: `frontend/src/App.tsx` or `frontend/src/layouts/RootLayout.tsx`

```tsx
import { Helmet } from 'react-helmet-async';
import { StructuredData } from '@/components/SEO/StructuredData';
import { getOrganizationSchema } from '@/schemas/organization';

export function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <Helmet>
        <StructuredData schema={getOrganizationSchema()} />
      </Helmet>
      {children}
    </>
  );
}
```

---

### Phase 3: Implement Page-Specific Schemas (Day 1, 6 hours)

**Step 3.1: Home Page - SoftwareApplication Schema**

Create: `frontend/src/schemas/softwareApplication.ts`

```typescript
import { SoftwareApplication, AggregateRating } from '@/utils/schema';

export function getSoftwareApplicationSchema(): SoftwareApplication {
  return {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    "name": "Serelo",
    "applicationCategory": "BusinessApplication",
    "operatingSystem": "Web, Windows, macOS, Linux",
    "description": "AI-powered social media management platform. Schedule posts, generate content with AI, and manage multiple social accounts from one dashboard.",
    "url": "https://app.serelo.artemisinnovations.co.za/",
    "screenshot": [
      "https://app.serelo.artemisinnovations.co.za//images/screenshots/dashboard.png",
      "https://app.serelo.artemisinnovations.co.za//images/screenshots/post-editor.png",
      "https://app.serelo.artemisinnovations.co.za//images/screenshots/analytics.png"
    ],
    "featureList": [
      "AI Content Generation",
      "Multi-platform Scheduling",
      "LinkedIn, Facebook, Instagram Support",
      "Analytics Dashboard",
      "Bulk Post Creation",
      "Content Calendar"
    ],
    "offers": [
      {
        "@type": "Offer",
        "name": "Free Plan",
        "price": "0",
        "priceCurrency": "ZAR",
        "description": "5 posts/month, 2 social accounts",
        "availability": "https://schema.org/InStock"
      },
      {
        "@type": "Offer",
        "name": "Pro Plan",
        "price": "99",
        "priceCurrency": "ZAR",
        "description": "100 posts/month, unlimited accounts",
        "availability": "https://schema.org/InStock"
      }
    ],
    "aggregateRating": {
      "@type": "AggregateRating",
      "ratingValue": 4.8,
      "reviewCount": 127,
      "bestRating": 5,
      "worstRating": 1
    },
    "softwareVersion": "1.0.0",
    "releaseNotes": "https://app.serelo.artemisinnovations.co.za//changelog"
  };
}
```

Update: `frontend/src/pages/Home.tsx`

```tsx
import { Helmet } from 'react-helmet-async';
import { StructuredData } from '@/components/SEO/StructuredData';
import { getSoftwareApplicationSchema } from '@/schemas/softwareApplication';

export function Home() {
  return (
    <>
      <Helmet>
        <title>Serelo - AI Social Media Manager</title>
        <StructuredData schema={getSoftwareApplicationSchema()} />
      </Helmet>

      {/* Page content */}
    </>
  );
}
```

**Step 3.2: Pricing Page - Offer Schema**

Create: `frontend/src/schemas/pricing.ts`

```typescript
import { Offer, Organization } from '@/utils/schema';

export function getPricingOffers(): Offer[] {
  const seller: Organization = {
    "@context": "https://schema.org",
    "@type": "Organization",
    "name": "Serelo"
  };

  return [
    {
      "@type": "Offer",
      "name": "Free Plan",
      "description": "Perfect for individuals getting started with social media management",
      "price": "0",
      "priceCurrency": "ZAR",
      "url": "https://app.serelo.artemisinnovations.co.za//pricing#free",
      "priceValidUntil": "2026-12-31",
      "availability": "https://schema.org/InStock",
      "seller": seller
    },
    {
      "@type": "Offer",
      "name": "Pro Plan",
      "description": "For professionals managing multiple brands and accounts",
      "price": "99",
      "priceCurrency": "ZAR",
      "url": "https://app.serelo.artemisinnovations.co.za//pricing#pro",
      "priceValidUntil": "2026-12-31",
      "availability": "https://schema.org/InStock",
      "seller": seller
    },
    {
      "@type": "Offer",
      "name": "Business Plan",
      "description": "For teams and agencies with advanced needs",
      "price": "299",
      "priceCurrency": "ZAR",
      "url": "https://app.serelo.artemisinnovations.co.za//pricing#business",
      "priceValidUntil": "2026-12-31",
      "availability": "https://schema.org/InStock",
      "seller": seller
    }
  ];
}
```

Update: `frontend/src/pages/Pricing.tsx`

```tsx
import { Helmet } from 'react-helmet-async';
import { StructuredData } from '@/components/SEO/StructuredData';
import { getPricingOffers } from '@/schemas/pricing';

export function Pricing() {
  return (
    <>
      <Helmet>
        <title>Pricing - Serelo</title>
        <StructuredData schema={getPricingOffers()} />
      </Helmet>

      {/* Pricing page content */}
    </>
  );
}
```

**Step 3.3: FAQ Page - FAQPage Schema**

Create: `frontend/src/schemas/faq.ts`

```typescript
import { FAQPage, Question } from '@/utils/schema';

export function getFAQSchema(): FAQPage {
  const questions: Question[] = [
    {
      "@type": "Question",
      "name": "What social media platforms does Serelo support?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Serelo currently supports LinkedIn, Facebook, and Instagram. We're actively working on adding Twitter/X, TikTok, and YouTube support."
      }
    },
    {
      "@type": "Question",
      "name": "How does AI content generation work?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Serelo uses OpenAI's GPT-4 to generate social media posts based on your topic, tone, and target audience. Simply provide a topic and our AI creates engaging, platform-optimized content in seconds."
      }
    },
    {
      "@type": "Question",
      "name": "Can I schedule posts to multiple platforms at once?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes! Serelo allows you to create a post once and schedule it to all connected social accounts simultaneously. You can also customize the content for each platform if needed."
      }
    },
    {
      "@type": "Question",
      "name": "Is my data secure?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Absolutely. Serelo is GDPR and POPIA compliant. We use industry-standard encryption, never store your social media passwords, and use OAuth 2.0 for secure authentication."
      }
    },
    {
      "@type": "Question",
      "name": "Can I cancel my subscription anytime?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes, you can cancel your subscription at any time with no cancellation fees. Your access continues until the end of your current billing period."
      }
    },
    {
      "@type": "Question",
      "name": "Do you offer a free trial?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes! Our Free plan includes 5 posts per month and 2 social accounts, with no credit card required. You can upgrade anytime as your needs grow."
      }
    }
  ];

  return {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    "mainEntity": questions
  };
}
```

Update: `frontend/src/pages/FAQ.tsx`

```tsx
import { Helmet } from 'react-helmet-async';
import { StructuredData } from '@/components/SEO/StructuredData';
import { getFAQSchema } from '@/schemas/faq';

export function FAQ() {
  return (
    <>
      <Helmet>
        <title>FAQ - Serelo</title>
        <StructuredData schema={getFAQSchema()} />
      </Helmet>

      {/* FAQ page content */}
    </>
  );
}
```

**Step 3.4: Breadcrumb Schema (All Pages)**

Create: `frontend/src/hooks/useBreadcrumbs.ts`

```typescript
import { useLocation } from 'react-router-dom';
import { BreadcrumbList, ListItem } from '@/utils/schema';

export function useBreadcrumbs(): BreadcrumbList {
  const location = useLocation();
  const pathSegments = location.pathname.split('/').filter(Boolean);

  const items: ListItem[] = [
    {
      "@type": "ListItem",
      "position": 1,
      "name": "Home",
      "item": "https://app.serelo.artemisinnovations.co.za/"
    }
  ];

  let currentPath = "";
  pathSegments.forEach((segment, index) => {
    currentPath += `/${segment}`;
    items.push({
      "@type": "ListItem",
      "position": index + 2,
      "name": segment.charAt(0).toUpperCase() + segment.slice(1),
      "item": `https://app.serelo.artemisinnovations.co.za/${currentPath}`
    });
  });

  return {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    "itemListElement": items
  };
}
```

Update: `frontend/src/layouts/RootLayout.tsx`

```tsx
import { StructuredData } from '@/components/SEO/StructuredData';
import { useBreadcrumbs } from '@/hooks/useBreadcrumbs';

export function RootLayout({ children }: { children: React.ReactNode }) {
  const breadcrumbs = useBreadcrumbs();

  return (
    <>
      <Helmet>
        <StructuredData schema={breadcrumbs} />
      </Helmet>
      {children}
    </>
  );
}
```

---

### Phase 4: Testing & Validation (Day 2, 8 hours)

**Step 4.1: Test with Google's Rich Results Test**

```powershell
# Install lighthouse CLI for automated testing
npm install -g @lhci/cli

# Run lighthouse on key pages
lhci autorun --collect.url="http://localhost:3000" `
  --collect.url="http://localhost:3000/pricing" `
  --collect.url="http://localhost:3000/faq"
```

**Manual Testing:**

1. **Google Rich Results Test:**
   - Visit: https://search.google.com/test/rich-results
   - Enter URL: https://app.serelo.artemisinnovations.co.za/
   - Check for valid structured data

2. **Schema.org Validator:**
   - Visit: https://validator.schema.org/
   - Paste JSON-LD from page source
   - Verify no errors

3. **View in Browser DevTools:**
   ```javascript
   // In browser console
   document.querySelectorAll('script[type="application/ld+json"]')
     .forEach(script => console.log(JSON.parse(script.textContent)));
   ```

**Step 4.2: Create Automated Tests**

Create: `frontend/src/tests/structured-data.test.tsx`

```typescript
import { render } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { Home } from '@/pages/Home';
import { Pricing } from '@/pages/Pricing';
import { FAQ } from '@/pages/FAQ';

describe('Structured Data', () => {
  it('Home page has SoftwareApplication schema', () => {
    const { container } = render(<Home />);

    const jsonLdScripts = container.querySelectorAll(
      'script[type="application/ld+json"]'
    );

    expect(jsonLdScripts.length).toBeGreaterThan(0);

    const schemas = Array.from(jsonLdScripts).map(script =>
      JSON.parse(script.textContent || '{}')
    );

    const softwareApp = schemas.find(s => s['@type'] === 'SoftwareApplication');
    expect(softwareApp).toBeDefined();
    expect(softwareApp.name).toBe('Serelo');
    expect(softwareApp.offers).toBeDefined();
  });

  it('Pricing page has Offer schemas', () => {
    const { container } = render(<Pricing />);

    const jsonLdScripts = container.querySelectorAll(
      'script[type="application/ld+json"]'
    );

    const schemas = Array.from(jsonLdScripts).map(script =>
      JSON.parse(script.textContent || '{}')
    );

    const offers = schemas.filter(s => s['@type'] === 'Offer');
    expect(offers.length).toBeGreaterThan(0);
    expect(offers[0].priceCurrency).toBe('ZAR');
  });

  it('FAQ page has FAQPage schema', () => {
    const { container } = render(<FAQ />);

    const jsonLdScripts = container.querySelectorAll(
      'script[type="application/ld+json"]'
    );

    const schemas = Array.from(jsonLdScripts).map(script =>
      JSON.parse(script.textContent || '{}')
    );

    const faqPage = schemas.find(s => s['@type'] === 'FAQPage');
    expect(faqPage).toBeDefined();
    expect(faqPage.mainEntity).toBeDefined();
    expect(faqPage.mainEntity.length).toBeGreaterThan(0);
  });

  it('All schemas have valid @context', () => {
    const { container } = render(<Home />);

    const jsonLdScripts = container.querySelectorAll(
      'script[type="application/ld+json"]'
    );

    const schemas = Array.from(jsonLdScripts).map(script =>
      JSON.parse(script.textContent || '{}')
    );

    schemas.forEach(schema => {
      expect(schema['@context']).toBe('https://schema.org');
      expect(schema['@type']).toBeDefined();
    });
  });
});
```

Run tests:
```powershell
npm test structured-data.test.tsx
```

---

## Verification Checklist

- [ ] Schema.org type definitions created
- [ ] StructuredData component created
- [ ] Organization schema on all pages
- [ ] SoftwareApplication schema on home page
- [ ] Offer schemas on pricing page
- [ ] FAQPage schema on FAQ page
- [ ] BreadcrumbList schema on all pages
- [ ] Validated with Google Rich Results Test
- [ ] Validated with Schema.org validator
- [ ] No errors in structured data
- [ ] Automated tests passing
- [ ] Tested on mobile and desktop
- [ ] Documentation updated

---

## Success Criteria

1. ✅ All pages have Organization schema
2. ✅ Home page has SoftwareApplication with ratings and offers
3. ✅ Pricing page has detailed Offer schemas
4. ✅ FAQ page has FAQPage schema
5. ✅ Breadcrumbs on all pages
6. ✅ No errors in Google Rich Results Test
7. ✅ No errors in Schema.org validator
8. ✅ Rich snippets appear in Google search (2-4 weeks after deployment)
9. ✅ Automated tests for all schemas
10. ✅ Documentation complete

**Estimated Total Time:** 2 days (1 frontend engineer)

---

## Expected Results

### Search Result Improvements

**Before (Plain Snippet):**
```
Serelo - AI Social Media Manager
https://app.serelo.artemisinnovations.co.za/
AI-powered social media management platform...
```

**After (Rich Snippet):**
```
Serelo - AI Social Media Manager ⭐⭐⭐⭐⭐ 4.8 (127)
https://app.serelo.artemisinnovations.co.za/
AI-powered social media management platform...
💰 From R0/month | 🆓 Free trial | ⚡ AI content generation
```

### FAQ Rich Snippet:
```
Serelo - FAQ
▼ What social media platforms does Serelo support?
▼ How does AI content generation work?
▼ Can I schedule posts to multiple platforms?
```

---

## Related Gaps

- **GAP-SEO02:** Canonical URLs (prevents duplicate content)
- **GAP-SEO03:** Open Graph images (social sharing)
- **GAP-SEO06:** Core Web Vitals (page experience signals)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
