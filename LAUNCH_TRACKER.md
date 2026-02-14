# Serelo Launch Tracker

> Updated: Feb 11, 2026 | ✅ Done | ⚠️ Partial | ❌ Not done | 🔧 Needs fix

---

## Outstanding Work

### Backend Domain Migration — ✅ DONE (commit d066533)

~~All `artemisinnovations.co.za` refs updated to `serelo.co.za` in 7 files, 19 occurrences.~~

### OAuth Consoles — ✅ DONE

~~Google Cloud Console + GitHub OAuth App — both updated to `https://app.serelo.co.za/auth/*/callback`~~

### Paystack

- ⚠️ Currently deployed with TEST keys (`pk_test_*`)
- ⏳ Compliance 5/5 submitted — **awaiting Paystack review** (24-48h)
- ❌ Jenkins credentials need LIVE keys once approved

### Sentry

- ✅ Code: fully implemented backend + frontend
- ❌ Not wired: no `SENTRY_DSN` in Jenkinsfile, docker-compose, or Jenkins credentials
- Silently disabled in production

### PostHog

- ✅ Code: fully implemented backend + frontend
- ❌ Not wired: no `POSTHOG_*` in Jenkinsfile or Jenkins credentials
- Silently disabled in production

### Database

- ❌ Run `seed_plans.py` against prod (NOT `seed_test_data.py` which creates `password123` users)
- ❌ MongoDB backup cron — script exists at `backend/scripts/backup/mongodb_backup.py`, not scheduled

### DNS

- ⚠️ SPF exists (registrar default)
- ❌ DKIM not configured
- ❌ DMARC not configured
- Impact: emails from `@serelo.co.za` may land in spam

### Monitoring

- ❌ UptimeRobot not configured
- ❌ Prometheus/Grafana not deployed

### CI/CD

- ❌ Last API build FAILED
- ⚠️ Jenkinsfile seeds with `seed_test_data.py` instead of `seed_plans.py`
- ❌ Need successful deploy of both API + Web with new domain env vars

### Deployment State (last SSH check)

- API: `FRONTEND_URL` = old domain, `PAYSTACK` = test keys, no `ENVIRONMENT=production`
- Web: marked `unhealthy`, stale build with old domain in `dist/`
- Celery: running with old env vars

### Marketing / External

- ❌ `serelo.co.za` root domain — no WordPress site (not a launch blocker)
- ❌ No mailboxes for `support@`, `billing@`, etc. (need at least forwarding)

---

## Priority Action List

### Critical (Launch Blockers)

1. ~~Fix backend domain migration~~ ✅
2. ~~Update Google OAuth console redirect URI~~ ✅ (new project "Serelo", client created, Jenkins secrets updated)
3. ~~Update GitHub OAuth app redirect URI~~ ✅
4. ~~Switch Paystack Jenkins credentials to LIVE keys~~ ⏳ awaiting Paystack review
5. Seed production plans via `seed_plans.py`
6. ~~Set up email forwarding (ImprovMX free tier)~~ ✅
7. Fix Jenkins API build failure
8. Successful Jenkins deploy — both API and Web

### Important (Should Have)

9. Wire Sentry DSN into Jenkins + Jenkinsfile
10. Set up MongoDB backup cron on server
11. Set up UptimeRobot (free tier)
12. DKIM/DMARC DNS records

### Post-Launch

13. Wire PostHog into deployment
14. Deploy Prometheus/Grafana
15. Add Paystack live-key guard in production mode
16. Fix Jenkinsfile seed stage → `seed_plans.py`
17. ~~WordPress landing page on root domain~~ ✅ (Astra theme, RankMath SEO, LiteSpeed Cache, hero/features/pricing/contact sections)
18. Remove old `artemisinnovations` nginx config
19. Upgrade Jenkins to Java 21 (Java 17 EOL: March 2026)
20. ~~Add Serelo logo~~ ✅ (commit 5c3dcf1 — favicons, PWA manifest, OG tags, header logo)

---

## WordPress Landing Page Recipe

### 1. Install Plugins (3 only)
- [x] **Astra** theme → Appearance → Themes → Install → Activate
- [x] **RankMath SEO** → Plugins → Add New → Install → Activate → Run setup wizard
- [x] **LiteSpeed Cache** (or WP Super Cache) → Install → Activate
- [x] **WPForms Lite** → Install → Activate

### 2. RankMath Setup Wizard
- [x] Site type: **Software Company**
- [x] Homepage title: `Serelo — AI Content Generator for South African Businesses`
- [x] Homepage meta: `Generate blog posts and LinkedIn content with AI. Auto-publish to WordPress. Pay in Rands. Start free.`
- [x] Enable sitemap
- [x] Submit sitemap to Google Search Console (`serelo.co.za` property, verify via DNS TXT)

### 3. Build Home Page (1 page only)
- [x] Pages → Add New → Title: "Home"
- [x] Settings → Reading → Static page → select "Home"
- [x] **Hero:** "Write Less. Publish More." + subline + CTA button → `https://app.serelo.co.za/register`
- [x] **How It Works:** 3 steps (describe topic → AI writes → one-click publish)
- [x] **Why Serelo:** Rands, POPIA, free tier, fast
- [x] **Pricing:** Free / Starter R999 / Pro R2,999 / Business R5,999
- [x] **Contact:** WPForms embed + WhatsApp link
- [x] **Footer:** © 2026 Serelo | Privacy | Terms (link to app.serelo.co.za/privacy + /terms)

### 4. Final Checks
- [x] View site on mobile — make sure it's clean
- [x] Verify SSL is working (`https://serelo.co.za`)
- [x] Test CTA buttons link to `app.serelo.co.za`
- [x] Reply to Paystack that site is live

---

## Email Forwarding Setup (ImprovMX — Free)

**Service**: [ImprovMX](https://improvmx.com) — free tier: 25 aliases, forward to 1 inbox
**Alternative**: [ForwardEmail.net](https://forwardemail.net) — free, open source, unlimited aliases

### Aliases needed

| Alias | Forwards to |
|-------|-------------|
| `support@serelo.co.za` | `phillipjuanvanderberg@gmail.com` |
| `billing@serelo.co.za` | `phillipjuanvanderberg@gmail.com` |
| `security@serelo.co.za` | `phillipjuanvanderberg@gmail.com` |
| `privacy@serelo.co.za` | `phillipjuanvanderberg@gmail.com` |
| `legal@serelo.co.za` | `phillipjuanvanderberg@gmail.com` |
| `noreply@serelo.co.za` | (no forwarding needed — send-only) |
| `infra@serelo.co.za` | `phillipjuanvanderberg@gmail.com` |
| `sales@serelo.co.za` | `phillipjuanvanderberg@gmail.com` |

### DNS changes required (ImprovMX)

```
MX  serelo.co.za  mx1.improvmx.com  10
MX  serelo.co.za  mx2.improvmx.com  20
TXT serelo.co.za  v=spf1 include:spf.improvmx.com ~all
```

**Note**: This replaces the current MX (`mail.serelo.co.za`) and SPF records at your registrar.

---

## Done (Reference)

### Releases
✅ R0.1–R0.6, R1.0, R1.3, R1.4, R2.0, R2.1, R3.0, R4.0 — all complete

### Infrastructure
✅ Domain, DNS, Nginx, SSL, Docker, Jenkins, GHCR, security hardening, daily scans, cloud-init fix
✅ **Security scan false positives fixed (Feb 13)** — ClamAV daemon enabled, rkhunter config fixed, improved scan script filters false positives (Ruby gems, fail2ban test files), emails now send "ALL CLEAR" instead of false alarms

### Kill List (QA Audit)
✅ K1–K6 all resolved | ⚠️ K7 `ENVIRONMENT=production` in Jenkinsfile but not on deployed container

### What's Already Working
- DNS A records for `app.` and `api.serelo.co.za`
- SSL (Let's Encrypt, expires May 12, auto-renews)
- Frontend source code migrated to `serelo.co.za`
- `main.py` CORS updated to `https://app.serelo.co.za`
- Jenkins credentials updated (`SERELO_FRONTEND_URL`, `SERELO_VITE_API_URL`)
- HSTS, CSRF, rate limiting, NoSQL injection protection, Fernet encryption
- Health endpoints: `/health`, `/ready`, `/version`
- Fail2ban, ClamAV, rkhunter, chkrootkit — all clean
- MongoDB auth + localhost-only binding
