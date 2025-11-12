# 04: Onboarding Experience

**Priority:** P0 - Activation
**Effort:** 5-7 days
**Business Value:** ⭐⭐⭐⭐⭐
**Phase:** 1 (Month 2)

---

## Purpose

Create interactive first-post wizard to reduce time-to-value from 5-10 minutes to 60 seconds and increase activation rate from ~30% to ~70%.

---

## Problem Statement

**Current Experience:**
1. User signs up
2. Lands on empty dashboard
3. Must figure out: Create project → Upload sources → Navigate to generate tab → Fill complex form
4. **Time:** 5-10 minutes, high abandonment

**Competitor Comparison:**
- Jasper: Interactive tutorial with sample document
- Copy.ai: Pre-filled workflow templates
- Writesonic: One-click sample generation

---

## Expected Outcome

**First-Post Wizard (60 seconds):**
1. Welcome screen with sample topics
2. User selects OR enters custom topic
3. One-click generation (pre-filled defaults, system-provided sources)
4. Success: Preview + next steps

**Benefits:**
- Immediate "aha moment" (see what AI can do)
- Reduced activation friction
- Higher conversion to paying users
- Lower support burden

---

## User Value

**For Users:**
- Instant value demonstration
- No learning curve for first experience
- Clear next steps after wizard

**For Business:**
- Activation rate: 30% → 70% (estimated)
- Faster user feedback loop
- More users reach paid plans

---

## Implementation Plan

### Wizard Flow

```tsx
// frontend/src/components/FirstPostWizard.tsx
const FirstPostWizard = () => {
  const [step, setStep] = useState(1);

  // Step 1: Welcome + Topic Selection
  <WelcomeScreen>
    <h1>Let's create your first AI-generated post in 60 seconds</h1>
    <TopicSelector
      sampleTopics={[
        "Benefits of Remote Work",
        "How to Save Money in 2025",
        "Healthy Eating Tips for Busy Professionals",
      ]}
      onSelect={(topic) => {
        // Pre-fill generation form with:
        // - Selected topic
        // - Voice: Professional
        // - Length: Feature (1500 words)
        // - Sources: System-provided sample sources
        startGeneration(topic);
      }}
    />
  </WelcomeScreen>

  // Step 2: Generating (with tips)
  <GeneratingScreen>
    <ProgressBar value={progress} />
    <RotatingTips tips={[
      "💡 Upload your own documents for brand-consistent content",
      "💡 Schedule posts directly to LinkedIn from here",
      "💡 Try different voice presets to match your brand tone",
    ]} />
  </GeneratingScreen>

  // Step 3: Success
  <SuccessScreen post={generatedPost}>
    <h2>🎉 Your first post is ready!</h2>
    <PostPreview post={post} />
    <NextSteps>
      <Button onClick={() => navigate(`/posts/${post.id}`)}>
        View & Edit Post
      </Button>
      <Button variant="secondary" onClick={skipToProjects}>
        Upload Your Own Sources
      </Button>
      <Button variant="tertiary" onClick={skipToSocial}>
        Connect Social Accounts
      </Button>
    </NextSteps>
  </SuccessScreen>
};
```

### System-Provided Sample Sources

**Create sample content library:**
- Remote work benefits article
- Personal finance tips guide
- Health and wellness tips document

**Store as system sources:**
```python
# backend/scripts/seed_sample_sources.py
SAMPLE_SOURCES = {
    "remote_work": {
        "title": "Remote Work Research Insights",
        "content": "...(2000 words of remote work benefits data)...",
    },
    "money_saving": {
        "title": "Personal Finance Best Practices",
        "content": "...(2000 words of savings tips)...",
    },
    # ...
}
```

---

## Completion Definition

**Done When:**
1. ✅ Wizard appears on first login (not repeat visits)
2. ✅ Sample topics generate successfully
3. ✅ Generation completes in <90 seconds
4. ✅ Success screen shows clear next steps
5. ✅ Users can skip wizard (dismiss button)
6. ✅ Activation rate measured (target >60%)
7. ✅ A/B test: wizard vs no wizard

---

**Implementation Owner:** Frontend Team Lead
**Estimated Completion:** Week 1-2 of Month 2
