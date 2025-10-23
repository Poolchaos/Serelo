# Cookie Policy Review — 2025-10-23

Document: `frontend/src/pages/legal/CookiePolicyPage.tsx`
Scope: ePrivacy (EU), GDPR consent, POPIA alignment (ZA), CPRA interop (US), WCAG (Accessibility)
Role: Legal Policy & Compliance Analyst AI (non-legal advisory)

---

## Executive Summary

The Cookie Policy is strong and user-friendly, with clear sections, categories, a consent call-to-action, and third‑party references. It discloses essential vs optional cookies and includes an inline button to open the consent UI. To meet strict ePrivacy/GDPR expectations and avoid future audit findings, a few gaps should be addressed: standardize the consent trigger event across pages, document default‑deny behavior and category granularity, clarify analytics providers and cookie behaviors (e.g., Plausible’s default cookieless mode), and note GPC/Consent Mode v2 stance. With these clarifications and minor edits, the page can reach a high level of compliance and clarity.

Readiness: High with minor updates and confirmations.

---

## Detected Gaps & Issues (by Category)

### Legal/Compliance
1. Consent Controls (Critical)
   - The page shows a "Manage Your Cookie Preferences" button emitting `openCookieConsent`, while the Privacy Policy footer uses `open-cookie-settings`. Event mismatch may break consistency across the site.
   - No explicit statement that non‑essential cookies are default‑denied until consent (important for ePrivacy/GDPR).
   - No explicit statement that consent can be modified at any time via a persistent control (footer link exists on Privacy Policy, but not globally stated here).

2. Consent Logging and Scope (Recommended)
   - No description of consent granularity (essential/functional/analytics categories) and whether the CMP logs consent version, timestamp, and jurisdiction.

3. GPC / Consent Mode v2 / TCF (Recommended)
   - No statement on honoring Global Privacy Control (GPC) or use of Google Consent Mode v2 / IAB TCF when Google Analytics is enabled.

4. Third‑Party Analytics Accuracy (Recommended)
   - The table lists `plausible_user` cookie; Plausible’s default mode is cookieless. If you use Plausible with cookies, specify configuration. Otherwise, remove or qualify to avoid inaccuracies.

5. Browser‑level Controls (Minor)
   - Consider adding a standard note about managing cookies via browser settings for completeness.

### Security/Clarity
6. Token Cookies Disclosure (Recommended)
   - Listing `access_token` and `refresh_token` is transparent. Confirm flags: HttpOnly, Secure, SameSite=strict/lax, and rotation strategy.

7. Paystack/Third‑Party Cookies (Recommended)
   - Payment iframe/redirect cookies depend on PSP integration; call out that such cookies are only set during payment flows.

### Accessibility (WCAG)
8. Skip Link & Focus Management (Minor)
   - Add skip‑to‑content link and ensure focus styles are visible. Mirror the updates made on the Privacy Policy page.

9. Button Semantics (Minor)
   - Manage Preferences button is fine. Ensure it’s reachable by keyboard and announced properly (it is) and that the consent UI traps focus when open.

---

## Questions Requiring Clarification (Blockers for Proposed Revisions)

Please answer succinctly with facts only.

Consent & CMP
1) Which CMP or banner do you use (custom or vendor)? Are non‑essential cookies blocked by default until consent? Do you support category‑level consent (Essential / Functional / Analytics)?
2) Do you log consent (timestamp, version, jurisdiction)? Where is this stored and for how long?
3) Which custom event name should be the standard trigger to open the CMP? `openCookieConsent` or `open-cookie-settings`?

Analytics & Third Parties
4) Which analytics provider(s) will be active at launch (Google Analytics, Plausible, both, or only one)? If Plausible is used, is it configured in cookieless mode?
5) If Google Analytics is used, do you implement Consent Mode v2? Do you plan to use IAB TCF?
6) List any other tools that set cookies (A/B testing, feature flags, support/chat widgets, error monitoring).

Cookies & Security
7) Confirm flags for `access_token` and `refresh_token`: HttpOnly, Secure, SameSite value. Are tokens rotated/short‑lived?
8) Confirm whether Paystack sets cookies in your current integration and only during payment interactions.

GPC / Opt‑out
9) Do you honor Global Privacy Control (GPC) automatically? If not, should we state it’s on the roadmap?

Persistent Controls
10) Do you want a persistent “Cookie Settings” link added to the global footer (sitewide), in addition to the button on legal pages?

---

## Proposed Revisions (Deferred)

Specific text edits will be provided after clarifications. Edits will include:
- Category, Severity, Location, Suggested Revision Text, Compliance Reference (ePrivacy, GDPR Art. 7/21, CNIL/ICO guidance, CPRA interop).

---

## Compliance Coverage Summary (Current State)

- ePrivacy/GDPR Consent: Partial — good structure and CTA; needs default‑deny statement, persistent control reference, and event standardization; clarify analytics behaviors.
- CMP Logging: Unknown — pending confirmation.
- GPC/Consent Mode v2: Not declared — pending decision.
- Third‑Party Cookies: Partial — references present; refine specifics for accuracy.
- Security: Good — token cookies disclosed; confirm flags.
- WCAG: Good, with minor improvements for skip link and consistent focus states.

---

## Accessibility Notes

- Add a skip‑to‑content link and ensure main landmark.
- Ensure visible focus states and 44×44px touch targets for buttons/links.
- Verify consent UI is keyboard accessible, focus‑trapped, and screen‑reader friendly.

---

End of report. Please provide the clarifications above; I’ll then supply precise, citation‑backed edits and can implement them directly in the TSX file upon approval.
