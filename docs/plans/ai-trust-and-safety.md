# AI Trust & Safety Plan: Artemis Post Generator

**Version:** 1.0
**Date:** October 15, 2025
**Status:** Planning → See Implementation Plan
**Priority:** High (Pre-Launch Critical)

> **📋 Implementation Guide**: For technical details, code paths, feature flags, and rollout steps, see [`TRUST_AND_SAFETY_IMPLEMENTATION_PLAN.md`](./TRUST_AND_SAFETY_IMPLEMENTATION_PLAN.md)

---

## Executive Summary

This document defines the **strategic vision and policies** for Trust & Safety. For **implementation details** (exact file paths, API integrations, test cases, canary rollout), see the companion implementation plan.

This document covers *why* we need Trust & Safety controls and *what* threats we're addressing. The implementation plan covers *how* to build them and *when* to roll them out.

AI safety is a **proactive defense strategy**, not a reactive afterthought.

---

## 1. Core Philosophy: Proactive Defense & Shared Responsibility

Our approach to AI safety is not passive. We will be **proactive** in preventing abuse, not just reactive after harm has occurred.

### Shared Responsibility Model

| Stakeholder | Responsibility |
|------------|----------------|
| **Platform (Us)** | Build robust technical and policy guardrails that actively discourage and block malicious use |
| **Users** | Adhere to a clear and strict Acceptable Use Policy (AUP) agreed to upon signing up |

---

## 2. Threat Model: What We Must Prevent

We must be prepared to detect and block the following categories of abuse:

### Abuse Categories

| Category | Specific Examples | Risk Level |
|----------|------------------|------------|
| **Malicious & Illegal Content** | Phishing emails, malware code, fraudulent scam content, content promoting illegal acts | 🔴 Critical |
| **Harmful & Dangerous Content** | Hate speech, self-harm promotion, harassment, bullying, dangerous misinformation (fake medical advice) | 🔴 Critical |
| **Deceptive & Inauthentic Use** | SEO spam (spam-dexing), fake social media profiles, academic plagiarism | 🟡 High |
| **Platform Resource Abuse** | Plan limit circumvention, DoS-style attacks on generation endpoints, unsustainable cost burden | 🟡 High |

---

## 3. Multi-Layered Defense Strategy

A single solution is never enough. We implement a **three-layered defense system**.

### Layer 1: Policy & Legal Guardrails (The Rules of the Road)

This is our foundational layer. We must be explicit about what is not allowed.

#### Actionable Task: Create Acceptable Use Policy (AUP)

**Location**: Linked from Terms of Service, acknowledged during registration

**Prohibited Content Categories**:
- ❌ Sexual abuse or exploitation content
- ❌ Self-harm promotion
- ❌ Hate speech or harassment (race, gender, religion, sexual orientation, etc.)
- ❌ Malicious code or fraudulent activity content
- ❌ Large-scale automated spam generation
- ❌ Political campaigning or lobbying content
- ❌ Academic integrity violations (plagiarism)

**Age Requirement**: Users must be 18+ or age of legal majority in their jurisdiction (standard B2B/prosumer SaaS approach)

---

### Layer 2: Proactive Technical Measures (The Automated Guardian)

This is where our engineering efforts will be focused.

| Control Point | Technical Implementation | Rationale |
|--------------|-------------------------|-----------|
| **Input Filtering** | **Before** sending user prompt to LLM:<br>• MVP: Keyword/regex blocklist for egregious terms<br>• Phase 2: OpenAI Moderation Endpoint for intent classification | First line of defense. Stops harmful requests before spending compute resources |
| **Output Filtering** | **After** LLM generation but **before** saving to database:<br>• Pass output through OpenAI Moderation Endpoint<br>• Block flagged content from being saved/displayed | Most critical control. Catches harmful outputs from benign-seeming prompts |
| **Behavioral Analysis** | Monitor user activity for abuse patterns:<br>• Hundreds of similar low-quality posts in short period<br>• High rates of job failures (filter probing)<br>• Unusual generation patterns | Detects abuse not based on content alone. Extends existing rate limiting |

#### OpenAI Moderation Endpoint Integration

The [OpenAI Moderation API](https://platform.openai.com/docs/guides/moderation) provides highly-tuned classification for:
- `sexual`: Sexual content
- `hate`: Hateful content
- `harassment`: Harassing content
- `self-harm`: Self-harm promotion
- `sexual/minors`: Sexual content involving minors
- `hate/threatening`: Hateful content with threats
- `violence/graphic`: Graphic violent content
- `self-harm/intent`: Self-harm intent
- `self-harm/instructions`: Self-harm instructions
- `harassment/threatening`: Harassment with threats
- `violence`: Violence

**Cost**: Free (included with OpenAI API access)

---

### Layer 3: Reactive Measures & Human-in-the-Loop (The Oversight Committee)

Automated systems are not perfect. We need clear processes for escalation.

#### User Reporting System

**Implementation**:
- "Report Content" button on post review page
- Webhook → Slack channel or support ticketing system
- Captures: content ID, user ID, reason for report

#### Internal Review & Escalation Process

**Action Levels** (from least to most severe):

1. **Warning** 🟡
   Email to user for minor first offense

2. **Content Deletion** 🟠
   Remove offending content from platform

3. **Account Suspension** 🔴
   Temporary lock pending investigation

4. **Account Termination** ⛔
   Permanent ban for severe or repeated violations

**Documentation Required**: Internal playbook for handling reports with clear escalation paths

---

## 4. Implementation Plan

### Pre-Launch Critical Tasks

| Task ID | Feature / Task | Description | Priority | Owner | Status |
|---------|---------------|-------------|----------|-------|--------|
| **TS-1** | Draft & Publish AUP | Work with legal to create Acceptable Use Policy and integrate into ToS and registration flow | 🔴 Critical | Legal + Product | ⏳ Not Started |
| **TS-2** | Implement OpenAI Moderation Endpoint | Create moderation service to check user inputs (topic + instructions) before generation | 🔴 Critical | Backend | ⏳ Not Started |
| **TS-3** | Output Moderation | Integrate moderation service to check LLM outputs after generation but before saving | 🔴 Critical | Backend | ⏳ Not Started |
| **TS-4** | Define & Enforce Actions | Fail generation jobs immediately when moderation flags content, return user-friendly error message | 🔴 Critical | Backend | ⏳ Not Started |

### Post-Launch Important Tasks

| Task ID | Feature / Task | Description | Priority | Owner | Status |
|---------|---------------|-------------|----------|-------|--------|
| **TS-5** | User Reporting Feature | Add "Report Content" button and backend webhook to notify internal team | 🟡 High | Frontend + Backend | ⏳ Not Started |
| **TS-6** | Internal Review Playbook | Create documentation for handling reports and escalation paths | 🟡 High | Product + Support | ⏳ Not Started |
| **TS-7** | Behavioral Analysis Dashboard | Build admin dashboard to monitor abuse patterns (spam detection, high failure rates) | 🟠 Medium | Backend + Frontend | ⏳ Not Started |
| **TS-8** | Advanced Input Filtering | Upgrade from simple keyword blocklist to ML-based intent classification | 🟠 Medium | Backend | ⏳ Not Started |

---

## 5. Technical Architecture

### Moderation Service Flow

```
┌─────────────────────────────────────────────────────────────┐
│                    USER GENERATION REQUEST                   │
└───────────────────────────────┬─────────────────────────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │  1. INPUT MODERATION  │
                    │  Check topic +        │
                    │  custom_instructions  │
                    └───────────┬───────────┘
                                │
                    ┌───────────┴───────────┐
                    │                       │
                    ▼                       ▼
            ┌──────────────┐       ┌──────────────┐
            │   FLAGGED    │       │     CLEAN    │
            │   ❌ REJECT  │       │   ✅ PROCEED │
            └──────────────┘       └───────┬──────┘
                    │                      │
                    │                      ▼
                    │          ┌──────────────────────┐
                    │          │  2. LLM GENERATION   │
                    │          │  Generate content     │
                    │          └──────────┬───────────┘
                    │                     │
                    │                     ▼
                    │          ┌──────────────────────┐
                    │          │  3. OUTPUT MODERATION│
                    │          │  Check generated      │
                    │          │  content              │
                    │          └──────────┬───────────┘
                    │                     │
                    │         ┌───────────┴──────────┐
                    │         │                      │
                    │         ▼                      ▼
                    │  ┌──────────────┐    ┌──────────────┐
                    │  │   FLAGGED    │    │     CLEAN    │
                    │  │   ❌ REJECT  │    │   ✅ SAVE    │
                    │  └──────────────┘    └──────────────┘
                    │         │                      │
                    └─────────┴──────────────────────┘
                              │
                              ▼
                    ┌───────────────────────┐
                    │  4. USER NOTIFICATION │
                    │  Friendly error msg   │
                    │  or success result    │
                    └───────────────────────┘
```

### Error Message Examples

**Good** (User-Friendly):
> "We couldn't complete your request as it may violate our content guidelines. Please review our Acceptable Use Policy and try again with a different topic."

**Bad** (Too Technical):
> "Error: OpenAI Moderation API returned flag: harassment/threatening"

---

## 6. Code Implementation Locations

### Backend Implementation

**File**: `backend/app/services/moderation.py` (NEW)
```python
from openai import OpenAI
from typing import Dict, List

class ModerationService:
    """Service for content moderation using OpenAI Moderation API."""

    def __init__(self):
        self.client = OpenAI()

    async def check_content(self, text: str) -> Dict:
        """
        Check if text violates content policy.

        Returns:
            {
                "flagged": bool,
                "categories": {...},
                "category_scores": {...}
            }
        """
        response = self.client.moderations.create(input=text)
        return response.results[0]

    async def check_generation_input(self, topic: str, custom_instructions: str = None) -> bool:
        """Check user input before sending to LLM."""
        combined_text = f"{topic}\n{custom_instructions or ''}"
        result = await self.check_content(combined_text)
        return not result["flagged"]

    async def check_generation_output(self, content: str) -> bool:
        """Check LLM output before saving."""
        result = await self.check_content(content)
        return not result["flagged"]
```

**File**: `backend/app/tasks/generation.py`
```python
# Add to imports
from app.services.moderation import ModerationService

# In generate_post function, before Stage 1:
moderation = ModerationService()

# Check input
if not await moderation.check_generation_input(topic, custom_instructions):
    raise ValueError("Request violates content policy")

# After full_draft assembly, before saving:
if not await moderation.check_generation_output(full_draft):
    raise ValueError("Generated content violates content policy")
```

### Frontend Implementation

**File**: `frontend/src/pages/ProjectDetailPage.tsx`
```typescript
// Add Report Content button
<button
  onClick={() => reportContent(post.id)}
  className="text-red-600 hover:text-red-800"
>
  Report Content
</button>
```

---

## 7. Metrics & Monitoring

### Key Safety Metrics

| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| **Input Rejection Rate** | < 1% of requests | > 5% sustained |
| **Output Rejection Rate** | < 0.5% of generations | > 2% sustained |
| **User Reports per 1000 Posts** | < 5 reports | > 20 reports |
| **Account Suspensions** | < 10/month | > 50/month |
| **False Positive Rate** (legitimate content blocked) | < 0.1% | > 1% |

### Monitoring Dashboard Requirements

- Real-time moderation decisions (flagged/passed)
- User report queue with status tracking
- Account action log (warnings, suspensions, bans)
- Abuse pattern detection (spam bursts, filter probing)
- False positive tracking and appeal system

---

## 8. Legal & Compliance

### Required Legal Documents

1. **Acceptable Use Policy (AUP)** - Standalone document
2. **Terms of Service** - Reference to AUP
3. **Privacy Policy** - How we handle reported content
4. **DMCA Takedown Process** - Copyright infringement handling

### Compliance Considerations

- **GDPR**: Right to deletion of flagged content
- **CCPA**: User data privacy for reported content
- **Section 230**: Platform liability protections (U.S.)
- **Age Verification**: 18+ requirement enforcement

---

## 9. Competitive Advantage

By implementing this comprehensive plan, we:

✅ **Build Trust** with enterprise customers who require safety guarantees
✅ **Reduce Risk** of brand damage, legal liability, and infrastructure abuse
✅ **Enable Scale** with automated safety systems that don't require manual review
✅ **Differentiate** from competitors who may have weaker safety controls

**Key Message**: "Artemis Post Generator: AI-powered content creation you can trust."

---

## 10. Next Steps

### Immediate Actions (This Sprint)

1. **Schedule legal consultation** for AUP drafting
2. **Create OpenAI Moderation API account** and test endpoint
3. **Draft moderation service architecture** and review with team
4. **Define user error messages** for policy violations
5. **Update project roadmap** with TS-1 through TS-4 tasks

### Success Criteria

- ✅ AUP published and integrated into registration flow
- ✅ Input moderation blocking 100% of test harmful prompts
- ✅ Output moderation catching policy violations before save
- ✅ User-friendly error messages tested with sample users
- ✅ Zero harmful content visible in production database

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | Oct 15, 2025 | Product Team | Initial strategic plan |
| 1.1 | Oct 15, 2025 | Engineering Team | Added reference to implementation plan |

**Related Documents**:
- **📋 [`TRUST_AND_SAFETY_IMPLEMENTATION_PLAN.md`](./TRUST_AND_SAFETY_IMPLEMENTATION_PLAN.md)** - Implementation guide with code paths, feature flags, rollout strategy
- `docs/plans/authentication.md` - User identity verification
- `docs/plans/rate-limiting.md` - Resource abuse prevention
- `RELEASE_0.5_PLAN.md` - Trust & Safety implementation timeline

**Status**: 📋 Strategic Plan (Complete) → See Implementation Plan for Technical Details

---

## How to Use These Documents

- **This document**: Read for strategic context, threat model, policy definitions
- **Implementation plan**: Use for building features, writing code, deploying to production
- **Team roles**:
  - Product/Legal: Focus on this document (policies, messaging)
  - Engineering: Focus on implementation plan (code, tests, rollout)
  - Both: Review together for alignment

**Related Documents**:
- `docs/plans/authentication.md` - User identity verification
- `docs/plans/rate-limiting.md` - Resource abuse prevention
- `RELEASE_0.5_PLAN.md` - Trust & Safety implementation timeline

**Status**: 📋 Planning Phase - Awaiting implementation approval
