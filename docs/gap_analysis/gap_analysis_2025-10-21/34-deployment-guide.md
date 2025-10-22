# Implementation Plan: Deployment Guide

**Gap ID:** GAP-D04
**Priority:** MEDIUM (Documentation)
**Category:** Documentation - Operations
**Estimated Effort:** 3 days
**Dependencies:** Plan 19 (Health Checks), Plan 21 (Database Migrations)

---

## Overview

**Problem:** No comprehensive deployment guide leads to:
- **Inconsistent Deployments:** Different steps each time
- **Downtime:** Mistakes during deployment
- **Knowledge Silos:** Only one person knows how to deploy
- **No Rollback Plan:** Can't recover from bad deployment
- **Missing Smoke Tests:** No verification after deployment

**Risk Level:** MEDIUM
- **Operational:** Production outages from bad deploys
- **Business:** Revenue loss during downtime
- **Team:** Deployment anxiety, after-hours emergencies
- **Quality:** Bugs slip through to production

**Current State:**
- ❌ No written deployment process
- ❌ Manual deployment steps
- ❌ No deployment checklist
- ❌ No rollback procedure
- ❌ No smoke tests

**Desired State:**
- ✅ Comprehensive deployment guide
- ✅ Automated deployment scripts
- ✅ Pre-deployment checklist
- ✅ Rollback procedure documented
- ✅ Smoke tests automated

---

## Deployment Guide Structure

### 1. Pre-Deployment Checklist
- Environment validation
- Backup verification
- Maintenance window scheduling
- Team notification

### 2. Deployment Procedures
- Backend API deployment
- Frontend web deployment
- Database migrations
- Configuration updates

### 3. Post-Deployment Verification
- Smoke tests
- Health checks
- Performance validation
- Monitoring checks

### 4. Rollback Procedures
- When to rollback
- Rollback steps
- Data consistency checks

### 5. Troubleshooting
- Common issues
- Diagnostic commands
- Emergency contacts

---

## Implementation Plan

### Phase 1: Create Deployment Guide Document (8 hours)

Create: `docs/DEPLOYMENT_GUIDE.md`

```markdown
# Serelo Deployment Guide

**Version:** 2.0
**Last Updated:** 2025-10-21
**Maintained By:** DevOps Team

---

## Table of Contents

1. [Overview](#overview)
2. [Pre-Deployment Checklist](#pre-deployment-checklist)
3. [Backend API Deployment](#backend-api-deployment)
4. [Frontend Web Deployment](#frontend-web-deployment)
5. [Database Migrations](#database-migrations)
6. [Post-Deployment Verification](#post-deployment-verification)
7. [Rollback Procedures](#rollback-procedures)
8. [Troubleshooting](#troubleshooting)
9. [Emergency Contacts](#emergency-contacts)

---

## Overview

### Deployment Environments

| Environment | URL | Purpose | Deployment Frequency |
|-------------|-----|---------|---------------------|
| **Development** | dev.serelo.com | Feature testing | Multiple times/day |
| **Staging** | staging.serelo.com | Pre-production validation | Daily |
| **Production** | serelo.com | Live users | Weekly (Tuesdays) |

### Deployment Architecture

```
GitHub (main branch)
    ↓
Jenkins CI/CD Pipeline
    ↓
Docker Image Build
    ↓
AWS ECR (Container Registry)
    ↓
ECS/EC2 Deployment
    ↓
Health Check Validation
    ↓
DNS Cutover (Blue-Green)
```

### Deployment Windows

- **Staging:** Anytime (24/7)
- **Production:**
  - Preferred: Tuesday 10 AM - 12 PM SAST (low traffic)
  - Emergency: Anytime with approval
  - Blackout: Friday afternoon, weekends, holidays

### Prerequisites

- AWS CLI configured with production credentials
- Docker installed and running
- kubectl configured for EKS cluster
- Jenkins access with deployment permissions
- Slack access for team notifications

---

## Pre-Deployment Checklist

### 1. Code Readiness

- [ ] All tests passing in CI/CD pipeline
  ```bash
  # Check Jenkins job status
  curl -u $JENKINS_USER:$JENKINS_TOKEN \
    https://jenkins.serelo.com/job/serelo-api/lastBuild/api/json
  ```

- [ ] Code review completed (minimum 2 approvals)
- [ ] Feature flags configured (if applicable)
- [ ] No known critical bugs
- [ ] Release notes prepared

### 2. Database Readiness

- [ ] Database migrations reviewed
  ```bash
  # Check pending migrations
  python -m app.cli.migrate status
  ```

- [ ] Migrations tested in staging
- [ ] Backup completed within last 6 hours
  ```bash
  # Verify latest backup
  aws s3 ls s3://serelo-backups/mongodb/ --recursive | sort | tail -n 1
  ```

- [ ] Migration rollback plan prepared (if schema changes)

### 3. Infrastructure Readiness

- [ ] Health checks passing
  ```bash
  curl https://api.serelo.com/health/ready
  # Expected: {"status": "healthy"}
  ```

- [ ] Resource capacity verified (CPU, memory, disk)
  ```bash
  # Check ECS cluster capacity
  aws ecs describe-clusters --clusters serelo-production
  ```

- [ ] CDN cache invalidation plan ready (if needed)
- [ ] SSL certificates valid (>30 days)

### 4. Communication

- [ ] Deployment scheduled in team calendar
- [ ] Slack notification sent to #deployments channel
  ```
  @channel 🚀 Deployment starting in 30 minutes
  - Version: v2.5.0
  - Window: 10:00-10:30 AM SAST
  - Expected downtime: None (rolling deployment)
  - Rollback plan: Ready
  ```

- [ ] Support team notified
- [ ] Monitoring team on standby

### 5. Rollback Readiness

- [ ] Previous version image available in ECR
  ```bash
  aws ecr describe-images --repository-name serelo-api \
    --query 'sort_by(imageDetails,& imagePushedAt)[-2]'
  ```

- [ ] Database backup verified and downloadable
- [ ] Rollback procedure reviewed
- [ ] Rollback decision criteria defined (error rate >1%, latency >2s, etc.)

---

## Backend API Deployment

### Option 1: Automated Deployment (Jenkins)

**Step 1: Trigger Jenkins Pipeline**

```bash
# Trigger production deployment
curl -X POST https://jenkins.serelo.com/job/deploy-production-api/build \
  -u $JENKINS_USER:$JENKINS_TOKEN \
  --data-urlencode json='{"parameter": [{"name":"VERSION","value":"v2.5.0"}]}'
```

Jenkins pipeline automatically:
1. Builds Docker image from main branch
2. Runs tests
3. Pushes image to ECR
4. Updates ECS task definition
5. Performs rolling update
6. Runs smoke tests
7. Notifies Slack

**Step 2: Monitor Deployment**

```bash
# Watch ECS service update
aws ecs describe-services --cluster serelo-production \
  --services serelo-api --query 'services[0].deployments'

# Monitor in real-time
watch -n 5 'aws ecs describe-services --cluster serelo-production \
  --services serelo-api --query "services[0].deployments"'
```

Expected output:
```json
[
  {
    "status": "PRIMARY",
    "runningCount": 4,
    "desiredCount": 4,
    "rolloutState": "COMPLETED"
  }
]
```

### Option 2: Manual Deployment (Emergency)

**Step 1: Build and Push Docker Image**

```powershell
# Navigate to backend directory
cd backend

# Build image
docker build -t serelo-api:v2.5.0 .

# Tag for ECR
$ECR_REGISTRY = "123456789012.dkr.ecr.eu-west-1.amazonaws.com"
docker tag serelo-api:v2.5.0 $ECR_REGISTRY/serelo-api:v2.5.0
docker tag serelo-api:v2.5.0 $ECR_REGISTRY/serelo-api:latest

# Login to ECR
aws ecr get-login-password --region eu-west-1 | `
  docker login --username AWS --password-stdin $ECR_REGISTRY

# Push to ECR
docker push $ECR_REGISTRY/serelo-api:v2.5.0
docker push $ECR_REGISTRY/serelo-api:latest
```

**Step 2: Update ECS Service**

```powershell
# Register new task definition
aws ecs register-task-definition `
  --cli-input-json file://ecs-task-definition.json

# Update service (rolling deployment)
aws ecs update-service `
  --cluster serelo-production `
  --service serelo-api `
  --task-definition serelo-api:52 `
  --desired-count 4 `
  --deployment-configuration "maximumPercent=200,minimumHealthyPercent=100"
```

**Step 3: Run Database Migrations**

```bash
# SSH into one of the new containers (via ECS Exec)
aws ecs execute-command --cluster serelo-production \
  --task <task-id> --container serelo-api \
  --interactive --command "/bin/bash"

# Inside container, run migrations
python -m app.cli.migrate up

# Exit container
exit
```

**Step 4: Verify Deployment**

```bash
# Check all tasks are running
aws ecs list-tasks --cluster serelo-production --service-name serelo-api

# Check health
curl https://api.serelo.com/health/ready
```

---

## Frontend Web Deployment

### Option 1: Automated Deployment (S3 + CloudFront)

**Step 1: Build Production Bundle**

```powershell
cd frontend

# Install dependencies (if needed)
npm ci

# Build for production
npm run build
```

**Step 2: Deploy to S3**

```powershell
# Sync build to S3
aws s3 sync ./dist s3://serelo-frontend-production `
  --delete `
  --cache-control "public, max-age=31536000" `
  --exclude "index.html"

# Upload index.html separately (no cache)
aws s3 cp ./dist/index.html s3://serelo-frontend-production/index.html `
  --cache-control "no-cache, no-store, must-revalidate" `
  --metadata-directive REPLACE
```

**Step 3: Invalidate CloudFront Cache**

```powershell
# Create invalidation
$DISTRIBUTION_ID = "E1234EXAMPLE"
aws cloudfront create-invalidation `
  --distribution-id $DISTRIBUTION_ID `
  --paths "/*"

# Monitor invalidation
aws cloudfront get-invalidation `
  --distribution-id $DISTRIBUTION_ID `
  --id <invalidation-id>
```

Expected: Invalidation completes in 5-15 minutes.

### Option 2: Rollback Frontend

```powershell
# List recent deployments
aws s3api list-object-versions --bucket serelo-frontend-production `
  --prefix index.html

# Restore previous version
aws s3api copy-object --bucket serelo-frontend-production `
  --copy-source serelo-frontend-production/index.html?versionId=<version-id> `
  --key index.html

# Invalidate cache again
aws cloudfront create-invalidation `
  --distribution-id $DISTRIBUTION_ID `
  --paths "/*"
```

---

## Database Migrations

**See:** [Plan 21: Database Migration Strategy](./21-database-migration-strategy.md)

### Quick Reference

```bash
# Check migration status
python -m app.cli.migrate status

# Apply pending migrations
python -m app.cli.migrate up

# Rollback last migration (if needed)
python -m app.cli.migrate down <version>
```

**Important:** Always test migrations in staging first!

---

## Post-Deployment Verification

### 1. Automated Smoke Tests

```bash
# Run smoke test suite
npm run test:smoke -- --env=production

# Or manually:
curl -f https://api.serelo.com/health/ready || exit 1
curl -f https://app.serelo.artemisinnovations.co.za// || exit 1
curl -f https://api.serelo.com/api/v1/health || exit 1
```

### 2. Health Checks

```bash
# API health
curl https://api.serelo.com/health/ready

# Expected:
{
  "status": "healthy",
  "checks": {
    "database": "ok",
    "redis": "ok",
    "storage": "ok",
    "ai_service": "ok"
  }
}

# Frontend health
curl -I https://app.serelo.artemisinnovations.co.za//
# Expected: HTTP/2 200
```

### 3. Key User Flows

- [ ] User login works
  ```bash
  # Test login endpoint
  curl -X POST https://api.serelo.com/api/v1/auth/login \
    -H "Content-Type: application/json" \
    -d '{"email":"test@artemisinnovations.co.za","password":"test123"}'
  ```

- [ ] Post generation works
- [ ] Post scheduling works
- [ ] Social account connection works
- [ ] Payment processing works (test mode)

### 4. Monitoring Dashboards

- [ ] Grafana dashboard shows no errors
  - URL: https://grafana.serelo.com/d/serelo-overview
  - Check: Error rate <0.1%, latency <500ms

- [ ] Sentry shows no new errors
  - URL: https://sentry.io/organizations/serelo/issues/
  - Filter by: Last 15 minutes

- [ ] AWS CloudWatch metrics normal
  - ECS CPU <70%
  - ECS Memory <80%
  - ALB healthy target count = 4

### 5. Performance Validation

```bash
# API latency test
for i in {1..10}; do
  time curl -s https://api.serelo.com/health > /dev/null
done
# Expected: <200ms average

# Frontend load time
curl -w "@curl-format.txt" -o /dev/null -s https://app.serelo.artemisinnovations.co.za//
# Expected: time_total <2s
```

### 6. User Notifications

- [ ] Post in #general Slack channel:
  ```
  ✅ Deployment v2.5.0 completed successfully
  - Duration: 15 minutes
  - Downtime: 0 seconds
  - Health: All systems operational
  - Monitoring: https://grafana.serelo.com/
  ```

---

## Rollback Procedures

### When to Rollback

**Automatic Rollback Triggers:**
- Error rate >1% for 5 minutes
- API latency >2 seconds (p95) for 5 minutes
- Health checks failing for 3 consecutive checks
- Database connection errors >10/minute

**Manual Rollback Decision:**
- Critical bug discovered
- User-reported issues >10 in 15 minutes
- Payment processing failures
- Data corruption detected

### Backend Rollback

**Option 1: ECS Rollback (Fastest)**

```bash
# Get previous task definition
aws ecs describe-services --cluster serelo-production \
  --services serelo-api \
  --query 'services[0].deployments[1].taskDefinition'

# Rollback to previous task definition
aws ecs update-service --cluster serelo-production \
  --service serelo-api \
  --task-definition serelo-api:51 \
  --force-new-deployment
```

**Option 2: Docker Image Rollback**

```bash
# List recent images
aws ecr describe-images --repository-name serelo-api \
  --query 'sort_by(imageDetails,& imagePushedAt)[-5:]'

# Deploy previous version
aws ecs update-service --cluster serelo-production \
  --service serelo-api \
  --task-definition serelo-api \
  --force-new-deployment
```

**Option 3: Database Migration Rollback**

```bash
# Check current migration version
python -m app.cli.migrate status

# Rollback last migration
python -m app.cli.migrate down 003_rename_field

# Verify
python -m app.cli.migrate status
```

### Frontend Rollback

```powershell
# Already covered in "Frontend Web Deployment > Option 2"
# Use S3 versioning to restore previous index.html
```

### Rollback Verification

```bash
# Verify version rolled back
curl https://api.serelo.com/api/v1/version
# Expected: {"version": "v2.4.9"} (previous version)

# Re-run smoke tests
npm run test:smoke -- --env=production

# Check error rates dropped
# Monitor Grafana for 10 minutes
```

---

## Troubleshooting

### Issue 1: ECS Tasks Not Starting

**Symptoms:**
- Tasks stuck in PENDING state
- Tasks fail immediately after starting

**Diagnostic Commands:**
```bash
# Check task status
aws ecs describe-tasks --cluster serelo-production --tasks <task-id>

# Check stopped tasks
aws ecs list-tasks --cluster serelo-production \
  --desired-status STOPPED --max-results 5

# View logs
aws logs tail /ecs/serelo-api --follow
```

**Common Causes:**
- Insufficient memory/CPU in cluster → Scale up ECS capacity
- Image pull errors → Verify ECR permissions
- Health check failures → Check application logs
- Environment variable missing → Update task definition

### Issue 2: High Error Rate After Deployment

**Symptoms:**
- 500 errors in logs
- Sentry error spike
- User complaints

**Diagnostic Commands:**
```bash
# Check recent errors
aws logs filter-pattern "ERROR" --log-group-name /ecs/serelo-api \
  --start-time $(date -u -d '5 minutes ago' +%s)000

# Check Sentry
open https://sentry.io/organizations/serelo/issues/?query=is:unresolved
```

**Actions:**
1. Rollback immediately (see Rollback Procedures)
2. Investigate error in staging
3. Fix bug
4. Re-deploy with fix

### Issue 3: Database Migration Failed

**Symptoms:**
- Migration script errors
- Application can't connect to database
- Data inconsistency

**Diagnostic Commands:**
```bash
# Check migration status
python -m app.cli.migrate status

# Check database logs
aws logs tail /aws/rds/serelo-production/error --follow
```

**Actions:**
1. DO NOT rollback application (may worsen data inconsistency)
2. Fix migration script
3. Re-run migration
4. If unfixable, restore database from backup (see Disaster Recovery plan)

---

## Emergency Contacts

| Role | Name | Phone | Slack | Availability |
|------|------|-------|-------|-------------|
| **DevOps Lead** | [Name] | +27 XX XXX XXXX | @devops-lead | 24/7 |
| **Backend Lead** | [Name] | +27 XX XXX XXXX | @backend-lead | Mon-Fri 9-5 |
| **CTO** | [Name] | +27 XX XXX XXXX | @cto | 24/7 |
| **AWS Support** | - | - | - | 24/7 (Premium Support) |

**Escalation Path:**
1. DevOps Lead (first contact)
2. Backend Lead (if backend issue)
3. CTO (if critical/prolonged outage)

---

## Appendix

### A. Deployment Checklist (Printable)

```
□ Pre-Deployment
  □ Tests passing
  □ Code reviewed
  □ Backup verified
  □ Team notified

□ Deployment
  □ Backend deployed
  □ Frontend deployed
  □ Migrations run

□ Verification
  □ Health checks passing
  □ Smoke tests passing
  □ Monitoring normal
  □ Team notified (success)

□ Rollback (if needed)
  □ Rollback executed
  □ Verification re-run
  □ Post-mortem scheduled
```

### B. Useful Commands Cheat Sheet

```bash
# ECS
aws ecs list-services --cluster serelo-production
aws ecs describe-services --cluster serelo-production --services serelo-api
aws ecs update-service --cluster serelo-production --service serelo-api --force-new-deployment

# ECR
aws ecr describe-repositories
aws ecr describe-images --repository-name serelo-api

# Logs
aws logs tail /ecs/serelo-api --follow
aws logs filter-pattern "ERROR" --log-group-name /ecs/serelo-api

# S3
aws s3 ls s3://serelo-frontend-production/
aws s3 sync ./dist s3://serelo-frontend-production/ --delete

# CloudFront
aws cloudfront create-invalidation --distribution-id E1234 --paths "/*"
```

---

**Document Version:** 2.0
**Last Review:** 2025-10-21
**Next Review:** 2026-01-21 (Quarterly)
```

---

### Phase 2: Create Deployment Automation Scripts (8 hours)

Create: `scripts/deploy-production.sh`

```bash
#!/bin/bash
#
# Production deployment script
# Usage: ./scripts/deploy-production.sh v2.5.0
#

set -e  # Exit on error

VERSION=$1

if [ -z "$VERSION" ]; then
  echo "❌ Error: Version required"
  echo "Usage: ./scripts/deploy-production.sh v2.5.0"
  exit 1
fi

echo "🚀 Starting production deployment: $VERSION"

# Pre-deployment checks
echo "📋 Running pre-deployment checks..."
./scripts/pre-deployment-checks.sh || {
  echo "❌ Pre-deployment checks failed"
  exit 1
}

# Backend deployment
echo "🔧 Deploying backend API..."
./scripts/deploy-backend.sh $VERSION || {
  echo "❌ Backend deployment failed"
  ./scripts/rollback-backend.sh
  exit 1
}

# Database migrations
echo "📊 Running database migrations..."
./scripts/run-migrations.sh || {
  echo "❌ Migrations failed"
  ./scripts/rollback-backend.sh
  exit 1
}

# Frontend deployment
echo "🎨 Deploying frontend..."
./scripts/deploy-frontend.sh $VERSION || {
  echo "❌ Frontend deployment failed"
  exit 1
}

# Post-deployment verification
echo "✅ Running smoke tests..."
./scripts/smoke-tests.sh production || {
  echo "❌ Smoke tests failed - initiating rollback"
  ./scripts/rollback-all.sh
  exit 1
}

echo "✅ Deployment completed successfully!"
echo "📊 View monitoring: https://grafana.serelo.com/"
```

Create additional scripts:
- `scripts/pre-deployment-checks.sh`
- `scripts/deploy-backend.sh`
- `scripts/deploy-frontend.sh`
- `scripts/run-migrations.sh`
- `scripts/smoke-tests.sh`
- `scripts/rollback-all.sh`

---

### Phase 3: Create Deployment Dashboard (8 hours)

Simple web dashboard showing:
- Recent deployments (last 10)
- Current version in each environment
- Deployment status (in progress, success, failed)
- Quick rollback button (with confirmation)
- Link to monitoring dashboards

---

## Verification Checklist

- [ ] Deployment guide document created
- [ ] Pre-deployment checklist comprehensive
- [ ] Backend deployment procedure documented
- [ ] Frontend deployment procedure documented
- [ ] Database migration procedure documented
- [ ] Post-deployment verification steps defined
- [ ] Rollback procedures documented and tested
- [ ] Troubleshooting section covers common issues
- [ ] Emergency contacts updated
- [ ] Deployment automation scripts created
- [ ] Scripts tested in staging environment
- [ ] Team trained on deployment process

---

## Success Criteria

1. ✅ Any team member can deploy following the guide
2. ✅ Deployment completes in <30 minutes
3. ✅ Zero-downtime deployments (rolling updates)
4. ✅ Rollback executes in <5 minutes
5. ✅ 100% of deployments include smoke tests
6. ✅ Deployment success rate >95%
7. ✅ Documentation kept up-to-date (reviewed quarterly)

**Estimated Total Time:** 3 days (1 DevOps engineer + 1 technical writer)

---

## Related Gaps

- **GAP-O03:** Health Check Strategy (Plan 19) - Referenced in verification
- **GAP-O04:** Graceful Shutdown (Plan 20) - Enables zero-downtime deploys
- **GAP-O05:** Database Migrations (Plan 21) - Core part of deployment
- **GAP-D02:** Backup & DR (Plan 28) - Rollback depends on backups

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
