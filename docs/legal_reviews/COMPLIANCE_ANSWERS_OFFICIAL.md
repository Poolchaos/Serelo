# Privacy Policy Compliance - Official Answers

**Product:** Serelo Content Generation Platform
**Date:** 2025-11-08
**Respondent:** Product Owner - Phillip-Juan van der Berg
**Status:** OFFICIAL - Ready for Legal Review

---

## 📋 Official Responses to Data Protection & Compliance Questionnaire

### **1. Scope & Governance**

#### Q1: Do you process data of EU/UK and US residents? If yes, do you appoint an EU and/or UK representative?

**Answer:**
- Our service is initially targeted at the South African (ZA) market
- However, as a global online service, we anticipate processing data from EU, UK, and US residents
- For our initial launch, we have not yet formally appointed an EU/UK representative
- This requirement will be addressed in accordance with Article 27 of the GDPR as our user base in these regions becomes significant

**Action Required:** Appoint EU/UK representative when EU/UK user base reaches threshold requiring representation.

---

#### Q2: Who is the POPIA Information Officer (name/role/contact)? Do you have a PAIA manual link?

**Answer:**
- **Information Officer:** Phillip-Juan van der Berg (Director)
- **Contact:** privacy@artemisinnovations.co.za
- **PAIA Manual:** Prepared and will be available at `[Website URL]/legal/paia-manual` upon public launch

**Status:** ✅ Information Officer designated

---

#### Q3: Do you have a Data Protection Officer (DPO)? If not, confirm "No DPO appointed."

**Answer:**
- **No DPO appointed**
- Current scale and type of data processing do not mandate a formal DPO appointment under Article 37 of the GDPR

---

### **2. Data Inventory & Purposes**

#### Q4: List all categories of personal data collected (by user type) and the source.

**Answer - Registered Users:**

| Data Category | Description | Source |
|--------------|-------------|---------|
| Account Information | Full Name, Email Address | Direct user input |
| Authentication Credentials | Hashed Password | Direct user input |
| Social Connection Data | Provider Name, Provider-specific User ID, Email, Name | OAuth Provider (post-MVP) |
| Billing Information | Subscription status, plan type, non-sensitive customer ID (no credit card details stored) | Partner - Paystack |
| User-Generated Content | Text prompts, uploaded documents (DOCX, PDF), AI-generated text | Direct user input |
| Technical & Usage Data | IP Address, Browser User-Agent, action logs (project created, post generated) | Direct user interaction |

---

#### Q5: For each purpose, specify the lawful basis and whether it's required vs optional.

**Answer:**

| Purpose | Lawful Basis | Required/Optional |
|---------|-------------|-------------------|
| Account Creation & Service Provision | Performance of a Contract | Required |
| Payment Processing | Performance of a Contract | Required (for paid plans) |
| Service Analytics (Product Improvement) | Legitimate Interest | Required (aggregated/anonymized) |
| Marketing Communications | Consent | Optional (explicit opt-in) |
| Transactional Emails (password reset, billing) | Performance of a Contract | Required |
| Security, Fraud Prevention & Abuse Monitoring | Legitimate Interest | Required |
| AI Content Generation | Performance of a Contract | Required |

---

#### Q6: Provide retention durations or criteria per category.

**Answer:**

| Data Category | Retention Period | Notes |
|--------------|------------------|-------|
| Account Data & User-Generated Content | Active account lifetime | Deleted within 30 days after account deletion; removed from backups within 90 days |
| Server Logs (including IP addresses) | 90 days | For security and troubleshooting |
| Payment Records | 5-7 years | Legal financial record-keeping requirement (SA), retained even after account deletion |
| Support Tickets | 2 years after resolution | To maintain history of user interactions |

---

### **3. Third Parties & Transfers**

#### Q7: Confirm all sub-processors and tools in use.

**Answer:**

| Sub-Processor | Legal Entity | Service | Primary Region |
|--------------|-------------|---------|----------------|
| Payment Processor | Paystack (Pty) Ltd | Payment processing | ZA |
| AI Provider | OpenAI, L.L.C. | Content generation | US |
| Transactional Email | Resend Inc. | Email delivery | US |
| Hosting Provider | TBC (AWS EMEA SARL or Google Cloud EMEA Ltd) | Infrastructure | ZA or EU (planned) |
| Analytics | Plausible Insights OÜ | Cookieless analytics | EU |
| Error Monitoring | Sentry (Functional Software, Inc.) | Error tracking | US |

---

#### Q8: For each non-EEA/UK transfer, specify the transfer mechanism and whether TIAs are performed.

**Answer:**
- While initial focus is ZA, architecting for global compliance
- For data transferred to US (OpenAI, Resend, Sentry):
  - **Transfer Mechanism:** EU Standard Contractual Clauses (SCCs)
  - **Implementation:** Incorporated into Data Processing Agreements (DPAs) with each sub-processor
  - **Transfer Impact Assessments (TIAs):** Will be performed to ensure data is adequately protected

---

#### Q9: Do you store or process data in South Africa, EU, UK, US, or other regions? List data locations by data type.

**Answer:**

| Data Type | Primary Region | Details |
|-----------|---------------|---------|
| Core Application Data (Database, User Content) | South Africa (Cape Town) | Initial launch primary region |
| AI Prompt/Generation Processing | US | Processed by OpenAI |
| Payment Processing | ZA | Processed by Paystack |
| Analytics Processing | EU | Processed by Plausible |

---

### **4. Cookies & Consent**

#### Q10: Do you use analytics/marketing cookies? Which CMP/consent mechanism is implemented? Can users change/withdraw consent?

**Answer:**
- **Cookieless analytics provider:** Plausible (no analytics cookies set)
- **No marketing cookies** used
- **Essential cookies only:** Custom-built consent banner for session management
- **Cookie Settings:** Not currently required (essential cookies only)
- **Future Implementation:** If non-essential cookies added, will implement "Cookie Settings" link in footer for consent management

---

#### Q11: Do you honor GPC (Global Privacy Control) or use Consent Mode v2/TCF?

**Answer:**
- Not currently applicable (no tracking or advertising cookies)
- Privacy-first approach (cookieless analytics, no marketing cookies) aligns with GPC intent

---

### **5. AI/Automation**

#### Q12: What data is sent to OpenAI? Are prompts/outputs used by OpenAI for training? If not, confirm "training disabled."

**Answer:**
- **Data sent to OpenAI:**
  - User's text prompts
  - Text content from selected source documents
  - **No user metadata** sent
- **Training disabled:** Confirmed
- **Zero-retention policy** and Data Processing Addendum in place with OpenAI
- OpenAI does NOT use our users' data for model training

---

#### Q13: How long does OpenAI (and you) retain prompts/outputs? In which region(s)? Any human review?

**Answer:**

| Aspect | Details |
|--------|---------|
| **OpenAI Retention** | Does not retain our data (per agreement); data processed transiently only |
| **Our Retention** | Generated content retained as part of user account data until user deletes post or account |
| **Processing Region** | US (OpenAI) |
| **Human Review** | No human review except when content flagged for Acceptable Use Policy violations or security reasons |

---

#### Q14: Do you perform profiling or automated decision-making affecting legal or similarly significant effects?

**Answer:**
- **No**

---

### **6. Individual Rights & CPRA**

#### Q15: Do you "sell" or "share" personal information under CPRA definitions?

**Answer:**
- **We do not sell or share personal information**

---

#### Q16: How can California consumers exercise rights? Provide identity verification steps and authorized agent process.

**Answer:**
- **Request Method:** Submit formal request to privacy@artemisinnovations.co.za
- **Identity Verification:** Request must originate from email address associated with user's account
- **Authorized Agents:** Process detailed in public-facing Privacy Policy
- **Rights Available:** Know, delete, correct, limit use of sensitive PI, opt-out (though we don't sell/share)

---

#### Q17: Response timelines used for GDPR (30 days) and CPRA (45 days). Confirm or provide different values.

**Answer:**
- **Confirmed:** Committed to responding within legally mandated timelines
  - GDPR: 30 days
  - CPRA: 45 days

---

### **7. Security & Incidents**

#### Q18: Do you have a security incident/breach notification process with target timelines?

**Answer:**
- **Yes** - Internal Incident Response Plan in place
- **Investigation:** Prompt investigation of any suspected breach
- **Authority Notification:**
  - Notify relevant data protection authority (e.g., South African Information Regulator)
  - Without undue delay, not later than **72 hours** after becoming aware (where feasible)
- **Individual Notification:**
  - If breach likely results in high risk to individuals' rights and freedoms
  - Affected individuals notified directly

---

## 📊 Compliance Status Summary

### ✅ Fully Addressed
- POPIA Information Officer designation
- Data inventory and lawful bases
- Retention policies
- Sub-processor identification
- OpenAI data handling transparency
- Breach notification procedures

### ⚠️ Planned Implementation
- EU/UK representative (when user base threshold reached)
- PAIA manual publication (upon public launch)
- Cookie Settings mechanism (if non-essential cookies added)
- Transfer Impact Assessments (TIAs) for US transfers

### 🎯 Action Items for Privacy Policy Update

1. **Add Information Officer details** to Contact section
2. **Expand data categories section** with complete inventory
3. **Add lawful basis mapping** for each purpose
4. **Add retention schedule table** by data category
5. **Add complete sub-processor list** with regions
6. **Add international transfer section** with SCC references
7. **Add AI Processing Transparency section** with OpenAI details
8. **Add California Consumer Rights (CPRA) section**
9. **Add breach notification commitment**
10. **Add "Changes to Policy" notification process**

---

## 🔄 Next Steps

1. **Legal Review:** Submit these answers and proposed privacy policy updates to legal counsel
2. **PAIA Manual:** Finalize and publish PAIA manual at designated URL
3. **Privacy Policy Update:** Implement all 15 proposed revisions from legal review document
4. **Cookie Banner:** Verify essential cookie banner is compliant
5. **DPA Execution:** Ensure all sub-processors have signed DPAs with SCCs
6. **TIA Documentation:** Complete Transfer Impact Assessments for US data transfers
7. **Training:** Brief team on data handling procedures and individual rights fulfillment

---

## 📞 Contacts

**Product Owner / Information Officer:** Phillip-Juan van der Berg
**Email:** privacy@artemisinnovations.co.za
**Company:** ARTEMIS INNOVATIONS (PTY) LTD
**Region:** South Africa

---

**Document Control:**
- **Version:** 1.0
- **Date:** 2025-11-08
- **Next Review:** Upon legal counsel feedback
- **Approval Required:** Legal Counsel + Information Officer
