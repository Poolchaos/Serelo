# Security Remediation Tracker

**Audit Date:** 2025-07-22
**Remediation Start:** 2026-02-19
**Total Findings:** 31

## Findings

| ID | Severity | Description | Branch | Exploit Test Status | Status |
|---|---|---|---|---|---|
| RT-01 | CRITICAL | Source content (parsedText) injected RAW into LLM context — no prompt injection scan | `security/fix-RT-01` | 6/6 pass | [x] |
| RT-02 | CRITICAL | IDOR in Advanced RAG vectorize endpoint — no ownership check | `security/fix-RT-02` | 3/3 pass | [x] |
| RT-03 | CRITICAL | No consent withdrawal mechanism — GDPR Art. 7(3) / POPIA s. 11(2)(b) | `security/fix-RT-03` | 3/3 pass | [x] |
| RT-04 | HIGH | SSRF in link validation — HTTP GET to arbitrary URLs with no private IP filtering | `security/fix-RT-04` | 3/3 pass | [x] |
| RT-05 | HIGH | Test router exposed in production — routes registered unconditionally | `security/fix-RT-05` | 2/2 pass | [x] |
| RT-06 | HIGH | RAG search has no user isolation — searches ALL parsed documents | `security/fix-RT-02` | 3/3 pass | [x] |
| RT-07 | HIGH | Knowledge graph shared globally — no user scoping | `security/fix-RT-07` | 3/3 pass | [x] |
| RT-08 | HIGH | RAG global stats exposed to all authenticated users | `security/fix-RT-02` | 3/3 pass | [x] |
| RT-09 | HIGH | Account deletion misses 6+ collections (org members, invitations, orgs, publishing profiles, internal links, clients) | `security/fix-RT-09` | 2/2 pass | [x] |
| RT-10 | HIGH | No data export/portability endpoint — GDPR Art. 20 / POPIA s. 23 | `security/fix-RT-10` | 2/2 pass | [x] |
| RT-11 | HIGH | OAuth users bypass terms acceptance | `security/fix-RT-11` | 2/2 pass | [x] |
| RT-12 | HIGH | Audit logs not tamper-resistant — plain MongoDB inserts | `security/fix-RT-12` | 3/3 pass | [x] |
| RT-13 | MEDIUM | PII sent to LLM providers without per-provider consent | `security/fix-RT-13` | | [ ] |
| RT-14 | MEDIUM | System prompt leakage — weak output validation, safe template unused | `security/fix-RT-14` | | [ ] |
| RT-15 | MEDIUM | Google Gemini merges system into user message — no structural boundary | `security/fix-RT-15` | | [ ] |
| RT-16 | MEDIUM | Content moderation defaults disabled — opt-in, fail-open | `security/fix-RT-16` | | [ ] |
| RT-17 | MEDIUM | Prompt injection filter encoding bypass — detection runs before decoding | `security/fix-RT-17` | | [ ] |
| RT-18 | MEDIUM | S3 key exposed in SourceResponse API schema | `security/fix-RT-18` | | [ ] |
| RT-19 | MEDIUM | System health endpoint not admin-gated | `security/fix-RT-19` | | [ ] |
| RT-20 | MEDIUM | Containers run as root — no USER directive in Dockerfile | `security/fix-RT-20` | | [ ] |
| RT-21 | MEDIUM | S3 credentials default to minioadmin | `security/fix-RT-21` | | [ ] |
| RT-22 | MEDIUM | CSRF cookie secure=False hardcoded — not environment-conditional | `security/fix-RT-22` | | [ ] |
| RT-23 | MEDIUM | CSRF/JWT secret hardcoded fallback — "your-secret-key-here" | `security/fix-RT-23` | | [ ] |
| RT-24 | MEDIUM | PII (full email) logged plaintext in 4 locations | `security/fix-RT-24` | | [ ] |
| RT-25 | MEDIUM | Source deletion not audit-logged | `security/fix-RT-25` | | [ ] |
| RT-26 | MEDIUM | No data retention enforcement — posts/sources have no TTL | `security/fix-RT-26` | | [ ] |
| RT-27 | MEDIUM | Two fragmented audit systems — org service has separate audit_logs | `security/fix-RT-27` | | [ ] |
| RT-28 | LOW | Post re-fetch without userId filter (TOCTOU) | `security/fix-RT-28` | | [ ] |
| RT-29 | LOW | No MinIO bucket policy configured | `security/fix-RT-29` | | [ ] |
| RT-30 | LOW | Redis URL with password logged to stdout | `security/fix-RT-30` | | [ ] |
| RT-31 | LOW | IP addresses stored un-redacted in audit logs | `security/fix-RT-31` | | [ ] |
