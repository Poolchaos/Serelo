# Advanced Voice & Style - Phase 1: Expanded Presets
## Implementation Plan & Execution Tracker

**Status:** ✅ COMPLETE
**Started:** 2025-10-24
**Completed:** 2025-10-24
**Priority:** HIGH (Quick Win Feature)

---

## 📋 Executive Summary

Expanding our voice preset system from 4 basic options to 11 comprehensive style presets, with plan-based gating to drive Starter plan upgrades.

**Current State:**
- ✅ 4 voice presets: Professional, Casual, Witty, Technical
- ✅ Voice system fully implemented in backend and frontend
- ✅ Plan gating infrastructure exists (`VOICE_PRESETS` feature)

**Target State:**
- 🎯 11 voice presets with detailed prompt engineering
- 🎯 Plan gating: Free (4 presets) vs Starter+ (11 presets)
- 🎯 Enhanced UI with descriptions and plan upgrade prompts

---

## 🎨 New Voice Presets Specification

### Free Plan (4 Presets - No Change)
1. **Professional** - Formal, authoritative, third-person
2. **Casual** - Conversational, friendly, second-person
3. **Witty** - Playful, clever wordplay, light humor
4. **Technical** - Precise, detailed, code examples

### Starter+ Plan (7 New Presets)
5. **Gen Z** - Current slang, short sentences, lowercase casual
6. **Academic** - Scholarly citations, formal structure, research-focused
7. **Corporate** - Executive summary style, data-driven, business metrics
8. **Storytelling** - Narrative arc, emotional engagement, character-driven
9. **Humorous** - Satire, comedy, clever observations
10. **Inspirational** - Empowering, aspirational, motivational
11. **Conversational** - Warm, relatable, chat-like, friendly questions

---

## 🔧 Implementation Phases

### Phase 1: Backend Foundation ✅ (Estimated: 2 hours)
**Goal:** Add new voice options with robust prompt engineering

#### 1.1 Voice Validation & Constants
- [ ] Update `allowed_voices` list in `backend/app/api/v1/posts.py`
- [ ] Update bulk generation validation
- [ ] Add voice constants file for centralized management
- [ ] Update tests for voice validation

#### 1.2 Prompt Engineering
- [ ] Enhance `backend/app/prompts/v1_0/system.py` with all 11 voice descriptions
- [ ] Create detailed voice guidelines for outline generation
- [ ] Create detailed voice guidelines for section generation
- [ ] Test each voice with sample prompts

#### 1.3 Plan Gating Logic
- [ ] Update `backend/app/core/plan_gating.py` to define voice access rules
- [ ] Create new feature: `ADVANCED_VOICE_PRESETS`
- [ ] Add voice filtering logic based on user plan
- [ ] Update API responses to indicate locked voices

### Phase 2: Frontend UI Updates ✅ (Estimated: 3 hours)
**Goal:** Update all voice dropdowns with plan gating and descriptions

#### 2.1 Voice Configuration
- [ ] Create `frontend/src/config/voices.ts` - centralized voice definitions
- [ ] Define voice metadata (name, description, plan requirement, icon)
- [ ] Export typed voice list for components

#### 2.2 Component Updates
- [ ] Update `ProjectGenerate.tsx` voice dropdown
- [ ] Update `ProjectDetailPage.tsx` voice dropdown
- [ ] Update `BulkGenerationComponent.tsx` voice dropdown
- [ ] Add tooltips/descriptions for each voice
- [ ] Add lock icons for Starter+ voices on Free plan
- [ ] Add upgrade prompt when locked voice selected

#### 2.3 UI/UX Enhancements
- [ ] Create `VoiceSelector` component for consistent UI
- [ ] Add voice preview descriptions
- [ ] Add "Learn More" links for each voice
- [ ] Responsive design for mobile dropdowns

### Phase 3: Testing & Validation ✅ (Estimated: 2 hours)
**Goal:** Comprehensive testing across the stack

#### 3.1 Backend Tests
- [ ] Test new voice validation (valid/invalid voices)
- [ ] Test plan gating (Free user cannot use Starter+ voices)
- [ ] Test bulk CSV with new voices
- [ ] Integration tests for generation with each voice

#### 3.2 Frontend Tests
- [ ] E2E test: Free user sees only 4 voices
- [ ] E2E test: Starter user sees all 11 voices
- [ ] E2E test: Locked voice shows upgrade prompt
- [ ] E2E test: Generation works with each voice preset

#### 3.3 Prompt Quality Tests
- [ ] Manual test: Generate sample post with each voice
- [ ] Verify tone consistency across all sections
- [ ] Verify voice descriptions match output
- [ ] A/B comparison between similar voices (e.g., Casual vs Conversational)

### Phase 4: Documentation & Deployment ✅ (Estimated: 1 hour)
**Goal:** Complete documentation and rollout

#### 4.1 Documentation
- [ ] Update API documentation with new voices
- [ ] Create prompt engineering guide for each voice
- [ ] Update user-facing help articles
- [ ] Document plan gating rules

#### 4.2 Deployment
- [ ] Code review and final testing
- [ ] Deploy backend changes
- [ ] Deploy frontend changes
- [ ] Monitor for errors/issues
- [ ] Announce feature to users

---

## 🚧 Blockers & Dependencies

### Backend Blockers
- ❌ **NONE** - Voice system fully implemented, just needs expansion
- ✅ Plan gating infrastructure exists
- ✅ Prompt system supports dynamic voice injection

### Frontend Blockers
- ❌ **NONE** - Dropdowns already functional
- ✅ Plan information available via `useUserPlan()` hook
- ✅ Upgrade prompts infrastructure exists (see BillingPage)

### Testing Blockers
- ⚠️ **MINOR**: Need to ensure test users have different plans
- ✅ E2E authentication utilities exist
- ✅ Test database supports subscription creation

---

## 📊 Detailed Voice Prompt Engineering

### Voice 5: Gen Z
**Target Audience:** 18-25, social media savvy, TikTok/Instagram users
**Prompt Rules:**
```
- Use current slang: "no cap", "it's giving", "ate", "slay", "lowkey", "highkey"
- Keep sentences under 15 words
- Use lowercase for casual feel (except proper nouns)
- Embrace sentence fragments. Like this.
- Reference current pop culture (but stay timeless)
- Use emojis sparingly in examples (but not in headings)
- Second person ("you") throughout
- Energy level: HIGH
```

### Voice 6: Academic/Scholarly
**Target Audience:** Researchers, educators, students, institutions
**Prompt Rules:**
```
- Use formal academic structure: thesis statement, evidence, conclusion
- Include citations format: (Author, Year)
- Use hedging language: "suggests", "indicates", "may demonstrate"
- Third person throughout
- Complex sentence structure with subordinate clauses
- Technical terminology with proper definitions
- Reference theoretical frameworks
- Include methodology discussions where relevant
- Reading level: Graduate (16+)
```

### Voice 7: Corporate/Executive
**Target Audience:** C-suite, business leaders, enterprise B2B
**Prompt Rules:**
```
- Lead with executive summary
- Data-driven: cite metrics, KPIs, ROI
- Action-oriented: focus on outcomes and deliverables
- Use business jargon appropriately: "synergy", "leverage", "optimize"
- Include strategic implications
- Third person, authoritative
- Bullet points for key takeaways
- Time-conscious: respect reader's time
- Focus on bottom-line impact
```

### Voice 8: Storytelling/Narrative
**Target Audience:** Brand marketers, content creators, case study writers
**Prompt Rules:**
```
- Use narrative structure: setup, conflict, resolution
- Create relatable characters or scenarios
- Use sensory details and vivid imagery
- Build emotional connection
- Include dialogue or quotes where appropriate
- Show, don't tell
- Use story beats: hook, rising action, climax, resolution
- Personal anecdotes and examples
- First or second person for intimacy
```

### Voice 9: Humorous/Satirical
**Target Audience:** Entertainment, creative marketing, viral content
**Prompt Rules:**
```
- Use satire, irony, and clever observations
- Self-deprecating humor where appropriate
- Pop culture references and timely commentary
- Exaggeration for comedic effect
- Witty wordplay and puns (but not groan-worthy)
- Balance humor with information delivery
- Know when to be serious
- Avoid offensive humor (no politics, religion, sensitive topics)
- Conversational, second person
```

### Voice 10: Inspirational/Motivational
**Target Audience:** Coaches, leaders, personal development, wellness
**Prompt Rules:**
```
- Use empowering, aspirational language
- Challenge reader to grow: "Imagine if...", "What if you could..."
- Reference overcoming obstacles
- Include powerful quotes from thought leaders
- Use metaphors and analogies
- Second person, direct address
- Future-focused and optimistic
- Call to action: "Start today", "Take the first step"
- Celebrate small wins and progress
- Inclusive language: "we", "us", "together"
```

### Voice 11: Conversational/Friendly
**Target Audience:** General consumers, lifestyle brands, approachable B2C
**Prompt Rules:**
```
- Warm, welcoming tone like chatting with a friend
- Use rhetorical questions to engage reader
- Simple vocabulary, short paragraphs
- Personal pronouns: "you", "we", "us"
- Relatable examples from everyday life
- Casual transitions: "So,", "Now,", "Here's the thing..."
- Encouraging and supportive
- Light humor without being silly
- Reading level: 6-8th grade
- Feels like a helpful conversation, not a lecture
```

---

## 🧪 Testing Strategy

### Unit Tests (Backend)
```python
# tests/test_voice_presets.py

def test_voice_validation_all_presets():
    """Test that all 11 voices are valid."""
    valid_voices = [
        "Professional", "Casual", "Witty", "Technical",
        "Gen Z", "Academic", "Corporate", "Storytelling",
        "Humorous", "Inspirational", "Conversational"
    ]
    for voice in valid_voices:
        assert is_valid_voice(voice) is True

def test_voice_plan_gating_free_user():
    """Test that free users can only access 4 basic voices."""
    user = create_user(plan="free")
    available_voices = get_available_voices(user)
    assert len(available_voices) == 4
    assert "Gen Z" not in available_voices

def test_voice_plan_gating_starter_user():
    """Test that starter users can access all 11 voices."""
    user = create_user(plan="starter")
    available_voices = get_available_voices(user)
    assert len(available_voices) == 11
    assert "Gen Z" in available_voices
```

### E2E Tests (Frontend)
```typescript
// e2e/voice-presets.spec.ts

test('Free user sees 4 voice options', async ({ page }) => {
  await loginAsFreeUser(page);
  await page.goto('/projects/123/generate');

  const voiceDropdown = page.locator('select[name="voice"]');
  const options = await voiceDropdown.locator('option').count();

  expect(options).toBe(4);
  expect(await voiceDropdown.locator('option:has-text("Gen Z")').count()).toBe(0);
});

test('Starter user sees 11 voice options', async ({ page }) => {
  await loginAsStarterUser(page);
  await page.goto('/projects/123/generate');

  const voiceDropdown = page.locator('select[name="voice"]');
  const options = await voiceDropdown.locator('option').count();

  expect(options).toBe(11);
  expect(await voiceDropdown.locator('option:has-text("Gen Z")').count()).toBe(1);
});

test('Free user clicking locked voice shows upgrade prompt', async ({ page }) => {
  await loginAsFreeUser(page);
  await page.goto('/projects/123/generate');

  // Attempt to select locked voice
  await page.click('button:has-text("View All Voices")');
  await page.click('text=Gen Z');

  // Verify upgrade modal appears
  await expect(page.locator('text=Upgrade to Starter')).toBeVisible();
  await expect(page.locator('text=Unlock 7 additional voice presets')).toBeVisible();
});
```

---

## 📈 Success Metrics

### Technical Metrics
- ✅ All 11 voices validate correctly
- ✅ Zero regression in existing 4 voices
- ✅ Plan gating enforced on backend and frontend
- ✅ All tests passing (unit + E2E)

### Business Metrics (Track post-launch)
- 📊 % of Starter users using new voices
- 📊 Most popular new voice preset
- 📊 Conversion rate: Free users clicking "Upgrade" from voice selector
- 📊 Voice diversity across generated content

### Quality Metrics
- ✅ Each voice produces distinctly different outputs
- ✅ Voice tone consistent across all sections
- ✅ User feedback: Voice matches expectations

---

## 🚀 Rollout Plan

### Stage 1: Backend Deployment
1. Deploy backend with new voices
2. Existing users continue using 4 basic voices (no breaking changes)
3. Monitor error logs for validation issues

### Stage 2: Frontend Deployment
1. Deploy frontend with updated UI
2. Free users see 4 voices (no change to experience)
3. Starter+ users immediately see 11 voices
4. Monitor analytics for upgrade prompt clicks

### Stage 3: Communication
1. Email announcement to Starter+ users: "7 New Voice Presets Available!"
2. In-app notification for Free users: "Unlock 7 new voices with Starter"
3. Blog post: "How to Choose the Perfect Voice for Your Content"
4. Social media: Demo posts in each new voice

---

## 📝 Next Actions (Start Implementation)

**IMMEDIATE:**
1. ✅ Create this implementation plan
2. ⏳ Backend: Update voice constants and validation
3. ⏳ Backend: Enhance system prompts with all 11 voices
4. ⏳ Backend: Implement plan gating logic
5. ⏳ Frontend: Create voices configuration file
6. ⏳ Frontend: Update all voice dropdowns
7. ⏳ Tests: Write comprehensive test suite
8. ⏳ Deploy and monitor

**ESTIMATED TOTAL TIME:** 8 hours (1 full dev day)

---

## ✅ Completion Checklist

### Backend
- [ ] Voice constants updated
- [ ] System prompt enhanced
- [ ] Outline prompt enhanced
- [ ] Section prompt enhanced
- [ ] Plan gating implemented
- [ ] Backend tests passing

### Frontend
- [ ] Voices config created
- [ ] ProjectGenerate updated
- [ ] ProjectDetailPage updated
- [ ] BulkGeneration updated
- [ ] Upgrade prompts added
- [ ] Frontend tests passing

### Quality Assurance
- [ ] Manual testing of all 11 voices
- [ ] Voice tone consistency verified
- [ ] Plan gating working correctly
- [ ] No regressions in existing features
- [ ] Performance impact measured

### Deployment
- [ ] Code reviewed
- [ ] Backend deployed
- [ ] Frontend deployed
- [ ] Monitoring active
- [ ] User communication sent

---

**Document Status:** Living document - update as implementation progresses
**Last Updated:** 2025-10-24
**Next Review:** After Phase 1 completion
