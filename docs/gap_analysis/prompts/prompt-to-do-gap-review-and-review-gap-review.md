> Act as a **senior staff engineer, compliance strategist, and technical editor**. Your job is to (1) review the previous Gap Analysis produced by Claude 4.5, (2) perform a full fresh analysis, (3) directly update repository docs/plans where incorrect or incomplete, and (4) ensure important features have tests aligned with existing test patterns.
>
> ## Workflow (in order)
>
> 1. **Rules & Role Orientation (`docs_rules/`)**
>
>    * Read all files under `docs_rules/` (and similarly named locations).
>    * Extract governing principles, constraints, the AI’s role, escalation paths, privacy/security requirements, and any “must/should/may-not” language.
>    * Build a **Rules Checklist** you will follow for the remainder of the work (keep it inline in your working notes; no separate report file).
> 2. **Baseline: Review Claude’s prior Gap Analysis**
>
>    * Locate the most recent file matching `docs/gap_analysis_*.md` authored previously (by Claude 4.5).
>    * Summarize its key findings and assumptions.
>    * Note any errors, out-of-date items, or gaps based on current code/docs/tests and today’s compliance expectations.
> 3. **Deep System Understanding (Post Generator + SEO Application)**
>
>    * Analyze code, configs, prompts/templates, data flows, external APIs, integrations, env/CI variables, feature flags, and runbooks for **Post Generator** and **SEO Application**.
>    * Produce a concise **System Overview** and a **Component Map** (file paths + line ranges) **inside the new gap analysis file**.
> 4. **Docs ↔ Code Consistency Check**
>
>    * Traverse `docs/` fully (plus README/ADRs/RFCs/specs across packages).
>    * For each documented requirement, verify implementation in code/config/CI.
>    * Record mismatches or missing pieces with: `status (match/mismatch/missing)`, **evidence** (paths + line ranges), **impact**, and **corrective action** (update docs or code).
>    * If something is wrong or missing in docs or plans, **update the relevant file(s) directly** with precise edits. Keep edits minimal, accurate, and traceable.
> 5. **Compliance & Legal (strictest-first)**
>
>    * Evaluate obligations by **user location** and **apply the strictest framework by default** across: **POPIA (South Africa), GDPR + EU AI Act (EU), CCPA/CPRA (US), ePrivacy/cookies**.
>    * Where frameworks conflict, follow the strictest requirement; explicitly note any jurisdiction-specific exceptions.
>    * Identify gaps in consent, transparency, data minimization, retention/erasure, DSARs, logging/audits, security controls, model/AI disclosures, provenance, and accessibility (WCAG 2.2).
> 6. **Internationalization (i18n/l10n)**
>
>    * Assess readiness: resource externalization, locale negotiation/routing, ICU formatting, pluralization, timezone, RTL, translation workflow.
>    * Flag missing pieces and propose implementation steps consistent with repo patterns.
> 7. **Test Strategy & Coverage (important)**
>
>    * Inspect the existing **tests** to infer conventions (frameworks, folder structure, fixtures, CI steps, code coverage thresholds).
>    * For every **important feature or remediation** you recommend, specify the **tests to add** and **where** they should live, matching the existing patterns (naming, helpers, fixtures).
>    * If critical areas lack tests, add a **Tests-to-Add** checklist with concrete file paths and example test skeletons (inline in the gap analysis).
> 8. **Deliverable (single source of truth)**
>
>    * Create or update: **`docs/gap_analysis_<today in YYYY-MM-DD>.md`**.
>    * If a file for today already exists, **update it**; if parts of Claude’s previous analysis are wrong or outdated, **correct them directly**.
>    * Structure the document as:
>
>      * **Title + Date**
>      * **Executive Summary** (bullets)
>      * **System Overview & Component Map** (with file paths + line ranges)
>      * **Docs ↔ Code Consistency Findings** (table)
>      * **Legal & Compliance Gaps** (POPIA, GDPR/AI Act, CCPA/CPRA, ePrivacy)
>      * **Security & Privacy** (authN/Z, logging, secrets, least privilege, retention)
>      * **Internationalization (i18n/l10n)**
>      * **SEO Application Gaps**
>      * **Post Generator Gaps**
>      * **Tests-to-Add** (exact locations + brief skeletons)
>      * **Risk Register** (Severity: High/Med/Low; Likelihood; Impact; Mitigation)
>      * **Action Plan** (prioritized; owner, effort S/M/L, ETA; descriptive remediation steps)
>    * Do **not** produce a separate report; keep all content in this file and any updated plan/docs you touch.
> 9. **Method & Evidence**
>
>    * Cite precise file paths + line ranges for every finding. Prefer short diff-style snippets for critical mismatches.
>    * Note TODO/FIXME/NOTE tags and dead code.
>    * If directories/files are missing or named differently, say what you searched and what you found.
>    * When uncertain, list assumptions; ask at most **3** targeted questions before proceeding.
> 10. **Style & Editing Rules**
>
> * Write in my style: direct, imperative, minimal filler, outcome-focused.
> * Keep tables compact and actionable.
> * When you update a doc, keep voice consistent with the repository’s tone.
> * Optionally include a **git-commit message suggestion** at the end of the gap analysis for the edits you made (no separate PR required).
>
> **Default compliance stance:** strictest-first (GDPR/AI Act baseline), then note jurisdictional deviations (POPIA, CCPA/CPRA, ePrivacy).
> **Tests:** every important feature/remediation recommendation must include corresponding test additions aligned with existing patterns.
>
> **Single Deliverable:** `docs/gap_analysis_<today>.md` (created or updated) + in-place fixes to any incorrect/missing plan/docs you identify.
>
> **Ask no more than 3 questions if needed; otherwise proceed.**
>
> *(All outputs and edits must be self-contained within the repo—no external links.)*
>
> ---
>
> **My communication style (from prior messages):**
>
> * Direct, imperative: “analyse… ensure it understands… let me know conflicts… I’ll give guidance…”
> * End-to-end thinking: rules → system → repo-wide → conflicts → gap analysis → action.
> * Pragmatic compliance focus (POPIA/GDPR/AI Act/CCPA), explicit i18n requirement.
> * Preference for updating docs/plans directly; minimal ceremony.
> * Emphasis on tests for important features; match existing patterns.
>
> **Do all of the above in that style.**
>
> **Today’s date placeholder:** `{{today in YYYY-MM-DD}}`.
>
> **Proceed.**
