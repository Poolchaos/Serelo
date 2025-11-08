# MVP Gap Analysis & Roadmap

**Date:** November 5, 2025
**Status:** Comprehensive Technical & Testing Assessment
**Project Phase:** Pre-MVP Launch

---

## 1. MVP-CRITICAL WORK

### Backend Core Gaps

#### Missing CRUD Operations
- **Project UPDATE endpoint** (`PUT /api/v1/projects/{id}`)
- **Source UPDATE endpoint** (`PUT /api/v1/sources/{id}`)

#### Payment Gateway Configuration
- Update Paystack live plan codes (FREE placeholder IDs)
- Configure webhook URL for production
- Convert ZAR pricing to USD ($23/$59/$125/$249)
- Update `billing.py` PLAN_DEFINITIONS with live credentials

#### OAuth Token Refresh
- Implement platform-specific token refresh in `oauth_service.py:444`

#### Admin Role Protection
- Replace TODO placeholders with actual role checks in `admin_bulk.py:31` and `incidents.py:39`

### Frontend Critical Gaps

#### Missing Routes
- `/legal/terms` → TermsOfServicePage
- `/legal/privacy` → PrivacyPolicyPage
- `/legal/cookies` → CookiePolicyPage

#### Missing UI Components
- Account deletion UI (backend API exists)
- Email verification flow (backend ready)
- ToS acceptance checkbox on registration

### Testing Gaps - High Priority

#### E2E Cross-Browser Failures
- **80% failure rate on Firefox, WebKit, mobile browsers**
- Replace `waitForTimeout()` with deterministic waits
- Fix auth flow timing issues in `auth.spec.ts` and `auth.ts`

#### Mobile Accessibility Violations
- Touch targets below 44x44px minimum (WCAG 2.1 AA)
- Interactive elements require minimum size

#### Missing E2E Coverage
- **Post generation journey** (ZERO tests for core product value)
- AI generation with mock responses
- Platform-specific character limits
- Error states (timeout, rate limit, quota)

#### Backend Test Fixes
- Magic Edit tests: 14/14 failing due to missing `await` keywords
- Fix OpenAI mock import paths
- Estimated fix time: 30 minutes

#### Frontend Component Tests
- Only 1 component test exists (`MagicEditToolbar.test.tsx`)
- No unit test framework configured (Playwright E2E only)

### Documentation Gaps

#### API Documentation
- Stripe price IDs in `billing.py:184,205,227,249`
- Downgrade warning email placeholder in `cancellation_enforcement_service.py:198`

### Infrastructure Requirements

#### Production Deployment
- HTTPS enforcement (docs ready, implementation pending)
- MongoDB encryption at rest
- S3/MinIO encryption at rest
- Let's Encrypt + HSTS configuration

#### Security Phase 2
- ClamAV antivirus scanning for file uploads

---

## 2. POST-MVP / CAN WAIT

### Feature Enhancements

#### Subscription Management
- Prorated billing for mid-cycle upgrades
- Schedule downgrade at period end (not immediate)
- Failed renewal retry logic (3 attempts over 7 days)
- Dunning management with payment update flow

#### Content Features
- Direct CMS integrations (WordPress, Shopify, Webflow)
- Multi-language i18n support
- WYSIWYG rich text editor
- AI image generation
- Multi-user approval workflows
- Custom voice training

#### Advanced Functionality
- Source pagination (currently no pagination on list endpoint)
- Originality checks (SimHash/Copyscape integration)
- URL validation microservice (async link checking)
- Advanced hyperlinking with bidirectional links
- Near-duplicate detection

### Testing Enhancements

#### Coverage Expansion
- Backend coverage target: 80%+ (current ~65%)
- Frontend coverage target: 80%+ (current ~70%)
- Additional E2E scenarios for edge cases

#### Quality System
- Load testing with Locust
- Performance benchmarks
- Regression test suite expansion

### User Experience

#### Account Management
- Password reset UI testing
- Profile enhancement features
- Advanced notification preferences

#### Billing & Payments
- Billing history frontend UI
- Invoice download functionality
- Multi-currency switching UI

### Compliance

#### Legal & Data
- Account deletion automation (90-day inactive user cleanup)
- Enhanced data retention policies
- GDPR Article 17 full compliance audit
- Acceptable Use Policy page

### Infrastructure

#### Scalability
- Redis backend for rate limiter (multi-instance support)
- Horizontal scaling configuration
- CDN optimization
- Database connection pooling tuning

#### Monitoring
- APM tool integration
- Custom metrics for bulk generation
- Enhanced alerting rules
- Log aggregation setup

### Social Publishing

#### Platform Integrations
- Complete OAuth testing for Facebook/LinkedIn/Twitter
- Publishing profile management enhancements
- Scheduled post retry logic
- Engagement analytics

---

## Priority Legend

**MVP-Critical:** Blocks production launch or breaks core functionality
**Post-MVP:** Enhances product but not required for initial release