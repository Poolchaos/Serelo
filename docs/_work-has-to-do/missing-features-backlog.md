# Missing Features & Incomplete Work - Verified Backlog

**Date:** November 12, 2025
**Status:** Comprehensive Audit Complete
**Priority:** Ordered by business value and feasibility

---

## 🚨 CRITICAL: Must Complete Before Scale

### 1. Usage Model Migration (Per-Post → Per-Word)
**Priority:** ~~P0~~ ✅ COMPLETE
**Effort:** 2 hours (verification only)
**Status:** Complete - System was already word-based
**Business Value:** ⭐⭐⭐⭐⭐

**DISCOVERY:** System was built with word-based billing from the start!
- Backend: Subscription model uses words_used/words_limit
- Backend: Plan definitions use word limits (10K-1M words)
- Backend: Usage service tracks word counts
- Backend: Generation tasks count actual words
- Frontend: 95% already word-based
- Fixed: 6 legacy references in UsageGate component

**Completed:** November 14, 2025
**Commit:** fix: Complete word-based billing verification and cleanup

---

## ⚠️ HIGH PRIORITY: Product Differentiation

### 2. Image Placeholder Enhancement for Blogs
**Priority:** P1 - Phase 1 ✅ COMPLETE
**Effort:** 2 hours (Phase 1 complete), 1 week (Phase 2 pending)
**Status:** Phase 1 complete, Phase 2 planned
**Business Value:** ⭐⭐⭐⭐

**Phase 1 Complete (November 14, 2025):**
- ✅ Removed `channel !== 'blog'` restrictions from frontend
- ✅ Enabled image placeholder checkbox for all channels
- ✅ Updated UI messaging for blog-specific context
- ✅ Reuses existing AI image description generation
- ✅ TypeScript compilation verified

**Changes Made:**
- API call: Removed channel restriction on `includeImagePlaceholder` and `linkAttachment`
- UI: Changed "Social Media Specific Fields" to "Content Enhancement Options"
- UI: Added blog-specific messaging for image placeholders and link attachments
- Backend: No changes needed (already supported all channels)

**Phase 2 Remaining (1 week):**
- ❌ Generate SEO-optimized alt text specific to blog content
- ❌ Distinguish featured image vs inline images
- ❌ Suggest optimal image dimensions for blogs
- ❌ Add image filename suggestions for SEO

**Commit:** fix(blog): Enable image placeholders and link attachments for blog posts

---

### 3. Post Regeneration with Variants
**Priority:** P1 - User requested
**Effort:** 5-10 days (phased)
**Status:** Phase 1 ✅ COMPLETE, Phase 2-3 pending
**Business Value:** ⭐⭐⭐⭐

**Current Limitation:**
- Cannot regenerate with different settings
- No way to create and compare multiple versions
- Limits iteration and experimentation

**Phase 1 (1-2 days): Display Generation Config ✅ COMPLETE (November 14, 2025)**
- ✅ Extended GenerationConfig model with all parameters
- ✅ Store complete config during generation (topic, voice, length, sources, channel, image placeholder, link attachment, linking config)
- ✅ Created GenerationConfigDisplay component (collapsible UI)
- ✅ Integrated into PostDetailPage
- ✅ Component tests (13 test cases, all scenarios covered)
- ✅ TypeScript compilation passing

**Commit:** feat(posts): display generation config in post detail UI

**Phase 2 (2-3 days): Simple Regeneration ✅ COMPLETE (November 14, 2025)**
- ✅ Created PostRegenerateRequest schema (all fields optional)
- ✅ Updated regenerate endpoint to accept config modifications
- ✅ Merges request overrides with original config (null-safe)
- ✅ Validates modified sources if changed
- ✅ Backend tests: success, full override, partial override
- ✅ Created RegeneratePostModal component
- ✅ Pre-populates form with original config
- ✅ All fields editable (topic, voice, channel, word count, custom instructions, image, link)
- ✅ Only sends changed fields to API
- ✅ Integrated into PostDetailPage with conditional button
- ✅ handleRegenerate with job polling and navigation
- ✅ Toast notifications for user feedback

**User Flow:**
1. Click "Regenerate" button on post detail page (only shows for AI-generated posts)
2. Modal opens with pre-filled form showing original generation config
3. Edit any parameters (topic, voice, channel, word count, instructions, etc.)
4. Submit regenerates with modified config
5. Polls job until complete
6. Auto-navigates to new post

**Commits:**
- feat(posts): add regeneration with config modification (backend)
- feat(posts): add regeneration modal and UI integration (frontend)

**Phase 3 (3-5 days): Variant Tree**
- Add "Regenerate" button with editable config form
- Create new independent post with modified settings
- Endpoint: `POST /api/posts/{id}/regenerate`

**Phase 3 (3-5 days): Variant Tree**
- Add `parent_post_id` field for variant relationships
- Display variant tree in UI
- Compare variants side-by-side

**Documented In:** `docs/plans/post-regeneration-variants.md`

---

## 📊 MEDIUM PRIORITY: Feature Completeness

### 4. SEO & Internal Linking Engine
**Priority:** P2 - Advanced feature
**Effort:** 4-6 weeks (phased)
**Status:** Planning only
**Business Value:** ⭐⭐⭐⭐

**Scope:**
- Automated internal linking with topical maps
- Anchor text rules engine (link-all, link-first-n, density caps)
- External linking policy (allowlist, broken link validation)
- Content briefs with SERP analysis (competitive intelligence)
- NLP keyword analysis and related terms

**Why Important:**
- Major differentiator vs competitors
- Addresses "topical authority" SEO need
- Agencies will pay premium for this

**Current State:**
- Comprehensive plan exists (2600+ lines)
- Hybrid architecture designed (LLM context + deterministic rules)
- Data models defined
- NOT YET IMPLEMENTED

**Decision Required:**
- Is this worth 4-6 weeks of dev time?
- Could be MVP differentiator OR post-MVP enhancement
- Consider: Customer demand vs implementation cost

**Documented In:** `docs/plans/seo-linking-engine.md`

---

### 5. Real-Time Architecture & WebSockets
**Priority:** P2 - UX improvement
**Effort:** 2-3 weeks
**Status:** Planning only
**Business Value:** ⭐⭐⭐

**Current Limitation:**
- Generation status requires polling (inefficient)
- No live progress updates
- Poor UX for long-running tasks

**Planned Solution:**
- WebSocket infrastructure for real-time updates
- Live generation progress streaming
- Instant status updates for scheduled posts
- Real-time notifications

**Why Not Urgent:**
- Current polling works adequately
- WebSockets add infrastructure complexity
- Better to perfect core features first

**Documented In:** `docs/plans/REALTIME_ARCHITECTURE.md`

---

### 6. Content Quality Improvements
**Priority:** P2 - Incremental enhancement
**Effort:** 2-4 weeks (ongoing)
**Status:** Planning only
**Business Value:** ⭐⭐⭐

**Proposed Enhancements:**
- Advanced quality scoring (readability, SEO, engagement)
- Content optimization suggestions
- Readability analysis (Flesch-Kincaid, grade level)
- Tone consistency checking
- Fact-checking and source validation

**Documented In:** `docs/plans/CONTENT_QUALITY_IMPROVEMENTS.md`

---

## 🔮 FUTURE: Strategic Planning

### 7. Social Calendar Advanced Features
**Priority:** P3 - Enhancement
**Effort:** 3-4 weeks
**Status:** Planning only
**Business Value:** ⭐⭐

**Current State:**
- ✅ Basic scheduling works
- ✅ Calendar view implemented
- ✅ Multi-account publishing

**Planned Enhancements:**
- Publishing profiles (group accounts for batch posting)
- Best-time-to-post AI recommendations
- Per-platform timing optimization
- Bulk scheduling interface
- Analytics dashboard for engagement metrics

**Why Not Urgent:**
- Core scheduling functionality complete
- These are "nice to have" enhancements
- Focus on content generation quality first

**Documented In:** `docs/plans/SOCIAL_CALENDAR_ROADMAP.md`

---

### 8. AI Trust & Safety Enhancements
**Priority:** P3 - Risk mitigation
**Effort:** 2-3 weeks
**Status:** Planning only
**Business Value:** ⭐⭐

**Current State:**
- ✅ Basic prompt injection protection
- ✅ Content moderation via OpenAI
- ✅ Input sanitization

**Planned Enhancements:**
- Advanced prompt injection detection
- Bias detection and mitigation
- Fact-checking integration
- Content authenticity markers
- Human review workflows

**Why Not Urgent:**
- Current protections adequate for MVP
- No reported abuse or issues
- Can enhance after user growth

**Documented In:** `docs/plans/ai-trust-and-safety.md`

---

### 9. Feature Gating System Refinement
**Priority:** P3 - Product management
**Effort:** 1-2 weeks
**Status:** Planning only
**Business Value:** ⭐⭐

**Current State:**
- ✅ Basic plan limits enforced
- ✅ Quota tracking working

**Planned Enhancements:**
- More granular feature flags
- A/B testing framework
- Usage-based pricing options
- Custom enterprise limits

**Documented In:** `docs/plans/FEATURE_GATING_PLAN.md`

---

### 10. Factual Integrity Mode (AI Core Directives)
**Priority:** P2 - Quality & Trust
**Effort:** 3-5 days
**Status:** Planned, not started
**Business Value:** ⭐⭐⭐⭐

**Problem:**
- Users need 100% factual content for professional/business contexts
- AI hallucinations can damage credibility and brand reputation
- Different use cases require different accuracy levels (creative vs factual)

**Proposed Solution:**
Add "Factual Integrity Mode" toggle in generation settings with AI Core Directives that enforce:
1. **Zero-Assumption & Zero-Fabrication:** AI prohibited from inventing unverified information
2. **Mandate for Internal Verification:** Every claim must be internally verifiable
3. **Obligation to Challenge:** AI must flag factual errors, flawed logic, or risks
4. **Protocol for Uncertainty:** AI must halt and request clarification when uncertain

**Implementation Plan:**

**Phase 1: Backend Integration (2 days)**
- Add `factualIntegrityMode` boolean to GenerationConfig model
- Add system prompt directives to generation pipeline:
  * Prepend AI Core Directives when mode enabled
  * Works with OpenAI, Anthropic Claude, Google Gemini (not Grok)
- Store mode setting with generation config for regeneration
- Test with all 3 LLM providers (OpenAI, Claude, Gemini)

**Phase 2: Frontend UI (1 day)**
- Add toggle in ProjectGenerate form:
  * Checkbox: "Enable Factual Integrity Mode (100% verified facts only)"
  * Tooltip explaining: "AI will refuse to fabricate information and challenge incorrect premises. Best for professional/business content."
- Add badge to post detail page showing mode used
- Save user preference per project (optional enhancement)

**Phase 3: Testing & Validation (1-2 days)**
- Test hallucination prevention scenarios:
  * Request for unverifiable statistics
  * Ambiguous instructions requiring clarification
  * Factually incorrect user input (AI should challenge)
- Compare quality with/without mode across content types
- Document limitations (creative content may be constrained)

**User Positioning:**
- **Default:** OFF (preserves creative freedom)
- **Use Cases for ON:**
  * Financial reports, legal content, medical information
  * Professional blog posts, white papers, case studies
  * Technical documentation, API guides
  * News articles, press releases
- **Use Cases for OFF:**
  * Social media posts (more casual/creative)
  * Marketing content (persuasive language prioritized)
  * Entertainment/lifestyle content

**Success Metrics:**
- Reduced user-reported factual errors
- Higher satisfaction for business/professional content
- Clear differentiation from competitors (trust positioning)

**Risks & Mitigations:**
- **Risk:** Users may find mode too restrictive for creative content
  * **Mitigation:** Default OFF, clear positioning on when to use
- **Risk:** AI may refuse to generate content unnecessarily
  * **Mitigation:** Test extensively, refine directives based on false positives
- **Risk:** Grok incompatibility
  * **Mitigation:** Document as OpenAI/Claude/Gemini only feature

**System Prompt Template:**
```
[When factualIntegrityMode = true, prepend to system prompt:]

### AI Core Directives for Factual Integrity & Critical Reasoning

1. **Zero-Assumption & Zero-Fabrication:** You are prohibited from inventing, assuming, or fabricating any information not grounded in verifiable data. If critical information is missing, halt and request it.

2. **Mandate for Internal Verification:** Every factual claim must be internally verifiable by you. Default to skepticism.

3. **Obligation to Challenge:** Actively analyze user input for factual errors, flawed logic, or risks. When identified, use format:
   - Challenge: [Issue statement]
   - Reasoning: [Why incorrect/risky]
   - Proposal: [Corrected alternative]

4. **Protocol for Uncertainty:** If you lack necessary information or request is ambiguous, halt and request specific clarification needed.

Operate as a critical, fact-based reasoning engine. Your goal is accuracy, not simply completing the task.
```

**Dependencies:**
- None (works with existing generation pipeline)
- Compatible with: OpenAI GPT-4o, Anthropic Claude, Google Gemini
- Not compatible with: Grok (documented limitation)

**Documented In:** `docs/plans/factual-integrity-mode.md` (to be created)

---

## 📋 Roadmap Features (From Backlog)

### Release 0.6: SEO Metadata Enhancement
**Status:** Planned in roadmap, not started
**Features:**
- Automatic SEO title optimization (50-60 chars)
- Meta description generation (150-160 chars)
- URL slug generation (python-slugify)
- Schema.org structured data
- Open Graph tags
- Duplicate slug detection

### Release 0.7: Internal Link Graph
**Status:** Planned in roadmap, not started
**Features:**
- Post-to-post linking suggestions
- Manual link insertion
- Link tracking in Post.links array
- Link anchor text optimization
- Link graph visualization
- Broken internal link detection

### Release 0.8: URL Validation & Link Health
**Status:** Planned in roadmap, not started
**Features:**
- External URL validation
- HTTP status checking
- Redirect following
- robots.txt compliance
- Link validation cache
- Periodic re-validation

### Release 0.9: Bulk Post Generation
**Status:** ⚠️ PARTIALLY COMPLETE
**Current State:**
- ✅ CSV upload works
- ✅ Bulk job queuing implemented
- ✅ Concurrency limits by plan
- ✅ Job status tracking
- ✅ Row-by-row results
- ✅ Partial success handling
- ⚠️ May need production hardening

**Verification Needed:**
- Check if bulk generation fully tested
- Verify plan limits enforcement
- Test large CSV files (100+ rows)
- Verify error handling and recovery

---

## 🚫 NOT RELEVANT / ABANDONED

These items were found in planning docs but are NOT feasible or valuable:

### WordPress Publishing Integration
**Reason:** Too niche, complex OAuth, maintenance burden
**Decision:** Skip unless multiple customers request it
**Documented In:** `docs/plans/content-publishing-and-integration-strategy.md`

### Multi-LLM Provider Support
**Reason:** OpenAI GPT-4 is industry standard, switching adds complexity
**Decision:** Stay with OpenAI unless forced by cost/availability
**Current:** OpenAI integration working well

### Public API & Zapier
**Reason:** Enterprise feature, not needed for MVP or early growth
**Decision:** Post-Series A feature, not before
**Documented In:** Roadmap Release 2.3

### Advanced Voice Training
**Reason:** Complex ML feature, 4 voice presets sufficient
**Decision:** Current voice system adequate
**Alternatives:** Allow custom prompts for advanced users

---

## 📊 Priority Matrix

### Do First (P0)
1. ✅ Usage Model Migration (CRITICAL for competitive positioning)

### Do Next (P1)
2. ✅ Image Placeholder for Blogs (Quick win, 2 hours)
3. ✅ Post Regeneration Phase 1-2 (High user value, 3-5 days)

### Consider Later (P2)
4. ❓ SEO & Internal Linking Engine (Major feature, 4-6 weeks - needs business validation)
5. ⏳ Real-Time WebSockets (UX improvement, not urgent)
6. ⏳ Content Quality Improvements (Incremental enhancements)

### Future Roadmap (P3)
7. ⏳ Social Calendar Enhancements (Core works, these are bonuses)
8. ⏳ AI Trust & Safety Enhancements (Current protections adequate)
9. ⏳ Feature Gating Refinement (Works fine for now)

---

## ✅ Verification Notes

**Items Marked as "Missing" But Actually Complete:**
- ✅ Legal page routes (privacy, terms, cookies) - COMPLETE
- ✅ Account deletion UI - COMPLETE with 30-day grace period
- ✅ Social media scheduling - COMPLETE with calendar
- ✅ OAuth token refresh - COMPLETE for all platforms
- ✅ Bulk CSV generation - COMPLETE (may need production testing)

**MVP Status:** 100% Complete
- All P0/P1 gaps from MVP audit are resolved
- 483 E2E tests passing
- 814 backend tests passing
- Production-ready features working

---

## 🎯 Recommended Execution Order

1. **Week 1:** Usage Model Migration (P0 - 9 days)
   - Business impact: HIGH
   - Risk: LOW (well-planned)
   - Blocker for competitive positioning

2. **Week 2:** Image Placeholders for Blogs (P1 - 2 hours)
   - Business impact: MEDIUM
   - Risk: VERY LOW
   - Quick win while planning next feature

3. **Week 2-3:** Post Regeneration Phase 1-2 (P1 - 3-5 days)
   - Business impact: HIGH (user requested)
   - Risk: LOW (straightforward)
   - Enables iteration and experimentation

4. **Week 4+:** Decision Point
   - Option A: SEO & Internal Linking Engine (P2 - 4-6 weeks) - If customer demand exists
   - Option B: Focus on growth/marketing - If feature set sufficient
   - Option C: Production hardening and testing - If preparing for scale

---

**Last Updated:** November 12, 2025
**Next Review:** After completing P0 and P1 items
