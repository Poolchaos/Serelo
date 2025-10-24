# Email Infrastructure - Comprehensive Implementation Plan

**Date:** October 24, 2025
**Status:** Planning Phase
**Priority:** 🔴 **CRITICAL** - Required for production launch

---

## Executive Summary

Current state: Basic email service exists with SMTP but lacks:
- Mailtrap integration for development/testing
- Professional HTML templates
- Comprehensive coverage of all user journeys
- Proper test coverage
- Email logging and deliverability monitoring

**Goal:** Build production-ready transactional email system using Mailtrap for testing, with full template library and test coverage.

---

## 1. Current Email Implementation Audit

### ✅ Already Implemented
1. **EmailService** (`backend/app/services/email_service.py`)
   - ✅ Basic SMTP sending functionality
   - ✅ Verification emails (`send_verification_email`)
   - ✅ Password reset emails (`send_password_reset_email`)
   - ✅ Subscription cancellation warnings (`send_downgrade_warning_email`)
   - ✅ Cancellation confirmation (`send_cancellation_confirmation_email`)

### ❌ Missing/Incomplete
1. **Welcome email** after registration
2. **Subscription purchase confirmation** email
3. **Payment success** receipt email
4. **Payment failure** notification
5. **Plan change confirmation** (upgrade/downgrade)
6. **Account deletion** request confirmation
7. **Account deletion** final warning
8. **Social account disconnection** notification
9. **Usage limit warnings** (80%, 95%, 100%)
10. **Monthly usage summary** email
11. **Failed post publishing** notifications
12. **OAuth connection** success email
13. **Email change verification**
14. **2FA enablement** confirmation (future)
15. **Team invitation** emails (future)

---

## 2. Complete Email Catalog

### 2.1 Authentication & Account Management

#### **1. Welcome Email** 🆕
**Trigger:** Immediately after successful registration
**When:** User completes signup (email/password or OAuth)
**Purpose:** Onboarding, set expectations, guide next steps
**Template:** `welcome.html`

**Contents:**
- Welcome message with user's first name
- Brief overview of what Serelo does
- Quick start guide (3 steps: Connect account → Create content → Schedule)
- Link to getting started guide
- Link to support/contact
- Social media links

**Data Required:**
- `user_name` (first name)
- `email`
- `registration_date`
- `plan_type` (free by default)

---

#### **2. Email Verification** ✅ (Exists, needs enhancement)
**Trigger:** During registration
**When:** User signs up with email/password
**Purpose:** Verify email ownership
**Template:** `verify_email.html`

**Enhancement Needed:**
- Add branded header/footer
- Improve mobile responsiveness
- Add expiration countdown
- Include "Why verify?" section

---

#### **3. Email Change Verification** 🆕
**Trigger:** User requests to change email
**When:** User updates email in profile settings
**Purpose:** Verify new email ownership before switching
**Template:** `verify_email_change.html`

**Contents:**
- Confirmation that email change was requested
- Verification link for new email
- Warning that old email will remain active until verified
- Link to cancel if not requested

**Data Required:**
- `user_name`
- `old_email`
- `new_email`
- `verification_token`
- `request_time`

---

#### **4. Password Reset** ✅ (Exists, needs enhancement)
**Trigger:** User clicks "Forgot Password"
**When:** User requests password reset
**Purpose:** Secure password reset
**Template:** `password_reset.html`

**Enhancement Needed:**
- Add security note about not sharing link
- Add "If you didn't request this" warning
- Include location/IP (optional, for security)

---

#### **5. Password Changed Confirmation** 🆕
**Trigger:** After successful password change
**When:** User completes password reset or changes in settings
**Purpose:** Security notification
**Template:** `password_changed.html`

**Contents:**
- Confirmation that password was changed
- Date/time of change
- IP address and location (optional)
- "Not you?" link to secure account
- Instructions to contact support

---

#### **6. Account Deletion Request Confirmation** 🆕
**Trigger:** User requests account deletion
**When:** User initiates deletion from settings
**Purpose:** Confirm intent, provide cancellation option
**Template:** `account_deletion_request.html`

**Contents:**
- Confirmation deletion was requested
- Grace period duration (7/14/30 days)
- What will be deleted (all data, posts, connections)
- Prominent "Cancel Deletion" button
- Expiration date when deletion becomes permanent

**Data Required:**
- `user_name`
- `email`
- `grace_period_days`
- `deletion_date`
- `cancellation_token`

---

#### **7. Account Deletion Final Warning** 🆕
**Trigger:** 24 hours before permanent deletion
**When:** Day before grace period ends
**Purpose:** Last chance to cancel
**Template:** `account_deletion_warning.html`

**Contents:**
- Urgent warning deletion happens in 24 hours
- List of what will be lost
- Prominent "Cancel Deletion" button
- Support contact

---

### 2.2 Billing & Subscriptions

#### **8. Subscription Purchase Confirmation** 🆕
**Trigger:** Successful subscription payment
**When:** User completes checkout for paid plan
**Purpose:** Confirm purchase, provide receipt
**Template:** `subscription_purchase.html`

**Contents:**
- Thank you message
- Plan details (name, price, features)
- Billing cycle dates
- Payment method (last 4 digits)
- Invoice/receipt details
- Link to billing dashboard
- What to expect next

**Data Required:**
- `user_name`
- `plan_type`
- `amount`
- `currency`
- `billing_cycle_start`
- `billing_cycle_end`
- `payment_method_last4`
- `transaction_id`
- `invoice_url` (if applicable)

---

#### **9. Payment Success Receipt** 🆕
**Trigger:** Successful recurring payment
**When:** Monthly subscription renewal processed
**Purpose:** Provide receipt, confirm continued service
**Template:** `payment_receipt.html`

**Contents:**
- Payment confirmation
- Amount charged
- Next billing date
- Invoice number
- Download invoice link
- Plan details
- Usage summary for previous month

**Data Required:**
- `user_name`
- `amount`
- `currency`
- `payment_date`
- `next_billing_date`
- `invoice_number`
- `invoice_url`
- `posts_used_last_month`
- `plan_type`

---

#### **10. Payment Failed Notification** 🆕
**Trigger:** Failed payment attempt
**When:** Subscription renewal payment fails
**Purpose:** Prompt user to update payment method
**Template:** `payment_failed.html`

**Contents:**
- Clear notification payment failed
- Reason (if available): card declined, insufficient funds, expired
- Retry schedule (will retry in 3 days, 5 days, 7 days)
- Prominent "Update Payment Method" button
- Consequences if not resolved (service interruption)
- Grace period remaining
- Support contact

**Data Required:**
- `user_name`
- `plan_type`
- `amount`
- `failure_reason`
- `retry_date`
- `grace_period_end_date`
- `update_payment_url`

---

#### **11. Subscription Downgrade Scheduled** 🆕
**Trigger:** User purchases lower-tier plan
**When:** User downgrades (Pro → Starter, Starter → Free)
**Purpose:** Confirm downgrade will occur at period end
**Template:** `downgrade_scheduled.html`

**Contents:**
- Confirmation downgrade scheduled
- Current plan details
- New plan details
- Effective date (end of billing period)
- What changes (features lost, limits reduced)
- Impact on scheduled posts/accounts
- Option to cancel downgrade
- "Change Your Mind?" CTA to upgrade again

**Data Required:**
- `user_name`
- `current_plan`
- `new_plan`
- `effective_date`
- `features_lost`
- `new_limits`
- `scheduled_posts_count`
- `connected_accounts_count`

---

#### **12. Subscription Upgrade Confirmation** 🆕
**Trigger:** User upgrades plan
**When:** User purchases higher-tier plan
**Purpose:** Confirm immediate upgrade, thank user
**Template:** `upgrade_confirmation.html`

**Contents:**
- Thank you for upgrading
- New plan details
- New features unlocked
- New limits
- Prorated charge explanation (if applicable)
- Next billing date
- "Get Started" guide for new features

---

#### **13. Subscription Cancellation Confirmation** 🆕
**Trigger:** User cancels subscription
**When:** User cancels from billing page
**Purpose:** Confirm cancellation, retention opportunity
**Template:** `cancellation_confirmation.html`

**Contents:**
- Confirmation cancellation received
- Access until date (end of billing period)
- What happens at end date
- Prominent "Reactivate" button
- Feedback request (why did you cancel?)
- What you'll miss
- Free plan details

---

#### **14. Downgrade Warning Emails (7, 3, 1 day)** ✅ (Exists)
**Enhancement:** Add urgency indicators, better CTAs

---

#### **15. Cancellation Enforcement Complete** ✅ (Exists)
**Enhancement:** Add win-back offer, survey link

---

### 2.3 Usage & Limits

#### **16. Usage Warning (80% limit)** 🆕
**Trigger:** User reaches 80% of monthly post limit
**When:** Automated check after each post generation
**Purpose:** Notify user, suggest upgrade
**Template:** `usage_warning_80.html`

**Contents:**
- Current usage (e.g., "You've used 40 of 50 posts")
- 10 posts remaining this month
- Billing cycle resets date
- Upgrade recommendation
- Tips to optimize usage

---

#### **17. Usage Critical (95% limit)** 🆕
**Trigger:** User reaches 95% of monthly post limit
**Purpose:** Urgent warning, upgrade CTA
**Template:** `usage_warning_95.html`

---

#### **18. Usage Limit Reached (100%)** 🆕
**Trigger:** User hits monthly post limit
**Purpose:** Explain limit reached, offer upgrade
**Template:** `usage_limit_reached.html`

**Contents:**
- Clear notification limit reached
- When limit resets
- Current limitations
- Upgrade options with pricing
- "Upgrade Now" CTA

---

#### **19. Monthly Usage Summary** 🆕
**Trigger:** End of billing cycle
**When:** Last day of each month
**Purpose:** Engagement, transparency, upsell
**Template:** `monthly_summary.html`

**Contents:**
- Posts generated this month
- Most used features
- Connected accounts summary
- Posts published successfully
- Performance metrics (if available)
- "Next month starts tomorrow" message
- Upgrade suggestion if near limits

---

### 2.4 Content & Publishing

#### **20. Failed Post Publishing Notification** 🆕
**Trigger:** Scheduled post fails to publish
**When:** Publishing service encounters error
**Purpose:** Alert user to take action
**Template:** `post_failed.html`

**Contents:**
- Which post failed
- Platform(s) affected
- Failure reason (auth expired, platform error, etc.)
- Action required
- How to republish
- Support link

---

#### **21. Bulk Generation Complete** 🆕
**Trigger:** CSV bulk generation finishes
**When:** Background job completes
**Purpose:** Notify user results are ready
**Template:** `bulk_generation_complete.html`

**Contents:**
- Job completion notification
- Number of posts generated
- Success/failure summary
- Link to view results
- Any errors/warnings

---

#### **22. Social Account Disconnected** 🆕
**Trigger:** Social account disconnection (manual or automatic)
**When:** OAuth token expires, user disconnects, or enforcement
**Purpose:** Notify user, prompt reconnection
**Template:** `account_disconnected.html`

**Contents:**
- Which account was disconnected
- Reason (expired, user action, plan downgrade)
- Impact on scheduled posts
- Reconnection instructions
- Support contact

---

### 2.5 System & Security

#### **23. OAuth Connection Success** 🆕
**Trigger:** User successfully connects social account
**When:** OAuth flow completes
**Purpose:** Confirmation, security notification
**Template:** `oauth_connected.html`

**Contents:**
- Confirmation account connected
- Platform and account name
- Permissions granted
- Security note about access
- How to disconnect

---

#### **24. Security Alert - New Login** 🆕 (Future)
**Trigger:** Login from new device/location
**Purpose:** Security notification
**Template:** `security_alert_login.html`

---

#### **25. System Maintenance Notification** 🆕 (Future)
**Trigger:** Scheduled maintenance
**Purpose:** Advance warning
**Template:** `maintenance_notice.html`

---

## 3. Implementation Plan

### Phase 1: Mailtrap Integration & Core Infrastructure (Week 1)
**Priority:** 🔴 CRITICAL

#### Tasks:
1. **Set up Mailtrap** ✅
   - Create Mailtrap account (you mentioned you have one)
   - Get SMTP credentials
   - Configure environments (dev, staging, production)

2. **Update EmailService Configuration**
   - Add Mailtrap SMTP settings for development
   - Add environment detection (dev uses Mailtrap, prod uses real SMTP)
   - Add email logging/tracking
   - Add retry logic for failures

3. **Create Base Email Template System**
   - Design master HTML template with header/footer
   - Add CSS inliner for email compatibility
   - Create plain text auto-generator from HTML
   - Add template rendering engine (Jinja2 or similar)

4. **Enhance Existing Templates**
   - Improve verification email design
   - Improve password reset design
   - Add mobile responsiveness
   - Add tracking pixels (optional)

#### Files to Create/Modify:
```
backend/app/services/email_service.py (enhance)
backend/app/templates/
    base.html (new)
    emails/
        verification.html (enhance)
        password_reset.html (enhance)
        welcome.html (new)
backend/app/config/email_config.py (new)
.env.example (update with Mailtrap vars)
```

---

### Phase 2: Authentication & Onboarding Emails (Week 1-2)
**Priority:** 🔴 HIGH

#### Emails to Implement:
1. Welcome email
2. Email change verification
3. Password changed confirmation
4. Account deletion request
5. Account deletion warning

#### Test Coverage:
- Unit tests for each email method
- Integration tests for email sending
- Template rendering tests
- Mailtrap inbox verification tests

---

### Phase 3: Billing & Subscription Emails (Week 2-3)
**Priority:** 🔴 CRITICAL

#### Emails to Implement:
1. Subscription purchase confirmation
2. Payment receipt
3. Payment failed
4. Downgrade scheduled
5. Upgrade confirmation
6. Cancellation confirmation

#### Test Coverage:
- Webhook-triggered email tests
- Payment flow integration tests
- Subscription lifecycle tests

---

### Phase 4: Usage & Notifications (Week 3-4)
**Priority:** 🟡 MEDIUM

#### Emails to Implement:
1. Usage warnings (80%, 95%, 100%)
2. Monthly summary
3. Failed post publishing
4. Bulk generation complete
5. Social account disconnected
6. OAuth connection success

---

### Phase 5: Testing & Monitoring (Week 4)
**Priority:** 🔴 HIGH

#### Tasks:
1. **Comprehensive Test Suite**
   - Email delivery tests
   - Template rendering tests
   - Link validation tests
   - Unsubscribe functionality tests
   - Mobile compatibility tests

2. **Email Monitoring Dashboard** (Optional)
   - Track delivery rates
   - Monitor bounce rates
   - Log all sent emails
   - Error tracking

3. **Performance Testing**
   - Bulk email sending
   - Queue management
   - Rate limiting

---

## 4. Technical Architecture

### 4.1 Enhanced EmailService Structure

```python
class EmailService:
    def __init__(self):
        self.environment = os.getenv("ENVIRONMENT", "development")
        self.use_mailtrap = self.environment in ["development", "staging"]

        if self.use_mailtrap:
            self.smtp_server = os.getenv("MAILTRAP_SMTP_SERVER", "smtp.mailtrap.io")
            self.smtp_port = int(os.getenv("MAILTRAP_SMTP_PORT", "2525"))
            self.smtp_username = os.getenv("MAILTRAP_USERNAME")
            self.smtp_password = os.getenv("MAILTRAP_PASSWORD")
        else:
            self.smtp_server = os.getenv("SMTP_SERVER")
            self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
            self.smtp_username = os.getenv("SMTP_USERNAME")
            self.smtp_password = os.getenv("SMTP_PASSWORD")

        self.template_engine = Jinja2Templates(directory="app/templates/emails")
        self.email_logger = EmailLogger()

    async def send_email(
        self,
        to_email: str,
        subject: str,
        template_name: str,
        context: dict,
        attachments: list = None
    ) -> EmailResult:
        """
        Send email using template.

        Returns EmailResult with:
        - success: bool
        - message_id: str
        - error: Optional[str]
        """
        pass

    async def send_welcome_email(self, user: User) -> EmailResult:
        pass

    async def send_subscription_confirmation(
        self,
        user: User,
        subscription: Subscription,
        transaction: PaymentTransaction
    ) -> EmailResult:
        pass

    # ... etc for all email types
```

---

### 4.2 Email Logging & Tracking

```python
class EmailLog(BaseModel):
    """Email audit log."""
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    user_id: Optional[PyObjectId] = None
    to_email: str
    subject: str
    template_name: str
    status: EmailStatus  # SENT, FAILED, BOUNCED, OPENED, CLICKED
    sent_at: datetime
    delivered_at: Optional[datetime] = None
    opened_at: Optional[datetime] = None
    clicked_at: Optional[datetime] = None
    error_message: Optional[str] = None
    message_id: Optional[str] = None
    metadata: dict = {}
```

---

### 4.3 Environment Variables

```bash
# Email Configuration
ENVIRONMENT=development  # development, staging, production

# Mailtrap (Development/Staging)
MAILTRAP_SMTP_SERVER=smtp.mailtrap.io
MAILTRAP_SMTP_PORT=2525
MAILTRAP_USERNAME=your_username
MAILTRAP_PASSWORD=your_password

# Production SMTP (SendGrid, AWS SES, etc.)
SMTP_SERVER=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USERNAME=apikey
SMTP_PASSWORD=your_sendgrid_api_key

# Email Settings
FROM_EMAIL=noreply@serelo.com
FROM_NAME=Serelo
SUPPORT_EMAIL=support@serelo.com
FRONTEND_URL=https://serelo.com

# Email Features
EMAIL_LOGGING_ENABLED=true
EMAIL_TRACKING_ENABLED=false  # Tracking pixels (GDPR consideration)
EMAIL_RETRY_ATTEMPTS=3
EMAIL_RETRY_DELAY=300  # seconds
```

---

## 5. Testing Strategy

### 5.1 Unit Tests

```python
# tests/test_email_service.py

@pytest.mark.asyncio
async def test_send_welcome_email():
    """Test welcome email sends correctly."""
    user = create_test_user()
    result = await email_service.send_welcome_email(user)

    assert result.success is True
    assert result.message_id is not None

    # Verify template rendered correctly
    # Verify email contains expected content
    # Verify links are valid

@pytest.mark.asyncio
async def test_subscription_purchase_email():
    """Test subscription purchase confirmation."""
    # ...

# Test all email types
```

### 5.2 Integration Tests

```python
# tests/integration/test_email_flows.py

@pytest.mark.asyncio
async def test_registration_sends_verification_email(test_client):
    """Test registration triggers verification email."""
    response = await test_client.post("/api/v1/auth/register", json={
        "email": "test@example.com",
        "password": "SecurePass123!",
        "first_name": "Test",
        "last_name": "User"
    })

    assert response.status_code == 201

    # Check email was logged
    email_log = await db.email_logs.find_one({"to_email": "test@example.com"})
    assert email_log is not None
    assert email_log["template_name"] == "verification"
```

### 5.3 Template Tests

```python
# tests/test_email_templates.py

def test_welcome_email_template_renders():
    """Test welcome email template renders without errors."""
    context = {
        "user_name": "John",
        "email": "john@example.com",
        "registration_date": datetime.utcnow()
    }

    html = render_template("welcome.html", context)

    assert "Welcome" in html
    assert "John" in html
    assert "href=" in html  # Has links

def test_all_templates_have_required_elements():
    """Ensure all templates have unsubscribe, footer, etc."""
    for template in get_all_templates():
        html = render_template(template, get_test_context())

        assert "unsubscribe" in html.lower()
        assert "Serelo" in html
        # Add more assertions
```

---

## 6. Monitoring & Maintenance

### 6.1 Email Deliverability Checklist

- [ ] SPF record configured
- [ ] DKIM signatures enabled
- [ ] DMARC policy set
- [ ] Reverse DNS (PTR) configured
- [ ] Unsubscribe links in all marketing emails
- [ ] Bounce handling implemented
- [ ] Complaint handling implemented
- [ ] Rate limiting to prevent spam flags

### 6.2 Ongoing Monitoring

- Track delivery rates
- Monitor bounce rates
- Track open rates (if enabled)
- Monitor complaint rates
- Log all failures
- Set up alerts for high failure rates

---

## 7. Impact Assessment

### Affected Systems

1. **Authentication Flow** - Registration, verification, password reset
2. **Billing System** - Webhooks, subscription changes
3. **Usage Tracking** - Limit warnings
4. **Account Management** - Deletions, changes
5. **Content Publishing** - Failure notifications
6. **Cancellation Enforcement** - Warning/confirmation emails

### Test Updates Required

- All registration tests need email verification checks
- Subscription tests need email confirmation checks
- Cancellation tests need email verification
- Usage limit tests need email notifications
- Account deletion tests need email flow validation

### Migration Considerations

- Existing users won't have received welcome emails (acceptable)
- Add email preferences to user profile (future)
- GDPR compliance for email data
- Unsubscribe management (marketing vs transactional)

---

## 8. Success Criteria

### Must Have (Launch Blockers)
- ✅ Mailtrap integration working in development
- ✅ All authentication emails (verification, password reset, welcome)
- ✅ All billing emails (purchase, receipt, failure, cancellation)
- ✅ Email logging enabled
- ✅ Test coverage > 80% for email functionality
- ✅ Mobile-responsive templates
- ✅ Plain text fallbacks for all emails

### Should Have
- ✅ Usage warning emails
- ✅ Monthly summary emails
- ✅ Failed publishing notifications
- ✅ Email delivery monitoring
- ✅ Retry logic for failures

### Nice to Have
- Email open tracking
- Click tracking
- A/B testing capability
- Email preference center
- Email analytics dashboard

---

## 9. Timeline Estimate

**Total Estimated Time:** 3-4 weeks (80-120 hours)

- Week 1: Infrastructure + Core emails (40 hrs)
- Week 2: Billing emails + Tests (40 hrs)
- Week 3: Usage/notification emails (30 hrs)
- Week 4: Testing, monitoring, polish (20-30 hrs)

**Can be parallelized with other work since it's infrastructure.**

---

## 10. Next Steps

1. **Immediate:** Get Mailtrap credentials and configure .env
2. **Set up base template system** (2-3 days)
3. **Implement Phase 1 emails** (1 week)
4. **Write comprehensive tests** (ongoing)
5. **Review and iterate** (1 week)

---

## Questions to Resolve

1. **Do you have Mailtrap API credentials ready?**
2. **Which production email service?** (SendGrid, AWS SES, Postmark)
3. **Email branding assets?** (Logo, colors, fonts)
4. **Legal requirements?** (Unsubscribe, GDPR, POPIA compliance)
5. **Email tracking preferences?** (Open rates, click tracking)

---

## Recommendations

1. **Start with Phase 1 immediately** - Core infrastructure is critical
2. **Use Mailtrap in development** - It's perfect for this
3. **Implement email logging from day 1** - Essential for debugging
4. **Don't skip plain text versions** - Some email clients require them
5. **Mobile-first design** - 60%+ of emails opened on mobile
6. **Test in real email clients** - Use Litmus or Email on Acid
7. **Plan for i18n** - Even if English-only now, structure for translations

Would you like me to start implementing Phase 1 (Mailtrap integration + base templates), or would you prefer to review/adjust this plan first?
