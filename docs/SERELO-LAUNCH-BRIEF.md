# SERELO — LAUNCH EXECUTION BRIEF

> **Purpose:** This is the single source of truth for all code and website changes needed before launch. It distills 10 rounds of strategy debate into actionable technical tasks.
> **Date:** 2026-02-17

---

## PRIORITY 1: BEFORE FIRST DEMO (Monday-Tuesday)

These are hard blockers. No demo until all are done.

---

### 1.1 Landing Page Updates

**Headline:**
> Your clients have the expertise. Serelo turns it into published content.

**Subheadline:**
> Upload a client document. Get a publish-ready SEO article in minutes. One click to WordPress.

**Primary CTA button:** "Book a 15-Minute Demo" → links to Calendly booking page

**Secondary CTA (below fold):** "Send Me a Sample Article Instead" → links to a simple email capture form or mailto with a subject line template

**Do NOT show pricing on the landing page.** Pricing is revealed during the demo, anchored against R15K/mo writer cost.

**Social proof section (no testimonials yet, use these instead):**
- "Built by a 15-year full-stack engineer. Enterprise-grade reliability."
- "Source-grounded architecture — writes only from your uploaded documents. No hallucinations."
- "Onboarding the first 10 agencies personally. Founding customer pricing locked permanently."

**How It Works (3 steps):**
1. Upload your client's documents (PDF, DOCX, CSV, or Markdown)
2. Serelo generates a publish-ready SEO article grounded in the source material
3. One-click publish to WordPress — or export and use anywhere

**Remove or hide:** Any self-serve signup flow. For now, all signups go through the founder via demo.

---

### 1.2 Paystack Billing Setup

**Create 3 subscription plans in Paystack:**

| Plan | Monthly Price (ZAR) | Article Limit/Month |
|------|---------------------|---------------------|
| Starter | R1,499 | 15 articles |
| Professional | R3,999 | 60 articles |
| Agency | R7,999 | Unlimited |

- Seed the Paystack plan IDs into the database
- Verify the subscription checkout flow end-to-end (test subscription → webhook fires → account upgrades)
- Test `subscription.create` and `invoice.payment_failed` webhook handlers

---

### 1.3 Deploy & Verify

- Deploy latest changes to Afrihost production
- Verify: live URL loads, login/signup works, landing page links to app correctly
- Test WordPress publish end-to-end: connect to a real WordPress site → generate article → publish → verify it appears as a draft in WordPress

---

### 1.4 Output Quality Test

Before the first demo, run this comparison test:

1. Pick a real B2B document (whitepaper, case study, or industry report)
2. **Test A:** Paste it into ChatGPT-4o with a basic prompt: "Write a blog post based on this document"
3. **Test B:** Paste it into ChatGPT-4o with a detailed prompt: "Write a 1200-word SEO blog post based on this document. Include specific data points, use a professional tone, add H2 subheadings, and include a meta description"
4. **Test C:** Upload the same document to Serelo and generate an article

Compare on: factual accuracy, source-specific details, generic filler language, SEO structure, estimated editing time.

**If Serelo clearly wins:** Lead demos with output quality ("Look at the difference")
**If results are similar:** Lead demos with workflow speed ("Same quality, 3 minutes instead of 20 minutes of prompting")

---

### 1.5 LinkedIn Integration

- Test the LinkedIn publish flow
- If broken and repair > 4 hours: **defer**. Note in demos: "LinkedIn publishing is in final testing — WordPress is live and working"
- Don't let this block launch

---

## PRIORITY 2: BEFORE FIRST PAYING CUSTOMER (Wednesday-Thursday)

Not demo blockers, but needed before a trial user hits them.

---

### 2.1 Subscription Gating / Article Limits

- Implement middleware that counts articles generated per workspace per billing cycle
- Starter: 15 articles/month, Professional: 60 articles/month, Agency: unlimited
- **Soft limit at 80%:** Show a warning banner in the app ("You've used 12 of 15 articles this month. Upgrade to Professional for 60 articles.")
- At limit: show upgrade prompt, NOT an error. Don't break the user's flow.
- ✅ **Prompt Template plan gating:** Mirror Template limits — FREE=0, STARTER=5, PRO=25, BUSINESS=100, ENTERPRISE=unlimited. Enforced via `@require_feature` decorator + count check on create endpoint. List endpoint returns `prompt_template_count` / `prompt_template_limit`.

---

### 2.2 Trial Account Provisioning

The founder needs a way to manually create trial accounts (demo-first model, no self-serve signup).

- Add a `trial_ends_at` field (or equivalent) to User/Workspace
- Admin ability to create a 30-day trial account without requiring Paystack payment
- Trial accounts get Professional-tier access (60 articles) during the trial period

---

### 2.3 Usage Dashboard (for the founder)

The founder needs to see, for each trial/paying user:
- Last login date
- Number of articles generated
- Number of articles published to WordPress
- Documents uploaded

This is critical for the Day 3/Day 7 check-in emails — the founder needs to know who's active and who's gone silent.

---

## DO NOT BUILD (Month 2+)

These are explicitly deferred. Do not spend time on them before having paying customers:

- Automated email sequences (manual emails for first 10 customers)
- Self-serve trial signup page
- Team collaboration features beyond what exists
- API access for Agency tier
- Stripe integration (needed for UK market, Month 2)
- Advanced analytics dashboard
- Additional social integrations (Facebook, TikTok)
- White-label features

**The rule:** If no trial user has asked for it, don't build it.

---

## PRICING DETAILS (for any in-app pricing display or checkout)

| | Starter | Professional | Agency |
|---|---------|-------------|--------|
| Price | R1,499/mo | R3,999/mo | R7,999/mo |
| Articles | 15/month | 60/month | Unlimited |
| Client Workspaces | 3 | 10 | Unlimited |
| Team Members | 1 | 3 | 10 |
| WordPress Publish | ✓ | ✓ | ✓ |
| Voice Presets | 2 | 4 | All |
| Priority Support | — | ✓ | ✓ |

*Note: Pricing is NOT shown on the landing page. It appears only in the app's billing/upgrade section and is discussed during demos.*

---

## KEY PRODUCT CONTEXT (for the AI working on Serelo)

- **What Serelo does:** Source-grounded AI article generation. Agencies upload client documents → Serelo generates SEO blog posts that reference ONLY the uploaded material → one-click publish to WordPress.
- **Target customer:** South African content/digital agencies producing B2B content for clients.
- **Key differentiator:** Articles are grounded in uploaded source documents. No hallucinations. No generic filler. Every claim traces back to the client's own material.
- **Current architecture:** Python/FastAPI backend, React/TypeScript frontend, MongoDB, Redis/Celery for async tasks, Docker, Multi-LLM (GPT-4o, Claude, Gemini), Paystack billing.
- **The 3-stage AI pipeline:** Outline generation → Draft writing → SEO optimization. Each stage uses the uploaded documents as the grounding source.

---

## LAUNCH TIMELINE

| Day | Focus |
|-----|-------|
| Monday | Paystack setup, deploy, landing page copy, WordPress test |
| Tuesday | LinkedIn test (fix or defer), article quality test, agency research |
| Wednesday | First outreach (10 LinkedIn connections), Calendly setup |
| Thursday | Second outreach batch, first demos if any booked |
| Friday | Follow-ups, Week 2 planning |
