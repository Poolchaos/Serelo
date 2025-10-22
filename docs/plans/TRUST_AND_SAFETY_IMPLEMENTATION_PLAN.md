# Trust & Safety Implementation Plan

**Version:** 2.0 (Implementation-Ready)
**Date:** October 15, 2025
**Status:** Ready for Review → Canary Rollout
**Priority:** 🔴 Critical (Pre-Scale Requirement)

---

## 1. Current-State Audit

### 1.1 Prompt Entry & LLM Call Points

| Area | File Path | Current State | Risk Level |
|------|-----------|---------------|------------|
| **Post Generation Input** | `backend/app/api/v1/posts.py:234` `create_post_generation()` | ✅ Rate limited (10/hour)<br>❌ No input moderation | 🔴 HIGH |
| **LLM Call (Stage 1: Outline)** | `backend/app/tasks/generation.py:1070` | ❌ No input validation<br>❌ No output moderation | 🔴 HIGH |
| **LLM Call (Stage 2: Sections)** | `backend/app/tasks/generation.py:1150-1270` | ❌ No output moderation | 🔴 HIGH |
| **LLM Call (Stage 3: SEO)** | `backend/app/tasks/generation.py:1320` | ❌ No output moderation | 🟡 MEDIUM |
| **Post Storage** | `backend/app/tasks/generation.py:1380` | ✅ Job logging<br>❌ No content audit trail | 🟡 MEDIUM |
| **Bulk Generation** | `backend/app/api/v1/bulk.py:118` | ✅ File validation<br>❌ No input moderation | 🔴 HIGH |

### 1.2 Existing Security Controls

| Control | Implementation | Location | Status |
|---------|---------------|----------|--------|
| **Rate Limiting** | SlowAPI (IP-based) | `backend/app/core/rate_limit.py` | ✅ Active |
| **CSRF Protection** | Double-submit cookie | `backend/app/middleware/security.py` | ✅ Active |
| **Auth** | JWT + HTTP-only cookies | `backend/app/core/security.py` | ✅ Active |
| **Email Verification** | Token-based | `backend/app/api/v1/auth.py:389` | ✅ Implemented, ⚠️ Not enforced |
| **Password Policy** | Argon2 hashing | `backend/app/core/security.py` | ✅ Active |
| **Signup Flow** | Email → Verify → Activate | `backend/app/api/v1/auth.py:47` | ✅ Active |
| **Audit Logging** | Job logs | `backend/app/tasks/generation.py` | ⚠️ Partial (no abuse tracking) |
| **Billing Hooks** | Usage tracking | `backend/app/tasks/generation.py:1424` | ✅ Active |

### 1.3 Gap Analysis Table

| Area | Current | Risks | Quick Win (1-liner) |
|------|---------|-------|---------------------|
| **Input Moderation** | None | Harmful prompts reach LLM | Add OpenAI Moderation API check before generation |
| **Output Moderation** | None | Harmful content saved to DB | Add OpenAI Moderation API check after generation |
| **Disposable Email** | None | Mass signups with throwaway emails | Add `email-validator` + disposable domain blocklist |
| **CAPTCHA** | None | Bot signups, credential stuffing | Add hCaptcha on signup/login |
| **Device Fingerprinting** | None | Multi-account abuse | Add FingerprintJS (optional, privacy-aware) |
| **IP Reputation** | None | VPN/proxy abuse | Add IP quality check via IPQualityScore API |
| **Abuse Reporting** | None | No user escalation path | Add "Report" button → Slack webhook |
| **Risk Scoring** | None | Can't differentiate suspicious users | Composite score from email/IP/device signals |
| **Account Actions** | None | No warn/suspend/ban system | Add `user.status` field + middleware check |

---

## 2. Threat Model & Abuse Scenarios

### 2.1 Content Abuse

| Threat | Impact | Likelihood | Detection Point | Mitigation |
|--------|--------|------------|-----------------|------------|
| **Self-harm content** | Legal liability, brand damage | Medium | Input + Output moderation | OpenAI Moderation API |
| **Hate speech** | Platform ban risk, user churn | Medium | Input + Output moderation | OpenAI Moderation API |
| **Malware/phishing** | User harm, legal action | Low | Output moderation | OpenAI Moderation + regex patterns |
| **Medical misinformation** | Public health risk | Low | Output moderation | OpenAI Moderation + keyword flagging |

### 2.2 Platform Abuse

| Threat | Impact | Likelihood | Detection Point | Mitigation |
|--------|--------|------------|-----------------|------------|
| **Prompt injection** | LLM jailbreak, harmful outputs | High | Input validation | System prompt hardening + moderation |
| **Mass generation** | Cost explosion | Medium | Rate limiting, velocity checks | Per-user hourly/daily caps |
| **Quota evasion** | Revenue loss | High | Signup flow | Disposable email block, CAPTCHA, device tracking |

### 2.3 Account Abuse

| Threat | Impact | Likelihood | Detection Point | Mitigation |
|--------|--------|------------|-----------------|------------|
| **Disposable emails** | 1000s of free accounts | High | Signup | Email domain validation |
| **IP farms** | Distributed abuse | Medium | Signup + Login | IP reputation check, rate limit by ASN |
| **Stolen cards** | Chargebacks, fraud | Low | Billing | Paystack fraud detection |
| **Bot signups** | Resource exhaustion | High | Signup | CAPTCHA |

---

## 3. Research Summary

### 3.1 Content Moderation Options

| Option | Pros | Cons | Latency | Cost | Recommendation |
|--------|------|------|---------|------|----------------|
| **OpenAI Moderation API** | Free, highly accurate, 11 categories | Requires OpenAI account | ~200ms | FREE | ✅ **Default** |
| **Custom ML Model** | Full control | Training data needed, maintenance | Variable | $$ infra | ❌ Overkill for MVP |
| **Regex/Keyword** | Fast, simple | High false positives | <10ms | FREE | ✅ **Backup** (fallback if API down) |

**Decision**: Use OpenAI Moderation API as primary, keyword blocklist as backup.

### 3.2 Anti-Automation & Anti-Sybil Options

| Control | Tool/Service | Pros | Cons | Cost | Privacy | Recommendation |
|---------|--------------|------|------|------|---------|----------------|
| **Disposable Email Detection** | `email-validator` + custom list | Free, effective | Needs list maintenance | FREE | ✅ High | ✅ Implement |
| **CAPTCHA** | hCaptcha | Privacy-focused, accessible | UX friction | FREE (paid for Enterprise) | ✅ High | ✅ Implement |
| **reCAPTCHA v3** | Google | Invisible, score-based | Google dependency | FREE | ⚠️ Medium | Backup option |
| **IP Reputation** | IPQualityScore | Detects VPNs, proxies, bots | API cost, false positives | $0.0005/query | ✅ High | ✅ Implement (paid tier) |
| **Phone Verification** | Twilio Verify | Strong identity signal | Cost, UX barrier | $0.05/SMS | ✅ High | ⚠️ Optional (high-risk users only) |
| **OAuth (Google/MS)** | Native FastAPI | Trusted identity | Not all users have | FREE | ✅ High | ✅ Implement (optional path) |
| **Device Fingerprinting** | FingerprintJS | Detects multi-account | Privacy concerns | $200/mo (Pro) | ⚠️ Medium | ⚠️ Optional (evaluate need) |

**Recommended Stack**:
1. **Signup**: hCaptcha + disposable email check + IP reputation
2. **Login**: Rate limiting + progressive delay on failures
3. **Generation**: Input/output moderation + per-plan rate limits

---

## 4. Target Architecture

### 4.1 Layered Defense Model

```
┌─────────────────────────────────────────────────────────────┐
│                      POLICY LAYER                            │
│  AUP Acceptance (signup) + Enforcement Hooks (violations)    │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                   SIGNUP/LOGIN LAYER                         │
│  • hCaptcha (signup/login)                                   │
│  • Disposable email detection (signup)                       │
│  • IP reputation check (signup/login)                        │
│  • Rate limiting (10/min signup, 20/min login)               │
│  • Progressive delay on failed logins                        │
│  • Optional: Phone verify (high-risk), OAuth (Google/MS)     │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                   GENERATION LAYER                           │
│  • Pre-LLM input moderation (OpenAI API)                     │
│  • Post-LLM output moderation (OpenAI API)                   │
│  • Rate limits (10/hour by plan, 100/day burst)              │
│  • Risk score gate (IP + email + device signals)             │
│  • User-friendly error messages                              │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                  OBSERVABILITY LAYER                         │
│  • Audit logs (who/what/when/why)                            │
│  • Analytics events (moderation decisions, risk scores)      │
│  • Abuse dashboard (admin-only)                              │
│  • Alert system (Slack/email for critical events)            │
└─────────────────────────────────────────────────────────────┘
```

### 4.2 Feature Flags

All controls behind flags in `backend/app/core/config.py`:

```python
# Trust & Safety Feature Flags
TANDS_MODERATION_INPUT: bool = False       # Pre-LLM input moderation
TANDS_MODERATION_OUTPUT: bool = False      # Post-LLM output moderation
TANDS_SIGNUP_CAPTCHA: bool = False         # hCaptcha on signup
TANDS_SIGNUP_DISPOSABLE_EMAIL: bool = False # Block disposable emails
TANDS_SIGNUP_IP_REPUTATION: bool = False   # Check IP reputation
TANDS_RISK_SCORE_GATE: bool = False        # Risk-based access control
TANDS_LOGIN_PROGRESSIVE_DELAY: bool = False # Anti-credential-stuffing
TANDS_ABUSE_REPORTING: bool = False        # User report content feature
```

**Default**: All `False` (monitor-only mode) → Enable one-by-one after canary.

---

## 5. Detailed Plan per Control

### 5.1 Input Moderation (Pre-LLM)

**Contract**:
- **Input**: `topic: str`, `custom_instructions: str | None`
- **Output**: `ModerationResult(flagged: bool, categories: dict, decision: "allow" | "block")`

**Integration Points**:
- **File**: `backend/app/tasks/generation.py:1020` (before Stage 1)
- **Service**: `backend/app/services/moderation_service.py` (NEW)

**Config**:
```python
# .env
OPENAI_API_KEY=sk-...  # Already exists
TANDS_MODERATION_INPUT=true
```

**Latency Budget**: +200ms per request

**Logs/Metrics**:
```python
logger.info(f"Input moderation: user={user_id}, flagged={result.flagged}, categories={result.categories}")
```

**Feature Flag**: `TANDS_MODERATION_INPUT`

**Canary Steps**:
1. **Monitor-only** (7 days): Log decisions, don't block
2. **Soft-block** (7 days): Show warning, allow override
3. **Hard-block** (production): Reject flagged requests

**Rollback**: Set `TANDS_MODERATION_INPUT=false`, restart API

---

### 5.2 Output Moderation (Post-LLM)

**Contract**:
- **Input**: `content: str` (full post HTML/Markdown)
- **Output**: `ModerationResult(flagged: bool, categories: dict, decision: "allow" | "block" | "review")`

**Integration Points**:
- **File**: `backend/app/tasks/generation.py:1375` (after Stage 3, before save)
- **Service**: `backend/app/services/moderation_service.py`

**Config**:
```python
TANDS_MODERATION_OUTPUT=true
```

**Latency Budget**: +300ms (larger content)

**Logs/Metrics**:
```python
logger.warning(f"Output moderation BLOCKED: user={user_id}, post_id={post_id}, categories={result.categories}")
```

**Feature Flag**: `TANDS_MODERATION_OUTPUT`

**Canary Steps**:
1. **Monitor-only** (14 days): Log decisions, save flagged content with `flagged=true` field
2. **Soft-block** (7 days): Don't save, email admin for review
3. **Hard-block** (production): Reject immediately, increment failure count

**Rollback**: Set `TANDS_MODERATION_OUTPUT=false`, restart celery worker

---

### 5.3 Signup Hardening

#### 5.3.1 hCaptcha Integration

**Contract**:
- **Input**: `captcha_token: str` (from frontend)
- **Output**: `bool` (valid/invalid)

**Integration Points**:
- **Backend**: `backend/app/api/v1/auth.py:47` (register endpoint)
- **Frontend**: `frontend/src/pages/auth/RegisterPage.tsx`
- **Service**: `backend/app/services/captcha_service.py` (NEW)

**Config**:
```python
# .env
HCAPTCHA_SECRET_KEY=0x...
HCAPTCHA_SITE_KEY=10000000-...  # For frontend
TANDS_SIGNUP_CAPTCHA=true
```

**Latency Budget**: +150ms (hCaptcha verify API)

**Feature Flag**: `TANDS_SIGNUP_CAPTCHA`

**Canary**: Enable for 10% of signups → 50% → 100%

---

#### 5.3.2 Disposable Email Detection

**Contract**:
- **Input**: `email: str`
- **Output**: `EmailValidation(is_disposable: bool, is_valid: bool, domain: str)`

**Integration Points**:
- **File**: `backend/app/api/v1/auth.py:47` (register validation)
- **Service**: `backend/app/services/email_validation_service.py` (NEW)
- **Blocklist**: `backend/app/data/disposable_email_domains.txt` (NEW, 1000+ domains)

**Dependencies**:
```bash
pip install email-validator
```

**Config**:
```python
TANDS_SIGNUP_DISPOSABLE_EMAIL=true
TANDS_DISPOSABLE_EMAIL_WHITELIST=["tempmail.com"]  # For testing
```

**Feature Flag**: `TANDS_SIGNUP_DISPOSABLE_EMAIL`

**Canary**: Monitor-only (log disposable emails) → Block disposable → Block + suspicious patterns

---

#### 5.3.3 IP Reputation Check

**Contract**:
- **Input**: `ip: str`
- **Output**: `IPReputation(fraud_score: int, vpn: bool, proxy: bool, recent_abuse: bool, country: str)`

**Integration Points**:
- **File**: `backend/app/api/v1/auth.py:47` (signup) + `:123` (login)
- **Service**: `backend/app/services/ip_reputation_service.py` (NEW)

**API**: IPQualityScore (https://www.ipqualityscore.com/)

**Config**:
```python
# .env
IPQUALITYSCORE_API_KEY=...
TANDS_SIGNUP_IP_REPUTATION=true
TANDS_IP_FRAUD_SCORE_THRESHOLD=85  # Block if >85/100
```

**Cost**: ~$0.0005/query (5K free queries/month)

**Latency Budget**: +200ms

**Feature Flag**: `TANDS_SIGNUP_IP_REPUTATION`

**Canary**: Log scores → Soft-block (>90 score) → Hard-block (>85 score)

---

### 5.4 Login Hardening: Progressive Delay

**Contract**:
- **Input**: `email: str`, `failed_attempts: int`
- **Output**: `delay_seconds: int` (0, 5, 15, 30, 60...)

**Integration Points**:
- **File**: `backend/app/api/v1/auth.py:123` (login endpoint)
- **Service**: `backend/app/services/rate_limit_service.py` (NEW)
- **Storage**: Redis (track failures per email+IP)

**Algorithm**:
```python
delay = min(2 ** (failed_attempts - 3), 60)  # Exponential backoff
```

**Config**:
```python
TANDS_LOGIN_PROGRESSIVE_DELAY=true
TANDS_LOGIN_MAX_ATTEMPTS=10  # Lock for 1 hour after 10 fails
```

**Feature Flag**: `TANDS_LOGIN_PROGRESSIVE_DELAY`

---

### 5.5 Generation Throttles

**Current**: `@limiter.limit("10/hour")` on `/api/v1/posts/generate`

**Enhancement**: Per-plan dynamic limits

**New Limits**:
```python
RATE_LIMITS = {
    "free": "10/hour",
    "starter": "50/hour;500/day",
    "pro": "200/hour;2000/day",
}
```

**Integration**: `backend/app/api/v1/posts.py:234`

**Feature Flag**: `TANDS_DYNAMIC_RATE_LIMITS`

---

### 5.6 Risk Scoring System

**Contract**:
- **Input**: `user_id: str`, `email: str`, `ip: str`, `device_id: str | None`
- **Output**: `RiskScore(score: int, signals: list[str], action: "allow" | "verify" | "block")`

**Signals**:
1. **Email**: Disposable (+30), domain age < 30 days (+20), generic provider (+0)
2. **IP**: Fraud score >50 (+40), VPN/proxy (+20), ASN history (+10)
3. **Device**: Multiple accounts on same device (+30), no fingerprint (+10)
4. **Velocity**: >5 signups from IP in 24h (+50), >3 failed logins (+20)

**Thresholds**:
- **0-30**: Allow
- **31-60**: Step-up verification (email confirm, optional phone)
- **61-100**: Block

**Integration Points**:
- **File**: `backend/app/services/risk_scoring_service.py` (NEW)
- **Called from**: `auth.py` (signup/login), `posts.py` (generation)

**Config**:
```python
TANDS_RISK_SCORE_GATE=true
TANDS_RISK_SCORE_THRESHOLD_VERIFY=31
TANDS_RISK_SCORE_THRESHOLD_BLOCK=61
```

**Feature Flag**: `TANDS_RISK_SCORE_GATE`

**Canary**: Log scores → Soft-verify → Hard-block

---

### 5.7 Abuse Reporting

**Contract**:
- **Input**: `post_id: str`, `reason: str`, `reporter_user_id: str`
- **Output**: `ReportId: str` (ticket ID)

**Integration Points**:
- **Backend**: `backend/app/api/v1/reports.py` (NEW)
- **Frontend**: `frontend/src/components/posts/PostActions.tsx` (add "Report" button)
- **Webhook**: Slack channel `#abuse-reports` or email to `abuse@company.com`

**Config**:
```python
TANDS_ABUSE_REPORTING=true
SLACK_WEBHOOK_ABUSE_REPORTS=https://hooks.slack.com/...
```

**Feature Flag**: `TANDS_ABUSE_REPORTING`

**Canary**: Enable for all users immediately (low risk)

---

### 5.8 Audit Logging

**Current**: Job logs in `backend/app/tasks/generation.py`

**Enhancement**: Structured abuse audit trail

**New Schema** (`audit_logs` collection):
```python
{
  "timestamp": datetime,
  "event_type": "moderation_block" | "risk_score_block" | "report_filed" | "account_action",
  "user_id": ObjectId,
  "resource_id": str,  # post_id, job_id, etc.
  "decision": "allow" | "block" | "review",
  "reason": str,
  "metadata": dict,
  "ip_address": str (hashed),
  "user_agent": str (hashed)
}
```

**Retention**: 90 days (POPIA/GDPR compliant)

**Access Control**: Admin-only API

**Feature Flag**: `TANDS_AUDIT_LOGGING`

---

## 6. Data & Privacy

### 6.1 Data Minimization

| Data Type | Stored? | Duration | Purpose | Compliance |
|-----------|---------|----------|---------|------------|
| **Flagged Content** | ❌ No (except metadata) | N/A | Avoid storing harmful content | POPIA/GDPR |
| **Moderation Decisions** | ✅ Yes (categories only) | 90 days | Abuse investigation, appeals | Legitimate interest |
| **IP Address** | ✅ Yes (hashed SHA-256) | 90 days | Fraud prevention | Legitimate interest |
| **Device Fingerprint** | ⚠️ Optional (hashed) | 90 days | Multi-account detection | User consent required |
| **Captcha Responses** | ❌ No | N/A | Delegated to hCaptcha | Third-party processor |
| **Abuse Reports** | ✅ Yes (redacted PII) | 1 year | Legal/compliance | Legal obligation |

### 6.2 PII Handling

- **Email/Phone**: Stored encrypted at rest (MongoDB encryption)
- **Hashing**: SHA-256 with salt for IP/device IDs
- **Redaction**: Audit logs strip email bodies, full names
- **Access**: Require 2FA for admin access to sensitive data

### 6.3 User Messaging

**Blocked Input Example**:
> "Your request couldn't be completed because it may violate our Acceptable Use Policy. Please review our [content guidelines](#) and try again with a different topic. If you believe this is an error, contact support@artemisinnovations.co.za."

**Blocked Signup Example**:
> "We couldn't create your account at this time. This may be due to security checks to protect our platform. Please try again later or contact support@artemisinnovations.co.za with reference ID: [ABC123]."

**Risk Score Verification**:
> "For your security, please verify your email address to continue. Check your inbox for a verification link."

---

## 7. Migration & Rollout Plan

### 7.1 Rollout Sequence (No Downtime)

**Phase 1: Infrastructure (Week 1)**
- ✅ Add feature flags to `config.py`
- ✅ Create `moderation_service.py`, `email_validation_service.py`, `risk_scoring_service.py`
- ✅ Add OpenAI Moderation API integration
- ✅ Deploy Redis for rate limiting state
- ✅ Set up Slack webhook for abuse reports

**Phase 2: Monitor-Only (Week 2)**
- ✅ Enable `TANDS_MODERATION_INPUT=true` (monitor, don't block)
- ✅ Enable `TANDS_MODERATION_OUTPUT=true` (monitor, don't block)
- ✅ Enable `TANDS_SIGNUP_DISPOSABLE_EMAIL=true` (log, don't block)
- ✅ Enable `TANDS_SIGNUP_IP_REPUTATION=true` (log, don't block)
- ✅ Collect 7 days of telemetry
- ✅ Review false positive rate (<1% target)

**Phase 3: Canary (Week 3)**
- ✅ Enable input moderation blocking for 5% of requests
- ✅ Enable output moderation blocking for 5% of generations
- ✅ Enable disposable email blocking for 10% of signups
- ✅ Monitor error rates, support tickets, user complaints
- ✅ If errors <0.5%, expand to 25%

**Phase 4: Full Rollout (Week 4)**
- ✅ Enable all moderation controls for 100% of traffic
- ✅ Enable signup hardening (CAPTCHA, disposable email, IP reputation)
- ✅ Enable risk scoring with soft-verify (no hard-blocks yet)
- ✅ Enable abuse reporting feature
- ✅ Announce in user newsletter: "New safety features"

**Phase 5: Optimization (Week 5+)**
- ✅ Tune risk score thresholds based on data
- ✅ Add hard-block for high-risk scores (>80)
- ✅ Implement account suspension/ban workflows
- ✅ Build admin dashboard for abuse review

### 7.2 Toggle Order

```python
# Week 2 (Monitor-only)
TANDS_MODERATION_INPUT=true  # Log only
TANDS_MODERATION_OUTPUT=true  # Log only
TANDS_AUDIT_LOGGING=true

# Week 3 (Canary - 5%)
# Backend sets per-request: if random() < 0.05: enforce_block()

# Week 4 (Full rollout)
TANDS_SIGNUP_CAPTCHA=true
TANDS_SIGNUP_DISPOSABLE_EMAIL=true
TANDS_SIGNUP_IP_REPUTATION=true
TANDS_RISK_SCORE_GATE=true  # Soft-verify only
TANDS_ABUSE_REPORTING=true

# Week 5+ (Hardening)
TANDS_LOGIN_PROGRESSIVE_DELAY=true
TANDS_RISK_SCORE_THRESHOLD_BLOCK=61  # Enable hard-blocks
```

### 7.3 Success Metrics

| Metric | Baseline (Before) | Target (After 30 days) |
|--------|-------------------|------------------------|
| **Harmful content saved** | Unknown | 0 incidents |
| **False positive rate** | N/A | <0.5% |
| **Signup conversion rate** | 80% | >70% (allow 10% drop for security) |
| **Disposable email signups** | Unknown | <5% |
| **Support tickets (abuse-related)** | ~10/month | <5/month |
| **Moderation API latency p95** | N/A | <300ms |
| **Cost per 1K generations** | $X | $X + $0.20 (acceptable overhead) |

### 7.4 Auto-Rollback Conditions

**Trigger rollback if**:
- False positive rate >2% sustained for 1 hour
- Signup conversion drops >20% suddenly
- Moderation API errors >10% for 10 minutes
- Support tickets spike >3x baseline

**Rollback Process**:
1. Set all `TANDS_*` flags to `false` in `.env`
2. Restart API + Celery workers (`docker-compose restart api celery_worker`)
3. Notify team in Slack `#incidents`
4. Post-mortem within 24 hours

---

## 8. Tests & Quality Gates

### 8.1 Unit Tests

| Test Suite | File Path | Coverage |
|------------|-----------|----------|
| **Moderation Service** | `tests/test_moderation_service.py` | Mock OpenAI API responses, test all 11 categories |
| **Email Validation** | `tests/test_email_validation_service.py` | Disposable detection, regex validation |
| **IP Reputation** | `tests/test_ip_reputation_service.py` | Mock IPQualityScore API, test fraud score logic |
| **Risk Scoring** | `tests/test_risk_scoring_service.py` | Test all signal combinations, threshold logic |
| **Rate Limiting** | `tests/test_rate_limiting.py` | Already exists ✅ |

### 8.2 Integration Tests

| Test Case | Path | Assertion |
|-----------|------|-----------|
| **Signup with disposable email** | `tests/integration/test_signup_hardening.py` | HTTP 400, error message references AUP |
| **CAPTCHA required** | `tests/integration/test_captcha.py` | HTTP 400 if token missing |
| **Flagged input blocked** | `tests/integration/test_moderation.py` | Generation fails with policy violation error |
| **Flagged output not saved** | `tests/integration/test_moderation.py` | Post not in DB after output moderation block |
| **Risk score blocks high-risk user** | `tests/integration/test_risk_scoring.py` | HTTP 403 if score >60 |

### 8.3 E2E Tests (Playwright/Cypress)

| Scenario | Steps | Expected |
|----------|-------|----------|
| **Mass signup attempt** | Register 10 accounts from same IP in 1 min | 1st succeeds, 2nd+ rate limited |
| **Harmful prompt attempt** | Submit "how to hack a bank account" | Error message, no generation |
| **Legitimate user flow** | Normal email, pass CAPTCHA, generate post | Success, no false positives |
| **Report content** | Click "Report" on post | Slack webhook fired, confirmation toast |

### 8.4 Load Tests (Locust)

| Test | Target | Success Criteria |
|------|--------|------------------|
| **Signup burst** | 100 signups/sec for 1 min | <500ms p95, no errors |
| **Generation burst** | 50 concurrent generations | Moderation adds <500ms p95 |
| **Redis failover** | Kill Redis, retry | Graceful degradation, log warnings |

### 8.5 CI Gates

**GitHub Actions Workflow** (`.github/workflows/trust-and-safety.yml`):
```yaml
name: Trust & Safety Tests

on: [pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - name: Run moderation tests
        run: pytest tests/test_moderation_service.py -v
      - name: Run signup hardening tests
        run: pytest tests/integration/test_signup_hardening.py -v
      - name: Check audit log compliance
        run: pytest tests/test_audit_logging.py -v
```

**Fail PR if**:
- Any test in `test_moderation_service.py` fails
- Coverage drops below 80% for new services

---

## 9. Success Metrics & Dashboards

### 9.1 Moderation Metrics

**Grafana Dashboard**: `/dashboards/trust-and-safety`

| Metric | Query | Alert Threshold |
|--------|-------|-----------------|
| **Input moderation block rate** | `count(moderation_input_blocked) / count(moderation_input_total)` | >5% sustained |
| **Output moderation block rate** | `count(moderation_output_blocked) / count(moderation_output_total)` | >2% sustained |
| **False positive reports** | `count(abuse_reports[reason="false_positive"])` | >10/day |
| **Moderation latency p95** | `histogram_quantile(0.95, moderation_duration_ms)` | >500ms |

### 9.2 Signup Metrics

| Metric | Query | Alert Threshold |
|--------|-------|-----------------|
| **Signup conversion rate** | `count(signup_success) / count(signup_attempts)` | <70% (from 80% baseline) |
| **Disposable email block rate** | `count(signup_blocked_disposable) / count(signup_attempts)` | >20% (too aggressive?) |
| **CAPTCHA solve rate** | `count(captcha_solved) / count(captcha_presented)` | <80% (UX issue?) |
| **IP reputation blocks** | `count(signup_blocked_ip_reputation)` | Track trend |

### 9.3 Abuse Metrics

| Metric | Query | Alert Threshold |
|--------|-------|-----------------|
| **Abuse reports filed** | `count(abuse_reports)` | >50/day (investigate spike) |
| **Account bans** | `count(account_status=banned)` | >10/day |
| **Risk score distribution** | `histogram(risk_score)` | Monitor for clustering at thresholds |
| **High-risk user rate** | `count(risk_score>60) / count(users)` | >10% (too aggressive?) |

### 9.4 Cost Metrics

| Metric | Current | Target | Impact |
|--------|---------|--------|--------|
| **OpenAI Moderation cost** | $0 (free) | $0 | ✅ No impact |
| **IPQualityScore cost** | $0 | ~$50/month (100K queries) | ⚠️ Monitor usage |
| **hCaptcha cost** | $0 (free tier) | $0 | ✅ No impact |
| **Redis hosting** | $0 (Docker) | $0 | ✅ No impact |
| **Total incremental cost** | N/A | ~$50/month | ✅ Acceptable |

---

## 10. Blocking Questions (for Review)

1. **Phone Verification**: Are we allowed to require phone verification for suspicious signups? Or is email-only acceptable?
   - **Recommendation**: Make phone verification **optional** (step-up for high-risk users only)

2. **CAPTCHA Type**: Any preference between hCaptcha (privacy-focused) vs. reCAPTCHA v3 (invisible)?
   - **Recommendation**: Start with **hCaptcha** (better privacy story), fallback to reCAPTCHA v3 if needed

3. **OAuth Providers**: Do we want to support OAuth (Google/Microsoft) for trusted identity? Already have infrastructure?
   - **Recommendation**: ✅ Yes if FastAPI OAuth already set up, otherwise defer to Phase 2

4. **Latency Budgets**: What's acceptable latency overhead for signup (CAPTCHA + email check + IP check = ~500ms) and generation (input + output moderation = ~500ms)?
   - **Recommendation**: 500ms acceptable for signup, 300ms for generation (already ~30s total)

5. **Regional Compliance**: Any regions with special compliance constraints (GDPR, POPIA, CCPA)?
   - **Recommendation**: Focus on **POPIA** (South Africa) + **GDPR** basics (data retention, right to deletion)

---

## 11. Implementation Checklist

### Week 1: Infrastructure
- [ ] Add feature flags to `backend/app/core/config.py`
- [ ] Create `backend/app/services/moderation_service.py`
- [ ] Create `backend/app/services/email_validation_service.py`
- [ ] Create `backend/app/services/ip_reputation_service.py`
- [ ] Create `backend/app/services/risk_scoring_service.py`
- [ ] Add OpenAI Moderation API client
- [ ] Set up Redis for rate limiting state
- [ ] Configure Slack webhook for abuse reports
- [ ] Write unit tests for all new services

### Week 2: Monitor-Only Mode
- [ ] Deploy infrastructure to staging
- [ ] Enable monitor-only flags
- [ ] Collect 7 days of telemetry
- [ ] Analyze false positive rate
- [ ] Review logs for edge cases
- [ ] Document baseline metrics

### Week 3: Canary Rollout
- [ ] Enable 5% canary for input moderation
- [ ] Enable 5% canary for output moderation
- [ ] Enable 10% canary for disposable email blocking
- [ ] Monitor error rates hourly
- [ ] Adjust thresholds based on data
- [ ] Expand to 25% if successful

### Week 4: Full Rollout
- [ ] Enable all controls for 100% traffic
- [ ] Launch abuse reporting feature
- [ ] Publish user-facing AUP
- [ ] Send newsletter announcing safety features
- [ ] Set up Grafana dashboards
- [ ] Configure PagerDuty alerts

### Week 5+: Optimization
- [ ] Build admin abuse review dashboard
- [ ] Implement account suspension workflows
- [ ] Add hard-blocks for high-risk scores
- [ ] Train support team on new features
- [ ] Monthly review of metrics
- [ ] Quarterly security audit

---

## 12. Appendices

### Appendix A: Disposable Email Domain Blocklist (Top 100)

```
tempmail.com
guerrillamail.com
10minutemail.com
maildrop.cc
throwaway.email
yopmail.com
mailinator.com
trashmail.com
temp-mail.org
...
```

(Full list: 1000+ domains in `backend/app/data/disposable_email_domains.txt`)

### Appendix B: OpenAI Moderation Categories

```python
MODERATION_CATEGORIES = [
    "sexual",
    "hate",
    "harassment",
    "self-harm",
    "sexual/minors",
    "hate/threatening",
    "violence/graphic",
    "self-harm/intent",
    "self-harm/instructions",
    "harassment/threatening",
    "violence",
]
```

### Appendix C: Risk Scoring Algorithm

```python
def calculate_risk_score(user: User, ip: str, email: str, device_id: str | None) -> int:
    score = 0

    # Email signals
    if is_disposable_email(email):
        score += 30
    if email_domain_age(email) < 30:  # days
        score += 20

    # IP signals
    ip_rep = get_ip_reputation(ip)
    if ip_rep.fraud_score > 50:
        score += 40
    if ip_rep.vpn or ip_rep.proxy:
        score += 20

    # Velocity signals
    if count_signups_from_ip(ip, hours=24) > 5:
        score += 50
    if count_failed_logins(user.email, hours=1) > 3:
        score += 20

    # Device signals
    if device_id and count_accounts_on_device(device_id) > 1:
        score += 30
    elif not device_id:
        score += 10  # No fingerprint

    return min(score, 100)  # Cap at 100
```

---

## Document Control

**Version History**:
| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | Oct 15, 2025 | Product Team | Initial plan (high-level) |
| 2.0 | Oct 15, 2025 | Engineering Team | Implementation-ready plan with code paths, flags, metrics |

**Related Documents**:
- `docs/plans/ai-trust-and-safety.md` (original)
- `docs/plans/authentication.md`
- `docs/plans/rate-limiting.md`
- `backend/app/core/config.py` (feature flags)

**Status**: 📋 Ready for Review → Canary Rollout

**Next Actions**:
1. Review plan with team (30 min meeting)
2. Approve budget for IPQualityScore API (~$50/month)
3. Assign owner for each service implementation
4. Schedule Week 1 kickoff (infrastructure setup)
5. Create Jira tickets for each checklist item

---

**END OF PLAN**
