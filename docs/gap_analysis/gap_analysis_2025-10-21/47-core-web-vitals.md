# Implementation Plan 47: Core Web Vitals Monitoring

**Target Gap:** GAP-SEO06
**Priority:** MEDIUM - SEO
**Estimated Effort:** 1 week (Frontend + DevOps engineer)
**Owner:** Frontend team + DevOps

## Overview

Implement monitoring and optimization for Core Web Vitals (LCP, FID, CLS) to improve Google Page Experience ranking signal. Currently, no performance metrics tracked.

## Objectives

1. Measure Core Web Vitals using web-vitals library
2. Send metrics to backend for storage
3. Visualize metrics in admin dashboard
4. Set up alerting for poor scores
5. Document optimization recommendations
6. Track improvements over time

## Current State

**Problems:**
- ❌ No Core Web Vitals measurement
- ❌ No visibility into user-perceived performance
- ❌ Cannot identify performance regressions
- ❌ Missing Google ranking signal optimization

**Core Web Vitals:**
- **LCP (Largest Contentful Paint):** Loading performance - Should be <2.5s
- **FID (First Input Delay):** Interactivity - Should be <100ms
- **CLS (Cumulative Layout Shift):** Visual stability - Should be <0.1

**Google Ranking Impact:**
- Core Web Vitals are confirmed ranking factors (Page Experience update)
- Poor scores can reduce search visibility
- Good scores = competitive advantage

## Implementation

### Phase 1: Frontend - Measure Core Web Vitals (2 days)

**Install web-vitals Library:**

```bash
cd frontend
npm install web-vitals
```

**File:** `frontend/src/utils/webVitals.ts`

```typescript
import { onCLS, onFID, onLCP, onFCP, onTTFB, Metric } from 'web-vitals';
import { analyticsService } from '@/services/analytics';

interface WebVitalMetric {
  name: string;
  value: number;
  rating: 'good' | 'needs-improvement' | 'poor';
  delta: number;
  id: string;
  navigationType: string;
}

/**
 * Report Core Web Vitals to analytics backend.
 * Automatically called on page load.
 */
export function reportWebVitals() {
  const sendToAnalytics = (metric: Metric) => {
    const webVital: WebVitalMetric = {
      name: metric.name,
      value: metric.value,
      rating: getRating(metric),
      delta: metric.delta,
      id: metric.id,
      navigationType: metric.navigationType,
    };

    // Send to backend
    analyticsService.reportWebVital(webVital).catch((error) => {
      console.error('Failed to report web vital:', error);
    });

    // Log to console in development
    if (import.meta.env.DEV) {
      console.log('Web Vital:', webVital);
    }
  };

  // Core Web Vitals
  onLCP(sendToAnalytics); // Largest Contentful Paint
  onFID(sendToAnalytics); // First Input Delay
  onCLS(sendToAnalytics); // Cumulative Layout Shift

  // Additional metrics (not Core Web Vitals but useful)
  onFCP(sendToAnalytics); // First Contentful Paint
  onTTFB(sendToAnalytics); // Time to First Byte
}

/**
 * Determine metric rating based on Google thresholds.
 */
function getRating(metric: Metric): 'good' | 'needs-improvement' | 'poor' {
  const { name, value } = metric;

  switch (name) {
    case 'LCP':
      // Good: ≤2500ms, Needs Improvement: ≤4000ms, Poor: >4000ms
      if (value <= 2500) return 'good';
      if (value <= 4000) return 'needs-improvement';
      return 'poor';

    case 'FID':
      // Good: ≤100ms, Needs Improvement: ≤300ms, Poor: >300ms
      if (value <= 100) return 'good';
      if (value <= 300) return 'needs-improvement';
      return 'poor';

    case 'CLS':
      // Good: ≤0.1, Needs Improvement: ≤0.25, Poor: >0.25
      if (value <= 0.1) return 'good';
      if (value <= 0.25) return 'needs-improvement';
      return 'poor';

    case 'FCP':
      // Good: ≤1800ms, Needs Improvement: ≤3000ms, Poor: >3000ms
      if (value <= 1800) return 'good';
      if (value <= 3000) return 'needs-improvement';
      return 'poor';

    case 'TTFB':
      // Good: ≤800ms, Needs Improvement: ≤1800ms, Poor: >1800ms
      if (value <= 800) return 'good';
      if (value <= 1800) return 'needs-improvement';
      return 'poor';

    default:
      return 'needs-improvement';
  }
}

/**
 * Get human-readable description of metric.
 */
export function getMetricDescription(name: string): string {
  const descriptions = {
    LCP: 'Largest Contentful Paint - measures loading performance. Should occur within 2.5 seconds of page start.',
    FID: 'First Input Delay - measures interactivity. Pages should have FID of 100 milliseconds or less.',
    CLS: 'Cumulative Layout Shift - measures visual stability. Pages should maintain CLS of 0.1 or less.',
    FCP: 'First Contentful Paint - measures when first content is rendered. Should occur within 1.8 seconds.',
    TTFB: 'Time to First Byte - measures server response time. Should be 800 milliseconds or less.',
  };

  return descriptions[name] || '';
}
```

**Initialize in App:**

```tsx
// frontend/src/App.tsx
import { useEffect } from 'react';
import { reportWebVitals } from '@/utils/webVitals';

function App() {
  useEffect(() => {
    // Report web vitals once on mount
    reportWebVitals();
  }, []);

  return (
    // ... app content
  );
}
```

### Phase 2: Backend - Store Metrics (1 day)

**File:** `backend/app/models/web_vital.py`

```python
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Literal

class WebVital(BaseModel):
    id: str = Field(default_factory=lambda: str(ObjectId()))
    user_id: str | None = None  # Anonymous if not logged in
    session_id: str
    page_url: str
    metric_name: Literal['LCP', 'FID', 'CLS', 'FCP', 'TTFB']
    value: float
    rating: Literal['good', 'needs-improvement', 'poor']
    device_type: str  # mobile, tablet, desktop
    browser: str
    connection_type: str  # 4g, wifi, etc.
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        collection = "web_vitals"
```

**File:** `backend/app/api/v1/analytics.py`

```python
from fastapi import APIRouter, Depends, Request
from app.models.web_vital import WebVital
from app.services.analytics_service import AnalyticsService
from typing import Optional

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.post("/web-vitals")
async def report_web_vital(
    metric: dict,
    request: Request,
    analytics_service: AnalyticsService = Depends(get_analytics_service)
):
    """
    Receive Core Web Vitals from frontend.
    No authentication required (public endpoint).

    **Example Payload:**
    \`\`\`json
    {
      "name": "LCP",
      "value": 1850.3,
      "rating": "good",
      "id": "v1-1234567890",
      "navigationType": "navigate"
    }
    \`\`\`
    """
    # Extract device info from user agent
    user_agent = request.headers.get('user-agent', '')
    device_type = analytics_service.detect_device_type(user_agent)
    browser = analytics_service.detect_browser(user_agent)

    # Get connection type from Network Information API (if available)
    connection_type = request.headers.get('downlink', 'unknown')

    # Get session ID from cookie (for grouping metrics)
    session_id = request.cookies.get('session_id', metric['id'])

    # Create WebVital record
    web_vital = WebVital(
        session_id=session_id,
        page_url=request.headers.get('referer', 'unknown'),
        metric_name=metric['name'],
        value=metric['value'],
        rating=metric['rating'],
        device_type=device_type,
        browser=browser,
        connection_type=connection_type,
    )

    # Store in MongoDB
    await analytics_service.store_web_vital(web_vital)

    return {"status": "recorded"}

@router.get("/web-vitals/summary")
async def get_web_vitals_summary(
    days: int = 7,
    analytics_service: AnalyticsService = Depends(get_analytics_service)
):
    """
    Get aggregated Core Web Vitals metrics.

    **Returns:**
    - P75 values for LCP, FID, CLS (Google's standard)
    - Percentage of "good" scores
    - Trend over time
    - Breakdown by device type
    """
    summary = await analytics_service.get_web_vitals_summary(days)
    return summary
```

### Phase 3: Admin Dashboard (2 days)

**File:** `frontend/src/pages/admin/WebVitalsDashboard.tsx`

```tsx
import React, { useState } from 'react';
import {
  Container, Grid, Card, CardContent, Box, Select, MenuItem,
  Alert, LinearProgress, Chip
} from '@mui/material';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';
import { useQuery } from '@tanstack/react-query';
import { analyticsService } from '@/services/analytics';

export function WebVitalsDashboard() {
  const [timeRange, setTimeRange] = useState(7); // days

  const { data: summary, isLoading } = useQuery(
    ['web-vitals-summary', timeRange],
    () => analyticsService.getWebVitalsSummary(timeRange)
  );

  if (isLoading) return <LinearProgress />;

  return (
    <Container maxWidth="xl">
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 3 }}>
        <h1>Core Web Vitals</h1>
        <Select
          value={timeRange}
          onChange={(e) => setTimeRange(e.target.value as number)}
          size="small"
        >
          <MenuItem value={1}>Last 24 hours</MenuItem>
          <MenuItem value={7}>Last 7 days</MenuItem>
          <MenuItem value={30}>Last 30 days</MenuItem>
          <MenuItem value={90}>Last 90 days</MenuItem>
        </Select>
      </Box>

      {/* Summary Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} md={4}>
          <MetricCard
            title="LCP (Largest Contentful Paint)"
            value={summary?.lcp.p75}
            unit="ms"
            threshold={{ good: 2500, poor: 4000 }}
            rating={summary?.lcp.rating}
            description="Measures loading performance"
          />
        </Grid>
        <Grid item xs={12} md={4}>
          <MetricCard
            title="FID (First Input Delay)"
            value={summary?.fid.p75}
            unit="ms"
            threshold={{ good: 100, poor: 300 }}
            rating={summary?.fid.rating}
            description="Measures interactivity"
          />
        </Grid>
        <Grid item xs={12} md={4}>
          <MetricCard
            title="CLS (Cumulative Layout Shift)"
            value={summary?.cls.p75}
            unit=""
            threshold={{ good: 0.1, poor: 0.25 }}
            rating={summary?.cls.rating}
            description="Measures visual stability"
          />
        </Grid>
      </Grid>

      {/* Trend Chart */}
      <Card sx={{ mb: 4 }}>
        <CardContent>
          <h3>Trends Over Time</h3>
          <LineChart width={1000} height={300} data={summary?.trend_data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="date" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="lcp" stroke="#8884d8" name="LCP (ms)" />
            <Line type="monotone" dataKey="fid" stroke="#82ca9d" name="FID (ms)" />
            <Line type="monotone" dataKey="cls" stroke="#ffc658" name="CLS" />
          </LineChart>
        </CardContent>
      </Card>

      {/* Device Breakdown */}
      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <h3>Performance by Device</h3>
              <Box sx={{ mt: 2 }}>
                <DeviceBreakdown data={summary?.device_breakdown} />
              </Box>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <h3>Recommendations</h3>
              <RecommendationsList recommendations={summary?.recommendations} />
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Container>
  );
}

function MetricCard({ title, value, unit, threshold, rating, description }) {
  const ratingColor = rating === 'good' ? 'success' : rating === 'needs-improvement' ? 'warning' : 'error';

  return (
    <Card>
      <CardContent>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 2 }}>
          <h4 style={{ margin: 0 }}>{title}</h4>
          <Chip label={rating.replace('-', ' ')} size="small" color={ratingColor} />
        </Box>
        <Box sx={{ fontSize: '2.5rem', fontWeight: 'bold', mb: 1 }}>
          {value?.toFixed(unit === 'ms' ? 0 : 2)}
          <span style={{ fontSize: '1rem', fontWeight: 'normal', marginLeft: 4 }}>{unit}</span>
        </Box>
        <LinearProgress
          variant="determinate"
          value={Math.min((value / threshold.poor) * 100, 100)}
          sx={{
            height: 8,
            borderRadius: 4,
            bgcolor: '#f0f0f0',
            '& .MuiLinearProgress-bar': {
              bgcolor: rating === 'good' ? 'green' : rating === 'needs-improvement' ? 'orange' : 'red'
            }
          }}
        />
        <Box sx={{ mt: 1, fontSize: '0.875rem', color: '#666' }}>
          {description}
        </Box>
        <Box sx={{ mt: 1, fontSize: '0.75rem', color: '#999' }}>
          Good: ≤{threshold.good}{unit} • Poor: >{threshold.poor}{unit}
        </Box>
      </CardContent>
    </Card>
  );
}
```

### Phase 4: Performance Optimizations (2 days)

**Document optimization strategies based on Common issues:**

**File:** `docs/performance/CORE_WEB_VITALS_OPTIMIZATION.md`

```markdown
# Core Web Vitals Optimization Guide

## LCP (Largest Contentful Paint) - Target: <2.5s

### Common Issues
1. **Slow server response times (TTFB >800ms)**
2. **Large images not optimized**
3. **Render-blocking resources (CSS/JS)**

### Solutions

#### 1. Optimize Images
\`\`\`tsx
// Use next-gen formats (WebP)
<img src="hero.webp" alt="Hero" loading="lazy" />

// Responsive images
<img
  srcSet="hero-480w.webp 480w, hero-800w.webp 800w"
  sizes="(max-width: 600px) 480px, 800px"
  src="hero-800w.webp"
  alt="Hero"
/>

// Preload LCP image
<link rel="preload" as="image" href="hero.webp" />
\`\`\`

#### 2. Reduce Server Response Time
- Use CDN (CloudFront) for static assets
- Enable HTTP/2
- Implement server-side caching (Redis)
- Optimize database queries

#### 3. Eliminate Render-Blocking Resources
\`\`\`html
<!-- Defer non-critical CSS -->
<link rel="preload" href="styles.css" as="style" onload="this.onload=null;this.rel='stylesheet'">

<!-- Defer non-critical JS -->
<script defer src="analytics.js"></script>
\`\`\`

---

## FID (First Input Delay) - Target: <100ms

### Common Issues
1. **Long JavaScript execution**
2. **Heavy third-party scripts**
3. **Main thread blocking**

### Solutions

#### 1. Code Splitting
\`\`\`tsx
// Lazy load routes
const Dashboard = lazy(() => import('./pages/Dashboard'));
const Posts = lazy(() => import('./pages/Posts'));

<Suspense fallback={<Loading />}>
  <Route path="/dashboard" element={<Dashboard />} />
</Suspense>
\`\`\`

#### 2. Optimize Third-Party Scripts
\`\`\`html
<!-- Load analytics asynchronously -->
<script async src="https://www.googletagmanager.com/gtag/js"></script>

<!-- Defer non-critical scripts -->
<script defer src="https://connect.facebook.net/en_US/sdk.js"></script>
\`\`\`

#### 3. Use Web Workers for Heavy Computation
\`\`\`typescript
// Offload markdown parsing to worker
const worker = new Worker('markdown-worker.js');
worker.postMessage({ markdown: content });
worker.onmessage = (e) => setHtml(e.data);
\`\`\`

---

## CLS (Cumulative Layout Shift) - Target: <0.1

### Common Issues
1. **Images without dimensions**
2. **Dynamically injected content**
3. **Web fonts causing FOIT/FOUT**

### Solutions

#### 1. Always Set Image Dimensions
\`\`\`tsx
// Reserve space with aspect-ratio
<img src="image.jpg" width="800" height="600" alt="Example" />

// Or use CSS aspect-ratio
<div style={{ aspectRatio: '16/9' }}>
  <img src="image.jpg" alt="Example" />
</div>
\`\`\`

#### 2. Reserve Space for Dynamic Content
\`\`\`tsx
// Show skeleton loader
{isLoading ? (
  <Skeleton variant="rectangular" height={200} />
) : (
  <ContentCard />
)}
\`\`\`

#### 3. Optimize Web Fonts
\`\`\`html
<!-- Preload critical fonts -->
<link rel="preload" href="font.woff2" as="font" type="font/woff2" crossorigin>

<!-- Use font-display: swap -->
<style>
@font-face {
  font-family: 'Inter';
  src: url('inter.woff2') format('woff2');
  font-display: swap;  /* Fallback font shown immediately */
}
</style>
\`\`\`

---

## Monitoring & Alerting

### Lighthouse CI
\`\`\`bash
# Run Lighthouse in CI pipeline
npm install -g @lhci/cli

lhci autorun --config=lighthouserc.json
\`\`\`

### Alerts
- Slack notification if P75 LCP >3000ms
- PagerDuty if CWV scores drop below "good" threshold for 24 hours
```

### Phase 5: CI/CD Integration (1 day)

**Lighthouse CI Configuration:**

```json
// lighthouserc.json
{
  "ci": {
    "collect": {
      "url": [
        "http://localhost:5173/",
        "http://localhost:5173/dashboard",
        "http://localhost:5173/posts"
      ],
      "numberOfRuns": 3
    },
    "assert": {
      "assertions": {
        "categories:performance": ["error", { "minScore": 0.8 }],
        "largest-contentful-paint": ["error", { "maxNumericValue": 2500 }],
        "first-input-delay": ["error", { "maxNumericValue": 100 }],
        "cumulative-layout-shift": ["error", { "maxNumericValue": 0.1 }]
      }
    },
    "upload": {
      "target": "temporary-public-storage"
    }
  }
}
```

**GitHub Actions Workflow:**

```yaml
# .github/workflows/lighthouse-ci.yml
name: Lighthouse CI

on:
  pull_request:
    branches: [main]

jobs:
  lighthouse:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v3

      - name: Setup Node.js
        uses: actions/setup-node@v3
        with:
          node-version: 18

      - name: Install dependencies
        run: cd frontend && npm ci

      - name: Build app
        run: cd frontend && npm run build

      - name: Serve app
        run: cd frontend && npm run preview &

      - name: Run Lighthouse CI
        run: |
          npm install -g @lhci/cli
          lhci autorun --config=lighthouserc.json

      - name: Comment PR with results
        uses: treosh/lighthouse-ci-action@v9
        with:
          uploadArtifacts: true
          temporaryPublicStorage: true
```

## Testing

### Manual Testing

1. **Open DevTools > Lighthouse**
2. **Run audit with "Performance" category**
3. **Check Core Web Vitals scores:**
   - LCP: <2.5s ✅
   - FID: <100ms ✅
   - CLS: <0.1 ✅
4. **Test on slow 3G network (DevTools > Network)**
5. **Test on mobile device (real device, not just emulator)**

### Automated Testing

```bash
# Run Lighthouse CI locally
npm install -g @lhci/cli
lhci autorun
```

### Validation Checklist

- [ ] Web vitals reported to backend
- [ ] Metrics stored in MongoDB
- [ ] Dashboard displays P75 values
- [ ] Trends chart shows historical data
- [ ] Device breakdown accurate
- [ ] Lighthouse CI fails if scores below threshold
- [ ] Slack alerts sent for poor scores

## Rollout

1. **Phase 1:** Frontend measurement (2 days) - Deploy
2. **Phase 2:** Backend storage (1 day) - Deploy API
3. **Phase 3:** Dashboard (2 days) - Deploy admin UI
4. **Phase 4:** Optimizations (2 days) - Apply fixes
5. **Phase 5:** CI/CD integration (1 day) - Enable Lighthouse CI

## Success Criteria

- ✅ Core Web Vitals measured for all pages
- ✅ P75 scores visible in admin dashboard
- ✅ LCP <2.5s (P75)
- ✅ FID <100ms (P75)
- ✅ CLS <0.1 (P75)
- ✅ Lighthouse CI integrated (fails PR if scores drop)
- ✅ Alerts configured for performance degradation

## Estimated Time

- **Total:** 1 week (Frontend + DevOps)
  - Frontend measurement: 2 days
  - Backend API: 1 day
  - Dashboard: 2 days
  - Optimizations: 2 days
  - CI/CD integration: 1 day

## Dependencies

- web-vitals library
- MongoDB for metric storage
- Lighthouse CI
- GitHub Actions

## Future Enhancements

1. **Real User Monitoring (RUM):** Track actual user experiences (not just lab data)
2. **Geographic Breakdown:** Performance by region/country
3. **A/B Testing:** Test performance impact of changes
4. **Predictive Alerts:** ML model predicts performance degradation before it happens
