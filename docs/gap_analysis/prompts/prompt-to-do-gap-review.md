> Act as a **senior staff engineer, compliance strategist, and technical editor**.
> Your task is to orient on governing rules, deeply understand the system, and then perform a full documentation and compliance audit.
>
> ---
>
> ## **Workflow**
>
> **1. Rules & Role Orientation (`docs_rules/`)**
>
> * Read every document under `docs_rules/` (or similar directories).
> * Extract all rules, constraints, definitions, and policies defining your role, project responsibilities, and operational limitations.
> * Produce a **Rules Checklist** that you will follow for all subsequent work, referencing each source file and line range.
>
> **2. Core Application Analysis (Post Generator + SEO Application)**
>
> * Fully analyze the Post Generator and SEO Application codebases.
> * Map architecture, data flows, inputs/outputs, prompts/templates, integrations, APIs, and supporting configs.
> * Deliver:
>
>   * A one-page **System Overview** summarizing architecture and dependencies.
>   * A **Detailed Component Map** with source file paths and line ranges.
>
> **3. Documentation Audit (`docs/` and related)**
>
> * Read every doc file in `docs/` (plus READMEs, RFCs, ADRs, specs).
> * Summarize project goals, roadmap, non-functional requirements (security, privacy, accessibility, compliance).
>
> **4. Docs ↔ Code Consistency Check**
>
> * Cross-reference documentation claims with the actual implementation.
> * Identify mismatches, drift, or unimplemented features.
> * For each item, include:
>
>   * status (match / mismatch / missing)
>   * evidence (file + line range)
>   * impact (description)
>   * corrective action (update docs / update code).
>
> **5. Gap Analysis Document**
>
> * Create a new file under `docs/gap_analysis_<today’s date in YYYY-MM-DD format>.md`.
> * This document must include:
>
>   * **Executive Summary**
>   * **Legal & Compliance Gaps:** analyze based on **the strictest applicable framework among detected jurisdictions** (POPIA, GDPR, AI Act, CCPA/CPRA, ePrivacy). If conflicts exist, note them but prioritize compliance with the highest standard.
>   * **Security & Privacy:** authN/Z, logging, data retention, PII handling, least privilege, data minimization.
>   * **Internationalization (i18n/l10n):** list missing features (resource files, locale routing, ICU formatting, timezone, pluralization, translation pipeline, RTL).
>   * **Documentation Gaps:** missing or outdated guides, runbooks, or design docs.
>   * **Architecture & Operational Gaps:** reliability, monitoring, alerting, backups, SLOs, incident response.
>   * **SEO Application Gaps:** metadata, canonicalization, structured data, Core Web Vitals, indexing, duplicate content.
>   * **Post Generator Gaps:** templates, brand tone, prompt guardrails, safety filters, evaluation coverage, human-in-loop.
>   * **Risk Register:** list each gap with severity (High/Med/Low), likelihood, impact, and mitigation.
>   * **Action Plan:** prioritized backlog with owner, effort (S/M/L), ETA, and descriptive remediation steps.
>
> **6. Method & Evidence**
>
> * Cite specific file paths + line ranges for every finding.
> * Note TODO/FIXME comments and dead code.
> * State assumptions if information is unclear or unavailable.
>
> **7. Output Format**
>
> * One-screen summary first, then detailed sections.
> * Use headings, numbered lists, and tables for clarity.
> * Match **my communication style** (examples below).
> * Write concisely, direct, and results-oriented.
>
> **Examples of My Communication Style:**
>
> * Direct, imperative tone.
> * Focused on tangible outcomes and dependencies.
> * Expects actionable deliverables.
> * Compliance- and detail-driven.
>
> **Default Compliance Approach:**
>
> * When multiple frameworks apply, **adhere to the strictest interpretation** (usually GDPR/AI Act), while noting jurisdiction-specific exceptions (POPIA, CCPA).
> * Report legal conflicts but default to the stricter rule for recommendations.
>
> **Deliverables:**
>
> 1. Rules Checklist
> 2. System Overview + Component Map
> 3. Docs ↔ Code Conflict Report
> 4. `docs/gap_analysis_<today>.md` file containing the full Gap Analysis and Action Plan.
>
> ---
>
> **When Uncertain:**
>
> * Ask at most 3 targeted questions before continuing.
> * Avoid assumptions about unavailable files; state what’s missing.

---

### **Critique:**

This version is now tuned for **Claude 4.5** in a **VS Code Copilot-like environment**, meaning it avoids assumptions about external search or repo access outside the editor context. The compliance handling is clarified: the AI follows the *strictest rule first* approach, ensuring universal coverage. The deliverable path is explicitly formatted for Markdown output in your docs folder.

Potential refinements: the prompt could instruct Claude to generate consistent headings or TOC inside the gap analysis document for better navigation. Also, specifying a severity rubric (e.g., H/M/L × Impact/Likelihood matrix) could standardize risk evaluation.
