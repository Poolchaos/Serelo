# Documentation Structure & Organization Rules

**Generated**: November 14, 2025
**Purpose**: Define documentation organization principles, naming conventions, and categorization rules

---

## Organization Principles

### 1. Separation of Concerns

Documentation is organized by **function** and **lifecycle stage**, not by technology or team:

- **Planning** → `plans/` - What we're building and why
- **Implementation** → `features/`, `implementations/` - How we built it
- **Operation** → `operations/`, `deployment/` - How we run it
- **Support** → `help-center/`, `guides/` - How users use it
- **Governance** → `_rules/` - How we must work (immutable)
- **Research** → `_research/`, `audits/`, `analysis/` - Why we make decisions
- **History** → `archive/` - What we've completed

### 2. Document Lifecycle

All documents follow a lifecycle:

```
Planning → Implementation → Testing → Deployment → Operation → Archive
```

**Active documents** exist in lifecycle folders.
**Completed documents** should move to `archive/` or be deleted (per core rules).
**Checklists** must be deleted immediately after completion (per core rule §6).

### 3. Single Source of Truth

- Each topic has **one authoritative document**
- Related documents reference the authoritative source
- No duplicate information across files
- Updates happen in one place only

### 4. Discoverability

- Folder names indicate content type clearly
- File names describe content precisely
- Index files provide navigation within complex folders
- Cross-references use relative paths

---

## Folder Categories

### Governance (Immutable)

**Folders**: `_rules/`

**Purpose**: Define universal and project-specific development standards.

**Rules**:
- Never modified during feature work
- Changes require formal approval process
- All team members must read and index before work
- Conflicts with other documents: rules file wins

**Naming**: `<scope>_rules.md` (e.g., `core_rules.md`, `project_rules.md`)

---

### Meta-Documentation (This Layer)

**Folders**: `_index/`

**Purpose**: Document the documentation - structure, navigation, feature tracking.

**Files**:
- `navigation-map.md` - High-level documentation overview
- `doc-structure.md` - This file (organization rules)
- `feature-index.md` - Complete feature catalog
- `feature-gap-report.md` - Gap analysis results

**Rules**:
- Updated when documentation structure changes
- Not for feature documentation
- Provides navigation and organization context

---

### Active Work Tracking

**Folders**: `_work-has-to-do/`

**Purpose**: Track current work items, blockers, and migration tasks.

**Naming**: `<topic>-<status>.md` (e.g., `usage-model-migration.md`, `test-failures-to-fix.md`)

**Rules**:
- Contains actionable work items only
- Items completed → move to appropriate lifecycle folder or delete
- No historical tracking (use git history)
- Should be reviewed weekly for staleness

---

### Strategic Planning

**Folders**: `plans/`, `_research/`

**Purpose**: Define product vision, technical architecture, and strategic direction.

**Document Types**:

1. **Core Plans** (authoritative specifications):
   - `blueprint.md` - Overall project plan
   - `features.md` - Feature requirements
   - `<domain>-spec.md` - Domain specifications (security, compliance, etc.)

2. **Feature Plans** (detailed feature specifications):
   - `<feature-name>-<domain>.md` (e.g., `social-publishing-suite.md`)
   - Should define: purpose, requirements, architecture, acceptance criteria

3. **Research** (inform planning):
   - `<topic>-analysis.md` - Research findings
   - `<topic>-comparison.md` - Competitive analysis
   - `<topic>-audit.md` - Current state assessment

**Naming Conventions**:
- Use lowercase with hyphens: `social-publishing-suite.md`
- Capitalize only proper nouns or acronyms in titles
- Suffix indicates type: `-spec`, `-plan`, `-roadmap`

**Rules**:
- Plans are forward-looking (what we will build)
- Once implemented, create completion doc in `features/`
- Plans updated for scope changes, not implementation details
- Research informs plans but doesn't replace them

---

### Implementation Documentation

**Folders**: `features/`, `implementations/`, `architecture/`, `backend/`, `frontend/`

**Purpose**: Document how features were implemented and system architecture decisions.

**Document Types**:

1. **Completion Reports** (historical record):
   - `FEATURE_<N>_SUMMARY.md` - Numbered feature completion
   - `<FEATURE_NAME>_COMPLETE.md` - Named feature completion
   - `<FEATURE_NAME>_IMPLEMENTATION_SUMMARY.md` - Implementation details

2. **Quick References** (developer shortcuts):
   - `<FEATURE_NAME>_QUICK_REFERENCE.md` - Quick access to common patterns
   - `<DOMAIN>_QUICK_START.md` - Getting started guides

3. **Architecture Decisions**:
   - `<TOPIC>_ARCHITECTURE.md` - Architectural patterns
   - `<TOPIC>_CLARIFICATION.md` - Architecture clarifications

4. **Implementation Plans**:
   - `<FEATURE>_IMPLEMENTATION_PLAN.md` - Detailed implementation steps

**Naming Conventions**:
- Use UPPERCASE for completion reports: `OAUTH_IMPLEMENTATION_SUMMARY.md`
- Use Title Case for references: `Feature_Gating_Quick_Reference.md`
- Use lowercase for plans: `implementation-plan.md`

**Rules**:
- Completion reports created after feature delivery
- Must reference tests that validate the feature
- Should be moved to `archive/` after 6 months
- Quick references stay active if frequently used
- Architecture docs updated when patterns change

---

### Testing Documentation

**Folders**: `testing/`

**Purpose**: Define testing strategies, execution procedures, and infrastructure.

**Document Types**:
- `<TEST_TYPE>_TESTING_GUIDE.md` - How to run tests (E2E, integration, etc.)
- `<SYSTEM>_DOCUMENTATION.md` - Complete testing system docs
- `<FEATURE>_TEST_INFRASTRUCTURE.md` - Test infrastructure for specific features

**Naming Conventions**:
- Use UPPERCASE: `E2E_TESTING_GUIDE.md`
- Be specific about test type: `POST_GENERATION_E2E_INFRASTRUCTURE.md`

**Rules**:
- Must align with core rule testing requirements (≥85% coverage)
- Updated when test infrastructure changes
- Include commands to execute tests
- Document test data setup/teardown procedures

---

### Setup & Configuration

**Folders**: `setup/`, `deployment/`

**Purpose**: Enable environment configuration and deployment.

**Document Types**:

1. **Setup Guides** (`setup/`):
   - `<SERVICE>_SETUP.md` - Third-party service configuration
   - `<ENV>_<SERVICE>_SETUP.md` - Environment-specific setup
   - `ENV_<TOPIC>.md` - Environment variable configuration

2. **Deployment Guides** (`deployment/`):
   - `<ENV>_DEPLOYMENT.md` - Environment deployment procedures
   - `<SERVICE>_CONFIG.md` - Service configuration
   - `<PHASE>_CHECKLIST.md` - Deployment checklists

**Naming Conventions**:
- Use UPPERCASE: `OAUTH_SETUP.md`, `PRODUCTION_DEPLOYMENT.md`
- Environment prefix: `JENKINS_OAUTH_CREDENTIALS.md`
- Checklist suffix: `PRODUCTION_LAUNCH_CHECKLIST.md`

**Rules**:
- Setup guides for initial configuration only
- Deployment guides for ongoing deployment procedures
- Checklists deleted after successful deployment (per core rules)
- No secrets in documentation (reference secret managers)

---

### Operations & Maintenance

**Folders**: `operations/`, `security/`, `infrastructure/`

**Purpose**: Document ongoing system operation, incident response, and maintenance.

**Document Types**:
- `<PROCESS>_PROCEDURE.md` - Operational procedures
- `<SYSTEM>_MANAGEMENT.md` - System management guides
- `<TOPIC>_SECURITY.md` - Security implementation guides

**Naming Conventions**:
- Use UPPERCASE: `SECRET_ROTATION.md`, `BACKUP_RECOVERY.md`
- Be specific: `PROMPT_INJECTION_SECURITY.md`

**Rules**:
- Procedures must be actionable (step-by-step)
- Include rollback procedures
- Document incident response processes
- Update after post-mortems

---

### User & Developer Guides

**Folders**: `guides/`, `help-center/`

**Purpose**: Help users and developers complete tasks successfully.

**Document Types**:

1. **Developer Guides** (`guides/`):
   - `<TOPIC>_GUIDE.md` - Technical guides for developers
   - `<INTEGRATION>_SETUP_GUIDE.md` - Integration guides

2. **User Help** (`help-center/articles/`):
   - `<NN>-<topic-with-hyphens>.md` - Numbered user articles
   - Sequential numbering indicates recommended reading order

**Naming Conventions**:
- Guides: Mixed case with underscores: `OAuth_Setup_Guide.md`
- Help articles: Lowercase with hyphens: `01-welcome-to-serelo.md`
- Two-digit numbering for articles: `01`, `02`, ..., `15`

**Rules**:
- Help articles written for non-technical users
- Developer guides assume technical knowledge
- Include screenshots for UI-related guides
- Keep help articles focused on single task
- Update guides when UI/flow changes

---

### Analysis & Audits

**Folders**: `audits/`, `analysis/`, `decisions/`

**Purpose**: Document assessments, findings, and significant decisions.

**Document Types**:
- `<TOPIC>_AUDIT.md` - Audit reports with findings
- `<TOPIC>_ANALYSIS.md` - Technical analysis
- `<DECISION>_DECISION.md` - Architecture decision records

**Naming Conventions**:
- Use UPPERCASE: `MOBILE_ACCESSIBILITY_AUDIT.md`
- Include year for audits: `UI_UX_DESIGN_AUDIT_2025.md`
- Decisions: describe the choice: `CURRENCY_DECISION.md`

**Rules**:
- Audits include: findings, severity, recommendations
- Analysis informs decisions but separate from decision docs
- Decision records include: context, decision, rationale, alternatives, consequences
- Keep audit history (don't overwrite old audits)

---

### Visual Documentation

**Folders**: `diagrams/`

**Purpose**: Visual representations of architecture, flows, and concepts.

**Document Types**:
- `<TOPIC>_FLOW_DIAGRAMS.md` - Process flow diagrams (Mermaid source)
- `*.svg` - Generated diagram files
- `*.mmd` - Mermaid source files

**Naming Conventions**:
- Use UPPERCASE with underscores: `OAUTH_FLOW_DIAGRAMS.md`
- Match source and generated files: `flow.mmd` → `flow.svg`

**Rules**:
- Store Mermaid source in `.mmd` files
- Auto-generate SVG files in CI/CD
- Include alt text for accessibility
- Keep diagrams simple and focused

---

### Release Documentation

**Folders**: `releases/`

**Purpose**: Document release contents and version history.

**Naming Convention**: `RELEASE_<VERSION>_SUMMARY.md` (e.g., `RELEASE_0.9_SUMMARY.md`)

**Rules**:
- One file per release
- Include: features, fixes, breaking changes, migrations
- Created at release time, never modified
- Reference related feature completion docs

---

### Historical Records

**Folders**: `archive/`

**Purpose**: Preserve historical context without cluttering active documentation.

**Content**:
- Completed checklists (before deletion)
- Superseded plans
- Historical analysis
- Old completion reports (after 6 months in `features/`)

**Naming Conventions**:
- Preserve original names
- Optionally prefix with date: `2025-10-11_<original-name>.md`

**Rules**:
- Archive instead of delete when historical context valuable
- Don't update archived docs (git history is source of truth)
- Review annually for purging truly obsolete docs
- Link to archived docs when referencing historical decisions

---

## Naming Conventions Summary

### File Naming Patterns

| Type | Pattern | Example |
|------|---------|---------|
| Planning | lowercase-with-hyphens | `social-publishing-suite.md` |
| Completion | UPPERCASE_WITH_UNDERSCORES | `OAUTH_IMPLEMENTATION_SUMMARY.md` |
| Quick Reference | Title_Case_With_Underscores | `Feature_Gating_Quick_Reference.md` |
| Guides | Mixed_Case_Guide | `OAuth_Setup_Guide.md` |
| Help Articles | NN-lowercase-with-hyphens | `01-welcome-to-serelo.md` |
| Checklists | UPPERCASE_CHECKLIST | `PRODUCTION_LAUNCH_CHECKLIST.md` |
| Analysis | UPPERCASE_ANALYSIS | `SECURITY_GAP_ANALYSIS.md` |
| Decisions | UPPERCASE_DECISION | `CURRENCY_DECISION.md` |

### Suffixes & Their Meanings

| Suffix | Meaning | Example |
|--------|---------|---------|
| `-spec.md` | Formal specification | `security-spec.md` |
| `-plan.md` | Implementation plan | `wordpress-integration-plan.md` |
| `-roadmap.md` | Feature roadmap | `social-calendar-roadmap.md` |
| `_SUMMARY.md` | Completion summary | `FEATURE_1_SUMMARY.md` |
| `_COMPLETE.md` | Feature completion | `ANALYTICS_COMPLETE.md` |
| `_GUIDE.md` | How-to guide | `E2E_TESTING_GUIDE.md` |
| `_REFERENCE.md` | Quick reference | `QUICK_REFERENCE.md` |
| `_CHECKLIST.md` | Task checklist | `DEPLOYMENT_CHECKLIST.md` |
| `_ARCHITECTURE.md` | Architecture doc | `PLAN_CHANGE_ARCHITECTURE.md` |
| `_ANALYSIS.md` | Analysis report | `COMPETITOR_PRICING_ANALYSIS.md` |
| `_AUDIT.md` | Audit report | `MOBILE_ACCESSIBILITY_AUDIT.md` |
| `_DECISION.md` | Decision record | `CURRENCY_DECISION.md` |

### Capitalization Rules

- **UPPERCASE**: Completed work, references, operational docs (deployment, testing, operations)
- **Title Case**: Quick references, guides (when part of title)
- **lowercase**: Planning, specifications, ongoing work
- **Proper Nouns**: Capitalized regardless of pattern (OAuth, WordPress, Jenkins)

---

## Content Structure Guidelines

### Document Header Template

Every documentation file should start with:

```markdown
# [Document Title]

**Purpose**: [One-sentence description]
**Last Updated**: [Date]
**Owner**: [Team/Role]
**Status**: [Draft | Active | Archived | Deprecated]

---

## Table of Contents

[If document >500 lines]

---

## [Content Sections]
```

### Markdown Standards

- Use ATX-style headers (`#`, `##`, `###`)
- One H1 per document (the title)
- Headers follow semantic hierarchy (don't skip levels)
- Use tables for structured data
- Use code blocks with language specified: ` ```python `
- Use relative links: `../features/OAUTH_IMPLEMENTATION_SUMMARY.md`
- Use meaningful link text (not "click here")

### Cross-References

When referencing other documents:

```markdown
See [OAuth Setup Guide](../setup/OAUTH_SETUP.md) for configuration details.

Related documentation:
- [OAuth Implementation Summary](../features/OAUTH_IMPLEMENTATION_SUMMARY.md)
- [Security Specification](../plans/security-spec.md)
```

### Code Examples

- Include working examples, not pseudocode
- Show expected output where relevant
- Explain why, not just what
- Use comments sparingly (code should be self-documenting)

---

## Maintenance Rules

### Weekly

- Review `_work-has-to-do/` for completed items
- Delete completed checklists (per core rules)
- Update feature-index.md for new features

### Monthly

- Archive completed feature documentation (>6 months old)
- Audit cross-references for broken links
- Update navigation-map.md for structural changes
- Review setup guides for accuracy

### Quarterly

- Full documentation audit for staleness
- Update doc-structure.md for new patterns
- Review archived docs for purging
- Validate all code examples still work

### Annually

- Purge truly obsolete archived documentation
- Review naming conventions for consistency
- Update organization principles if needed
- Comprehensive broken link check

---

## Document Lifecycle Management

### Creating New Documents

1. Determine lifecycle stage (planning, implementation, operation)
2. Choose appropriate folder based on stage
3. Follow naming convention for that folder
4. Use document header template
5. Add to feature-index.md if feature-related
6. Update navigation-map.md if new category

### Updating Existing Documents

1. Update "Last Updated" date
2. Maintain git history (no squashing doc changes)
3. Update cross-references if structure changed
4. Increment version if major change

### Deprecating Documents

1. Add "DEPRECATED" to title
2. Set status to "Deprecated" in header
3. Add deprecation notice at top with replacement doc link
4. Move to `archive/` after 1 month
5. Update all cross-references to new doc

### Archiving Documents

1. Move to `archive/` folder
2. Preserve original name or prefix with date
3. Update cross-references to archived location
4. Don't modify archived content (historical record)

---

## Quality Standards

### All Documentation Must

- Have clear purpose stated in header
- Use correct grammar and spelling
- Follow naming conventions
- Include working examples where applicable
- Be reviewed before merging
- Have no broken internal links
- Meet accessibility standards (alt text, semantic structure)

### Documentation Must Not

- Contain secrets or credentials
- Duplicate information from other docs
- Use jargon without explanation
- Include obsolete information
- Have misleading titles
- Contain emoji (per core rule §6 - Emoji Policy)
- Include "summary" or "overview" documents for completed work (per core rule §6)

---

## Integration with Core Rules

This structure document supports core rules:

- **Core Rule §6**: No summaries, only plans and checklists
- **Core Rule §6**: Checklists deleted after completion
- **Core Rule §10**: Operational-only documentation
- **Core Rule §11.2**: Infrastructure preservation (documented in operations/)
- **Core Rule §12**: Git standards (documented in _rules/)

When core rules and this structure conflict, core rules win.

---

## Exception Process

If documentation doesn't fit existing structure:

1. **First**: Try to fit into existing categories
2. **Second**: Check if it's truly documentation (might be code, might be temporary)
3. **Third**: Propose new category with rationale
4. **Fourth**: Update doc-structure.md to include new pattern

Exceptions require approval from Senior Architect or Product Owner.

---

## Tools & Automation

### Recommended Tools

- **Markdown linting**: markdownlint
- **Link checking**: markdown-link-check
- **Diagram generation**: mermaid-cli
- **Spell checking**: cspell

### Automation Opportunities

- Auto-generate navigation-map.md from folder structure
- Auto-validate naming conventions in CI
- Auto-check for broken cross-references
- Auto-archive old completion documents
- Auto-detect duplicate content

---

**Last Updated**: November 14, 2025
**Owner**: AI Development Team
**Status**: Active
**Review Frequency**: Monthly
