# Content Studio MVP - Product Requirements Document
**Product:** Serelo Content Studio  
**Version:** 1.0  
**Date:** October 30, 2025  
**Status:** Draft - Awaiting Approval  
**Owner:** Product Team

---

## Document Structure

1. [Executive Summary](#executive-summary)
2. [Strategic Context](#strategic-context)
3. [Feature Specifications](#feature-specifications)
4. [User Flows & Wireframes](#user-flows--wireframes)
5. [Technical Architecture](#technical-architecture)
6. [Success Metrics](#success-metrics)
7. [Release Plan](#release-plan)
8. [Appendices](#appendices)

---

## Executive Summary

### Overview
The Content Studio MVP transforms Serelo from an AI content generator into a strategic SEO content platform. This 60-day initiative delivers three core features that address the #1 user requests: brand consistency, competitive content planning, and rapid iteration.

### Business Objectives
- **Primary Goal**: Increase user activation (free → active power user) by 40%
- **Secondary Goal**: Drive 25% conversion to paid tier via gated premium features
- **Market Position**: Differentiate from generic AI writers through brand-aware, data-driven workflows

### Target Users
1. **In-house marketing teams** at SMBs (50-200 employees)
2. **Small agile agencies** (3-15 content creators)
3. **Power users**: SEO specialists, content strategists, editors

### MVP Scope (60 Days)
| Feature | Priority | Impact | Effort |
|---------|----------|--------|--------|
| Brand Knowledge Hub | P0 | High | Medium |
| Brief & Outline Builder | P0 | High | Medium |
| Magic Edit Toolbar | P0 | High | Low |

### Success Criteria
- ✅ 50% of active users upload brand knowledge within 30 days
- ✅ 60% of content created via briefs (vs. blank-slate generation)
- ✅ 40% reduction in full regeneration events
- ✅ Time-to-publish decreases by 25%
- ✅ All E2E tests pass (Chromium + WebKit)

### Out of Scope (Phase 2)
- Bulk generation enhancements
- Automated internal linking
- Content score dashboard
- Multi-channel publishing
- Team collaboration features

---

## Strategic Context

### Problem Statement

**Current User Pain Points** (from feedback analysis):
1. **"Help me come up with content ideas based on a keyword"** → Users lack strategic direction
2. **"Help me quickly refine a generated article"** → Iteration requires full regeneration (slow, wasteful)
3. **"Help me organize my content beyond a simple list"** → No campaigns or folders
4. **"Help me implement a linking strategy"** → Manual linking is tedious
5. **"Help me manage content as part of a larger campaign"** → No campaign-level planning

### Market Context

**Competitive Landscape** (from dual-AI analysis):
- **Jasper, Copy.ai**: Strong brand voice features, but expensive ($59-249/mo)
- **Surfer, Frase**: Excellent SERP analysis, but require paid API subscriptions
- **MarketMuse**: Premium content strategy, but complex ($149-599/mo)
- **Serelo Opportunity**: Combine brand-first approach with affordable, self-contained SEO tools

**Key Differentiators**:
1. ✅ **Brand Knowledge Hub**: Multi-modal asset upload (not just voice samples)
2. ✅ **Integrated Fact Cards**: RAG-powered citations directly in outlines
3. ✅ **No External API Dependency**: Self-contained SERP analysis (cost-effective)
4. ✅ **Contextual Editing**: Magic Edit toolbar (Jasper-quality UX at lower price)

### Strategic Decisions

#### Decision 1: Brand-First vs. SEO-First
- **Chosen**: Brand-First (upload knowledge → inform generation)
- **Rationale**: Solves team consistency problem; enables enterprise positioning
- **Trade-off**: Requires vector DB infrastructure

#### Decision 2: SERP Data Strategy
- **Chosen**: Self-contained scraping + on-page analysis
- **Rationale**: Avoid $1k-5k/mo third-party API costs; MVP viability
- **Trade-off**: Less comprehensive than DataForSEO; sufficient for MVP

#### Decision 3: Feature Prioritization
- **Chosen**: Magic Edit → Brand Knowledge → Briefs
- **Rationale**: Quick UX win first, then strategic foundation
- **Trade-off**: Delays bulk/linking features to Phase 2

#### Decision 4: Pricing Tier
- **Chosen**: Free (basic), Pro ($49-79/mo), Enterprise (custom)
- **Gating**: Brand Knowledge + Advanced Briefs gated to Pro tier
- **Rationale**: Balance accessibility with monetization path

---

## Feature Specifications

### Feature 1: Brand Knowledge Hub

#### Overview
A centralized repository for brand assets (guidelines, voice samples, product facts, style rules) that inform all AI content generation.

#### User Story
> "As a marketing manager, I want to upload my brand guidelines, voice samples, and key product facts so that all AI-generated content is consistent and accurate."

#### Functional Requirements

**FR-1.1: Knowledge Asset Upload**
- Users can upload files: `.txt`, `.md`, `.pdf`, `.docx` (max 10MB per file)
- Users can create text snippets directly in UI
- Each asset is tagged: "Brand Voice" | "Product Fact" | "Style Rule" | "General"
- Storage: Encrypted at rest in S3/Azure Blob

**FR-1.2: Knowledge Library Management**
- View all uploaded assets in a table (name, type, date, size)
- Edit/delete individual assets
- Search/filter by tag or filename
- Preview asset content in modal

**FR-1.3: Knowledge Ingestion Pipeline**
- Parse uploaded files → extract text
- Chunk text into 500-token segments
- Generate embeddings (OpenAI `text-embedding-3-small`)
- Store embeddings in vector DB (Pinecone/Qdrant)
- Metadata: `file_id`, `chunk_index`, `tag`, `upload_date`

**FR-1.4: Knowledge Retrieval (RAG)**
- During generation, embed user's topic/brief
- Retrieve top 5 most relevant chunks (cosine similarity > 0.75)
- Inject chunks into generation prompt as context
- Track which assets were used (for audit trail)

**FR-1.5: Knowledge Usage Transparency**
- After generation, show "Knowledge Used" panel
- List assets referenced with excerpt snippets
- Allow users to view full source document

#### Non-Functional Requirements

**NFR-1.1: Performance**
- File upload: < 10s for 10MB file
- Embedding generation: < 30s for 5000-word document
- RAG retrieval: < 2s for top-5 query

**NFR-1.2: Security**
- All files encrypted at rest (AES-256)
- Access control: only project members can view knowledge
- No data used for model training

**NFR-1.3: Scalability**
- Support up to 100 assets per project
- Total storage: 1GB per project (Free), 10GB (Pro)

#### User Interface Requirements

**UI-1.1: Knowledge Hub Page**
- Location: New tab in Project sidebar ("Knowledge")
- Layout: Header with "Upload" button + table of assets
- Table columns: Name | Type | Tag | Date | Actions (Edit, Delete, Preview)

**UI-1.2: Upload Modal**
- Drag-drop file zone
- Tag selector (dropdown: Brand Voice, Product Fact, Style Rule, General)
- Optional: Description text field
- Submit → loading indicator → success/error toast

**UI-1.3: Knowledge Used Panel**
- Location: Right sidebar in post editor (collapsible)
- Content: List of asset cards with:
  - Asset name + icon
  - Excerpt (first 100 chars)
  - "View Full" link
- Empty state: "No knowledge used in this generation"

#### Acceptance Criteria

✅ **AC-1.1**: User can upload a .txt file and see it in Knowledge Library  
✅ **AC-1.2**: User can tag an asset as "Brand Voice"  
✅ **AC-1.3**: When generating content with Brand Knowledge enabled, relevant assets appear in "Knowledge Used" panel  
✅ **AC-1.4**: Deleting an asset removes it from library and vector DB  
✅ **AC-1.5**: Search filters Knowledge Library by filename or tag  

#### Edge Cases & Error Handling

**E-1.1: Unsupported File Type**
- Error: "File type not supported. Please upload .txt, .md, .pdf, or .docx"
- UI: Show error toast, do not upload file

**E-1.2: File Too Large**
- Error: "File exceeds 10MB limit. Please reduce size."
- UI: Show error toast with file size

**E-1.3: Vector DB Unavailable**
- Fallback: Store file but skip embedding generation
- UI: Warning banner "Knowledge will be processed shortly"
- Background: Retry embedding job every 5 minutes

**E-1.4: No Relevant Knowledge Found**
- Behavior: Generation proceeds without knowledge injection
- UI: Knowledge Used panel shows "No relevant knowledge found for this topic"

---

### Feature 2: Brief & Outline Builder

#### Overview
Generate competitive content briefs and structured outlines based on SERP analysis and brand knowledge, with citable fact cards for each section.

#### User Story
> "As a content writer, I want to provide a keyword and get a competitive content brief and an outline with citable facts so I can write a high-quality article faster."

#### Functional Requirements

**FR-2.1: Brief Creation Workflow**
- New page: "Create Brief" within Project
- Input fields:
  - Target keyword (required)
  - Secondary keywords (optional, comma-separated)
  - Competitor URLs (optional, up to 5)
  - Tone/Audience (dropdown: Professional, Casual, Technical, etc.)
- Submit → processing (30-60s) → Brief detail page

**FR-2.2: SERP Analysis Engine**
- Query Google for target keyword (use SerpAPI or Scrapy + proxy)
- Fetch top 20 organic results
- For each result:
  - Extract title, meta description, URL
  - Scrape HTML → extract headings (H1-H3)
  - Count: word count, image count, heading count
- Aggregate data:
  - Average word count, heading count, image count
  - Most common headings (cluster by semantic similarity)
  - NLP keyword extraction (TF-IDF + spaCy entities)

**FR-2.3: Brief Generation**
- Create structured brief JSON:
  ```json
  {
    "target_keyword": "content marketing strategy",
    "suggested_title": "10 Proven Content Marketing Strategies...",
    "meta_description": "Learn the top strategies...",
    "target_word_count": 2500,
    "target_heading_count": 12,
    "target_image_count": 5,
    "nlp_keywords": ["SEO", "audience", "distribution", ...],
    "outline": [ /* see FR-2.4 */ ]
  }
  ```
- Store in `briefs` table with `project_id`, `status`, `created_at`

**FR-2.4: Outline Generation**
- Cluster extracted headings by topic (K-means or hierarchical clustering)
- Generate H2 structure (6-10 sections)
- For each H2, generate 2-4 H3 sub-points
- Example outline:
  ```
  H2: What is Content Marketing Strategy?
    H3: Definition and Core Components
    H3: Why It Matters for Your Business
  H2: Step 1: Define Your Target Audience
    H3: Creating Buyer Personas
    H3: Understanding Pain Points
  ...
  ```

**FR-2.5: Fact Card Generation (RAG)**
- For each outline section (H2 + H3):
  - Embed section heading
  - Query Brand Knowledge Hub (top 3 relevant chunks)
  - Query web snippets from SERP results (extract 2-3 sentences related to heading)
- Create "Fact Card" for each section:
  ```json
  {
    "heading": "Define Your Target Audience",
    "facts": [
      {
        "source": "Brand Knowledge: Marketing Guide 2024.pdf",
        "excerpt": "Our target audience is B2B SaaS companies with 50-200 employees...",
        "type": "internal"
      },
      {
        "source": "HubSpot Blog",
        "url": "https://...",
        "excerpt": "87% of marketers say defining audience is critical...",
        "type": "external"
      }
    ]
  }
  ```

**FR-2.6: Brief → Draft Generation**
- From Brief detail page, user clicks "Generate Draft"
- System uses Brief data + Fact Cards to construct generation prompt
- Prompt structure:
  ```
  You are writing an article with the following brief:
  - Title: {suggested_title}
  - Target Length: {word_count} words
  - Outline: {outline}
  
  Use these facts for each section:
  [Fact Cards]
  
  Brand Context:
  [Relevant Brand Knowledge chunks]
  
  Write a comprehensive, SEO-optimized article...
  ```
- Generate draft → save as Post linked to Brief

**FR-2.7: Brief Management**
- View all briefs in Project: table with keyword, date, status (Draft, In Progress, Published)
- Edit brief (update keywords, outline, manually add fact cards)
- Delete brief
- Duplicate brief (for variations)

#### Non-Functional Requirements

**NFR-2.1: Performance**
- SERP analysis: < 60s for 20 results
- Fact card generation: < 30s per brief
- Brief → Draft generation: < 90s for 2500-word article

**NFR-2.2: Data Quality**
- Heading clustering accuracy: ≥ 80% (manual spot-check)
- Fact card relevance: ≥ 75% (user feedback score)
- NLP keyword overlap with top 10 results: ≥ 60%

**NFR-2.3: Compliance**
- Do not store scraped article content (only metadata + headings)
- Fact cards include source attribution (no hallucinated citations)
- Respect robots.txt when scraping

#### User Interface Requirements

**UI-2.1: Create Brief Page**
- Layout: Centered form with title "Create Content Brief"
- Fields:
  - Target Keyword (text input with char counter)
  - Secondary Keywords (text input, comma-separated)
  - Competitor URLs (repeated text input, max 5)
  - Tone (dropdown with icons)
  - Enable Brand Knowledge (toggle, default ON)
- Submit button: "Analyze & Create Brief"
- Loading state: Progress indicator with messages:
  - "Analyzing SERP results..."
  - "Extracting headings..."
  - "Generating outline..."
  - "Fetching fact cards..."

**UI-2.2: Brief Detail Page**
- Header: Brief title (editable) + status badge
- Tabs: Overview | Outline | Fact Cards | SERP Data
- **Overview Tab**:
  - Suggested title, meta description
  - Target metrics (word count, headings, images) as cards
  - NLP keywords as pills/tags
  - Action button: "Generate Draft from Brief"
- **Outline Tab**:
  - Collapsible H2/H3 tree structure
  - Edit inline (add/remove/reorder headings)
  - Save changes button
- **Fact Cards Tab**:
  - List of sections with fact cards
  - Each card shows source + excerpt
  - "View Full Source" link for brand knowledge
- **SERP Data Tab**:
  - Table of top 20 results (title, URL, word count, headings)
  - Visual charts: avg word count, heading distribution

**UI-2.3: Briefs List Page**
- Location: New tab in Project sidebar ("Briefs")
- Layout: Table with columns:
  - Keyword | Date Created | Status | Actions (View, Edit, Delete, Generate)
- Filter: Status dropdown (All, Draft, In Progress, Published)
- Sort: Date (newest first)
- Empty state: "No briefs yet. Create your first brief to get started!"

#### Acceptance Criteria

✅ **AC-2.1**: User enters keyword "content marketing" and receives brief with 8+ H2 headings  
✅ **AC-2.2**: Outline includes at least one fact card per H2 section  
✅ **AC-2.3**: Fact cards cite both Brand Knowledge (if available) and external sources  
✅ **AC-2.4**: Generated draft follows outline structure (H2/H3 match brief)  
✅ **AC-2.5**: NLP keywords from brief appear in generated draft  
✅ **AC-2.6**: User can edit outline and regenerate draft with updated structure  

#### Edge Cases & Error Handling

**E-2.1: Keyword with No SERP Results**
- Fallback: Use generic outline template (e.g., "Introduction, Benefits, How-To, Conclusion")
- UI: Warning "Limited SERP data available. Using generic structure."

**E-2.2: SERP Scraping Fails (Rate Limited)**
- Fallback: Retry with exponential backoff (3 attempts)
- If all fail: Store brief as "Pending" and retry in background job
- UI: "Brief queued for processing. You'll be notified when ready."

**E-2.3: No Brand Knowledge Available**
- Behavior: Fact cards only include external sources
- UI: Info message "Add brand knowledge for more personalized facts"

**E-2.4: Fact Cards Irrelevant**
- Mitigation: User can manually remove fact cards from Brief detail page
- Feedback: "Report irrelevant fact" button → logs for model improvement

**E-2.5: Competitor URL Scraping Blocked**
- Behavior: Skip that URL, continue with others
- UI: Warning icon next to failed URL with tooltip "Unable to access this URL"

---

### Feature 3: Magic Edit Toolbar

#### Overview
Contextual editing toolbar that appears on text selection, enabling rapid in-place refinement without full regeneration.

#### User Story
> "As an editor, I want to highlight any piece of text and use a simple command to rewrite, shorten, or expand it so I can iterate on content quickly."

#### Functional Requirements

**FR-3.1: Selection Detection**
- Detect text selection in post editor (React contentEditable or draft.js)
- Minimum selection: 10 characters
- Maximum selection: 500 words (longer selections show warning)

**FR-3.2: Toolbar Display**
- Floating toolbar appears above/below selection (avoid viewport overflow)
- Toolbar contains:
  - Preset action buttons: `Rewrite` | `Shorten` | `Expand` | `Change Tone`
  - Custom command text input (placeholder: "e.g., make more technical")
  - Submit button (↵ Enter to execute)
- Toolbar position: centered above selection, or below if near top of viewport
- Dismiss: Click outside selection or press Escape

**FR-3.3: Partial Regeneration API**
- Endpoint: `POST /api/v1/posts/{id}/edit`
- Request body:
  ```json
  {
    "selection": {
      "start": 245,  // character offset
      "end": 389
    },
    "action": "rewrite",  // or "shorten", "expand", "tone"
    "custom_prompt": "make more technical",  // optional
    "context": "... [surrounding paragraphs] ..."  // 200 chars before/after
  }
  ```
- Response: Streaming SSE (Server-Sent Events) with replacement text
- Preserve surrounding text unchanged

**FR-3.4: Streaming Response Handling**
- Stream replacement text token-by-token
- Show loading indicator in toolbar ("Generating...")
- Replace selection text incrementally (typewriter effect)
- On complete: Add accept/reject buttons
  - Accept: Keep new text, hide toolbar
  - Reject: Restore original text, hide toolbar

**FR-3.5: Version History**
- Track each edit as a version in `post_versions` table
- Store: `post_id`, `version_num`, `content_snapshot`, `edit_type`, `timestamp`
- Limit: 10 versions per post (oldest deleted on rollover)
- UI: Version history panel in editor (accessible via icon)
  - Show list of versions with timestamp + edit type
  - Click version → preview diff (show added/removed text)
  - Restore version button

**FR-3.6: Preset Actions**
- **Rewrite**: "Rewrite this text to be clearer and more engaging"
- **Shorten**: "Condense this text by 40% while preserving key points"
- **Expand**: "Expand this text with more detail and examples"
- **Change Tone**: Dropdown appears with options (Professional, Casual, Technical, Friendly) → "Rewrite this in a [tone] tone"

**FR-3.7: Custom Commands**
- Free-form text input for specific edits
- Examples shown in placeholder (rotate on focus):
  - "make this sound more confident"
  - "translate to 5th grade reading level"
  - "add a statistic to support this claim"
- Validation: Min 5 chars, max 100 chars

#### Acceptance Criteria

✅ **AC-3.1**: User selects text, toolbar appears within 100ms  
✅ **AC-3.2**: Click "Rewrite" → replacement text streams in < 5s  
✅ **AC-3.3**: Accepting edit updates post content and hides toolbar  
✅ **AC-3.4**: Rejecting edit restores original text  
✅ **AC-3.5**: Custom command "make more technical" produces appropriate edit  
✅ **AC-3.6**: Version history shows last 10 edits with timestamps  
✅ **AC-3.7**: Restoring previous version reverts to that content

---

*(To be populated)*

---

## User Flows & Wireframes

### Flow 1: Upload Brand Knowledge

**Actor**: Marketing Manager  
**Precondition**: User has Project created

**Steps**:
1. Navigate to Project → "Knowledge" tab (new)
2. Click "Upload Asset" button → Modal appears
3. Drag-drop `brand_guidelines.pdf` OR click to browse
4. Select file → Choose tag: "Brand Voice"
5. Optional: Add description
6. Click "Upload" → Loading indicator
7. Success toast → Asset appears in Knowledge Library

**Postcondition**: Brand knowledge available for generation

---

### Flow 2: Create Content Brief

**Actor**: Content Strategist  
**Precondition**: User has Project

**Steps**:
1. Navigate to Project → "Briefs" tab → Click "Create Brief"
2. Fill form: Target keyword, secondary keywords, URLs, tone
3. Click "Analyze & Create Brief" → Processing (60s)
4. Review Brief Detail: Overview, Outline, Fact Cards, SERP Data
5. (Optional) Edit outline
6. Click "Generate Draft from Brief" → Draft generation (90s)
7. Review draft in Editor

**Postcondition**: Brief stored, Draft ready for editing

---

### Flow 3: Use Magic Edit Toolbar

**Actor**: Content Editor  
**Precondition**: User viewing draft in Post Editor

**Steps**:
1. Select text (mouse drag)
2. Magic Edit toolbar appears (< 100ms)
3. Click "Rewrite" OR enter custom command
4. Loading → Replacement text streams in
5. Click ✓ Accept or ✗ Reject
6. (Optional) View version history → Restore previous version

**Postcondition**: Text edited in-place, version saved

---

## Technical Architecture

### System Components

**Frontend (React/TypeScript)**:
- Knowledge Hub UI (upload, library, preview)
- Brief Builder Form + Detail pages
- Magic Edit Toolbar (floating component)
- Post Editor with version history panel

**Backend (FastAPI/Python)**:
- Knowledge Service (upload, parsing, RAG retrieval)
- Brief Service (SERP analysis, outline generation, fact cards)
- Edit Service (SSE streaming, version management)
- Post Service (CRUD, publishing)

**Data Layer**:
- MongoDB: Projects, briefs, posts, versions, knowledge assets metadata
- Qdrant (Vector DB): Knowledge embeddings for RAG
- S3/Azure Blob: Uploaded files
- Redis: Celery task queue + caching

**External Services**:
- OpenAI API: Text generation + embeddings
- SERP Data: SerpAPI (paid) OR Scrapy crawler (free)

### Key Database Schema

```sql
knowledge_assets (
  id, project_id, filename, file_type, tag, 
  description, file_url, created_at
)

knowledge_chunks (
  id, asset_id, chunk_index, content, 
  embedding VECTOR(1536), created_at
)

briefs (
  id, project_id, target_keyword, secondary_keywords,
  status, suggested_title, target_word_count,
  outline JSONB, fact_cards JSONB, serp_data JSONB,
  created_at, updated_at
)

post_versions (
  id, post_id, version_num, content_snapshot,
  edit_type, custom_prompt, created_at
)
```

### Infrastructure Estimate

**Monthly Costs** (100 active users):
- OpenAI API: ~$500
- Servers + DB: ~$200
- Storage: ~$50
- **Total**: ~$750/mo

---

## Success Metrics

### Product OKRs (90-Day Horizon)

**Objective 1: Increase User Activation**
- KR1: 50% of active users upload ≥1 brand knowledge asset within 30 days
- KR2: 60% of content created via briefs (vs. blank-slate generation)
- KR3: Weekly active users (WAU) increases by 35%

**Objective 2: Improve Content Quality & Velocity**
- KR1: Time-to-publish decreases by 25% (Brief → Draft → Publish)
- KR2: Magic Edit reduces full regenerations by 40%
- KR3: User satisfaction score ≥ 4.2/5 for Brief-generated content

**Objective 3: Drive Paid Conversions**
- KR1: 25% of free users upgrade to Pro tier
- KR2: Pro feature usage rate ≥ 70% (users who enable gated features)
- KR3: Monthly recurring revenue (MRR) increases by 50%

### Leading Indicators (Weekly Tracking)

**Engagement Metrics**:
- Magic Edit toolbar activation rate
- Brief creation rate (briefs/project/week)
- Knowledge asset uploads per project
- Version history usage rate

**Quality Metrics**:
- Draft acceptance rate (% drafts published without major edits)
- User-reported satisfaction (in-app survey after publish)
- Fact card relevance score (user feedback: helpful/not helpful)

**Retention Metrics**:
- Day 7/14/30 retention rates
- Feature activation rate (% users who try each feature)
- Churn rate (monthly)

### Instrumentation Plan

**Analytics Events** (Mixpanel/Amplitude):
- `knowledge_asset_uploaded` (tag, file_type, project_id)
- `brief_created` (keyword, competitor_count, has_brand_knowledge)
- `brief_outline_edited` (changes_count)
- `draft_generated_from_brief` (brief_id, generation_time)
- `magic_edit_used` (action_type, selection_length, success)
- `version_restored` (version_age_minutes)
- `post_published` (source: brief | blank, has_knowledge)

**Performance Monitoring** (DataDog/NewRelic):
- API latency (p50, p95, p99)
- SERP analysis duration
- Knowledge RAG retrieval time
- SSE streaming throughput

---

## Release Plan

### Phase 1: MVP Launch (Days 1-60)

**Week 1-2: Magic Edit Toolbar**
- Backend: SSE endpoint, version history storage
- Frontend: Toolbar component, streaming UI, version panel
- Testing: E2E tests for all preset actions + custom commands
- **Deliverable**: Magic Edit live in staging

**Week 3-4: Brand Knowledge Hub**
- Backend: Upload API, file parsing, embedding pipeline
- Frontend: Knowledge Hub page, upload modal, library table
- Infrastructure: S3 bucket, Qdrant cluster setup
- Testing: E2E for upload, delete, preview
- **Deliverable**: Knowledge Hub live in staging

**Week 5-6: Brief Builder (Part 1: SERP Analysis)**
- Backend: SERP scraper, heading extraction, NLP keywords
- Frontend: Create Brief form, processing UI
- Testing: SERP accuracy validation (manual spot-check)
- **Deliverable**: Brief creation (without fact cards) in staging

**Week 7-8: Brief Builder (Part 2: Outlines & Fact Cards)**
- Backend: Outline generation, RAG fact card pipeline
- Frontend: Brief detail page (tabs), outline editor
- Testing: E2E for full brief → draft workflow
- **Deliverable**: Complete Brief system in staging

**Week 9: Integration & Testing**
- Cross-browser E2E (Chromium + WebKit)
- Performance optimization (caching, lazy loading)
- Security audit (encryption, access control)
- Bug bash with internal team

**Week 10: Beta Launch**
- Deploy to production with feature flag
- Invite 20-30 pilot users
- Collect feedback via in-app surveys
- Monitor metrics dashboard

---

### Phase 2: Enhancements (Days 61-120)

**Planned Features** (Post-MVP):
1. Bulk generation from CSV of briefs
2. Content score dashboard (real-time checklist)
3. Automated internal linking suggestions
4. Publishing calendar view
5. Team collaboration (comments, approvals)

**Rollout Strategy**:
- Gradual rollout (10% → 50% → 100% over 2 weeks)
- A/B test: Brief-generated vs. blank-slate content (quality comparison)
- Pricing gate activation: Brand Knowledge + Advanced Briefs → Pro tier

---

## Appendices

### Appendix A: Competitive Feature Comparison

| Feature | Serelo MVP | Jasper | Surfer | Frase |
|---------|-----------|--------|--------|-------|
| Brand Knowledge Upload | ✅ Multi-file | ✅ Samples only | ❌ | ✅ Rules only |
| Content Briefs with SERP | ✅ | ❌ | ✅ | ✅ |
| Fact Cards (Citations) | ✅ | ❌ | ❌ | ⚠️ Limited |
| Magic Edit Toolbar | ✅ | ✅ | ❌ | ❌ |
| Version History | ✅ | ⚠️ Basic | ❌ | ❌ |
| Self-Contained SERP | ✅ | N/A | ❌ (paid API) | ❌ (paid API) |
| **Price** | **$49-79/mo** | $59-249/mo | $89-219/mo | $45-115/mo |

### Appendix B: Open Questions & Decisions

**Resolved**:
✅ SERP data strategy → Self-contained scraper (no external API dependency)  
✅ Pricing tier → Free (basic) + Pro ($49-79/mo) + Enterprise (custom)  
✅ Vector DB → Qdrant (managed free tier)  
✅ Feature priority → Magic Edit → Knowledge → Briefs  

**Pending** → **RESOLVED** (Oct 30, 2025):
✅ WordPress integration timeline → **Phase 2 (fast-follow)** - Publishing capability is final workflow step  
✅ Multi-language support → **Phase 3+** - Perfect English-language experience first  
✅ API access for Enterprise tier → **Phase 3+** - Focus on core product before programmatic access  

### Appendix C: Risk Register

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| SERP scraping rate-limited | High | Medium | Use rotating proxies, respect rate limits, fallback to SerpAPI |
| Vector DB performance degradation | Medium | Low | Monitor query latency, upgrade to paid Qdrant if needed |
| Fact cards deemed irrelevant by users | High | Medium | Collect feedback, tune similarity threshold, allow manual removal |
| Magic Edit latency >5s | High | Low | Use streaming, show progress, cache embeddings |
| OpenAI API cost overrun | High | Medium | Implement usage caps, optimize prompts, consider GPT-3.5 fallback |

### Appendix D: Glossary

- **RAG**: Retrieval-Augmented Generation (combining knowledge retrieval with LLM generation)
- **SERP**: Search Engine Results Page
- **NLP Keywords**: Natural Language Processing extracted keywords (entities, topics)
- **Fact Card**: Citable excerpt from brand knowledge or web source
- **SSE**: Server-Sent Events (streaming protocol)
- **Brief**: Structured content plan with outline, keywords, and metrics

---

## Document Control

**Version**: 1.0  
**Last Updated**: October 30, 2025  
**Next Review**: Before Sprint 1 kickoff  

**Approval Required From**:
- [x] Product Owner (prioritization) - **APPROVED Oct 30, 2025**
- [ ] Engineering Lead (technical feasibility)
- [ ] Design Lead (UI/UX sign-off)
- [ ] Finance (budget approval for APIs)

**Approval Status**: ✅ **STRATEGICALLY APPROVED - READY FOR EXECUTION**

**Change Log**:
- v1.0 (Oct 30, 2025): Initial PRD created from dual-AI research consolidation
- v1.1 (Oct 30, 2025): Resolved pending questions, received strategic approval, ready for Sprint 1 kickoff

---

**END OF DOCUMENT**
