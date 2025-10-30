# Consolidated Product Strategy: Advanced Content Workflows for Serelo
**Dual-AI Research & Strategic Planning**  
**Date:** October 30, 2025  
**Status:** Ready for Stakeholder Review

---

## Executive Summary

Two independent AI research streams analyzed the competitive landscape for advanced content strategy tools. This document synthesizes both perspectives into a unified, actionable roadmap prioritizing features that deliver maximum user value with minimal technical risk.

**Key Consensus Points:**
- **Content briefs & SERP analysis** are table-stakes for modern SEO tools
- **In-editor iteration** (highlight & refine) is critical for user experience
- **Campaign/folder organization** becomes essential at scale
- **Automated internal linking** is a high-value differentiator
- **Brand voice & knowledge management** drives consistency for teams

**Recommended MVP Focus (Next 60-90 Days):**
1. Magic Edit Toolbar (iteration UX)
2. Campaigns + Content Brief System
3. Brand Knowledge Hub
4. Automated Internal Linking (Phase 2 gate)

---

## Part I: Consolidated Competitive Intelligence

### Market Landscape Summary

Both research streams analyzed 9 major competitors across three tiers:

**Tier 1: Enterprise SEO Platforms**
- **MarketMuse**: Content inventory, personalized difficulty, topic clusters, automated internal linking
- **Surfer SEO**: Real-time Content Score (500+ signals), auto-optimize, strong integrations
- **Frase**: Combined SEO + GEO optimization, content opportunities/alerts, SERP briefs

**Tier 2: AI Content Assistants**
- **Jasper**: Marketing AI studio, brand voice training, no-code app builder, governance controls
- **Copy.ai**: GTM-focused workflows, integrations, enterprise automation
- **Writesonic**: Bulk generation, templates, cost-conscious alternative

**Tier 3: Specialized Tools**
- **Outranking**: Concept extraction, automated interlinking, semantic SERP analysis
- **LinkWhisper**: WordPress plugin for automated internal linking
- **StoryChief**: Multi-channel publishing, calendars, approval workflows

### Convergence Patterns (Both AIs Agree)

| Feature Category | Market Standard | User Value | Implementation Complexity |
|------------------|----------------|------------|---------------------------|
| **Content Briefs** | SERP analysis → outline + keywords | Strategic planning | Medium |
| **Contextual Editing** | Highlight → toolbar (rewrite/expand/shorten) | Iteration speed | Low |
| **Campaign Organization** | Folders/tags/campaigns | Content scaling | Low |
| **Internal Linking** | Automated suggestions + anchor text | SEO automation | Medium-High |
| **Brand Voice** | Upload samples → enforce style | Team consistency | Medium |
| **Content Scoring** | Real-time feedback with checklist | Quality assurance | Medium |
| **Bulk Generation** | Template + batch processing | Agency workflows | Medium |

---

## Part II: Jobs-to-be-Done Analysis

### JTBD Framework (Cross-Referenced)

**JTBD 1: Strategic Ideation**
- User quote: *"Help me come up with content ideas based on a keyword."*
- What they really mean: "Give me a competitive blueprint that shows me what to write and how to structure it to rank."
- **Gap in Serelo**: No SERP analysis, no outline generation, no keyword clustering
- **Market benchmark**: Surfer's Content Editor, Frase's Brief Builder

**JTBD 2: Rapid Iteration**
- User quote: *"Help me quickly refine a generated article."*
- What they really mean: "Let me tweak parts of the output without starting over."
- **Gap in Serelo**: No in-place editing, regeneration discards entire draft
- **Market benchmark**: Jasper Commands, Copy.ai inline refinement

**JTBD 3: Content Organization**
- User quote: *"Help me organize my content beyond a simple list."*
- What they really mean: "Let me group content by campaign/client/theme."
- **Gap in Serelo**: Flat list within Projects
- **Market benchmark**: Agorapulse asset library, StoryChief campaigns

**JTBD 4: Linking Strategy**
- User quote: *"Help me implement a linking strategy across posts."*
- What they really mean: "Automate the tedious work of internal linking while following SEO best practices."
- **Gap in Serelo**: No linking automation, no link health monitoring
- **Market benchmark**: MarketMuse internal linking, LinkWhisper automation

**JTBD 5: Campaign-Level Planning**
- User quote: *"Help me manage content as part of a larger campaign."*
- What they really mean: "Let me plan a content series with shared themes, keywords, and linking."
- **Gap in Serelo**: No campaign construct
- **Market benchmark**: MarketMuse Content Strategy, StoryChief calendars

---

## Part III: Unified Feature Proposal

Both AIs converged on **four core features** with slightly different emphasis. Here's the consolidated proposal:

### Feature 1: Magic Edit Toolbar (AI #2's Phase 1 / AI #1's "Regenerate with Constraints")

**Concept**: Contextual, in-place editing for generated content.

**UX Flow**:
1. User highlights text in review editor
2. Floating toolbar appears with: `Rewrite | Shorten | Expand | Change Tone | [Custom Command]`
3. User selects action → AI streams replacement inline
4. User can accept/reject → version history tracks changes

**Technical Requirements**:
- Frontend: Selection detection, toolbar positioning, diff highlighting
- Backend: Streaming partial regeneration API with context preservation
- Storage: Version history (max 10 per post?)

**Success Metrics**:
- Reduce "full regenerate" events by 40%
- Increase editor session length by 25%
- User satisfaction score ≥ 4.5/5 for iteration speed

**Priority**: **CRITICAL PATH** (both AIs agree this is Phase 1)

---

### Feature 2: Content Strategist + Briefs (AI #2's "Content Strategist" / AI #1's "Brief + Outline Builder")

**Concept**: Generate competitive content blueprints from target keywords.

**UX Flow**:
1. User navigates to Campaign → "Create Brief"
2. Enters target keyword(s), optional competitor URLs
3. System fetches SERP data, analyzes top 10-20 results
4. Returns: suggested title, H2/H3 outline, NLP keywords, avg metrics (word count, images)
5. User edits brief → "Generate Draft from Brief"

**Technical Requirements**:
- Data layer: SERP API (Google Custom Search or DataForSEO), NLP keyword extraction
- Processing: Topic clustering, heading extraction from HTML
- Storage: Brief templates, outline structures

**Key Differentiator** (AI #1's insight):
- Include **"Supporting Fact Cards"** → extracted snippets with source citations inline
- This solves the "fact-checking" burden and builds E-E-A-T credibility

**Success Metrics**:
- 50% of content created via briefs within 3 months of launch
- Draft acceptance rate increases by 30%
- Time-to-publish decreases by 20%

**Priority**: **HIGH** (core value prop)

---

### Feature 3: Campaigns + Hierarchical Organization (Both AIs agree)

**Concept**: Add a Campaign layer between Projects and Posts.

**UX Flow**:
1. Within a Project, user creates Campaigns (e.g., "Q4 Product Launch", "Client: Acme Corp")
2. Posts belong to exactly one Campaign
3. Campaign settings control: shared brand voice, linking rules, publishing schedule
4. Filter/search posts by Campaign + tags

**Technical Requirements**:
- Schema: `Campaign` table with `project_id`, settings JSON
- Migration: Existing posts get default "General" campaign
- UI: Campaign selector, card-based campaign view

**Success Metrics**:
- Users with >10 posts adopt Campaigns within 2 weeks
- Average posts-per-campaign increases over time (showing they're grouping content)

**Priority**: **HIGH** (enables Features 4 & 5)

---

### Feature 4: Brand Knowledge Hub (AI #1's top recommendation)

**Concept**: Centralized repository for brand assets to enforce consistency.

**UX Flow**:
1. User uploads: brand docs (PDFs/DOCX), tone examples, style rules, custom glossaries
2. System extracts knowledge embeddings
3. During generation, user can "Enable Brand Knowledge" → AI references uploaded materials
4. Post-generation, show "Knowledge Used" panel with citations

**Technical Requirements**:
- File upload + parsing (PDF, DOCX, TXT)
- Vector DB for semantic search (Qdrant/Weaviate)
- Prompt engineering: inject relevant knowledge snippets into generation context
- UI: Knowledge library management, usage indicators

**Key Insight** (AI #1):
- This is a **high-impact, low-friction** feature that addresses enterprise needs (governance, consistency)
- Differentiates from competitors who have weaker brand voice enforcement

**Success Metrics**:
- 70% of teams upload at least 1 brand asset
- Content quality scores improve by 15% when Brand Knowledge enabled
- Reduce manual edits for tone/style by 30%

**Priority**: **MEDIUM-HIGH** (quick win for enterprise positioning)

---

### Feature 5: Linking Hub + Automated Internal Links (Both AIs agree on high value)

**Concept**: Automate internal linking based on semantic relevance and SEO rules.

**UX Flow**:
1. User enables "Auto-Linking" at Campaign level
2. Defines: preferred external URLs, anchor text rules, max links per post
3. During draft generation or post-finalization, system:
   - Scans all published posts in the domain (if provided)
   - Identifies semantic matches for internal links
   - Suggests anchor text + target URL
4. User reviews suggestions → one-click insertion

**Technical Requirements**:
- Domain crawler (optional: use Screaming Frog API or build lightweight)
- Semantic matching: keyword overlap + embedding similarity
- Link health dashboard: orphaned posts, broken links (like LinkWhisper)
- Storage: Link graph, anchor text preferences

**Key Differentiator** (AI #1's insight):
- Include **"Link Health Panel"** showing metrics: internal/external link ratio, orphan detection, broken link alerts
- This turns a feature into a mini-SEO audit tool

**Success Metrics**:
- Users who enable auto-linking see 2x more internal links per post
- Link coverage score (% posts with ≥3 internal links) increases by 40%
- Upgrade conversion to Pro plan (if gated) increases by 25%

**Priority**: **MEDIUM** (Phase 2 / Pro tier gate)

---

## Part IV: Reconciled Implementation Roadmap

### Phase 1: Iteration & Planning (Months 1-2)

**Goal**: Deliver immediate UX wins and strategic foundation.

**Features**:
1. ✅ Magic Edit Toolbar (Critical Path)
2. ✅ Campaigns (Organizational Foundation)
3. ✅ Content Strategist v1 (Brief + Outline, no advanced SERP yet)

**Why This Order**:
- Magic Edit addresses #1 user complaint (iteration friction)
- Campaigns unlock organizational workflows
- Briefs position us as strategic tool, not just generator

**Resource Estimate**:
- Frontend: 3 weeks (toolbar UI, campaign views, brief builder)
- Backend: 4 weeks (partial regen API, SERP integration, brief storage)
- QA/E2E: 1 week (Playwright tests for new flows)

**Success Gates**:
- All E2E tests pass (including Firefox cross-browser)
- User feedback sessions with 5-10 beta users
- Performance: Magic Edit latency <3s p95

---

### Phase 2: Automation & Scale (Months 3-4)

**Goal**: Deliver high-value automation features for Pro/Agency tiers.

**Features**:
1. ✅ Brand Knowledge Hub
2. ✅ Linking Hub + Auto-Linking
3. ✅ Content Strategist v2 (add supporting fact cards, advanced SERP metrics)

**Why This Order**:
- Brand Knowledge is reusable infrastructure for future features
- Linking Hub is a clear upsell differentiator
- Enhanced briefs leverage existing Brief v1 foundation

**Resource Estimate**:
- Frontend: 4 weeks (knowledge library, linking dashboard, fact card UI)
- Backend: 5 weeks (vector DB, domain crawler, linking engine, advanced SERP)
- QA/E2E: 1 week

**Success Gates**:
- Link health metrics accurate vs manual audit
- Brand Knowledge improves quality scores in blind test
- Conversion to paid tier increases (if gated)

---

### Phase 3: Polish & Distribution (Month 5+)

**Goal**: Round out the platform with workflow efficiency features.

**Features**:
1. ✅ Bulk Generation + Templates
2. ✅ Publishing Calendar + CSV Export
3. ✅ Lightweight Content Score (on-page checklist)
4. ✅ Collaboration & Approvals (enterprise)

**Why This Order**:
- Bulk/calendar features target agencies (volume users)
- Content Score provides feedback loop for quality
- Collaboration enables team workflows

---

## Part V: Risk Analysis & Mitigation

### Technical Risks

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| SERP API rate limits | Medium | High | Implement caching + fallback to free APIs (Google Custom Search) |
| Vector DB performance at scale | High | Medium | Use managed service (Pinecone), lazy loading for large knowledge bases |
| Domain crawler blocked by robots.txt | Medium | Medium | Respect robots.txt, offer manual URL upload as fallback |
| Magic Edit latency >5s | High | Low | Use streaming responses, show "thinking" indicators |

### Product Risks

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Users don't understand Campaigns | Medium | Medium | In-app onboarding tour, suggest first campaign during project creation |
| Auto-linking suggestions feel inaccurate | High | Medium | Start conservative (high relevance threshold), allow user tuning |
| Brand Knowledge doesn't improve output | High | Low | Extensive prompt engineering testing, show "knowledge used" transparency |
| Feature complexity overwhelms new users | Medium | Medium | Tiered onboarding: simple flow first, advanced features gated behind "Pro Tips" |

### Market Risks

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Competitors copy features quickly | Medium | High | Focus on integration quality + UX polish, not just feature parity |
| SERP data costs exceed budget | High | Medium | Start with freemium data sources, premium data as paid add-on |
| Users expect WordPress plugin (like LinkWhisper) | Medium | Medium | Prioritize WordPress API integration in Phase 2 |

---

## Part VI: Success Metrics & OKRs

### Product OKRs (6-Month Horizon)

**Objective 1: Become the Go-To SEO Content Platform**
- KR1: 40% of active users create at least one Brief per month
- KR2: Average Content Score ≥ 75/100 for Brief-generated posts
- KR3: 60% of Pro users enable auto-linking within 30 days

**Objective 2: Accelerate User Workflows**
- KR1: Time-to-publish decreases by 30% (Brief → Draft → Publish)
- KR2: Magic Edit reduces full regenerations by 50%
- KR3: Users with >20 posts adopt Campaigns at 80% rate

**Objective 3: Drive Enterprise Adoption**
- KR1: 25% of teams upload Brand Knowledge assets
- KR2: NPS score ≥ 50 among users with Brand Knowledge
- KR3: 15% conversion from free → Pro tier (vs. current baseline)

### Leading Indicators (Weekly Tracking)

- **Engagement**: Magic Edit usage rate, Brief creation rate
- **Quality**: Draft acceptance %, user-reported satisfaction
- **Retention**: Weekly active users, feature activation rate
- **Revenue**: Trial → paid conversion, Pro feature usage

---

## Part VII: Open Questions for Stakeholder Decision

Before finalizing the roadmap, we need answers to:

### 1. Business Model & Pricing
- Which features are free vs. Pro/Enterprise?
- Recommended gating:
  - **Free**: Magic Edit, Campaigns (3 campaigns/project), Basic Briefs
  - **Pro**: Unlimited campaigns, Brand Knowledge, Auto-Linking, Advanced Briefs
  - **Enterprise**: API access, SSO, Collaboration, Custom SERPs

- **Q**: Do you agree with this gating, or do you want different tiers?

### 2. Technical Infrastructure
- **Q**: Do we have budget for paid SERP APIs (DataForSEO: ~$1k-5k/month) or should we start with free alternatives (Google Custom Search: 100 queries/day)?
- **Q**: Vector DB preference? (Pinecone managed vs. self-hosted Qdrant)
- **Q**: Domain crawler approach? (Build internal, use Screaming Frog API, or partner with Semrush/Ahrefs?)

### 3. Target Customer Prioritization
- **Q**: Should we optimize Phase 1 for individual creators (Magic Edit focus) or agencies (Campaigns + Bulk)?
- Both AIs suggest individual creators first → then scale to agencies.

### 4. Integration Priorities
- **Q**: Which integrations are mandatory for Phase 2?
  - WordPress API (both AIs agree: critical)
  - Google Docs (AI #1 suggests)
  - Google Analytics + Search Console (for content scoring)
  - Ahrefs/Semrush (for premium SERP data)

### 5. Compliance & Data Governance
- **Q**: Any restrictions on crawling user domains or storing third-party content?
- **Q**: Is SOC2/GDPR compliance required for Phase 2 (enterprise features)?

### 6. Team Capacity & Timeline
- **Q**: How many FTE devs are available? (Both AIs estimated 2-3 months with full team)
- **Q**: Is 60-90 day timeline to Phase 1 launch acceptable?

---

## Part VIII: Consolidated Recommendations

### ✅ STRATEGIC APPROVAL GRANTED (October 30, 2025)

**Approval Summary**:
- Product Owner has reviewed and approved the consolidated strategy
- All pending questions have been resolved
- Execution phase is authorized to begin immediately

**Resolved Decisions**:
✅ WordPress integration → **Phase 2 (fast-follow)** - Publishing capability completes the workflow  
✅ Multi-language support → **Phase 3+** - Perfect English-language experience first  
✅ API access for Enterprise → **Phase 3+** - Focus on core product before programmatic access  

---

### Where Both AIs Strongly Agree (High Confidence)

✅ **Magic Edit Toolbar** is the #1 priority (UX quick win)  
✅ **Campaigns** are essential organizational infrastructure  
✅ **Content Briefs** are table-stakes for SEO positioning  
✅ **Auto-Linking** is a valuable Pro tier differentiator  
✅ **Brand Knowledge** is important for enterprise/team users  

### Where AIs Had Different Emphasis (Reconciled)

| Feature | AI #1 Focus | AI #2 Focus | Consolidated Position |
|---------|-------------|-------------|----------------------|
| Content Scoring | Lightweight on-page checklist | Not prioritized | Include in Phase 2 as feedback mechanism |
| Bulk Generation | High priority for agencies | Phase 3 feature | Move to Phase 2 if agency customers prioritized |
| Fact Cards | Supporting citations for briefs | Not mentioned | Include in Brief v2 (Phase 2) |
| Collaboration | Essential for enterprise | Not detailed | Phase 3, but design Brief/Campaign schema now to support it |

### What to Build First (Final Consensus)

**Minimum Viable Strategic Platform (60 days)**:
1. Magic Edit Toolbar (Weeks 1-3)
2. Campaigns (Weeks 2-4)
3. Content Strategist v1: Briefs + Outlines (Weeks 4-8)

**Next Value Layer (Days 60-120)**:
4. Brand Knowledge Hub (Weeks 9-12)
5. Linking Hub + Auto-Linking (Weeks 11-14)
6. Brief v2: Fact Cards + Advanced SERP (Weeks 13-16)

**Scale Features (Day 120+)**:
7. Bulk Generation + Templates
8. Publishing Calendar + Multi-channel
9. Content Score + Quality Metrics
10. Collaboration + Approvals

---

## Part IX: Next Steps → **NOW EXECUTING**

### ✅ Immediate Actions (COMPLETED - Oct 30)
1. ✅ **Stakeholder Review**: Consolidated plan approved by leadership
2. ✅ **Answer Open Questions**: All decisions finalized (see Part VIII)
3. ⏳ **Technical Spike**: Magic Edit toolbar prototype (1-day spike to validate latency)
4. ⏳ **User Research**: Interview 5-8 target users to validate JTBD priorities

### 🚀 Sprint 1 Kickoff (In Progress - Oct 30)
**Focus**: Magic Edit Toolbar implementation (see `SPRINT_1_MAGIC_EDIT_PLAN.md`)

**Parallel Work Tracks**:
1. **Engineering Team**: Deliver Magic Edit Toolbar (Weeks 1-2)
2. **Senior Engineers**: Technical spikes for Phase 2
   - SERP Data API evaluation (DataForSEO vs Google Custom Search vs Serper.dev)
   - Vector DB setup (Qdrant Cloud proof-of-concept)
3. **Design Team**: Create high-fidelity mockups for Brand Knowledge Hub + Brief Builder

### Week 2-3 Actions
1. ✅ **Detailed PRD**: Full spec for Magic Edit + Campaigns (see `CONTENT_STUDIO_MVP_PRD.md`)
2. ⏳ **Schema Design**: Design Campaign + Brief data models (Sprint 2 prep)
3. ⏳ **API Research**: Evaluate SERP API options + costs (technical spike)
4. ⏳ **E2E Test Plan**: Define acceptance criteria for Phase 1 features (in progress)

### Week 4+ Actions
1. ⏳ **Sprint 2 Kickoff**: Campaigns implementation (Nov 13)
2. ⏳ **Sprint 3 Kickoff**: Brand Knowledge Hub (Nov 27)
3. ⏳ **Sprint 4-5 Kickoff**: Brief Builder Part 1 & 2 (Dec 11)
4. ⏳ **Beta Recruitment**: Identify 10-15 pilot users for Phase 1

---

## Appendix A: Competitive Feature Matrix

| Feature | Serelo Current | Jasper | Surfer | Frase | MarketMuse | Copy.ai | Recommendation |
|---------|----------------|--------|--------|-------|------------|---------|----------------|
| Magic Edit | ❌ | ✅ | ❌ | ❌ | ❌ | ✅ | **Build Phase 1** |
| Campaigns | ❌ | ✅ | ❌ | ✅ | ✅ | ❌ | **Build Phase 1** |
| Content Briefs | ❌ | ❌ | ✅ | ✅ | ✅ | ❌ | **Build Phase 1** |
| Brand Voice | ⚠️ (basic) | ✅ | ❌ | ✅ | ❌ | ✅ | **Enhance Phase 2** |
| Auto-Linking | ❌ | ❌ | ✅ | ❌ | ✅ | ❌ | **Build Phase 2** |
| Content Score | ❌ | ❌ | ✅ | ✅ | ✅ | ❌ | **Build Phase 2** |
| Bulk Gen | ⚠️ (limited) | ✅ | ❌ | ❌ | ❌ | ✅ | **Enhance Phase 3** |
| Collaboration | ❌ | ✅ | ⚠️ | ✅ | ✅ | ✅ | **Build Phase 3** |

---

## Appendix B: Sample User Stories

**As a solo content creator**, I want to quickly refine AI-generated paragraphs without regenerating the entire article, so that I can publish faster.  
→ **Solved by**: Magic Edit Toolbar

**As an SEO specialist**, I want to generate content outlines based on what's currently ranking, so that I know my content has a chance to compete.  
→ **Solved by**: Content Strategist (Briefs)

**As an agency account manager**, I want to organize client content into campaigns, so that I can manage multiple clients without confusion.  
→ **Solved by**: Campaigns

**As a content marketer**, I want my AI-generated content to match our brand voice, so that I don't have to manually rewrite for tone.  
→ **Solved by**: Brand Knowledge Hub

**As a power user**, I want the system to automatically suggest internal links between my posts, so that I don't have to manually research and insert them.  
→ **Solved by**: Linking Hub

---

## Appendix C: Technical Architecture Notes

### Magic Edit Toolbar
- **API**: `POST /api/v1/posts/{id}/edit`
  - Body: `{ selection: { start, end }, action: "rewrite|shorten|expand", custom_prompt?: string }`
  - Returns: streaming SSE with replacement text
- **Frontend**: React hook for selection detection, floating portal for toolbar
- **Storage**: Version history in `post_versions` table (max 10 versions)

### Campaigns
- **Schema**: 
  ```sql
  campaigns (
    id, project_id, name, description,
    settings: jsonb, -- { brand_voice, linking_rules, etc. }
    created_at, updated_at
  )
  posts.campaign_id -- FK to campaigns
  ```
- **Migration**: Create default campaign for existing posts

### Content Strategist (Briefs)
- **External APIs**:
  - Option 1: DataForSEO (~$0.05/query) → full SERP data
  - Option 2: Google Custom Search (free 100/day) → basic results
  - Option 3: Serper.dev ($50/5k queries) → middle ground
- **Processing**:
  1. Fetch top 20 SERP results
  2. Extract headings (H1-H3) from HTML
  3. Cluster by semantic similarity
  4. Extract NLP keywords (spaCy or GPT for entity extraction)
  5. Return structured brief JSON
- **Storage**: `briefs` table with `outline: jsonb`, `keywords: text[]`

### Brand Knowledge Hub
- **Storage**:
  - Files in S3/Azure Blob
  - Embeddings in Qdrant/Pinecone
- **Processing**:
  1. Parse uploaded file (PDF → text via PyPDF2)
  2. Chunk into 500-token segments
  3. Generate embeddings (OpenAI text-embedding-3-small)
  4. Store in vector DB with metadata (file name, upload date)
- **Query**: During generation, embed user's topic → retrieve top 5 relevant chunks → inject into prompt

### Linking Hub
- **Crawler**:
  - Option 1: Build with Scrapy (Python) → crawl user's domain
  - Option 2: Use Screaming Frog API (~$200/yr)
  - Option 3: User provides sitemap XML
- **Matching**:
  - Keyword overlap (TF-IDF)
  - Semantic similarity (embeddings cosine distance)
  - Anchor text extraction (noun phrases via spaCy)
- **Rules Engine**:
  - Max links per post
  - Preferred anchor text dictionary
  - External URL whitelist
- **UI**: Table of suggested links with accept/reject

---

## Document Control

**Version**: 1.0  
**Authors**: AI Research Team (Dual Analysis)  
**Status**: Awaiting Stakeholder Approval  
**Next Review**: After open questions answered  

**Approval Required From**:
- [ ] Product Owner
- [ ] Engineering Lead
- [ ] Finance (for SERP API budget)
- [ ] Sales/Marketing (for pricing tiers)

---

**End of Consolidated Strategy Document**
