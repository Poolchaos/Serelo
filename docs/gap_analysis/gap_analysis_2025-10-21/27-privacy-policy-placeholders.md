# Implementation Plan: Privacy Policy Placeholder Fix

**Gap ID:** GAP-C06
**Priority:** HIGH (Legal Compliance)
**Category:** Compliance & Legal
**Estimated Effort:** 2 days
**Dependencies:** None

---

## Overview

**Problem:** Privacy policy contains placeholder text like "[COMPANY_LEGAL_NAME]", "[ADDRESS]", "[DPO_EMAIL]" instead of actual company information. This creates legal risks:
- Policy may be deemed invalid or unenforceable
- Users cannot contact company about data rights
- GDPR/POPIA non-compliance (must provide real contact information)
- Unprofessional appearance damages trust

**Risk Level:** HIGH
- **Legal Invalidity:** Privacy policy may not be legally binding
- **GDPR Violation:** Art. 13/14 require clear identity and contact info
- **POPIA Violation:** Sec. 18 requires information officer details
- **User Trust:** Obvious placeholders erode confidence

**Current State:**
```
Privacy Policy

[COMPANY_LEGAL_NAME] ("we", "us", "our") operates the Serelo platform...

Contact Us:
Email: [PRIVACY_EMAIL]
Address: [COMPANY_ADDRESS]
DPO: [DPO_NAME] at [DPO_EMAIL]
```

**Target State:**
```
Privacy Policy

Artemis Innovations (Pty) Ltd ("we", "us", "our") operates the Serelo platform...

Contact Us:
Email: privacy@artemisinnovations.co.za
Address: 123 Business Street, Cape Town, 8001, South Africa
Data Protection Officer: Jane Smith at dpo@artemisinnovations.co.za
```

---

## Required Information

### Company Information

| Field | Value | Source |
|-------|-------|--------|
| **Legal Name** | [To be provided] | Company registration |
| **Registration Number** | [To be provided] | CIPC certificate |
| **Physical Address** | [To be provided] | Company records |
| **Country of Registration** | South Africa | Known |
| **Website** | https://app.serelo.artemisinnovations.co.za/ | Known |

### Contact Information

| Field | Value | Purpose |
|-------|-------|---------|
| **General Email** | contact@artemisinnovations.co.za | General inquiries |
| **Privacy Email** | privacy@artemisinnovations.co.za | GDPR/POPIA requests |
| **Support Email** | support@artemisinnovations.co.za | Technical support |
| **DPO Name** | [To be appointed] | GDPR requirement |
| **DPO Email** | dpo@artemisinnovations.co.za | Data protection queries |

### Legal Representatives

| Role | Name | Contact |
|------|------|---------|
| **Information Officer** | [To be appointed] | POPIA requirement (South Africa) |
| **EU Representative** | [If targeting EU] | GDPR Art. 27 (non-EU companies) |
| **Data Protection Officer** | [Optional but recommended] | GDPR Art. 37 |

---

## Implementation Plan

### Phase 1: Gather Information (Day 1, 4 hours)

**Step 1.1: Complete Information Checklist**

Create: `docs/legal/PRIVACY_POLICY_INFORMATION.md`

```markdown
# Privacy Policy Information Checklist

## Company Details

- [ ] **Legal Entity Name:** _______________________
- [ ] **Registration Number:** _______________________
- [ ] **Registration Country:** South Africa
- [ ] **Physical Address:**
  - Street: _______________________
  - City: _______________________
  - Province: _______________________
  - Postal Code: _______________________
  - Country: South Africa

## Contact Information

- [ ] **General Inquiries Email:** contact@artemisinnovations.co.za
- [ ] **Privacy/DPO Email:** privacy@artemisinnovations.co.za
- [ ] **Support Email:** support@artemisinnovations.co.za
- [ ] **Phone Number (Optional):** _______________________

## GDPR/POPIA Officers

- [ ] **Information Officer (POPIA - Required):**
  - Name: _______________________
  - Email: _______________________
  - Phone: _______________________

- [ ] **Data Protection Officer (Optional):**
  - Name: _______________________
  - Email: dpo@artemisinnovations.co.za
  - Phone: _______________________

- [ ] **EU Representative (If targeting EU market):**
  - Company: _______________________
  - Address: _______________________
  - Contact: _______________________

## Sub-processors

- [ ] **OpenAI:**
  - DPA Status: [ ] Requested [ ] Signed
  - Location: United States
  - Purpose: AI content generation

- [ ] **Paystack:**
  - DPA Status: [ ] Requested [ ] Signed
  - Location: Nigeria
  - Purpose: Payment processing

- [ ] **Microsoft (LinkedIn API):**
  - DPA Status: [ ] Standard DPA applies
  - Location: Global
  - Purpose: Social media integration

- [ ] **Meta (Facebook API):**
  - DPA Status: [ ] Standard DPA applies
  - Location: Global
  - Purpose: Social media integration

## Legal Review

- [ ] Privacy policy reviewed by legal counsel: Yes [ ] No [ ]
- [ ] Reviewer: _______________________
- [ ] Date: _______________________
- [ ] Signed off by: _______________________
```

**Step 1.2: Set Up Email Aliases**

```powershell
# If using Google Workspace or Office 365
# Create email aliases in admin console:
# - privacy@artemisinnovations.co.za
# - dpo@artemisinnovations.co.za
# - contact@artemisinnovations.co.za
# - support@artemisinnovations.co.za

# All can forward to same inbox initially
# Separate later as team grows
```

---

### Phase 2: Update Privacy Policy (Day 1, 4 hours)

**Step 2.1: Create Environment Variables**

Update: `.env.example`

```env
# Company Legal Information
COMPANY_LEGAL_NAME="Artemis Innovations (Pty) Ltd"
COMPANY_REGISTRATION_NUMBER="2024/123456/07"
COMPANY_ADDRESS="123 Business Street, Cape Town, 8001, South Africa"

# Contact Information
CONTACT_EMAIL="contact@artemisinnovations.co.za"
PRIVACY_EMAIL="privacy@artemisinnovations.co.za"
SUPPORT_EMAIL="support@artemisinnovations.co.za"

# POPIA Information Officer (Required for South Africa)
INFORMATION_OFFICER_NAME="John Doe"
INFORMATION_OFFICER_EMAIL="privacy@artemisinnovations.co.za"
INFORMATION_OFFICER_PHONE="+27 21 123 4567"

# Data Protection Officer (Optional but recommended)
DPO_NAME="Jane Smith"
DPO_EMAIL="dpo@artemisinnovations.co.za"
DPO_PHONE="+27 21 123 4567"

# EU Representative (Only if targeting EU market)
EU_REPRESENTATIVE_NAME=""
EU_REPRESENTATIVE_ADDRESS=""
EU_REPRESENTATIVE_EMAIL=""
```

**Step 2.2: Update Backend Configuration**

Update: `backend/app/core/config.py`

```python
class Settings(BaseSettings):
    # Existing settings...

    # Company legal information
    COMPANY_LEGAL_NAME: str = "Artemis Innovations (Pty) Ltd"
    COMPANY_REGISTRATION_NUMBER: str = "2024/123456/07"
    COMPANY_ADDRESS: str = "123 Business Street, Cape Town, 8001, South Africa"

    # Contact information
    CONTACT_EMAIL: str = "contact@artemisinnovations.co.za"
    PRIVACY_EMAIL: str = "privacy@artemisinnovations.co.za"
    SUPPORT_EMAIL: str = "support@artemisinnovations.co.za"

    # POPIA Information Officer
    INFORMATION_OFFICER_NAME: str = "John Doe"
    INFORMATION_OFFICER_EMAIL: str = "privacy@artemisinnovations.co.za"
    INFORMATION_OFFICER_PHONE: str = "+27 21 123 4567"

    # Data Protection Officer
    DPO_NAME: Optional[str] = None
    DPO_EMAIL: Optional[str] = "dpo@artemisinnovations.co.za"
    DPO_PHONE: Optional[str] = None

    # EU Representative (if applicable)
    EU_REPRESENTATIVE_NAME: Optional[str] = None
    EU_REPRESENTATIVE_ADDRESS: Optional[str] = None
    EU_REPRESENTATIVE_EMAIL: Optional[str] = None

    class Config:
        env_file = ".env"
```

**Step 2.3: Update Privacy Policy Template**

Update: `frontend/src/pages/legal/Privacy.tsx`

```tsx
/**
 * Privacy Policy with dynamic company information.
 */
import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';

interface CompanyInfo {
  legal_name: string;
  registration_number: string;
  address: string;
  contact_email: string;
  privacy_email: string;
  information_officer: {
    name: string;
    email: string;
    phone: string;
  };
  dpo?: {
    name: string;
    email: string;
    phone?: string;
  };
  eu_representative?: {
    name: string;
    address: string;
    email: string;
  };
}

export function Privacy() {
  const { data: companyInfo } = useQuery({
    queryKey: ['company-info'],
    queryFn: async () => {
      const response = await api.get('/public/company-info');
      return response.data as CompanyInfo;
    }
  });

  if (!companyInfo) {
    return <div>Loading...</div>;
  }

  return (
    <div className="max-w-4xl mx-auto p-8 prose">
      <h1>Privacy Policy</h1>
      <p><em>Last Updated: {new Date().toLocaleDateString()}</em></p>

      <section>
        <h2>1. Introduction</h2>
        <p>
          {companyInfo.legal_name} (Registration No: {companyInfo.registration_number})
          ("we", "us", "our") operates the Serelo platform at https://app.serelo.artemisinnovations.co.za/.
        </p>
        <p>
          This Privacy Policy explains how we collect, use, and protect your personal
          information in compliance with:
        </p>
        <ul>
          <li>Protection of Personal Information Act, 2013 (POPIA) - South Africa</li>
          <li>General Data Protection Regulation (GDPR) - European Union</li>
          <li>Electronic Communications and Transactions Act, 2002 (ECTA) - South Africa</li>
        </ul>
      </section>

      {/* ... rest of privacy policy ... */}

      <section>
        <h2>12. Contact Information</h2>

        <h3>General Inquiries:</h3>
        <p>
          Email: <a href={`mailto:${companyInfo.contact_email}`}>
            {companyInfo.contact_email}
          </a>
        </p>

        <h3>Privacy & Data Protection:</h3>
        <p>
          Email: <a href={`mailto:${companyInfo.privacy_email}`}>
            {companyInfo.privacy_email}
          </a>
        </p>

        <h3>Information Officer (POPIA):</h3>
        <p>
          {companyInfo.information_officer.name}<br />
          Email: <a href={`mailto:${companyInfo.information_officer.email}`}>
            {companyInfo.information_officer.email}
          </a><br />
          Phone: {companyInfo.information_officer.phone}
        </p>

        {companyInfo.dpo && (
          <>
            <h3>Data Protection Officer (DPO):</h3>
            <p>
              {companyInfo.dpo.name}<br />
              Email: <a href={`mailto:${companyInfo.dpo.email}`}>
                {companyInfo.dpo.email}
              </a>
              {companyInfo.dpo.phone && <><br />Phone: {companyInfo.dpo.phone}</>}
            </p>
          </>
        )}

        {companyInfo.eu_representative && (
          <>
            <h3>EU Representative (GDPR Article 27):</h3>
            <p>
              {companyInfo.eu_representative.name}<br />
              {companyInfo.eu_representative.address}<br />
              Email: <a href={`mailto:${companyInfo.eu_representative.email}`}>
                {companyInfo.eu_representative.email}
              </a>
            </p>
          </>
        )}

        <h3>Postal Address:</h3>
        <address>{companyInfo.address}</address>
      </section>

      <section>
        <h2>13. Supervisory Authorities</h2>

        <h3>South Africa (POPIA):</h3>
        <p>
          Information Regulator (South Africa)<br />
          Website: <a href="https://www.justice.gov.za/inforeg/" target="_blank" rel="noopener">
            www.justice.gov.za/inforeg
          </a><br />
          Email: inforegulator@justice.gov.za
        </p>

        <h3>European Union (GDPR):</h3>
        <p>
          You have the right to lodge a complaint with your local Data Protection Authority.
          Find your DPA: <a href="https://edpb.europa.eu/about-edpb/about-edpb/members_en" target="_blank" rel="noopener">
            EDPB Member List
          </a>
        </p>
      </section>
    </div>
  );
}
```

**Step 2.4: Create Company Info API Endpoint**

Create: `backend/app/api/v1/public.py`

```python
"""
Public API endpoints (no authentication required).
"""
from fastapi import APIRouter
from app.core.config import settings

router = APIRouter()


@router.get("/company-info")
async def get_company_info():
    """
    Get company information for privacy policy and legal pages.

    This endpoint is public (no auth required) so privacy policy can be
    accessed before user registration.
    """
    info = {
        "legal_name": settings.COMPANY_LEGAL_NAME,
        "registration_number": settings.COMPANY_REGISTRATION_NUMBER,
        "address": settings.COMPANY_ADDRESS,
        "contact_email": settings.CONTACT_EMAIL,
        "privacy_email": settings.PRIVACY_EMAIL,
        "information_officer": {
            "name": settings.INFORMATION_OFFICER_NAME,
            "email": settings.INFORMATION_OFFICER_EMAIL,
            "phone": settings.INFORMATION_OFFICER_PHONE
        }
    }

    # Optional fields
    if settings.DPO_NAME:
        info["dpo"] = {
            "name": settings.DPO_NAME,
            "email": settings.DPO_EMAIL,
            "phone": settings.DPO_PHONE
        }

    if settings.EU_REPRESENTATIVE_NAME:
        info["eu_representative"] = {
            "name": settings.EU_REPRESENTATIVE_NAME,
            "address": settings.EU_REPRESENTATIVE_ADDRESS,
            "email": settings.EU_REPRESENTATIVE_EMAIL
        }

    return info
```

Register in `backend/app/main.py`:

```python
from app.api.v1 import public

# Public endpoints (no auth)
app.include_router(public.router, prefix="/api/v1/public", tags=["Public"])
```

---

### Phase 3: Legal Review & Validation (Day 2, 8 hours)

**Step 3.1: Complete Information Gathering**

```powershell
# Schedule meeting with:
# 1. Company founders (get legal entity details)
# 2. Legal counsel (review final policy)
# 3. Compliance officer (verify POPIA/GDPR requirements)

# Checklist:
# [ ] Obtained company registration certificate
# [ ] Verified physical address
# [ ] Set up privacy@ email alias
# [ ] Appointed Information Officer
# [ ] (Optional) Appointed DPO
# [ ] Reviewed by legal counsel
# [ ] Signed off by management
```

**Step 3.2: Create Legal Review Checklist**

Create: `docs/legal/PRIVACY_POLICY_REVIEW_CHECKLIST.md`

```markdown
# Privacy Policy Review Checklist

## Completeness Check

- [ ] No placeholder text remains (search for `[` and `]`)
- [ ] Company legal name accurate
- [ ] Registration number correct
- [ ] Physical address complete and current
- [ ] All email addresses functional and monitored
- [ ] Information Officer details accurate
- [ ] DPO details accurate (if applicable)
- [ ] EU Representative details accurate (if applicable)

## POPIA Compliance (South Africa)

- [ ] Information Officer appointed and named
- [ ] Purpose of processing clearly stated
- [ ] Legal basis for processing identified
- [ ] Data subject rights explained (Sec. 23-27)
- [ ] Retention periods specified
- [ ] Security measures described
- [ ] Cross-border transfer details provided
- [ ] Complaint process to Information Regulator explained

## GDPR Compliance (European Union)

- [ ] Data Controller identity clear
- [ ] Legal basis for processing identified (Art. 6)
- [ ] Data subject rights explained (Art. 15-22)
- [ ] DPO contact provided (if required by Art. 37)
- [ ] EU Representative contact (if Art. 27 applies)
- [ ] Data retention periods specified
- [ ] International data transfers explained
- [ ] Right to lodge complaint explained

## Content Accuracy

- [ ] Sub-processors list complete and accurate
- [ ] Data categories list complete
- [ ] Processing purposes accurate
- [ ] Third-party services correctly described
- [ ] Cookie policy matches actual cookies used
- [ ] Links to external resources work

## Language & Clarity

- [ ] Written in plain, clear language
- [ ] No complex legal jargon without explanation
- [ ] Formatting makes sections easy to find
- [ ] Table of contents provided
- [ ] Contact information prominent
- [ ] Last updated date accurate

## Legal Review

- [ ] Reviewed by qualified legal counsel
- [ ] Reviewer name: _______________________
- [ ] Review date: _______________________
- [ ] Changes recommended: [ ] Yes [ ] No
- [ ] Final approval: [ ] Yes [ ] No
- [ ] Approved by: _______________________
- [ ] Approval date: _______________________

## Deployment

- [ ] Updated in production
- [ ] Users notified of changes (if material changes)
- [ ] Previous version archived
- [ ] Effective date set

---

**Signatures:**

Legal Counsel: __________________ Date: __________

Management: __________________ Date: __________

Information Officer: __________________ Date: __________
```

**Step 3.3: Automated Placeholder Check**

Create: `scripts/check_placeholders.py`

```python
"""
Check for remaining placeholders in legal documents.
"""
import re
from pathlib import Path


def check_file_for_placeholders(file_path: Path) -> list[str]:
    """Check file for placeholder patterns."""
    placeholders = []

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

        # Find all text in square brackets
        matches = re.findall(r'\[([^\]]+)\]', content)

        # Filter out markdown links and likely non-placeholders
        for match in matches:
            # Skip if it's a link (contains http or www)
            if 'http' in match.lower() or 'www.' in match.lower():
                continue

            # Skip if it's a short word (likely not a placeholder)
            if len(match) < 3:
                continue

            # Flag as potential placeholder
            placeholders.append(match)

    return placeholders


def main():
    """Check all legal documents."""
    legal_files = [
        'frontend/src/pages/legal/Privacy.tsx',
        'frontend/src/pages/legal/Terms.tsx',
        'docs/legal/PRIVACY_POLICY.md',
        'docs/legal/TERMS_OF_SERVICE.md'
    ]

    found_placeholders = False

    for file_path in legal_files:
        path = Path(file_path)
        if not path.exists():
            print(f"⚠️  File not found: {file_path}")
            continue

        placeholders = check_file_for_placeholders(path)

        if placeholders:
            found_placeholders = True
            print(f"❌ {file_path}")
            for placeholder in placeholders:
                print(f"   - [{placeholder}]")
        else:
            print(f"✅ {file_path}")

    if found_placeholders:
        print("\n❌ Placeholders found! Update before deployment.")
        exit(1)
    else:
        print("\n✅ No placeholders found. Legal documents ready.")
        exit(0)


if __name__ == "__main__":
    main()
```

Run check:
```powershell
python scripts/check_placeholders.py
```

---

## Verification Checklist

- [ ] Information gathering checklist completed
- [ ] Email aliases set up and tested
- [ ] Environment variables configured
- [ ] Company info API endpoint created
- [ ] Privacy policy updated with real information
- [ ] Terms of service updated with real information
- [ ] No placeholder text remains
- [ ] Automated placeholder check passes
- [ ] Legal counsel review completed
- [ ] Management sign-off obtained
- [ ] Changes deployed to production
- [ ] Users notified (if material changes)

---

## Success Criteria

1. ✅ No placeholder text (e.g., `[COMPANY_NAME]`) in any legal document
2. ✅ Company legal name, registration number, and address accurate
3. ✅ All email addresses (privacy@, dpo@) functional and monitored
4. ✅ Information Officer appointed and contact details provided
5. ✅ DPO appointed (if applicable) with contact details
6. ✅ Legal counsel reviewed and approved privacy policy
7. ✅ Management signed off on final policy
8. ✅ Automated placeholder check integrated into CI/CD
9. ✅ POPIA and GDPR requirements met
10. ✅ Privacy policy publicly accessible before registration

**Estimated Total Time:** 2 days (1 day for information gathering + legal review, 1 day for implementation)

---

## Post-Implementation

### Annual Review

Privacy policy should be reviewed annually:
- [ ] Check if processing purposes changed
- [ ] Verify sub-processor list current
- [ ] Update last modified date
- [ ] Notify users of material changes
- [ ] Archive previous version

### Ongoing Maintenance

- [ ] Monitor privacy@ email for requests
- [ ] Respond to data subject requests within 30 days (POPIA) / 1 month (GDPR)
- [ ] Update policy when new data processing activities added
- [ ] Track policy version history

---

## Related Gaps

- **GAP-C01:** Data Processing Agreements (list sub-processors in policy)
- **GAP-C03:** Account deletion (reference right to erasure)
- **GAP-C05:** Cookie consent (reference cookie policy)
- **GAP-C07:** Data export (reference right to data portability)

---

**Status:** � In Progress
**Assigned To:** Management
**Started:** 2025-10-21
**Completed:** [DATE]
**Verified By:** [Legal Counsel]
