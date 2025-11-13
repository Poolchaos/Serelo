# Serelo Production Deployment Guide

**Last Updated**: November 13, 2025
**Production Server**: 165.73.87.59
**Registry**: GitHub Container Registry (ghcr.io/poolchaos)

---

## 🏗️ Production Architecture

### Infrastructure Stack
- **Container Registry**: GitHub Container Registry (GHCR)
- **CI/CD**: Jenkins (2 pipelines: API + Web)
- **Container Orchestration**: Docker + Docker Networks
- **Production Server**: Ubuntu with Docker
- **Reverse Proxy**: Nginx (assumed, ports bound to 127.0.0.1)

### Services Deployed

| Service | Container | Port | Network | Image |
|---------|-----------|------|---------|-------|
| **API** | serelo-api | 8000 (internal) | serelo-net | ghcr.io/poolchaos/serelo-api |
| **Web** | serelo-web | 3001→80 | serelo-net | ghcr.io/poolchaos/serelo-web |
| **MongoDB** | serelo-mongodb | 27017 (internal) | serelo-net | mongo:7.0 |
| **Redis** | serelo-redis | 6379 (internal) | serelo-net | redis:7-alpine |
| **MinIO** | serelo-minio | 9000, 9001 (internal) | serelo-net | minio/minio:latest |
| **Celery Worker** | serelo-celery-worker | N/A | serelo-net | ghcr.io/poolchaos/serelo-api |

**Network**: All services communicate via `serelo-net` Docker bridge network

### Resource Limits

```yaml
API Container:
  Memory: 2GB limit / 1GB reservation
  CPU: Dynamic (controlled by Jenkins during build)

Web Container:
  Memory: 512MB limit / 256MB reservation
```

---

## 🚀 Deployment Process

### Jenkins Pipelines

#### 1. API Deployment (`Jenkinsfile.api.prod`)

**Trigger**: Manual or on push to `main` branch

**Stages**:
1. **Initial Memory Check** - Verifies server has sufficient memory
2. **Workspace Setup** - Clones repo (shallow, depth=1)
3. **Docker Build** - Builds backend image with BuildKit cache
4. **Push to Registry** - Pushes to GHCR with commit SHA tag + latest
5. **Approve Deploy** - Manual approval with strategy selection (rolling/immediate)
6. **Deploy Infrastructure** - Ensures Redis + MinIO are running
7. **Deploy to Production** - Deploys new API container
8. **Health Verification** - Checks `/health` endpoint
9. **Cleanup** - Removes old images
10. **Notification** - Sends deployment notifications

**Build Strategy**:
- Memory-adaptive: Adjusts Docker build resources based on available RAM
- Cache-enabled: Uses previous image as build cache
- Resource limits: Memory (600MB-1GB), Swap (800MB-1.5GB), CPU quota (20k-50k)

#### 2. Web Deployment (`Jenkinsfile.web.prod`)

**Trigger**: Manual or on push to `main` branch

**Stages**:
1. **Safe Memory Management** - Ensures 300MB+ available
2. **Workspace Setup** - Clones repo
3. **Docker Build** - Builds frontend (multi-stage with Node.js + Nginx)
4. **Push to Registry** - Pushes to GHCR
5. **Approve Deploy** - Manual approval
6. **Deploy to Production** - Deploys new web container
7. **Health Verification** - Checks nginx health
8. **Cleanup** - Removes old images

**Build Arguments**:
- `VITE_API_URL`: API endpoint URL
- `VITE_PAYSTACK_PUBLIC_KEY`: Paystack public key

---

## 🔐 Secrets Management

### Jenkins Credentials

All secrets stored in Jenkins Credential Store:

#### API Secrets
- `SERELO_MONGODB_URL` - MongoDB connection string
- `SERELO_MONGODB_DB_NAME` - Database name
- `SERELO_REDIS_URL` - Redis connection URL
- `SERELO_S3_ENDPOINT` - MinIO/S3 endpoint
- `SERELO_S3_ACCESS_KEY` - S3 access key
- `SERELO_S3_SECRET_KEY` - S3 secret key
- `SERELO_JWT_SECRET` - JWT signing secret (min 32 chars)
- `SERELO_OPENAI_KEY` - OpenAI API key
- `SERELO_PAYSTACK_SECRET` - Paystack secret key
- `SERELO_PAYSTACK_PUBLIC` - Paystack public key
- `SERELO_SOCIAL_ENCRYPTION_KEY` - Social token encryption key
- `SERELO_GOOGLE_AUTH_CLIENT_ID` - Google OAuth client ID
- `SERELO_GOOGLE_AUTH_CLIENT_SECRET` - Google OAuth secret
- `SERELO_GITHUB_AUTH_CLIENT_ID` - GitHub OAuth client ID
- `SERELO_GITHUB_AUTH_CLIENT_SECRET` - GitHub OAuth secret
- `SERELO_OAUTH_STATE_SECRET` - OAuth state token secret
- `SERELO_FRONTEND_URL` - Frontend URL (for CORS)

#### Web Secrets
- `SERELO_VITE_API_URL` - API URL for frontend
- `SERELO_PAYSTACK_PUBLIC` - Paystack public key (frontend)

#### Registry Secrets
- `GHCR_USERNAME` - GitHub Container Registry username
- `GHCR_TOKEN` - GitHub Personal Access Token (PAT)
- `github-repo-access` - SSH key for repo access

### Secret Rotation Procedure

**When to Rotate**:
- Every 90 days (recommended)
- Immediately if compromised
- After team member departure
- Before major releases

**How to Rotate**:

1. **Generate New Secret**:
   ```bash
   # JWT Secret (min 32 chars)
   openssl rand -base64 48

   # OAuth State Secret
   openssl rand -hex 32

   # Social Token Encryption Key (32 bytes)
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```

2. **Update in Jenkins**:
   - Jenkins → Credentials → System → Global credentials
   - Find credential by ID
   - Update → Change Secret
   - Save

3. **Redeploy Services**:
   ```bash
   # Trigger Jenkins pipeline or manual deploy
   # Containers will restart with new secrets
   ```

4. **Verify**:
   ```bash
   ssh tmsanity_admin@165.73.87.59
   docker logs serelo-api --tail 50
   # Check for successful startup, no auth errors
   ```

5. **Revoke Old Secret**:
   - Paystack: Regenerate keys in dashboard
   - OAuth: Delete old credentials in provider console
   - API keys: Deactivate in provider portal

---

## 📊 Health Monitoring

### Health Check Endpoints

| Endpoint | Purpose | Response | Use Case |
|----------|---------|----------|----------|
| `/health` | Liveness probe | `{"status": "healthy"}` | Basic uptime check |
| `/api/v1/health` | API liveness | `{"status": "healthy", "timestamp": "..."}` | Load balancer check |
| `/api/v1/ready` | Readiness probe | MongoDB, Redis, S3 status | Deployment verification |
| `/api/v1/version` | Version info | Version, environment, uptime | Deployment tracking |
| `/metrics` | Prometheus metrics | Prometheus format | Performance monitoring |

### Production Health Checks

**Docker Healthchecks**:
```yaml
API Container:
  Check: curl -f http://localhost:8000/health
  Interval: 30s
  Timeout: 10s
  Retries: 5
  Start Period: 60s

Web Container:
  Check: wget --no-verbose --tries=1 --spider http://localhost:80/health
  Interval: 30s
  Timeout: 10s
  Retries: 3
  Start Period: 40s
```

**Manual Health Check**:
```bash
# SSH to production server
ssh tmsanity_admin@165.73.87.59

# Check all containers
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

# Check API health
curl http://localhost:8000/api/v1/ready | jq

# Check Web health
curl http://localhost:3001/health

# View logs
docker logs serelo-api --tail 100 --follow
docker logs serelo-web --tail 100 --follow
```

---

## 🔄 Deployment Strategies

### 1. Rolling Deployment (Default)

**When**: Normal releases, feature deployments

**Process**:
1. Build new image with SHA tag
2. Push to registry
3. Manual approval in Jenkins
4. Pull new image on production server
5. Stop old container
6. Start new container
7. Health check verification
8. Old image cleanup

**Downtime**: ~5-10 seconds (container restart)

### 2. Immediate Deployment

**When**: Hotfixes, critical security patches

**Process**:
- Same as rolling but skips approval wait
- Faster deployment cycle

**Risk**: Higher (less review time)

### 3. Blue-Green Deployment (Manual)

**When**: Major releases, risky changes

**Process**:
```bash
# 1. Deploy to "blue" environment
docker run -d --name serelo-api-blue \
  -p 127.0.0.1:8001:8000 \
  --network serelo-net \
  [... same env vars ...] \
  ghcr.io/poolchaos/serelo-api:${NEW_TAG}

# 2. Verify blue environment
curl http://localhost:8001/api/v1/ready

# 3. Switch nginx upstream
# Edit nginx config to point to :8001

# 4. Reload nginx
sudo nginx -t && sudo nginx -s reload

# 5. Monitor for issues
# If good: remove old container
# If bad: revert nginx config
```

---

## 🐛 Troubleshooting

### Common Issues

#### 1. Container Won't Start

**Symptoms**:
```bash
docker ps -a
# STATUS: Exited (1) seconds ago
```

**Debug**:
```bash
# Check logs
docker logs serelo-api

# Check specific error
docker logs serelo-api 2>&1 | grep -i error

# Check environment variables
docker inspect serelo-api | jq '.[0].Config.Env'
```

**Common Causes**:
- Missing/invalid environment variable
- MongoDB connection failure
- Port already in use
- Insufficient memory

#### 2. High Memory Usage

**Symptoms**:
```bash
free -h
# available < 500MB
```

**Actions**:
```bash
# Check container memory
docker stats --no-stream

# Kill memory hog
docker restart serelo-api

# Force cleanup
docker system prune -af --volumes
```

#### 3. API Not Responding

**Symptoms**:
```bash
curl http://localhost:8000/health
# Connection refused or timeout
```

**Debug**:
```bash
# Check container status
docker ps | grep serelo-api

# Check port binding
netstat -tlnp | grep 8000

# Check health
docker exec serelo-api curl http://localhost:8000/health

# Check logs for errors
docker logs serelo-api --tail 100
```

#### 4. Database Connection Errors

**Symptoms**:
```
pymongo.errors.ServerSelectionTimeoutError
```

**Debug**:
```bash
# Check MongoDB container
docker ps | grep mongodb

# Test connection from API container
docker exec serelo-api ping serelo-mongodb

# Check MongoDB logs
docker logs serelo-mongodb --tail 50
```

**Fix**:
```bash
# Restart MongoDB
docker restart serelo-mongodb

# Wait for startup
sleep 10

# Restart API
docker restart serelo-api
```

---

## 📦 Rollback Procedure

### Quick Rollback (< 5 minutes)

```bash
# 1. SSH to production
ssh tmsanity_admin@165.73.87.59

# 2. Find previous working image
docker images | grep serelo-api | head -5

# 3. Stop current container
docker stop serelo-api
docker rm serelo-api

# 4. Start previous image
docker run -d --name serelo-api \
  -p 127.0.0.1:8000:8000 \
  --restart unless-stopped \
  --network serelo-net \
  [... copy all env vars from Jenkinsfile ...] \
  ghcr.io/poolchaos/serelo-api:PREVIOUS_SHA

# 5. Verify
curl http://localhost:8000/api/v1/ready
```

### Jenkins Rollback

1. Go to Jenkins → Serelo API Production Pipeline
2. Find previous successful build
3. Click "Replay"
4. Approve deployment
5. Verify health checks

---

## 🔧 Maintenance Tasks

### Weekly

```bash
# Check disk space
df -h

# Check Docker disk usage
docker system df

# Review logs for errors
docker logs serelo-api --since 7d | grep -i error
```

### Monthly

```bash
# Update Docker images
docker pull mongo:7.0
docker pull redis:7-alpine
docker pull minio/minio:latest

# Restart infrastructure
docker restart serelo-mongodb serelo-redis serelo-minio

# Clean up old images
docker image prune -a --filter "until=720h" -f
```

### Quarterly

- Rotate all secrets (see Secret Rotation Procedure)
- Update Docker Engine
- Review and update security policies
- Performance audit and optimization

---

## 📈 Performance Monitoring

### Metrics Collection

**Prometheus Metrics**: Available at `/metrics`

**Key Metrics**:
- Request rate (req/sec)
- Response time (P50, P95, P99)
- Error rate (%)
- Active connections
- Memory usage (MB)
- CPU usage (%)

### Log Aggregation

**Container Logs**:
```bash
# Stream all logs
docker-compose -f docker-compose.prod.yml logs -f

# Filter by service
docker logs serelo-api -f --since 1h

# Search for errors
docker logs serelo-api 2>&1 | grep -i "error\|exception\|failed"
```

**Sentry Integration**: Configured in `app/core/sentry.py`
- Error tracking: Automatic
- Performance traces: 10% sample rate
- User context: Attached to all errors

**PostHog Integration**: Configured in `app/monitoring/analytics.py`
- Event tracking: User actions
- Feature usage: Analytics
- Conversion funnels: Billing events

---

## 🚨 Incident Response

### Severity Levels

**P0 - Critical** (Response time: < 15 min)
- Complete service outage
- Data breach/security incident
- Payment processing failure

**P1 - High** (Response time: < 1 hour)
- Significant feature degradation
- Elevated error rate (>5%)
- Slow response times (>3s P95)

**P2 - Medium** (Response time: < 4 hours)
- Minor feature issues
- Non-critical bugs
- UI glitches

### Incident Checklist

1. **Assess Severity**
   - Check health endpoints
   - Review error rates
   - Check Sentry for spikes

2. **Immediate Mitigation**
   - Rollback if recent deployment
   - Scale resources if capacity issue
   - Enable maintenance mode if needed

3. **Investigation**
   - Collect logs from affected period
   - Check recent code changes
   - Review monitoring dashboards

4. **Resolution**
   - Apply fix
   - Test in staging
   - Deploy to production
   - Verify resolution

5. **Post-Mortem**
   - Document incident
   - Identify root cause
   - Create prevention tasks

---

## 📚 Additional Resources

- **Jenkins UI**: [Internal Jenkins URL]
- **GitHub Container Registry**: https://github.com/Poolchaos/serelo/pkgs/container/serelo-api
- **Production Server**: ssh tmsanity_admin@165.73.87.59
- **Sentry Dashboard**: [Configure Sentry URL]
- **PostHog Dashboard**: https://us.i.posthog.com

---

**Document Owner**: DevOps Team
**Review Frequency**: Monthly
**Last Review**: November 13, 2025
