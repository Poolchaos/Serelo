# Plan Gating & Feature Access Audit

**Generated**: 2026-02-17

---

## Plan Tiers

| Tier | Price (ZAR) | Price (USD) | Word Limit/mo | Max Post Length | Team Members | WordPress Sites | Custom Templates |
|---|---|---|---|---|---|---|---|
| FREE | R0 | $0 | 10,000 (lifetime) | 1,500 | 1 | 0 | 0 |
| STARTER | R999 | $49 | 75,000 | 3,000 | 1 | 5 | 5 |
| PRO | R2,999 | $149 | 300,000 | 5,000 | 5 | 20 | 25 |
| BUSINESS | R5,999 | $299 | 600,000 | 5,000 | 10 | 10 | 100 |
| AGENCY | R9,999 | $499 | 1,000,000 | 10,000 | 20 | Unlimited | 200 |
| ENTERPRISE | R19,999 | $999 | Unlimited | 20,000 | Unlimited | Unlimited | Unlimited |

---

## Paystack Plan Codes

| Plan | Code | Status |
|---|---|---|
| FREE | None | No billing |
| STARTER | `PLN_wji3yk722495nu4` | Active |
| PRO | `PLN_0204dphkwgu6umd` | Active |
| BUSINESS | `PLN_business_001` | Placeholder |
| AGENCY | `PLN_agency_001` | Placeholder |
| ENTERPRISE | None | Contact sales |

---

## Feature Access Matrix (FEATURE_PLANS)

| Feature | FREE | STARTER | PRO | BUSINESS | ENTERPRISE |
|---|---|---|---|---|---|
| SINGLE_POST_GENERATION | Y | Y | Y | Y | Y |
| CORE_SEO_METADATA | Y | Y | Y | Y | Y |
| BASIC_EXPORT | Y | Y | Y | Y | Y |
| VOICE_PRESETS | Y | Y | Y | Y | Y |
| CUSTOM_INSTRUCTIONS | Y | Y | Y | Y | Y |
| BULK_GENERATION | — | Y | Y | Y | Y |
| WORDPRESS_PUBLISHING | — | Y | Y | Y | Y |
| CUSTOM_TEMPLATES | — | Y | Y | Y | Y |
| POST_REGENERATION | — | Y | Y | Y | Y |
| ADVANCED_SEO_ANALYSIS | — | Y | Y | Y | Y |
| HTML_EXPORT | — | Y | Y | Y | Y |
| ZIP_EXPORT | — | Y | Y | Y | Y |
| INTERNAL_LINK_MANAGEMENT | — | Y | Y | Y | Y |
| TEAM_COLLABORATION | — | — | Y | Y | Y |
| ADVANCED_ANALYTICS | — | — | Y | Y | Y |
| WHITE_LABEL_EXPORTS | — | — | Y | Y | Y |
| INCREASED_RATE_LIMITS | — | — | Y | Y | Y |
| API_KEY_ACCESS | — | — | Y | Y | Y |
| PRIORITY_SUPPORT | — | — | Y | Y | Y |

Note: AGENCY is not listed in FEATURE_PLANS. It inherits ENTERPRISE-level access based on plan hierarchy checks.

---

## Bulk Generation Limits

| Plan | Max Posts per Batch |
|---|---|
| FREE | 0 |
| STARTER | 100 |
| PRO | 500 |
| BUSINESS | 1,000 |
| ENTERPRISE | Unlimited |

---

## Template Limits

| Plan | Max Custom Templates |
|---|---|
| FREE | 0 |
| STARTER | 5 |
| PRO | 25 |
| BUSINESS | 100 |
| AGENCY | 200 |
| ENTERPRISE | Unlimited |

---

## Rate Limits (Posts per Hour)

| Plan | Limit |
|---|---|
| FREE | 5 |
| STARTER | 20 |
| PRO | 50 |
| BUSINESS | 100 |
| ENTERPRISE | 200 |

---

## Voice Presets

### FREE (4 voices)

| Preset | Description |
|---|---|
| Professional | Formal, authoritative — enterprise/B2B |
| Casual | Conversational, friendly — consumer-facing |
| Witty | Playful humor, wordplay |
| Technical | Precise, detailed — expert audiences |

### STARTER+ (7 additional voices, 11 total)

| Preset | Description |
|---|---|
| Gen Z | Current slang, short sentences |
| Academic | Scholarly, citations, formal analysis |
| Corporate | Executive summary, data-driven |
| Storytelling | Narrative arc, emotional engagement |
| Humorous | Satire/comedy balanced with info |
| Inspirational | Empowering, aspirational |
| Conversational | Warm, chatting-over-coffee tone |

---

## LLM Providers

| Provider | Default Model | Role |
|---|---|---|
| OpenAI | gpt-4o-2024-05-13 | Primary |
| Anthropic | claude-3-5-sonnet-20241022 | Fallback 1 |
| Google | gemini-1.5-pro | Fallback 2 / long-context |

### Fallback Chain
`openai → anthropic → google` (configurable via `LLM_PROVIDER_FALLBACK_CHAIN`).

### Cost Optimization Modes (`LLM_COST_OPTIMIZATION_MODE`)

| Mode | Metadata (<500 tok) | Outline (500-5K) | Long (>50K) | General |
|---|---|---|---|---|
| disabled | Primary | Primary | Primary | Primary |
| balanced | OpenAI | OpenAI | Gemini | OpenAI |
| aggressive | Anthropic | Anthropic | Gemini | Anthropic |

Long context auto-switch: When input > 50K tokens, auto-selects Gemini regardless of mode (`LLM_USE_GEMINI_FOR_LONG_CONTEXT=true`).

### Pricing (per 1M tokens)

| Provider | Input | Output |
|---|---|---|
| OpenAI | $5.00 | $15.00 |
| Anthropic | $3.00 | $15.00 |
| Google | $1.25 | $7.00 |

---

## Export Formats

| Format | Extension | Plan | Notes |
|---|---|---|---|
| Markdown | .md | All | YAML frontmatter + Markdown body |
| HTML | .html | Starter+ | Styled HTML with SEO meta. PRO+ = white-label (no branding) |

ZIP_EXPORT gated as Starter+ but not implemented in export endpoint.

---

## Document Input Formats

| Format | Parser | Library |
|---|---|---|
| DOCX | _parse_docx | python-docx |
| PDF | _parse_pdf | pypdf (rejects image-only) |
| Markdown | _parse_markdown | chardet encoding detection |
| CSV | _parse_csv | pandas + chardet |

---

## Social Platforms

| Platform | OAuth Config | Publish | Status |
|---|---|---|---|
| Facebook | Full (v18.0 Graph API) | Y | Functional |
| LinkedIn | Full (v2 OAuth) | Y | Functional |
| Twitter | Enum + token refresh | — | No OAuth config |
| Instagram | Enum + token refresh (Meta Graph) | — | No OAuth config |

---

## Authentication Methods

| Method | Backend | Frontend |
|---|---|---|
| Email/password | Y | Y |
| Google OAuth | Y | Y |
| GitHub OAuth | Y | Y |
| Microsoft OAuth | Config exists | Callback route exists, not in OAuthProvider type |

---

## Email Types (19 transactional emails)

| Email | Trigger |
|---|---|
| Verification | Signup |
| Password reset | Forgot password |
| Email change notification | Email updated (sent to old address) |
| Organization invitation | Team invite (7-day expiry) |
| Subscription started | New subscription |
| Subscription renewal | Renewal processed |
| Payment failure | Payment failed |
| Downgrade scheduled | Downgrade queued |
| Downgrade confirmed | Downgrade executed |
| Downgrade warning | Before downgrade |
| Plan downgrade warning | Plan-specific warning |
| Downgrade cancellation | Downgrade cancelled |
| Subscription reactivation | Subscription reactivated |
| Cancellation confirmation | Post-downgrade enforcement |
| Inactive account warning | Inactivity detected |
| Account deletion scheduled | Deletion queued |
| Account deletion confirmed | Deletion executed |
| Fair use warning | Approaching fair-use limit |
| Fair use throttle | Throttled for fair-use violation |

SMTP: gmail.com:587, from `noreply@serelo.co.za`.

---

## Middleware Stack

| Middleware | Purpose |
|---|---|
| Rate limiting | Redis-backed (slowapi) with in-memory fallback |
| NoSQL injection protection | Blocks MongoDB operator injection in request params |
| Paystack webhook verification | HMAC signature validation |
| Request size limits | Max body size enforcement |
| Security headers | CSP, HSTS, X-Frame-Options, etc. |
| Sentry context | Attaches user/request context to error reports |
| Session activity tracking | Tracks last activity per session |
| CSRF protection | Double-submit cookie pattern |

---

## Celery Tasks

| Task | Queue | Purpose |
|---|---|---|
| Content generation | generation | 3-stage AI pipeline (outline → draft → SEO) |
| Social post generation | generation | Platform-specific content (LinkedIn/Facebook) |
| Document parsing | parsing | Parse uploaded DOCX/PDF/CSV/MD |
| Social publishing | generation | Publish to Facebook/LinkedIn |
| Link processing | generation | Process internal links |
| Link validation | generation | Validate URLs |
| Subscription downgrades | maintenance | Execute scheduled downgrades |
| Fair-use monitoring | maintenance | Check usage against fair-use policy |
| Inactive account cleanup | maintenance | Warn/delete inactive accounts |
| Account deletion | maintenance | GDPR-compliant data removal |
| Concurrency cleanup | maintenance | Clean stale job locks |
| OpenAI health check | maintenance | Verify OpenAI API availability |
