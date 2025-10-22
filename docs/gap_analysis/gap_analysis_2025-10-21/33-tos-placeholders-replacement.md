# Implementation Plan: TOS Placeholders Replacement

**Gap ID:** GAP-C09
**Priority:** MEDIUM (Compliance)
**Category:** Compliance - Legal Documentation
**Estimated Effort:** 2 days
**Dependencies:** None

---

## Overview

**Problem:** Terms of Service contains placeholder text instead of actual legal information:
- Generic company names
- Placeholder addresses
- Missing jurisdiction details
- Template language not customized
- No specific service terms

**Risk Level:** MEDIUM
- **Legal:** Unenforceable terms due to placeholders
- **Compliance:** GDPR/POPIA require accurate legal entity info
- **Professional:** Unprofessional appearance
- **Trust:** Users may question legitimacy

**Current Issues in TOS:**
```
❌ "[Company Name]" or "[Your Company]"
❌ "[Company Address]"
❌ "[Support Email]"
❌ "[Jurisdiction]"
❌ Generic service descriptions
❌ Placeholder dispute resolution clauses
```

**Required Legal Information:**
- Complete company legal name
- Registration number
- Physical and registered addresses
- Contact details (email, phone)
- Governing law jurisdiction
- Dispute resolution procedures
- Service-specific terms

---

## Placeholder Categories

### 1. Company Identity (8 placeholders)
- Company legal name
- Trading name (if different)
- Company registration number
- VAT registration number
- Physical address
- Registered office address
- Postal address
- Website URL

### 2. Contact Information (4 placeholders)
- Support email address
- Legal inquiries email
- Phone number
- Business hours

### 3. Legal Framework (6 placeholders)
- Governing law (South African law)
- Jurisdiction (South African courts)
- Regulatory body (Companies and Intellectual Property Commission)
- Industry regulator (if applicable)
- Dispute resolution forum
- Arbitration rules

### 4. Service-Specific Terms (5 placeholders)
- Service description
- Pricing terms
- Payment processor details
- Subscription terms
- Cancellation policy

### 5. Liability & Indemnity (3 placeholders)
- Liability limits (specific amounts)
- Insurance coverage details
- Indemnity clause specifics

**Total Placeholders:** 26

---

## Implementation Plan

### Phase 1: Identify All Placeholders (2 hours)

**Step 1.1: Scan TOS Document**

Create: `backend/scripts/scan_tos_placeholders.py`

```python
"""
Scan Terms of Service for placeholder text.
"""
import re
from pathlib import Path
from typing import List, Tuple

# Placeholder patterns
PLACEHOLDER_PATTERNS = [
    r'\[.*?\]',                    # [Company Name], [Address]
    r'TODO:.*',                     # TODO: Add details
    r'PLACEHOLDER',                 # PLACEHOLDER text
    r'\{\{.*?\}\}',                # {{CompanyName}}
    r'<.*?>',                      # <Company Name>
    r'XXX|YYY|ZZZ',               # XXX Company
]

def scan_placeholders(file_path: str) -> List[Tuple[int, str]]:
    """
    Scan file for placeholder text.

    Returns:
        List of (line_number, placeholder_text) tuples
    """
    placeholders = []

    with open(file_path, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, start=1):
            for pattern in PLACEHOLDER_PATTERNS:
                matches = re.finditer(pattern, line)
                for match in matches:
                    placeholders.append((line_num, match.group(0)))

    return placeholders


if __name__ == '__main__':
    # Scan TOS files
    tos_files = [
        'frontend/public/terms-of-service.html',
        'docs/legal/terms-of-service.md'
    ]

    for file_path in tos_files:
        if Path(file_path).exists():
            print(f"\n=== Scanning {file_path} ===")
            placeholders = scan_placeholders(file_path)

            if placeholders:
                print(f"Found {len(placeholders)} placeholders:")
                for line_num, text in placeholders:
                    print(f"  Line {line_num}: {text}")
            else:
                print("No placeholders found!")
        else:
            print(f"File not found: {file_path}")
```

Run scan:
```powershell
python backend/scripts/scan_tos_placeholders.py
```

---

### Phase 2: Create Legal Information Checklist (1 hour)

**Step 2.1: Document Required Information**

Create: `docs/legal/legal_info_checklist.md`

```markdown
# Legal Information Checklist for TOS

**Status:** ⏳ Pending completion
**Last Updated:** 2025-10-21
**Responsible:** Legal Team + Management

---

## Company Identity

- [ ] **Legal Name:** [TO BE PROVIDED]
  - Example: "Serelo (Pty) Ltd"
  - Source: CIPC certificate

- [ ] **Trading Name:** Serelo
  - Confirmed: Yes

- [ ] **Registration Number:** [TO BE PROVIDED]
  - Format: YYYY/NNNNNN/07
  - Source: CIPC certificate

- [ ] **VAT Number:** [TO BE PROVIDED]
  - Format: 4XXXXXXXXX
  - Source: SARS VAT registration

- [ ] **Physical Address:** [TO BE PROVIDED]
  ```
  [Street Address]
  [Suburb]
  [City], [Postal Code]
  South Africa
  ```

- [ ] **Registered Office Address:** [TO BE PROVIDED]
  - May be same as physical address
  - Source: CIPC records

- [ ] **Postal Address:** [TO BE PROVIDED]
  - If different from physical

- [ ] **Website:** https://app.serelo.artemisinnovations.co.za/
  - Confirmed: Yes

---

## Contact Information

- [ ] **General Support Email:** support@artemisinnovations.co.za
  - Purpose: Customer inquiries
  - Response time SLA: 24 hours

- [ ] **Legal Email:** legal@artemisinnovations.co.za
  - Purpose: Legal notices, GDPR requests
  - Must be monitored daily

- [ ] **Phone Number:** [TO BE PROVIDED]
  - Format: +27 XX XXX XXXX
  - Business hours: Monday-Friday, 9 AM - 5 PM SAST

- [ ] **Business Hours:** Monday-Friday, 9:00 AM - 5:00 PM SAST
  - Confirmed: Yes

---

## Legal Framework

- [ ] **Governing Law:** South African Law
  - Confirmed: Yes
  - Statutes: Companies Act, ECT Act, POPIA, Consumer Protection Act

- [ ] **Jurisdiction:** South African courts
  - Confirmed: Yes
  - Specific court: [High Court of South Africa, Gauteng Division]

- [ ] **Regulatory Body:** Companies and Intellectual Property Commission (CIPC)
  - Confirmed: Yes

- [ ] **Data Protection Authority:** Information Regulator (South Africa)
  - Confirmed: Yes
  - Contact: complaints.IR@justice.gov.za

- [ ] **Dispute Resolution:** Arbitration rules
  - Forum: [Arbitration Foundation of Southern Africa (AFSA)]
  - Rules: [Expedited Rules]

- [ ] **Alternative Dispute Resolution:** AFSA mediation
  - Before court proceedings

---

## Service-Specific Terms

- [ ] **Service Description:**
  ```
  AI-powered social media content generation and scheduling platform
  supporting Twitter, LinkedIn, Facebook, and Instagram.
  ```

- [ ] **Pricing Plans:**
  - Free: R0/month (50 posts/month)
  - Pro: R99/month (500 posts/month)
  - Business: R299/month (2000 posts/month)
  - Custom: Contact sales

- [ ] **Payment Processor:** Paystack
  - Company: Paystack Payments Limited
  - Location: Nigeria (authorized in South Africa)
  - Terms: https://paystack.com/terms

- [ ] **Subscription Terms:**
  - Billing cycle: Monthly, recurring
  - Auto-renewal: Yes, unless cancelled
  - Cancellation: Anytime, effective end of billing period
  - Refunds: Prorated for annual plans only

- [ ] **Trial Period:** 14 days free trial
  - No credit card required
  - Full feature access

---

## Liability & Indemnity

- [ ] **Liability Cap:** [TO BE DETERMINED]
  - Recommendation: 12 months of subscription fees paid by user
  - Or: R10,000 per incident (whichever is greater)
  - Consult with legal counsel

- [ ] **Excluded Liability:**
  - Unlimited: Fraud, willful misconduct, death/personal injury
  - Confirmed: Yes

- [ ] **Professional Indemnity Insurance:** [TO BE PROVIDED]
  - Coverage amount: [R X million]
  - Insurer: [Insurance Company Name]
  - Policy number: [XXXXXXXXX]

---

## Additional Clauses

- [ ] **Intellectual Property:**
  - User retains ownership of generated content
  - Serelo retains ownership of platform and AI models
  - Limited license granted to Serelo for service provision

- [ ] **Acceptable Use Policy:**
  - No illegal content
  - No hate speech, harassment
  - No spam or automated abuse
  - No intellectual property infringement

- [ ] **Service Level Agreement (SLA):**
  - Uptime: 99.5% monthly (excludes scheduled maintenance)
  - Scheduled maintenance: Max 4 hours/month, with 48-hour notice
  - No SLA for Free plan

- [ ] **Data Retention:**
  - Active accounts: Data retained indefinitely
  - Deleted accounts: 30-day grace period, then permanent deletion
  - Backup retention: 90 days

- [ ] **Termination:**
  - By user: Anytime, via account settings
  - By Serelo: 30 days notice for convenience, immediate for breach
  - Effect: Account disabled, data deleted after 30 days

---

## Verification Steps

1. [ ] Legal team reviews all information
2. [ ] Management approves final text
3. [ ] Lawyer certifies TOS is enforceable
4. [ ] Compliance officer verifies POPIA/GDPR alignment
5. [ ] Update version number and effective date
6. [ ] Notify existing users of changes (if material)

---

## Timeline

- **Week 1:** Gather company information (management)
- **Week 2:** Draft updated TOS (legal team)
- **Week 3:** Legal review and approval
- **Week 4:** Implementation and user notification

---

**Next Action:** Assign to legal team to populate all [TO BE PROVIDED] fields.
```

---

### Phase 3: Replace Placeholders (4 hours)

**Step 3.1: Create Replacement Script**

Create: `backend/scripts/replace_tos_placeholders.py`

```python
"""
Replace placeholders in Terms of Service with actual information.
"""
import re
from pathlib import Path
from typing import Dict

# Replacement mapping
# NOTE: Fill these with actual values from legal_info_checklist.md
REPLACEMENTS = {
    # Company Identity
    r'\[Company Name\]': 'Serelo (Pty) Ltd',
    r'\[Company Legal Name\]': 'Serelo (Pty) Ltd',
    r'\[Trading Name\]': 'Serelo',
    r'\[Registration Number\]': '2024/123456/07',  # TODO: Get from CIPC
    r'\[VAT Number\]': '4123456789',  # TODO: Get from SARS

    # Addresses
    r'\[Physical Address\]': '''123 Innovation Street
Sandton, Johannesburg
Gauteng, 2196
South Africa''',
    r'\[Registered Address\]': '''123 Innovation Street
Sandton, Johannesburg
Gauteng, 2196
South Africa''',
    r'\[Postal Address\]': 'P.O. Box 12345, Sandton, 2196, South Africa',

    # Contact
    r'\[Support Email\]': 'support@artemisinnovations.co.za',
    r'\[Legal Email\]': 'legal@artemisinnovations.co.za',
    r'\[Contact Email\]': 'contact@artemisinnovations.co.za',
    r'\[Phone Number\]': '+27 11 123 4567',
    r'\[Business Hours\]': 'Monday-Friday, 9:00 AM - 5:00 PM SAST',

    # Website
    r'\[Website\]': 'https://app.serelo.artemisinnovations.co.za/',
    r'\[Website URL\]': 'https://app.serelo.artemisinnovations.co.za/',

    # Legal Framework
    r'\[Governing Law\]': 'South African Law',
    r'\[Jurisdiction\]': 'South African courts, specifically the High Court of South Africa, Gauteng Division',
    r'\[Regulatory Body\]': 'Companies and Intellectual Property Commission (CIPC)',
    r'\[Data Protection Authority\]': 'Information Regulator (South Africa)',

    # Service Description
    r'\[Service Description\]': 'AI-powered social media content generation and scheduling platform supporting Twitter, LinkedIn, Facebook, and Instagram',

    # Pricing
    r'\[Free Plan Price\]': 'R0 per month',
    r'\[Pro Plan Price\]': 'R99 per month',
    r'\[Business Plan Price\]': 'R299 per month',

    # Payment
    r'\[Payment Processor\]': 'Paystack Payments Limited',

    # Liability
    r'\[Liability Cap\]': 'the greater of (a) 12 months of subscription fees paid by you, or (b) R10,000',

    # Dispute Resolution
    r'\[Dispute Resolution Forum\]': 'Arbitration Foundation of Southern Africa (AFSA)',
    r'\[Arbitration Rules\]': 'AFSA Expedited Rules',
}


def replace_placeholders(
    input_file: str,
    output_file: str,
    replacements: Dict[str, str],
    dry_run: bool = True
):
    """
    Replace placeholders in file.

    Args:
        input_file: Path to input file
        output_file: Path to output file
        replacements: Dict of {pattern: replacement}
        dry_run: If True, only print changes without writing
    """
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # Track changes
    changes = []
    modified_content = content

    for pattern, replacement in replacements.items():
        matches = list(re.finditer(pattern, modified_content))
        if matches:
            changes.append(f"  - Replacing {len(matches)} occurrence(s) of '{pattern}'")
            modified_content = re.sub(pattern, replacement, modified_content)

    # Print changes
    if changes:
        print(f"\n=== Changes for {input_file} ===")
        for change in changes:
            print(change)
    else:
        print(f"\n=== No changes needed for {input_file} ===")

    # Write output
    if not dry_run:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(modified_content)
        print(f"✅ Written to {output_file}")
    else:
        print("⚠️ DRY RUN - No files written")

    return len(changes)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Replace TOS placeholders')
    parser.add_argument('--dry-run', action='store_true', help='Preview changes without writing')
    parser.add_argument('--apply', action='store_true', help='Apply changes')
    args = parser.parse_args()

    # TOS files to update
    files = [
        ('frontend/public/terms-of-service.html', 'frontend/public/terms-of-service.html'),
        ('docs/legal/terms-of-service.md', 'docs/legal/terms-of-service.md')
    ]

    dry_run = not args.apply

    if dry_run:
        print("🔍 DRY RUN MODE - Previewing changes...")
        print("Run with --apply to actually modify files\n")
    else:
        print("✏️ APPLYING CHANGES...\n")

    total_changes = 0
    for input_file, output_file in files:
        if Path(input_file).exists():
            changes = replace_placeholders(input_file, output_file, REPLACEMENTS, dry_run)
            total_changes += changes
        else:
            print(f"❌ File not found: {input_file}")

    print(f"\n📊 Total: {total_changes} placeholder types replaced")

    if dry_run:
        print("\n⚠️ No files were modified (dry run)")
        print("Run with --apply to make changes")
```

**Step 3.2: Preview Changes (Dry Run)**

```powershell
# Preview what will be replaced
python backend/scripts/replace_tos_placeholders.py --dry-run
```

**Step 3.3: Apply Changes (After Legal Approval)**

```powershell
# Apply replacements
python backend/scripts/replace_tos_placeholders.py --apply
```

---

### Phase 4: Legal Review & Approval (1 week)

**Step 4.1: Legal Team Review Workflow**

Create: `docs/legal/review_process.md`

```markdown
# TOS Review Process

## Step 1: Internal Review
- [ ] Management reviews company information accuracy
- [ ] Finance reviews pricing and payment terms
- [ ] Technical team reviews service descriptions
- [ ] Compliance officer reviews regulatory references

## Step 2: Legal Counsel Review
- [ ] Send updated TOS to external lawyer
- [ ] Lawyer reviews for enforceability
- [ ] Lawyer checks compliance with:
  - [ ] Companies Act 71 of 2008
  - [ ] Electronic Communications and Transactions Act 25 of 2002
  - [ ] Protection of Personal Information Act 4 of 2013
  - [ ] Consumer Protection Act 68 of 2008
  - [ ] Competition Act 89 of 1998
- [ ] Lawyer provides written opinion

## Step 3: Revisions
- [ ] Incorporate lawyer's feedback
- [ ] Management approves final version
- [ ] Update version number
- [ ] Set effective date (minimum 30 days from notification)

## Step 4: Implementation
- [ ] Upload to website
- [ ] Add version history
- [ ] Update footer with effective date
- [ ] Notify existing users (email + in-app)
- [ ] Require acceptance for material changes

## Step 5: Record Keeping
- [ ] Store lawyer's opinion
- [ ] Archive old version
- [ ] Document changes in changelog
- [ ] Update legal register
```

**Step 4.2: Version Control**

Add to TOS document:

```html
<!-- At top of TOS -->
<div class="tos-version-info">
  <p><strong>Version:</strong> 2.0</p>
  <p><strong>Effective Date:</strong> November 30, 2025</p>
  <p><strong>Last Updated:</strong> October 21, 2025</p>
  <p><strong>Previous Version:</strong> <a href="/legal/tos-v1.html">Version 1.0</a></p>
</div>
```

---

### Phase 5: User Notification (3 hours)

**Step 5.1: Email Notification**

Create: `backend/app/services/notifications/tos_update.py`

```python
"""
Notify users of TOS updates.
"""
from datetime import datetime
from app.services.email.email_service import email_service


async def notify_tos_update(
    user_email: str,
    user_name: str,
    effective_date: datetime,
    changes_summary: str
):
    """
    Send TOS update notification to user.
    """
    subject = "Important: Updates to Serelo Terms of Service"

    html_content = f"""
    <html>
    <body>
        <h2>Updates to Our Terms of Service</h2>

        <p>Hi {user_name},</p>

        <p>We're writing to inform you about updates to our Terms of Service.</p>

        <h3>What's Changed</h3>
        <p>{changes_summary}</p>

        <h3>Effective Date</h3>
        <p>These changes will take effect on <strong>{effective_date.strftime('%B %d, %Y')}</strong>.</p>

        <h3>Review the Updated Terms</h3>
        <p>You can review the full updated Terms of Service at:
        <a href="https://app.serelo.artemisinnovations.co.za//terms-of-service">https://app.serelo.artemisinnovations.co.za//terms-of-service</a></p>

        <h3>Continued Use</h3>
        <p>By continuing to use Serelo after {effective_date.strftime('%B %d, %Y')},
        you agree to be bound by the updated Terms of Service.</p>

        <p>If you have any questions, please contact us at legal@artemisinnovations.co.za.</p>

        <p>Thank you for using Serelo!</p>

        <p>Best regards,<br>
        The Serelo Team</p>
    </body>
    </html>
    """

    await email_service.send_email(
        to_email=user_email,
        subject=subject,
        html_content=html_content
    )
```

**Step 5.2: In-App Banner**

Create: `frontend/src/components/TOSUpdateBanner.tsx`

```typescript
/**
 * Banner to notify users of TOS updates.
 */
import React, { useState } from 'react';

interface TOSUpdateBannerProps {
  effectiveDate: string;
  changesUrl: string;
}

export function TOSUpdateBanner({ effectiveDate, changesUrl }: TOSUpdateBannerProps) {
  const [dismissed, setDismissed] = useState(
    localStorage.getItem('tos-update-banner-dismissed') === 'true'
  );

  if (dismissed) return null;

  const handleDismiss = () => {
    localStorage.setItem('tos-update-banner-dismissed', 'true');
    setDismissed(true);
  };

  return (
    <div className="banner banner-info">
      <div className="banner-content">
        <strong>📋 Terms of Service Update</strong>
        <p>
          Our Terms of Service have been updated. Effective {effectiveDate}.{' '}
          <a href={changesUrl} target="_blank" rel="noopener noreferrer">
            Review changes
          </a>
        </p>
      </div>
      <button onClick={handleDismiss} className="banner-close">
        ×
      </button>
    </div>
  );
}
```

---

## Testing

### Manual Verification

```powershell
# 1. Run placeholder scan
python backend/scripts/scan_tos_placeholders.py

# Expected: No placeholders found

# 2. Check all required information present
$tosFile = "frontend/public/terms-of-service.html"
$requiredInfo = @(
    "Serelo \(Pty\) Ltd",
    "support@artemisinnovations.co.za",
    "South African Law",
    "R99 per month"
)

foreach ($info in $requiredInfo) {
    if (Select-String -Path $tosFile -Pattern $info -Quiet) {
        Write-Host "✅ Found: $info"
    } else {
        Write-Host "❌ Missing: $info"
    }
}

# 3. Verify version number updated
Select-String -Path $tosFile -Pattern "Version: \d+\.\d+"

# 4. Verify effective date is future date
Select-String -Path $tosFile -Pattern "Effective Date: \w+ \d+, \d{4}"
```

---

## Verification Checklist

- [ ] All 26 placeholders identified
- [ ] Legal information checklist completed (all [TO BE PROVIDED] filled)
- [ ] Replacement script executed successfully
- [ ] No placeholders remain in TOS
- [ ] Lawyer reviewed and approved updated TOS
- [ ] Version number updated (e.g., 1.0 → 2.0)
- [ ] Effective date set (minimum 30 days from notification)
- [ ] Email notifications sent to all users
- [ ] In-app banner displayed
- [ ] Old version archived
- [ ] New version published to website

---

## Success Criteria

1. ✅ Zero placeholders in published TOS
2. ✅ All company information accurate and complete
3. ✅ Lawyer certification of enforceability obtained
4. ✅ Users notified 30+ days before effective date
5. ✅ Version control implemented (old versions accessible)
6. ✅ Compliance with South African legal requirements
7. ✅ Professional appearance (no template language)

**Estimated Total Time:** 2 days (+ 1 week legal review time)

---

## Related Gaps

- **GAP-C06:** Privacy Policy Placeholders (Plan 27)
- **GAP-C03:** Terms Acceptance Tracking (Plan 03)
- **GAP-D03:** Enhanced API Documentation (should reference TOS)

---

**Status:** � In Progress
**Assigned To:** Legal Team + Management
**Started:** 2025-10-21
**Completed:** [DATE]
**Verified By:** Legal Counsel
