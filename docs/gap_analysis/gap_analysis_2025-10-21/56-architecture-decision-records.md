# Implementation Plan 56: Architecture Decision Records (ADRs)

**Target Gap:** GAP-D06
**Priority:** LOW - Documentation
**Estimated Effort:** 1 week (initial setup) + ongoing
**Owner:** Tech Lead

## Overview

Document significant architectural decisions with context, alternatives considered, and rationale. Use ADR format (Michael Nygard standard).

## Objectives

1. Establish ADR process and template
2. Document past major decisions retroactively
3. Create workflow for future ADRs
4. Store in version control (docs/adr/)
5. Link ADRs to relevant code

## Current State

**Problems:**
- ❌ No documentation of why architectural choices were made
- ❌ New team members don't understand historical context
- ❌ Technical debt decisions not tracked
- ❌ Alternative solutions not recorded

## ADR Template

**File:** `docs/adr/template.md`

```markdown
# ADR-XXX: [Title]

**Status:** [Proposed | Accepted | Deprecated | Superseded by ADR-YYY]
**Date:** YYYY-MM-DD
**Deciders:** [Names of decision makers]
**Tags:** [backend, frontend, infrastructure, security, performance]

## Context

What is the issue we're facing? What factors are at play?

Include:
- Business requirements
- Technical constraints
- Current pain points
- Stakeholder concerns

## Decision

What did we decide to do?

Be specific and actionable. Use present tense: "We will use MongoDB for persistence."

## Alternatives Considered

### Option 1: [Name]

**Pros:**
- Advantage 1
- Advantage 2

**Cons:**
- Disadvantage 1
- Disadvantage 2

**Reasoning for rejection:** Why we didn't choose this.

### Option 2: [Name]

[Same structure as Option 1]

## Consequences

### Positive

- Benefit 1
- Benefit 2

### Negative

- Trade-off 1
- Technical debt introduced
- Maintenance burden

### Neutral

- Side effects that are neither good nor bad

## Implementation

Brief overview of how this decision will be implemented:
- Files affected
- Timeline
- Migration plan (if applicable)

## References

- Related GitHub issues
- Design documents
- External articles/papers
- Team discussions (Slack/email threads)

## Notes

Any additional context, future considerations, or follow-up items.
```

## Process

### Creating a New ADR

1. **When to create ADR:**
   - New major technology choice (database, framework)
   - Significant architectural change
   - Security/compliance decision
   - Breaking change to API
   - Performance optimization with trade-offs

2. **Workflow:**

```bash
# 1. Create new ADR (automatically numbered)
npm run adr:new "Use PostgreSQL for analytics"

# 2. Edit generated file: docs/adr/0015-use-postgresql-for-analytics.md

# 3. Submit for review (PR)
git checkout -b adr/postgresql-analytics
git add docs/adr/0015-use-postgresql-for-analytics.md
git commit -m "docs(adr): Add ADR-015 for PostgreSQL analytics"
git push

# 4. Team review and discussion

# 5. Merge when accepted
```

### ADR Helper Script

**File:** `scripts/adr.js`

```javascript
#!/usr/bin/env node

const fs = require('fs');
const path = require('path');

const ADR_DIR = path.join(__dirname, '../docs/adr');

function getNextNumber() {
  const files = fs.readdirSync(ADR_DIR).filter(f => f.match(/^\d{4}-/));
  if (files.length === 0) return 1;

  const numbers = files.map(f => parseInt(f.split('-')[0]));
  return Math.max(...numbers) + 1;
}

function createADR(title) {
  const number = getNextNumber().toString().padStart(4, '0');
  const slug = title.toLowerCase().replace(/\s+/g, '-').replace(/[^a-z0-9-]/g, '');
  const filename = `${number}-${slug}.md`;
  const filepath = path.join(ADR_DIR, filename);

  const template = fs.readFileSync(path.join(ADR_DIR, 'template.md'), 'utf-8');
  const content = template
    .replace('ADR-XXX', `ADR-${number}`)
    .replace('[Title]', title)
    .replace('YYYY-MM-DD', new Date().toISOString().split('T')[0]);

  fs.writeFileSync(filepath, content);
  console.log(`✅ Created ${filename}`);
  console.log(`📝 Edit: docs/adr/${filename}`);
}

function listADRs() {
  const files = fs.readdirSync(ADR_DIR)
    .filter(f => f.match(/^\d{4}-/) && f.endsWith('.md'))
    .sort();

  console.log('\n📋 Architecture Decision Records:\n');

  files.forEach(file => {
    const content = fs.readFileSync(path.join(ADR_DIR, file), 'utf-8');
    const statusMatch = content.match(/\*\*Status:\*\* \[([^\]]+)\]/);
    const status = statusMatch ? statusMatch[1] : 'Unknown';

    const number = file.split('-')[0];
    const title = file.replace(/^\d{4}-/, '').replace('.md', '').replace(/-/g, ' ');

    console.log(`  ${number}: ${title} [${status}]`);
  });
  console.log('');
}

const command = process.argv[2];
const arg = process.argv[3];

if (command === 'new' && arg) {
  createADR(arg);
} else if (command === 'list') {
  listADRs();
} else {
  console.log('Usage:');
  console.log('  npm run adr:new "Decision title"  - Create new ADR');
  console.log('  npm run adr:list                  - List all ADRs');
}
```

**Add to package.json:**

```json
{
  "scripts": {
    "adr:new": "node scripts/adr.js new",
    "adr:list": "node scripts/adr.js list"
  }
}
```

## Retroactive ADRs

Document past decisions (most important ones):

### ADR-0001: Use FastAPI for Backend

**Status:** Accepted
**Date:** 2024-03-01

**Context:** Need modern Python web framework for REST API.

**Decision:** Use FastAPI over Django/Flask.

**Alternatives:**
- Django REST Framework: Too heavyweight, ORM lock-in
- Flask: Too minimal, missing async support

**Consequences:**
- ✅ Native async/await support
- ✅ Automatic OpenAPI docs
- ✅ Pydantic validation
- ❌ Smaller ecosystem than Django

### ADR-0002: Use MongoDB for Main Database

**Status:** Accepted
**Date:** 2024-03-05

**Context:** Need flexible schema for evolving data model.

**Decision:** MongoDB Atlas M10 cluster.

**Alternatives:**
- PostgreSQL: Too rigid for rapid iteration
- DynamoDB: AWS lock-in, complex pricing

**Consequences:**
- ✅ Flexible schema (add fields without migrations)
- ✅ Horizontal scaling
- ❌ No ACID transactions across collections (until 4.0)
- ❌ Eventual consistency considerations

### ADR-0003: Use JWT for Authentication

**Status:** Accepted
**Date:** 2024-03-10

**Context:** Need stateless auth for horizontal scaling.

**Decision:** JWT with 24h expiration, refresh tokens.

**Alternatives:**
- Session cookies: Requires session store, scaling issues
- OAuth only: Too complex for primary auth

**Consequences:**
- ✅ Stateless (no session store needed)
- ✅ Works across domains
- ❌ Can't revoke tokens (must wait for expiry)
- ❌ Larger payload than session ID

### ADR-0004: Use OpenAI GPT-4o for Content Generation

**Status:** Accepted
**Date:** 2024-04-15

**Context:** Need high-quality AI text generation.

**Decision:** OpenAI GPT-4o as primary model.

**Alternatives:**
- Anthropic Claude: Slightly better code, but less availability
- Open source (Llama): Lower quality, high infra cost

**Consequences:**
- ✅ Best-in-class quality
- ✅ Reliable API with good uptime
- ❌ Expensive ($2.50/$10 per 1M tokens)
- ❌ Vendor lock-in
- **Mitigation:** Plan 52 adds Anthropic fallback

### ADR-0005: Use React with TypeScript

**Status:** Accepted
**Date:** 2024-03-15

**Context:** Need modern frontend framework with type safety.

**Decision:** React 18 + TypeScript + Vite.

**Alternatives:**
- Vue.js: Smaller ecosystem
- Next.js: Overkill for SPA (no SSR needed)
- Svelte: Less mature

**Consequences:**
- ✅ Large ecosystem, hiring pool
- ✅ Type safety with TypeScript
- ✅ Fast dev with Vite HMR
- ❌ More boilerplate than Vue

## ADR Index

**File:** `docs/adr/README.md`

```markdown
# Architecture Decision Records

## Active ADRs

- [ADR-0001: Use FastAPI for Backend](0001-use-fastapi-for-backend.md)
- [ADR-0002: Use MongoDB for Main Database](0002-use-mongodb-for-main-database.md)
- [ADR-0003: Use JWT for Authentication](0003-use-jwt-for-authentication.md)
- [ADR-0004: Use OpenAI GPT-4o](0004-use-openai-gpt4o.md)
- [ADR-0005: Use React with TypeScript](0005-use-react-with-typescript.md)

## Deprecated

- [ADR-0010: Use Redis for Sessions](0010-use-redis-for-sessions.md) - Superseded by ADR-0003

## Process

See [template.md](template.md) for ADR template.

To create a new ADR:
```bash
npm run adr:new "Your decision title"
```

## Guidelines

**When to create ADR:**
- New major technology choice
- Significant architectural change
- Security/compliance decision
- Breaking API changes
- Performance optimizations with trade-offs

**When NOT to create ADR:**
- Minor refactoring
- Bug fixes
- Routine updates
```

## Integration with Code

Link ADRs in relevant files:

```python
# backend/app/core/auth.py

"""
Authentication using JWT tokens.

Architecture: See ADR-0003 for JWT decision rationale.
"""

from jose import jwt

# ...
```

## Testing

### Validation Checklist

- [ ] ADR template created
- [ ] Helper script works (`npm run adr:new`)
- [ ] Past 5 major decisions documented
- [ ] ADR index created
- [ ] Process documented in README
- [ ] Team trained on ADR workflow

## Rollout

**Week 1:** Setup (2 days)
- Create ADR directory structure
- Write template
- Create helper script

**Week 1:** Retroactive ADRs (3 days)
- Document top 5 past decisions
- Team review and feedback
- Update based on feedback

## Success Criteria

- ✅ ADR template and process established
- ✅ Top 5 historical decisions documented
- ✅ Helper script created for easy ADR creation
- ✅ Team trained on when/how to create ADRs
- ✅ ADRs linked in README

## Dependencies

None (just markdown files)

## Future Enhancements

1. ADR visualization (decision timeline)
2. Automated linking in code (via comments)
3. Integration with GitHub issues
4. Quarterly ADR review process
5. ADR search tool
