# Legal Review Checklist - Privacy Policy Update

**Product:** Serelo Content Generation Platform
**Date:** 2025-11-08
**Status:** Ready for Legal Counsel Review
**Priority:** CRITICAL - Blocking Production Launch

---

## 📋 Documents for Review

### Primary Documents
1. ✅ **COMPLIANCE_ANSWERS_OFFICIAL.md** - Complete answers to all 18 data protection questions
2. ✅ **privacy_policy_review_2025-10-23.md** - Original legal review with 15 proposed revisions
3. 🔜 **Updated Privacy Policy** - To be drafted based on approved answers

### Supporting Documents
- `docs/operations/BACKUP_RECOVERY.md` - Data backup and disaster recovery procedures
- `docs/operations/SECRET_ROTATION.md` - Security credential rotation procedures
- `backend/app/main.py` - Production configuration validation code

---

## ✅ Questions Answered (All 18)

### Scope & Governance
- [x] Q1: EU/UK/US data processing and representative requirements
- [x] Q2: POPIA Information Officer designation (Phillip-Juan van der Berg)
- [x] Q3: Data Protection Officer status (not required)

### Data Inventory & Purposes
- [x] Q4: Complete data categories by user type
- [x] Q5: Lawful basis for each processing purpose
- [x] Q6: Retention durations by data category

### Third Parties & Transfers
- [x] Q7: Complete sub-processor list with legal entities
- [x] Q8: International transfer mechanisms (SCCs + TIAs)
- [x] Q9: Data storage and processing regions

### Cookies & Consent
- [x] Q10: Cookie usage and consent mechanism (cookieless analytics)
- [x] Q11: GPC/Consent Mode v2 compliance

### AI/Automation
- [x] Q12: OpenAI data usage and training status (training disabled)
- [x] Q13: Retention periods and human review practices
- [x] Q14: Profiling/automated decision-making (none)

### Individual Rights & CPRA
- [x] Q15: Data selling/sharing status (we don't)
- [x] Q16: California consumer rights exercise process
- [x] Q17: Response timelines (30 days GDPR, 45 days CPRA)

### Security & Incidents
- [x] Q18: Breach notification procedures (72-hour timeline)

---

## 🎯 Critical Decisions Made

### 1. Information Officer (POPIA s55)
**Decision:** Phillip-Juan van der Berg (Director)
**Contact:** privacy@artemisinnovations.co.za
**Impact:** Satisfies POPIA s55 requirement for designated Information Officer

### 2. Sub-Processor List
**Confirmed:**
- Paystack (Pty) Ltd - Payment processing - ZA
- OpenAI, L.L.C. - AI generation - US
- Resend Inc. - Transactional email - US
- Plausible Insights OÜ - Analytics - EU
- Sentry (Functional Software, Inc.) - Error monitoring - US

**Action Required:** Execute Data Processing Agreements (DPAs) with each

### 3. International Transfers
**Mechanism:** EU Standard Contractual Clauses (SCCs)
**Implementation:** Incorporated into DPAs with US sub-processors
**Action Required:** Complete Transfer Impact Assessments (TIAs)

### 4. OpenAI Data Handling
**Training Status:** Disabled via zero-retention policy + DPA
**Data Sent:** Text prompts + source document content only
**Retention:** Transient processing only (not stored by OpenAI)
**Region:** US

### 5. Cookie Compliance
**Analytics:** Cookieless (Plausible)
**Marketing Cookies:** None
**Essential Cookies:** Session management only
**Consent Mechanism:** Not required (essential cookies only)
**Future-Proofing:** Cookie Settings link if non-essential cookies added

### 6. Data Retention
- **Account data:** Until deletion (30-day purge, 90 days from backups)
- **Server logs:** 90 days
- **Payment records:** 5-7 years (legal requirement)
- **Support tickets:** 2 years after resolution

### 7. Breach Notification
**Authority:** Within 72 hours of becoming aware
**Individuals:** If high risk to rights/freedoms
**Process:** Internal Incident Response Plan

---

## 📝 Privacy Policy Updates Required

Based on `privacy_policy_review_2025-10-23.md`, the following 15 revisions are needed:

### High Priority (POPIA/GDPR Compliance)
1. ✅ Add Information Officer details (Phillip-Juan van der Berg, privacy@artemisinnovations.co.za)
2. ✅ Add PAIA manual reference (to be published at /legal/paia-manual)
3. ✅ Add complete data categories table (see Q4 answer)
4. ✅ Add lawful basis mapping for each purpose (see Q5 answer)
5. ✅ Add retention schedule by data category (see Q6 answer)
6. ✅ Add sub-processor list with legal entities and regions (see Q7 answer)
7. ✅ Add international transfer section with SCC references (see Q8 answer)
8. ✅ Add data storage locations by type (see Q9 answer)

### AI/OpenAI Transparency
9. ✅ Add AI Processing Transparency section
   - What data sent to OpenAI
   - Training disabled confirmation
   - Zero-retention policy
   - Transient processing only
   - US processing region

### Cookie Compliance
10. ✅ Confirm cookieless analytics approach
11. ✅ Confirm essential cookies only
12. ✅ Add future Cookie Settings mechanism if needed

### California Consumer Rights (CPRA)
13. ✅ Add "We do not sell or share personal information"
14. ✅ Add California consumer rights section
15. ✅ Add identity verification and authorized agent process

### Additional Compliance Elements
16. ✅ Add breach notification commitment (72-hour timeline)
17. ✅ Add supervisory authority contact information
18. ✅ Add right to withdraw consent mechanism
19. ✅ Add response timelines (30 days GDPR, 45 days CPRA)

---

## 🚨 Action Items for Legal Counsel

### Review Tasks
- [ ] **Review COMPLIANCE_ANSWERS_OFFICIAL.md** for legal accuracy
- [ ] **Verify Information Officer designation** is properly documented
- [ ] **Confirm lawful bases** for all processing purposes are appropriate
- [ ] **Validate retention periods** comply with SA/EU/US requirements
- [ ] **Review sub-processor list** - any missing entities?
- [ ] **Assess international transfer mechanisms** (SCCs + TIAs sufficient?)
- [ ] **Verify OpenAI data handling** disclosures are transparent
- [ ] **Confirm cookie compliance** approach (essential-only strategy)
- [ ] **Review breach notification procedures** meet regulatory requirements

### Documentation Tasks
- [ ] **Draft updated Privacy Policy** incorporating all 15 revisions
- [ ] **Prepare PAIA manual** for publication
- [ ] **Draft Data Processing Agreements (DPAs)** for sub-processors
- [ ] **Template Transfer Impact Assessment (TIA)** for US transfers
- [ ] **Review Terms of Service** for consistency with Privacy Policy
- [ ] **Draft cookie consent banner** copy (if future non-essential cookies)

### Compliance Tasks
- [ ] **Confirm EU/UK representative threshold** - when is appointment required?
- [ ] **Verify DPO appointment** - is one required at our scale?
- [ ] **Validate POPIA compliance** - are we meeting all s14-s24 requirements?
- [ ] **Check GDPR Art. 13/14** - are all transparency requirements met?
- [ ] **Assess CCPA/CPRA scope** - are we subject to these laws?
- [ ] **Review right to withdraw consent** - is mechanism clear enough?

---

## ⏱️ Timeline Expectations

### Critical Path
1. **Legal review** of COMPLIANCE_ANSWERS_OFFICIAL.md → **3-5 business days**
2. **Privacy Policy drafting** → **2-3 business days**
3. **DPA execution** with sub-processors → **1-2 weeks** (depends on vendor responsiveness)
4. **TIA completion** → **3-5 business days** (after DPAs executed)
5. **Final legal approval** → **1-2 business days**

### Best Case
**Total:** 2 weeks (expedited review)

### Standard Case
**Total:** 3-4 weeks (standard review process)

---

## 📞 Contacts

**Product Owner / Information Officer:**
Phillip-Juan van der Berg
privacy@artemisinnovations.co.za

**Company:**
ARTEMIS INNOVATIONS (PTY) LTD
Registration: [Company Registration Number]
Region: South Africa

**Primary Data Protection Law:** POPIA (Protection of Personal Information Act, 2013)

---

## 🔒 Confidentiality Notice

This document contains confidential business information and legal strategy. Distribution is restricted to:
- Legal counsel (internal or external)
- Product Owner (Phillip-Juan van der Berg)
- Executive leadership (as needed)

**Do NOT distribute** to development team, contractors, or external parties without explicit approval.

---

## ✅ Success Criteria

This legal review track is **COMPLETE** when:

1. ✅ All 18 compliance questions answered (DONE)
2. ⏳ Legal counsel approves answers
3. ⏳ Updated Privacy Policy drafted and approved
4. ⏳ PAIA manual prepared and published
5. ⏳ DPAs executed with all sub-processors
6. ⏳ TIAs completed for US data transfers
7. ⏳ Final legal sign-off for production launch

**Current Status:** Step 1 complete, Steps 2-7 pending legal counsel engagement

---

**Document Version:** 1.0
**Last Updated:** 2025-11-08
**Next Review:** Upon legal counsel feedback
