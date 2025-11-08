# Navigation Analytics Implementation

**Date:** November 5, 2025
**Status:** ✅ Implemented
**Decision:** Data-driven navigation improvements based on actual user behavior

---

## Overview

This document describes the navigation analytics tracking system implemented to gather data on how users navigate through the Serelo application. This data will inform future UX decisions.

---

## What We're Tracking

### 1. **Breadcrumb Navigation** (`breadcrumb_clicked`)
**Location:** All pages with breadcrumbs (primarily project pages)

**Properties:**
- `target_path`: Where the user is navigating to
- `target_label`: Label of the breadcrumb clicked
- `current_path`: Where the user is coming from

**Use Case:** Measure if users understand and use breadcrumb navigation to move between sections.

---

### 2. **Project Card Clicks** (`project_card_clicked`)
**Location:** Dashboard recent projects section

**Properties:**
- `project_id`: ID of the project clicked
- `project_name`: Name of the project
- `source`: Always "dashboard"

**Use Case:** Track project access patterns and which projects users work on most.

---

### 3. **Project Tab Navigation** (`project_tab_clicked`)
**Location:** Project detail pages (Overview, Posts, Generate, Sources, etc.)

**Properties:**
- `tab_id`: Unique tab identifier
- `tab_label`: Display name of the tab
- `project_id`: ID of the current project

**Use Case:** Understand which project sections users use most frequently.

---

### 4. **Header Navigation** (`header_nav_clicked`)
**Location:** Global header navigation links

**Properties:**
- `target_path`: Destination path
- `target_label`: Link label
- `current_path`: Current page

**Use Case:** Measure usage of global navigation vs other navigation methods.

---

## Implementation Details

### Analytics Service
**File:** `frontend/src/services/analyticsService.ts`

**Key Features:**
- Singleton service for consistent tracking
- Console logging in development
- Local storage backup (last 50 events)
- Ready for production analytics platform integration (PostHog, Mixpanel, etc.)

**Example Usage:**
```typescript
import { trackNavigation } from '../../services/analyticsService';

// Track breadcrumb click
trackNavigation.breadcrumbClick('/dashboard', 'Dashboard');

// Track project card click
trackNavigation.projectCardClick('proj-123', 'Q4 Campaign');
```

---

## Components Updated

### 1. **Breadcrumb.tsx**
- Added `onClick` handler to track breadcrumb clicks
- Sends event before navigation

### 2. **ProjectCard.tsx**
- Added `onClick` handler to track project card clicks from dashboard

### 3. **Header.tsx**
- Added `onClick` handler to track header navigation clicks

### 4. **ProjectTabNavigation.tsx**
- Added `onClick` handler to track tab switches within projects

---

## Data Analysis Strategy

### Phase 1: Data Collection (30 days post-launch)
**Goal:** Establish baseline user navigation patterns

**Key Metrics to Watch:**
1. **Breadcrumb usage rate:** % of sessions using breadcrumbs
2. **Back-to-dashboard frequency:** How often users return to dashboard
3. **Project switching patterns:** Do users frequently switch between projects?
4. **Tab usage distribution:** Which project tabs are used most?

### Phase 2: Decision Making
**Threshold for Action:**
- **IF** > 20% of users click "Dashboard" breadcrumb just to switch projects
- **THEN** implement Cmd+K command palette for quick project switching

- **IF** < 5% of users use breadcrumbs
- **THEN** investigate alternative orientation methods (sticky project name, etc.)

- **IF** tab switching is very frequent within same project
- **THEN** optimize tab loading/caching

---

## Accessing Analytics Data

### Development Mode
All events are logged to browser console with `[Analytics]` prefix.

### Debugging
```javascript
// In browser console
localStorage.getItem('serelo_analytics_events')
```

Returns last 50 tracked events in JSON format.

---

## Future Integration

### Production Analytics Platform
When ready to integrate with a platform like PostHog:

**File:** `frontend/src/services/analyticsService.ts`

**Update `sendToAnalyticsPlatform` method:**
```typescript
private sendToAnalyticsPlatform(event: AnalyticsEvent) {
  // PostHog example
  if (window.posthog) {
    window.posthog.capture(event.event, event.properties);
  }

  // Or Mixpanel
  if (window.mixpanel) {
    window.mixpanel.track(event.event, event.properties);
  }
}
```

---

## Privacy Considerations

**User Data:**
- No PII (Personally Identifiable Information) is tracked in navigation events
- User IDs are anonymized identifiers, not email addresses
- Events stored locally are cleared on logout

**Compliance:**
- GDPR: Users can request deletion of analytics data
- POPIA: Analytics data is processed for legitimate business interests
- Cookie policy: Analytics tracking disclosed in cookie policy

---

## Related Documentation

- `docs/UX_NAVIGATION_ANALYSIS.md` - Full navigation architecture analysis
- `frontend/src/services/analyticsService.ts` - Service implementation
- `frontend/src/components/common/Breadcrumb.tsx` - Enhanced breadcrumb component

---

## Success Criteria

**Definition of Success:**
- ✅ All navigation events tracked consistently
- ✅ No performance impact (< 5ms per event)
- ✅ Data informs at least 1 UX decision in first 60 days
- ✅ Zero privacy complaints related to tracking

**Definition of Failure:**
- ❌ Tracking breaks user experience
- ❌ Data is incomplete or unreliable
- ❌ No actionable insights after 60 days

---

**Status:** ✅ **READY FOR PRODUCTION**

All analytics tracking is implemented and ready to gather data post-launch. The system is non-invasive, performant, and provides the foundation for evidence-based UX decisions.
