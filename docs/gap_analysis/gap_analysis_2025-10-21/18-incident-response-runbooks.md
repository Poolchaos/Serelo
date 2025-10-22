# Implementation Plan: Incident Response Runbooks

**Gap ID:** GAP-D01
**Priority:** HIGH (Operational Readiness + Compliance)
**Category:** Documentation & Operations
**Estimated Effort:** 2 weeks
**Dependencies:** None

---

## Overview

**Problem:** No operational runbooks exist for handling incidents, outages, or security events. This violates GDPR Art. 33 (72-hour breach notification) and leaves the team unprepared for production incidents.

**Risk Level:** HIGH
- **GDPR Violation:** No documented breach response procedure (Art. 33 requires notification within 72 hours)
- **Extended Downtime:** Team doesn't know recovery procedures
- **Inconsistent Response:** No standardized incident handling
- **Communication Failures:** No clear escalation paths
- **Learning Gaps:** No post-mortem process to prevent recurrence

**Current State:**
- ❌ No `docs/operations/runbooks/` directory
- ❌ No incident playbooks documented
- ❌ No breach notification procedure
- ❌ No post-mortem template

---

## GDPR Requirements

### Article 33: Notification of Personal Data Breach

> "In the case of a personal data breach, the controller shall without undue delay and, where feasible, not later than 72 hours after having become aware of it, notify the personal data breach to the supervisory authority..."

**Required Information:**
1. Nature of breach (what happened)
2. Categories and number of data subjects affected
3. Categories and number of personal data records affected
4. Contact point for more information
5. Likely consequences of breach
6. Measures taken or proposed to address breach

---

## Implementation Plan

### Phase 1: Create Runbook Structure (Days 1-2, 2 days)

**Step 1.1: Create Runbooks Directory Structure**

```powershell
cd docs/operations
New-Item -ItemType Directory -Path runbooks
cd runbooks

# Create subdirectories
New-Item -ItemType Directory -Path templates
New-Item -ItemType Directory -Path incident_logs
```

**Step 1.2: Create Runbook Template**

Create: `docs/operations/runbooks/templates/RUNBOOK_TEMPLATE.md`

```markdown
# Runbook: [Incident Type]

**Last Updated:** [DATE]
**Owner:** [TEAM/PERSON]
**Severity:** [CRITICAL/HIGH/MEDIUM/LOW]

---

## Overview

**Purpose:** Brief description of this runbook's purpose.

**When to Use:** Specific conditions that trigger use of this runbook.

**Expected Duration:** Estimated time to resolve (e.g., 15 minutes, 2 hours, 4 hours).

---

## Prerequisites

- Access required (SSH, AWS Console, MongoDB, etc.)
- Tools needed (kubectl, mongodump, etc.)
- Permissions required

---

## Detection

**Symptoms:**
- [ ] Symptom 1 (e.g., "API health check failing")
- [ ] Symptom 2 (e.g., "Users reporting login failures")
- [ ] Symptom 3 (e.g., "Error rate > 5%")

**Monitoring Alerts:**
- Alert name: `[Alert Name]`
- Condition: `[Alert Condition]`

**Manual Detection:**
```bash
# Commands to manually detect issue
curl -I https://api.serelo.com/health
docker logs serelo-api-prod --tail 50
```

---

## Response Procedure

### Phase 1: Assessment (5 minutes)

**Step 1: Verify Incident**
```bash
# Verification commands
docker ps -a | grep serelo
curl https://api.serelo.com/health
```

**Step 2: Determine Severity**
- [ ] **CRITICAL:** Complete service outage, data breach, payment failures
- [ ] **HIGH:** Partial outage, degraded performance (>50% users affected)
- [ ] **MEDIUM:** Single feature broken, <50% users affected
- [ ] **LOW:** Minor issue, <10% users affected

**Step 3: Notify Stakeholders**
- **CRITICAL:** Page on-call engineer + CTO immediately (PagerDuty)
- **HIGH:** Slack #incidents channel + email engineering team
- **MEDIUM:** Slack #engineering channel
- **LOW:** Create Jira ticket

---

### Phase 2: Containment (10-30 minutes)

**Immediate Actions:**
1. Action 1 with command:
   ```bash
   docker stop serelo-api-prod
   ```

2. Action 2 with command:
   ```bash
   docker logs serelo-api-prod > /tmp/incident-logs-$(date +%Y%m%d-%H%M%S).txt
   ```

**Rollback (if applicable):**
```bash
# Rollback to previous version
git checkout HEAD~1
docker-compose -f docker-compose.prod.yml up -d api
```

---

### Phase 3: Investigation (30-60 minutes)

**Diagnostic Commands:**
```bash
# Check 1
docker exec serelo-api-prod python -c "import sys; print(sys.version)"

# Check 2
docker exec serelo-mongodb mongosh --eval "db.adminCommand('ping')"

# Check 3
docker exec serelo-redis redis-cli ping
```

**Log Analysis:**
```bash
# API logs
docker logs serelo-api-prod --since 1h | grep ERROR

# MongoDB logs
docker logs serelo-mongodb --since 1h | grep -i error

# Celery logs
docker logs serelo-celery-worker-prod --since 1h | grep -i failed
```

**Root Cause Checklist:**
- [ ] Cause 1 (e.g., "MongoDB connection pool exhausted")
- [ ] Cause 2 (e.g., "OpenAI API rate limit exceeded")
- [ ] Cause 3 (e.g., "Disk space full")

---

### Phase 4: Resolution (Variable)

**Fix Steps:**

**Option A: [Fix Description]**
```bash
# Commands to apply fix
docker exec serelo-api-prod python scripts/fix_issue.py
docker-compose -f docker-compose.prod.yml restart api
```

**Option B: [Alternative Fix]**
```bash
# Alternative fix commands
```

**Verification:**
```bash
# Verify fix
curl https://api.serelo.com/health
# Expected: {"status":"healthy"}
```

---

### Phase 5: Communication (Throughout)

**Initial Communication (Within 15 minutes of detection):**
```
Subject: [INCIDENT] [Severity] - [Brief Description]

Status: Investigating
Impact: [Description of user impact]
ETA: [Expected resolution time]

We are currently investigating [issue]. Updates will be provided every 30 minutes.

- Incident Commander: [Name]
```

**Update Communications (Every 30 minutes):**
```
Subject: [UPDATE] [INCIDENT] - [Brief Description]

Status: [Investigating/Identified/Fixing/Resolved]
Root Cause: [If known]
Progress: [What's been done]
Next Steps: [What's being done]
ETA: [Updated ETA]

- Incident Commander: [Name]
```

**Resolution Communication:**
```
Subject: [RESOLVED] [INCIDENT] - [Brief Description]

The incident has been resolved.

Root Cause: [Summary]
Resolution: [What was done]
Duration: [Total time]
Impact: [User impact summary]

Post-Mortem: [Link to post-mortem doc]

- Incident Commander: [Name]
```

---

## Post-Incident Actions

**Immediate (Within 24 hours):**
- [ ] Schedule post-mortem meeting (within 48 hours)
- [ ] Create post-mortem document from template
- [ ] Update incident log with details
- [ ] Thank responders

**Follow-up (Within 1 week):**
- [ ] Implement fixes identified in post-mortem
- [ ] Update monitoring/alerting to detect earlier
- [ ] Update this runbook with learnings
- [ ] Train team on new procedures

---

## Related Runbooks

- [Link to related runbook 1]
- [Link to related runbook 2]

---

## Revision History

| Date | Author | Changes |
|------|--------|---------|
| 2025-10-21 | [Name] | Initial creation |

---

## Appendix

### Useful Commands
```bash
# Command library
docker-compose -f docker-compose.prod.yml ps
docker stats --no-stream
df -h
```

### Contact Information
- **On-Call Engineer:** PagerDuty rotation
- **CTO:** [Email/Phone]
- **Infrastructure Team:** #infrastructure Slack
- **Customer Support:** #support Slack
```

---

### Phase 2: Create Specific Runbooks (Days 3-10, 8 days)

**Step 2.1: Data Breach Response Runbook**

Create: `docs/operations/runbooks/01-data-breach-response.md`

```markdown
# Runbook: Data Breach Response

**Last Updated:** 2025-10-21
**Owner:** Security Team + Legal
**Severity:** CRITICAL

---

## Overview

**Purpose:** Respond to confirmed or suspected personal data breach per GDPR Art. 33.

**When to Use:**
- Unauthorized access to user data detected
- Database backup exposed publicly
- User data accidentally sent to wrong email
- Ransomware attack affecting user data
- OAuth tokens leaked

**72-Hour Deadline:** GDPR requires notification within 72 hours of becoming aware.

---

## IMMEDIATE ACTIONS (Within 1 hour)

### Step 1: Containment
```bash
# If database compromised, rotate credentials immediately
# Generate new passwords
python backend/scripts/rotate_db_credentials.py

# If API compromised, block suspicious IPs
docker exec serelo-api-prod python scripts/block_ip.py --ip <IP_ADDRESS>

# If OAuth tokens leaked, revoke all tokens
python backend/scripts/revoke_all_tokens.py
```

### Step 2: Assess Scope
```bash
# Count affected users
docker exec serelo-mongodb mongosh serelo --eval "
  db.audit_logs.find({
    action: 'unauthorized_access',
    timestamp: { \$gte: new Date('2025-10-20') }
  }).count()
"

# Export affected user list
python backend/scripts/export_affected_users.py --since 2025-10-20 --output affected_users.csv
```

### Step 3: Notify Key Stakeholders
- [ ] CTO (immediate)
- [ ] Legal counsel (within 1 hour)
- [ ] DPO (Data Protection Officer) if appointed
- [ ] CEO (within 2 hours)

---

## BREACH ASSESSMENT (Hours 1-4)

### Data Categories Affected
Check which data types were accessed:
- [ ] Email addresses
- [ ] Names
- [ ] Phone numbers
- [ ] Payment information (credit cards, bank accounts)
- [ ] Password hashes
- [ ] OAuth access tokens
- [ ] IP addresses
- [ ] Usage data (posts, projects)
- [ ] Billing history
- [ ] Cookie consent preferences

### Number of Affected Users
```bash
# Count users
wc -l affected_users.csv
```

### How Breach Occurred
Document:
1. Attack vector (SQL injection, exposed S3 bucket, phishing, etc.)
2. Timeline (when access first occurred, when detected)
3. What attacker did (read data, export data, modify data, delete data)
4. How attacker was stopped

### Risk Assessment
- [ ] **High Risk:** Payment data, passwords, authentication tokens exposed
- [ ] **Medium Risk:** Email, name, usage data exposed
- [ ] **Low Risk:** Anonymous analytics data exposed

---

## GDPR NOTIFICATION (Within 72 hours)

### Step 1: Prepare Notification to Supervisory Authority

**Required Information (GDPR Art. 33):**

1. **Nature of Breach:**
   ```
   On [DATE] at [TIME], we discovered unauthorized access to our production
   database containing user personal data. The breach was caused by [CAUSE].
   ```

2. **Categories and Number of Data Subjects:**
   ```
   Affected users: [NUMBER]
   Categories: [EU residents, South African residents, etc.]
   ```

3. **Categories of Personal Data:**
   ```
   - Email addresses: [NUMBER] records
   - Names: [NUMBER] records
   - Phone numbers: [NUMBER] records (if applicable)
   - [Other categories]
   ```

4. **Contact Point:**
   ```
   Data Protection Contact: [NAME]
   Email: privacy@artemisinnovations.co.za
   Phone: [PHONE]
   ```

5. **Likely Consequences:**
   ```
   Risk of [phishing attacks, account takeover, identity theft, etc.]
   based on data exposed.
   ```

6. **Measures Taken:**
   ```
   - Immediate containment: [Actions taken]
   - User notification: [Plan]
   - Security improvements: [Planned fixes]
   - Monitoring: [Enhanced monitoring implemented]
   ```

### Step 2: Submit to Supervisory Authority

**EU (GDPR):**
- Submit to lead supervisory authority (country of main establishment)
- Online form: [Link to national DPA submission portal]
- Email: [DPA email]

**South Africa (POPIA):**
- Submit to Information Regulator
- Email: POPIAComplaints@inforegulator.org.za
- Form: [Link to POPIA complaint form]

### Step 3: Document Submission
```bash
# Save confirmation
mkdir -p docs/operations/incident_logs/breach_2025-10-21
cp notification_submission.pdf docs/operations/incident_logs/breach_2025-10-21/
```

---

## USER NOTIFICATION (Within 72 hours if high risk)

### Step 1: Draft User Notification Email

**Template:**
```
Subject: Important Security Notice - Action Required

Dear [Name],

We are writing to inform you of a security incident that may have affected
your Serelo account.

What Happened:
On [DATE], we discovered [BRIEF DESCRIPTION]. We immediately took action to
secure our systems.

What Information Was Affected:
- [List of data types: email, name, etc.]
- [Specifically what was NOT affected: passwords, payment info, etc.]

What We're Doing:
- [Security measures taken]
- [Ongoing monitoring]
- [System improvements]

What You Should Do:
1. Change your password immediately (if passwords potentially compromised)
2. Enable two-factor authentication
3. Monitor your account for suspicious activity
4. Be cautious of phishing emails claiming to be from Serelo

Your Rights:
Under GDPR/POPIA, you have the right to:
- Access your data
- Request deletion of your data
- Lodge a complaint with the supervisory authority

Contact Us:
If you have questions, contact us at security@artemisinnovations.co.za or [PHONE].

We sincerely apologize for this incident and are committed to protecting
your data.

Sincerely,
[CEO Name]
CEO, Serelo
```

### Step 2: Send Notifications
```bash
# Send breach notification emails
python backend/scripts/send_breach_notifications.py \
  --template breach_notification.html \
  --users affected_users.csv
```

---

## REMEDIATION (Days 2-14)

### Immediate Fixes
- [ ] Patch vulnerability
- [ ] Rotate all credentials
- [ ] Review and restrict access controls
- [ ] Enable enhanced monitoring

### Long-term Improvements
- [ ] Security audit
- [ ] Penetration testing
- [ ] Enhanced encryption
- [ ] Staff security training

---

## POST-INCIDENT

### Post-Mortem (Within 1 week)
Create detailed post-mortem: `docs/operations/post_mortems/breach_2025-10-21.md`

### Regulatory Follow-up
- [ ] Respond to supervisory authority inquiries
- [ ] Provide evidence of remediation
- [ ] Pay any fines assessed

### Public Communication (if required)
- [ ] Press release (if media coverage)
- [ ] Status page update
- [ ] Blog post explaining incident and fixes

---

## Checklist Summary

**Hour 1:**
- [ ] Contain breach
- [ ] Assess scope
- [ ] Notify CTO + Legal

**Hour 4:**
- [ ] Complete breach assessment
- [ ] Determine affected users/data

**Hour 24:**
- [ ] Draft notifications
- [ ] Begin remediation

**Hour 72:**
- [ ] Submit to supervisory authority
- [ ] Notify affected users (if high risk)

**Week 1:**
- [ ] Complete immediate fixes
- [ ] Conduct post-mortem

**Month 1:**
- [ ] Implement long-term improvements
- [ ] Report to board
```

**Step 2.2: Service Outage Runbook**

Create: `docs/operations/runbooks/02-service-outage.md`

```markdown
# Runbook: Service Outage

**Last Updated:** 2025-10-21
**Owner:** DevOps Team
**Severity:** CRITICAL/HIGH

---

## Overview

**Purpose:** Restore service availability when API or key services are down.

**When to Use:**
- Health check endpoint returning 503/504
- Users reporting "Service Unavailable"
- Monitoring alerts: "API Down"

---

## Detection

**Monitoring Alerts:**
- `serelo_api_health_check_failing`
- `serelo_api_response_time_high`
- `serelo_api_error_rate_critical`

**Manual Check:**
```bash
curl -I https://api.serelo.com/health
# Expected: HTTP/1.1 200 OK
# If getting: 503, 504, connection refused → OUTAGE
```

---

## Response Procedure

### Step 1: Quick Checks (2 minutes)

```bash
# Check if containers running
docker ps | grep serelo

# Check container health
docker inspect serelo-api-prod | grep -A 10 Health

# Check logs for errors
docker logs serelo-api-prod --tail 50 | grep ERROR
```

### Step 2: Restart Attempt (5 minutes)

```bash
# Try graceful restart
docker-compose -f docker-compose.prod.yml restart api

# Wait 30 seconds
sleep 30

# Check if recovered
curl https://api.serelo.com/health
```

**If restart doesn't work, proceed to Step 3.**

### Step 3: Check Dependencies (10 minutes)

**MongoDB:**
```bash
docker exec serelo-mongodb mongosh --eval "db.adminCommand('ping')"
# Expected: { ok: 1 }

# If failed, restart MongoDB
docker-compose -f docker-compose.prod.yml restart mongodb
```

**Redis:**
```bash
docker exec serelo-redis redis-cli ping
# Expected: PONG

# If failed, restart Redis
docker-compose -f docker-compose.prod.yml restart redis
```

**MinIO:**
```bash
curl http://localhost:9000/minio/health/live
# Expected: HTTP 200

# If failed, restart MinIO
docker-compose -f docker-compose.prod.yml restart minio
```

### Step 4: Check Resources (10 minutes)

**Disk Space:**
```bash
df -h
# If >90% full, clean up logs
docker system prune -af --volumes
```

**Memory:**
```bash
free -h
# If OOM (Out of Memory), increase container limits
```

**CPU:**
```bash
docker stats --no-stream
# If CPU at 100%, investigate runaway process
```

### Step 5: Rollback (if recent deployment)

```bash
# Rollback to previous version
cd /opt/serelo
git log --oneline -5  # Find previous commit
git checkout <PREVIOUS_COMMIT>

# Rebuild and restart
docker-compose -f docker-compose.prod.yml up -d --build api
```

---

## Common Issues

### Issue: MongoDB Connection Pool Exhausted
**Symptoms:** Errors like "connection pool exhausted"

**Fix:**
```python
# Update connection pool size
# backend/app/core/database.py
client = AsyncIOMotorClient(
    settings.MONGODB_URL,
    maxPoolSize=100  # Increase from 50
)
```

### Issue: OpenAI API Rate Limit
**Symptoms:** 429 errors from OpenAI

**Fix:**
```bash
# Check current usage
python backend/scripts/check_openai_usage.py

# If at limit, wait or upgrade tier
# Temporary: Pause new generation requests
```

### Issue: Celery Workers Stuck
**Symptoms:** Jobs not processing

**Fix:**
```bash
# Restart workers
docker-compose -f docker-compose.prod.yml restart celery_worker

# Clear stuck tasks (if corrupt)
docker exec serelo-redis redis-cli FLUSHDB
```

---

## Escalation

If service not restored within 1 hour:
1. Page senior engineer
2. Consider full system reboot
3. Contact infrastructure provider (if cloud hosted)
```

**Step 2.3: Additional Runbooks (Create these in similar detail)**

- `03-openai-quota-exceeded.md`
- `04-payment-failure.md`
- `05-database-corruption.md`
- `06-ddos-attack.md`
- `07-ssl-certificate-expiry.md`
- `08-disk-space-full.md`

---

### Phase 3: Post-Mortem Template (Day 11, 1 day)

Create: `docs/operations/runbooks/templates/POST_MORTEM_TEMPLATE.md`

```markdown
# Post-Mortem: [Incident Title]

**Date:** [Incident Date]
**Severity:** [CRITICAL/HIGH/MEDIUM/LOW]
**Duration:** [Total downtime/impact duration]
**Incident Commander:** [Name]

---

## Executive Summary

[2-3 sentences: What happened, impact, and resolution]

---

## Timeline

| Time (UTC) | Event |
|------------|-------|
| 14:23 | Initial detection: Health check alert triggered |
| 14:25 | IC paged, began investigation |
| 14:30 | Root cause identified: MongoDB connection pool exhausted |
| 14:35 | Fix deployed: Increased pool size |
| 14:40 | Service restored |
| 14:45 | Monitoring confirmed stable |

---

## Impact

**Users Affected:** [Number/Percentage]

**Services Affected:**
- API: Complete outage
- Post generation: Failed requests
- Dashboard: Unable to load

**Business Impact:**
- [X] generation requests failed
- [Y] users experienced errors
- Estimated revenue impact: $[Amount] (if applicable)

---

## Root Cause

**Primary Cause:**
[Detailed explanation of what caused the incident]

**Contributing Factors:**
1. Factor 1
2. Factor 2

**Why It Happened:**
[5 Whys analysis or similar]

---

## Resolution

**What Fixed It:**
[Explanation of the fix applied]

**Why It Worked:**
[Technical explanation]

---

## What Went Well

- Quick detection (within 2 minutes of outage)
- Clear runbook followed
- Communication timely
- Rollback plan worked

---

## What Went Wrong

- No automatic alerting before complete failure
- Insufficient capacity planning
- Manual intervention required
- User notification delayed

---

## Action Items

| Action | Owner | Priority | Due Date | Status |
|--------|-------|----------|----------|--------|
| Implement connection pool monitoring | DevOps | P0 | 2025-10-28 | Open |
| Add pre-emptive scaling | DevOps | P0 | 2025-11-04 | Open |
| Update runbook with learnings | IC | P1 | 2025-10-25 | Open |
| Conduct load testing | QA | P1 | 2025-11-11 | Open |
| Improve alerting thresholds | DevOps | P2 | 2025-11-18 | Open |

**Priority Legend:**
- P0: Critical, must fix before next deploy
- P1: High, fix within 2 weeks
- P2: Medium, fix within 1 month

---

## Lessons Learned

1. **Lesson 1:** [What we learned]
   - **Action:** [What we'll do differently]

2. **Lesson 2:** [What we learned]
   - **Action:** [What we'll do differently]

---

## Supporting Data

- Grafana Dashboard: [Link]
- Error Logs: [Link to logs]
- Slack Thread: [Link]
- Incident Ticket: [JIRA-123]

---

## Attendees

- [Name 1] - Role
- [Name 2] - Role
- [Name 3] - Role
```

---

### Phase 4: Incident Log System (Day 12-14, 3 days)

**Step 4.1: Create Incident Log Template**

Create: `docs/operations/incident_logs/INCIDENT_LOG_TEMPLATE.md`

```markdown
# Incident Log: [YYYY-MM-DD] - [Brief Title]

**Incident ID:** INC-[YYYYMMDD]-[###]
**Severity:** [CRITICAL/HIGH/MEDIUM/LOW]
**Status:** [OPEN/INVESTIGATING/RESOLVED/CLOSED]

---

## Incident Details

**Detected:** [Date/Time UTC]
**Resolved:** [Date/Time UTC]
**Duration:** [HH:MM]

**Incident Commander:** [Name]
**Responders:**
- [Name 1]
- [Name 2]

---

## Summary

[Brief description of what happened]

---

## Impact

- Users affected: [Number]
- Services impacted: [List]
- Revenue impact: $[Amount] (if applicable)

---

## Root Cause

[One sentence root cause]

---

## Resolution

[What was done to fix it]

---

## Action Items

- [ ] [Action 1] - [Owner] - [Due Date]
- [ ] [Action 2] - [Owner] - [Due Date]

---

## Related Documents

- Post-Mortem: [Link]
- Runbook Used: [Link]
- Monitoring Data: [Link]
```

**Step 4.2: Create Incident Log Index**

Create: `docs/operations/incident_logs/README.md`

```markdown
# Incident Log Index

All production incidents are logged here for tracking and learning.

## 2025

### October

| ID | Date | Severity | Summary | Duration | Status |
|----|------|----------|---------|----------|--------|
| INC-20251021-001 | 2025-10-21 | HIGH | API outage due to MongoDB connection pool | 17 min | CLOSED |
| INC-20251015-002 | 2025-10-15 | MEDIUM | Slow response times during peak load | 45 min | CLOSED |

## Statistics

- **Total Incidents (2025):** 2
- **CRITICAL:** 0
- **HIGH:** 1
- **MEDIUM:** 1
- **LOW:** 0

- **Average Resolution Time:** 31 minutes
- **Total Downtime:** 62 minutes (99.85% uptime)
```

---

## Verification Checklist

- [ ] Runbook directory structure created
- [ ] Runbook template created
- [ ] Data breach response runbook created (GDPR compliant)
- [ ] Service outage runbook created
- [ ] OpenAI quota exceeded runbook created
- [ ] Payment failure runbook created
- [ ] Post-mortem template created
- [ ] Incident log template created
- [ ] Incident log index created
- [ ] Team trained on runbook usage
- [ ] Runbooks tested in simulation exercise

---

## Success Criteria

This task is complete when:

1. ✅ All runbooks created for critical scenarios
2. ✅ Data breach response meets GDPR requirements
3. ✅ Team trained on runbook procedures
4. ✅ Runbooks tested in tabletop exercise
5. ✅ Incident log system established
6. ✅ Post-mortem process documented
7. ✅ Contact information up to date
8. ✅ Runbooks accessible to on-call team
9. ✅ Escalation procedures clear
10. ✅ Regulatory notification procedures documented

**Estimated Total Time:** 2 weeks (1 engineer + 1 operations manager)

---

## Related Gaps

- **GAP-C01:** Breach notification (runbook implements notification procedure)
- **GAP-O01:** Monitoring & alerting (runbooks triggered by alerts)
- **GAP-O02:** Backup & DR (referenced in recovery runbooks)
- **GAP-D02:** Backup & DR documentation

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
