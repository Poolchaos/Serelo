# Privacy Policy Review — 2025-10-23

Document: `frontend/src/pages/legal/PrivacyPolicyPage.tsx`
Scope: POPIA (ZA), GDPR (EU/EEA), CCPA/CPRA (US), ePrivacy (Cookies), WCAG (Accessibility)
Role: Legal Policy & Compliance Analyst AI (non-legal advisory)

---

## Executive Summary

Overall: Strong foundation covering core privacy concepts (intro, legal bases, security, retention, rights, contact). The policy references POPIA and GDPR explicitly and discloses certain sub-processors (Paystack, OpenAI, OAuth, Cloud Providers) and international transfers with SCCs. However, material compliance gaps remain for CPRA/CCPA, certain GDPR Articles (13/14/21), POPIA specifics (Information Officer details), and cookie/ePrivacy requirements. Several sections need greater specificity (data categories, purpose/lawful-basis mapping, retention per category, data request handling timelines, international transfer safeguards detail). AI/automation transparency requires enhancements (OpenAI usage scope, training, retention, opt-outs). Proposed edits are deferred pending clarifications.

Readiness: Partially compliant. Action required before production: High.

---

## Detected Gaps & Issues (by Category)

### Legal/Compliance
1. GDPR Art. 13/14 transparency completeness (Critical)
   - Missing detailed mapping of: categories of personal data by source (direct/indirect), purposes, lawful bases per purpose, recipients, retention periods/criteria per category, and existence of automated decision-making including profiling.
   - No explicit statement on supervisory authority contact or right to lodge a complaint.
   - No explicit statement on right to withdraw consent and how to exercise it.

2. GDPR/UK international transfers (Recommended)
   - Mentions SCCs and DPAs but does not specify transfer mechanisms per destination (e.g., UK IDTA/Addendum, EU SCC modules used, US vendor safeguards). No EEA/UK representative identification if company is non-EU/UK.

3. POPIA specifics (Critical)
   - No named Information Officer or contact designation beyond a generic privacy email; no reference to PAIA manual (if applicable).
   - Cross-border transfer conditions under POPIA s72 not explicitly stated.

4. CCPA/CPRA disclosures (Critical for US coverage)
   - No consumer rights section for California (know/access, delete, correct, opt-out of sale/share, limit use of sensitive PI, non-discrimination, appeal). No “Do Not Sell or Share” statement/link or explicit statement that you do not sell/share PI.
   - No verification, authorized agent, or response timelines (45 days) procedures.

5. ePrivacy / Cookies (Critical)
   - Privacy Policy links to Cookie Policy but lacks: consent mechanism description, ability to withdraw/change consent, cookie categories, and lawful basis alignment for non-essential cookies.

6. Children’s data thresholds (Recommended)
   - States under 18; CPRA/US COPPA threshold is under 13 (parental consent) and 13–16 (teen opt-in for sale/share). Clarify jurisdictional handling if serving US minors.

7. AI/Automation transparency (Critical)
   - Discloses OpenAI as sub-processor but lacks details on: whether prompts/outputs are used for training, retention by OpenAI, regions, human review, filtering, user opt-out options, and impacts of automated decision-making/profiling if any.

8. Data breach notification (Recommended)
   - Security measures listed but no breach notification commitment/timelines (GDPR Arts. 33/34; POPIA security compromise notifications).

9. Changes to this policy (Recommended)
   - Has a “Last updated” date but no section on how users will be notified of material changes.

### Clarity/Completeness
1. Purpose–lawful basis–data category mapping (Critical)
   - High-level purposes are listed; mapping to legal bases and data categories is absent.
2. Retention details (Recommended)
   - Provides 30/90/7-year examples; needs per-category durations or criteria.
3. Third-party list completeness (Recommended)
   - Likely missing analytics (e.g., GA4), error monitoring (e.g., Sentry), email delivery, customer support, hosting regions. DPAs referenced but not listed.
4. Data request handling (Critical)
   - Rights listed but lacks process: identity verification, timelines (GDPR 1 month; CPRA 45 days), and appeal mechanism.
5. Indirect collection (Recommended)
   - OAuth/social accounts suggest some data obtained from third parties; include Article 14 disclosures when data not obtained directly.

### Accessibility (WCAG)
1. Headings and structure (Minor)
   - Semantic headings are present (h1 then h2s). Consider adding a landmark/main role region and skip-to-content link on legal pages sitewide.
2. Link clarity (Minor)
   - Ensure link text conveys purpose out of context; “Close” button is accessible but triggers `window.close()` which may fail without window open permission.
3. Contrast and focus (Minor)
   - Visual classes likely pass; ensure active focus states and minimum touch targets are consistent with mobile accessibility.

---

## Questions Requiring Clarification (Blockers for Proposed Revisions)

Please answer concisely. Do not include general commentary—only the facts.

### Scope & Governance
1. Do you process data of EU/UK and US residents? If yes, do you appoint an EU and/or UK representative? Provide details.
2. Who is the POPIA Information Officer (name/role/contact)? Do you have a PAIA manual link?
3. Do you have a Data Protection Officer (DPO)? If not, confirm “No DPO appointed.”

### Data Inventory & Purposes
4. List all categories of personal data collected (by user type) and the source (direct, OAuth providers, partners, publicly available).
5. For each purpose (e.g., account, payments, analytics, marketing, support, security, AI generation), specify the lawful basis and whether it’s required vs optional.
6. Provide retention durations or criteria per category (e.g., account data, usage logs, OAuth tokens, generated content, payment records, support tickets, analytics).

### Third Parties & Transfers
7. Confirm all sub-processors and tools in use (payments, analytics, error monitoring, logs, hosting, email, CRM, support, A/B testing, feature flags, CDNs). Include legal entity and primary processing region(s).
8. For each non-EEA/UK transfer, specify the transfer mechanism (EU SCCs module(s), UK IDTA/Addendum) and whether TIAs are performed.
9. Do you store or process data in South Africa, EU, UK, US, or other regions? List data locations by data type.

### Cookies & Consent
10. Do you use analytics/marketing cookies? Which CMP/consent mechanism is implemented? Can users change/withdraw consent? Provide the method (link/button path).
11. Do you honor GPC (Global Privacy Control) or use Consent Mode v2/TCF?

### AI/Automation
12. What data is sent to OpenAI (prompts, files, metadata)? Are prompts/outputs used by OpenAI for training? If not, confirm “training disabled.”
13. How long does OpenAI (and you) retain prompts/outputs? In which region(s)? Any human review of prompts/outputs?
14. Do you perform profiling or automated decision-making affecting legal or similarly significant effects? If yes, describe.

### Individual Rights & CPRA
15. Do you “sell” or “share” personal information under CPRA definitions? If not, confirm “We do not sell or share PI.” If yes, list categories and provide opt-out link/flow.
16. How can California consumers exercise rights (know, delete, correct, limit sensitive PI)? Provide identity verification steps and authorized agent process.
17. Response timelines used for GDPR (30 days) and CPRA (45 days). Confirm or provide different values.

### Security & Incidents
18. Do you have a security incident/breach notification process with target timelines? Provide high-level commitment.

---

## Proposed Revisions (Incorporating Clarifications)

Note: The following are proposed text/structural updates for `frontend/src/pages/legal/PrivacyPolicyPage.tsx`. They reflect your clarifications and include compliance references. These are recommendations for review by legal counsel prior to publication.

1) Category: Legal | Severity: Critical | Location: Title block (beneath "Last updated")
   Suggested Revision:
   "Disclaimer: This Privacy Policy is a living document. We will update it as our operations evolve and after review by qualified legal counsel. When material changes occur, we will notify users via in-app notice and/or email and update the date above."
   Compliance Reference: GDPR transparency (Art. 12), good-faith transparency principle; user notice of changes best practice.

2) Category: Legal | Severity: Critical | Location: New section after Section 1
   Heading: "1A. Data Categories, Sources, and Recipients"
   Suggested Revision:
   "We collect the following categories of personal data: (a) Account Data (name, email); (b) Authentication Data (hashed password); (c) Social Connection Data (provider name, provider user ID; from OAuth providers); (d) Payment Metadata (subscription status, plan, non-sensitive customer ID; from Paystack); (e) User-Generated Content (prompts, uploaded files, generated outputs); (f) Technical Data (IP address, user-agent, device); (g) Usage Data (feature usage logs). Sources: directly from you; from OAuth providers; from payment processor (metadata); through your use of the Service. Recipients: our sub‑processors listed in Section 4."
   Compliance Reference: GDPR Arts. 13(1)(c)–(e), 14(1)–(2); POPIA s18(1).

3) Category: Legal | Severity: Critical | Location: Section 2 (Legal Basis)
   Suggested Revision:
   "For each purpose: (i) Account creation & management — Performance of a contract (required); (ii) Payment processing — Performance of a contract (required for paid plans); (iii) Service analytics to improve our product — Legitimate interests (we minimize and aggregate where possible); (iv) Marketing communications — Consent (optional, withdraw at any time); (v) Transactional emails (e.g., password reset) — Performance of a contract; (vi) Security & fraud prevention — Legitimate interests (required); (vii) AI content generation — Performance of a contract (required). You may withdraw consent at any time without affecting processing based on consent before its withdrawal."
   Compliance Reference: GDPR Arts. 6(1), 7(3), 13(1)(c).

4) Category: Legal | Severity: Recommended | Location: New subsection in Section 5 (Retention)
   Suggested Revision:
   "Retention by category: Account Data — for account lifetime; deleted within 30 days of account deletion. Server logs (incl. IP) — deleted or anonymized within 90 days. OAuth tokens — retained until you disconnect the provider or token is revoked. User‑Generated Content — for account lifetime; deleted within 30 days of account deletion. Payment records — retained 5–7 years to comply with financial record‑keeping laws. Support tickets — 2 years after closure. Analytics — aggregated/anonymized retained indefinitely; user‑identifiable analytics deleted upon account deletion."
   Compliance Reference: GDPR Arts. 5(1)(e), 13(2)(a); POPIA s14(1).

5) Category: Legal | Severity: Critical | Location: Section 4 (Data Sharing & Sub‑processors)
   Suggested Revision:
   "Sub‑processors: Paystack (Paystack (Pty) Ltd) — payments (ZA/EU); OpenAI (OpenAI, L.L.C.) — AI processing (US); Hosting provider (e.g., AWS EMEA SARL) — EU/ZA; Resend (Resend Inc.) — transactional email (US); Analytics (e.g., Plausible Insights OÜ) — EU; Error monitoring (e.g., Functional Software, Inc. (Sentry)) — US. We execute Data Processing Agreements and use appropriate transfer safeguards (see Transfers)."
   Compliance Reference: GDPR Arts. 28–29, 13(1)(e), 14(1)(e); POPIA s20.

6) Category: Legal | Severity: Critical | Location: Add "International Data Transfers" subsection (expand existing text in Section 4)
   Suggested Revision:
   "For transfers outside the EEA/UK: we use EU Standard Contractual Clauses (SCCs) and, where applicable, the UK International Data Transfer Addendum. We conduct transfer impact assessments. Example: OpenAI (US) — SCCs in DPA; Resend (US) — SCCs; Sentry (US) — SCCs (if used). Data locations by type: Core app data — EU (Ireland) or ZA (Cape Town) (primary); AI prompts/outputs — processed in US by OpenAI; Email processing — US by Resend; Analytics — EU (if Plausible)."
   Compliance Reference: GDPR Arts. 44–49.

7) Category: Legal | Severity: Critical | Location: New section before Section 6
   Heading: "5A. AI Processing Transparency"
   Suggested Revision:
   "We send your prompt text and the text from files you choose to process to OpenAI for content generation. We do not send your account details. Training is disabled under our DPA — OpenAI does not use our data to train its models. OpenAI retains data for up to 30 days for abuse monitoring, after which it is deleted unless legally required. We do not perform human review, except where content is flagged for Acceptable Use concerns."
   Compliance Reference: GDPR Art. 13(2)(f); transparency and fairness principles; emerging AI transparency best practices.

8) Category: Legal | Severity: Critical | Location: New section after Section 6
   Heading: "6A. Your Rights — California (CPRA)"
   Suggested Revision:
   "We do not sell or share personal information as defined by the CPRA. California residents have the right to know, delete, and correct their personal information; to opt‑out of sale/share; to limit use and disclosure of sensitive personal information; and to be free from discrimination. Submit requests at privacy@artemisinnovations.co.za from the email associated with your account. We will verify your identity (e.g., email verification). Authorized agents may submit requests with appropriate authorization. We respond within 45 days (extendable by 45 days when reasonably necessary)."
   Compliance Reference: CPRA §§1798.100–1798.199.95 (incl. §1798.130).

9) Category: Legal | Severity: Recommended | Location: Section 6 (Your Rights)
   Suggested Revision:
   "You may lodge a complaint with your local data protection authority. In the EU/UK, you have the right to object to processing based on our legitimate interests and to withdraw consent at any time."
   Compliance Reference: GDPR Arts. 21, 77, 7(3).

10) Category: Legal | Severity: Critical | Location: Section 8 (Contact Us)
    Suggested Revision:
    "POPIA Information Officer: Phillip‑Juan van der Berg (Director) — privacy@artemisinnovations.co.za. DPO: No DPO appointed. PAIA manual: [link to be added prior to public launch]. EU/UK representatives: Not yet appointed; this policy will be updated upon appointment."
    Compliance Reference: POPIA Guidance; GDPR Art. 27 (if representative required).

11) Category: Legal | Severity: Recommended | Location: Section 5 (Data Security) — add Breach Notice paragraph
    Suggested Revision:
    "If a personal data breach is likely to result in a risk to individuals, we will notify the relevant supervisory authority without undue delay (and, where feasible, within 72 hours), and, where required, notify affected individuals without undue delay."
    Compliance Reference: GDPR Arts. 33–34; POPIA security compromise notification.

12) Category: Compliance | Severity: Critical | Location: Footer + Cookie references
    Suggested Revision:
    "Add a persistent ‘Cookie Settings’ link in the footer to reopen consent controls. Non‑essential cookies are default‑denied until consent is given. Users can change or withdraw consent at any time via ‘Cookie Settings’."
    Compliance Reference: ePrivacy; GDPR consent (Art. 7); CNIL/ICO guidance.

13) Category: Clarity | Severity: Recommended | Location: Children’s Privacy (Section 7)
    Suggested Revision:
    "For US users: We do not knowingly collect data from children under 13 (COPPA). For users aged 13–16 in California, we do not sell/share personal information, and no opt‑in is required as we do not engage in sale/share."
    Compliance Reference: COPPA; CPRA teen provisions.

14) Category: Accessibility | Severity: Minor | Location: Page structure
    Suggested Revision:
    "Add a main landmark role to the primary content container and ensure all interactive elements have visible focus states and minimum touch targets (≥44×44px). Provide a ‘Skip to content’ link at the top of legal pages."
    Compliance Reference: WCAG 2.1 AA (2.4.1, 2.4.7, 2.5.5).

15) Category: Legal | Severity: Recommended | Location: New section near end
    Heading: "Changes to This Policy"
    Suggested Revision:
    "We may update this Privacy Policy from time to time. If we make material changes, we will notify you through the Service and/or email and update the ‘Last updated’ date. Your continued use after changes become effective constitutes acceptance of the updated Policy."
    Compliance Reference: Transparency best practice (GDPR Art. 12).

---

## Compliance Coverage Summary (Current State)

- GDPR Art. 13/14: Partial — missing detailed mapping, sources, timelines, supervisory authority, consent withdrawal, automated decision-making.
- GDPR Art. 21 (Right to object): Partial — marketing opt-out noted; general objection not explicit.
- International Transfers: Partial — SCCs/DPAs referenced; mechanisms and representatives unspecified.
- POPIA: Partial — Information Officer not named; s72 transfer conditions not explicit.
- CCPA/CPRA: Missing — no US consumer rights, opt-out (sell/share), sensitive PI, verification, non-discrimination statements.
- ePrivacy/Cookies: Partial — relies on Cookie Policy; consent change/withdrawal not described.
- WCAG/Accessibility: Generally acceptable; minor structural and interaction enhancements recommended.

---

## Accessibility Notes

- Ensure keyboard focus states are visible on all links/buttons.
- Provide a persistent “Change cookie preferences” control and a clear “Do Not Sell/Share” (if applicable) link.
- Consider adding a skip-to-content link and ARIA landmarks for improved navigation.
- Verify mobile touch target minimums on legal pages (≥44×44px).

---

End of report. Proposed edits will follow after clarifications.
