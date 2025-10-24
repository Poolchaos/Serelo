# Voice Presets - Manual Testing Guide

**Feature:** Advanced Voice Presets Phase 1
**Date:** October 24, 2025
**Tester:** You
**Environment:** Local Docker

---

## 🚀 Quick Start

### 1. Restart Services (if needed)
```powershell
# Restart backend (hot-reload should work, but just in case)
docker restart serelo_api

# Frontend should auto-reload via Vite
# If not, refresh browser: Ctrl + Shift + R
```

### 2. Clear Browser Cache
```javascript
// Open browser console (F12) and run:
localStorage.clear();
sessionStorage.clear();
location.reload();
```

---

## ✅ Test Scenarios

### Scenario 1: Free User - 4 Voices Available

**Steps:**
1. Log in as Free plan user (or create new account)
2. Navigate to: Projects → Select Project → Generate tab
3. Find the "Voice / Tone" dropdown

**Expected Results:**
- [ ] Dropdown shows 11 total options
- [ ] 4 voices are selectable:
  - [ ] Professional
  - [ ] Casual
  - [ ] Witty
  - [ ] Technical
- [ ] 7 voices show lock icon (🔒) and are disabled:
  - [ ] Gen Z
  - [ ] Academic
  - [ ] Corporate
  - [ ] Storytelling
  - [ ] Humorous
  - [ ] Inspirational
  - [ ] Conversational
- [ ] Below dropdown: "Some voices require Starter plan or higher. Upgrade now" message appears
- [ ] Clicking upgrade link goes to `/settings/billing`

**Test Voice Selection:**
- [ ] Select "Professional" → works
- [ ] Select "Casual" → works
- [ ] Select "Witty" → works
- [ ] Select "Technical" → works
- [ ] Try to select "Gen Z" → blocked with error toast

---

### Scenario 2: Starter User - All 11 Voices Available

**Steps:**
1. Upgrade account to Starter plan (or log in as Starter user)
2. Navigate to: Projects → Select Project → Generate tab
3. Find the "Voice / Tone" dropdown

**Expected Results:**
- [ ] Dropdown shows 11 total options
- [ ] All 11 voices are selectable (no lock icons)
- [ ] No "upgrade" message below dropdown
- [ ] All voices can be selected without errors

**Test Voice Selection:**
- [ ] Select each voice one by one
- [ ] No errors or toast messages
- [ ] Dropdown updates with selected voice

---

### Scenario 3: Generate Post with New Voice

**Steps:**
1. As Starter user, navigate to Generate tab
2. Enter topic: "The future of AI in healthcare"
3. Select voice: "Academic"
4. Click "Generate Post"

**Expected Results:**
- [ ] Post generation starts successfully
- [ ] No 403 errors (voice locked)
- [ ] No 400 errors (invalid voice)
- [ ] Generation completes
- [ ] Review post content - should use scholarly tone, citations style, formal language

**Test Other Voices:**
- [ ] Generate with "Gen Z" → short sentences, casual slang
- [ ] Generate with "Corporate" → executive summary style, metrics-focused
- [ ] Generate with "Storytelling" → narrative arc, emotional engagement

---

### Scenario 4: Bulk Generation with New Voices

**Steps:**
1. Navigate to: Projects → Advanced tab → Bulk Generator
2. Find "Default Voice" dropdown
3. Test voice selection

**Expected Results:**
- [ ] Free user: Only 4 voices available (same as Scenario 1)
- [ ] Starter user: All 11 voices available (same as Scenario 2)
- [ ] Same lock icon behavior
- [ ] Same upgrade prompt

---

### Scenario 5: Project Detail Page Voice Dropdown

**Steps:**
1. Navigate to: Dashboard → Select Project → Generate tab
2. Test voice dropdown in main project detail view

**Expected Results:**
- [ ] Same voice options as ProjectGenerate page
- [ ] Same plan gating behavior
- [ ] Consistent UI across all generation interfaces

---

## 🐛 Error Cases to Test

### Test 1: API Rejects Invalid Voice
**Steps:**
1. Open browser console (F12)
2. Manually send API request with invalid voice:
```javascript
fetch('/api/v1/posts/generate', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${localStorage.getItem('access_token')}`
  },
  body: JSON.stringify({
    project_id: 'YOUR_PROJECT_ID',
    topic: 'Test topic',
    voice: 'InvalidVoice' // Should fail
  })
});
```

**Expected Results:**
- [ ] Returns HTTP 400 Bad Request
- [ ] Error message: "Invalid voice. Allowed: Professional, Casual, ..."

### Test 2: API Rejects Locked Voice for Free User
**Steps:**
1. As Free user, send API request with locked voice:
```javascript
fetch('/api/v1/posts/generate', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${localStorage.getItem('access_token')}`
  },
  body: JSON.stringify({
    project_id: 'YOUR_PROJECT_ID',
    topic: 'Test topic',
    voice: 'Gen Z' // Should fail for Free user
  })
});
```

**Expected Results:**
- [ ] Returns HTTP 403 Forbidden
- [ ] Error message: "Voice 'Gen Z' requires a Starter or Pro plan. Upgrade to unlock."

---

## 📊 Voice Quality Check

### Generate Sample Posts
Generate one post with each voice and verify tone matches description:

#### Free Voices
- [ ] **Professional** → Formal, third-person, authoritative
- [ ] **Casual** → Conversational, "you" language, friendly
- [ ] **Witty** → Clever wordplay, light humor, engaging
- [ ] **Technical** → Precise, detailed, code examples

#### Starter+ Voices
- [ ] **Gen Z** → Short sentences, current slang, casual
- [ ] **Academic** → Citations, formal structure, scholarly
- [ ] **Corporate** → Executive summary, metrics, ROI-focused
- [ ] **Storytelling** → Narrative arc, emotional, character-driven
- [ ] **Humorous** → Satire, comedy, entertaining
- [ ] **Inspirational** → Empowering, motivational, aspirational
- [ ] **Conversational** → Warm, relatable, friendly questions

---

## ✅ Success Criteria

### Must Pass:
- [x] Backend tests: 35/35 passing ✅
- [ ] Free user sees 4 voices unlocked, 7 locked
- [ ] Starter user sees all 11 voices unlocked
- [ ] Voice selection persists in form
- [ ] API enforces plan gating (403 for locked voices)
- [ ] No console errors in browser
- [ ] Upgrade prompt appears for Free users

### Nice to Have:
- [ ] Voice generation produces distinct tones
- [ ] UI is responsive on mobile
- [ ] Voice descriptions are clear and helpful

---

## 🚨 If Something Doesn't Work

### Frontend Not Showing New Voices?
1. Hard refresh: `Ctrl + Shift + R`
2. Clear cache: `localStorage.clear(); location.reload();`
3. Check console for errors (F12)
4. Verify frontend volume mount is working

### Backend Rejecting Valid Voices?
1. Check Docker logs: `docker logs serelo_api --tail 50`
2. Restart API: `docker restart serelo_api`
3. Verify voice validation in logs

### Plan Gating Not Working?
1. Check user's plan in database/API
2. Verify `subscription` object in frontend
3. Check `useUserPlan()` hook returns correct plan_type
4. Look for console errors related to plan gating

---

## 📝 Test Results Log

**Date Tested:** _____________
**Tester:** _____________
**Environment:** Local Docker

### Test Summary:
- [ ] All scenarios passed
- [ ] Some issues found (list below)
- [ ] Critical issues blocking deployment

**Issues Found:**
1. _______________________________________
2. _______________________________________
3. _______________________________________

**Notes:**
_________________________________________
_________________________________________
_________________________________________

---

## 🎉 Ready for Production?

After successful testing:
- [ ] All test scenarios passed
- [ ] No critical bugs found
- [ ] Voice quality verified
- [ ] Plan gating working correctly
- [ ] Documentation updated

**Sign-off:** ________________ **Date:** ____________

---

**Next Steps After Testing:**
1. Deploy to production (if not already deployed)
2. Monitor analytics for voice usage
3. Collect user feedback
4. Plan Phase 2: Custom Voice Cloning
