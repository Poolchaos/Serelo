# Serelo Production Deployment Guide

## 📋 Overview

This guide covers the complete setup and deployment process for Serelo in production using Jenkins CI/CD pipelines and Docker.

---

## 🏗️ Architecture

### Services
- **serelo-web**: React 18 + Vite frontend served by Nginx
- **serelo-api**: FastAPI backend application
- **serelo-celery-worker**: Async task processing (content generation, parsing)
- **serelo-celery-beat**: Scheduled task runner
- **mongodb**: Database (MongoDB 7.0)
- **redis**: Message broker and cache (Redis 7)
- **minio**: S3-compatible object storage

### Network
All services run on a Docker bridge network (`serelo-net`) with internal communication.

---

## 🔧 Prerequisites

### Server Requirements
- **OS**: Ubuntu 20.04+ or similar Linux distribution
- **RAM**: Minimum 4GB, recommended 8GB+
- **CPU**: 2+ cores
- **Storage**: 50GB+ SSD
- **Docker**: 20.10+
- **Docker Compose**: 2.0+

### Jenkins Setup
- Jenkins 2.300+
- Docker plugin installed
- Pipeline plugin installed
- SSH access configured to production server

---

## 🔐 Required Jenkins Credentials

Configure these credentials in Jenkins (Manage Jenkins → Credentials):

### Registry Credentials
| Credential ID | Type | Description |
|--------------|------|-------------|
| `github-repo-access` | Username/Password | GitHub PAT for repo access |
| `GHCR_USERNAME` | Secret text | GitHub Container Registry username |
| `GHCR_TOKEN` | Secret text | GitHub Container Registry PAT |

### Database & Infrastructure
| Credential ID | Type | Description |
|--------------|------|-------------|
| `SERELO_MONGODB_URL` | Secret text | MongoDB connection string |
| `SERELO_MONGODB_DB_NAME` | Secret text | Database name (e.g., `serelo_prod`) |
| `SERELO_REDIS_URL` | Secret text | Redis URL (e.g., `redis://serelo-redis:6379`) |
| `SERELO_ROOT_USERNAME` | Secret text | MongoDB root username (e.g., `serelo_admin`) |
| `SERELO_ROOT_PASSWORD` | Secret text | MongoDB root password |

### Storage (S3/MinIO)
| Credential ID | Type | Description |
|--------------|------|-------------|
| `PROD_S3_ENDPOINT` | Secret text | S3 endpoint URL |
| `PROD_S3_ACCESS_KEY` | Secret text | S3 access key |
| `PROD_S3_SECRET_KEY` | Secret text | S3 secret key |

### Authentication & Security
| Credential ID | Type | Description |
|--------------|------|-------------|
| `PROD_JWT_SECRET_KEY` | Secret text | JWT signing key (min 32 chars) |
| `PROD_SOCIAL_TOKEN_ENCRYPTION_KEY` | Secret text | Social OAuth token encryption key |

### External Services
| Credential ID | Type | Description |
|--------------|------|-------------|
| `PROD_OPENAI_API_KEY` | Secret text | OpenAI API key for GPT-4 |
| `PROD_PAYSTACK_SECRET_KEY` | Secret text | Paystack payment gateway secret |
| `PROD_PAYSTACK_PUBLIC_KEY` | Secret text | Paystack public key |
| `RECAPTCHA_SECRET_KEY` | Secret text | Google reCAPTCHA v3 secret for bot protection |

### Social Media OAuth (Optional)
| Credential ID | Type | Description |
|--------------|------|-------------|
| `PROD_FACEBOOK_APP_ID` | Secret text | Facebook App ID |
| `PROD_FACEBOOK_APP_SECRET` | Secret text | Facebook App Secret |
| `PROD_FACEBOOK_REDIRECT_URI` | Secret text | OAuth redirect URI |
| `PROD_LINKEDIN_CLIENT_ID` | Secret text | LinkedIn Client ID |
| `PROD_LINKEDIN_CLIENT_SECRET` | Secret text | LinkedIn Client Secret |
| `PROD_LINKEDIN_REDIRECT_URI` | Secret text | OAuth redirect URI |

---

## 📝 Configuration Updates Required

### 1. Update Jenkinsfiles

In all three Jenkinsfile files, update the `PROD_SERVER` environment variable:

```groovy
environment {
    GHCR_URL = 'ghcr.io/poolchaos'
    IMAGE_NAME = 'serelo-api'  // or 'serelo-web'
    PROD_SERVER = 'your-username@your-server-ip'  // UPDATE THIS
    DOCKER_BUILDKIT = '1'
}
```

### 2. Server Setup

On your production server:

```bash
# Create project directory
mkdir -p ~/serelo
cd ~/serelo

# Create backups directory for MongoDB
mkdir -p ./backups

# Create Docker network
docker network create serelo-net || echo "Network already exists"

# Verify Docker is running
docker --version
docker-compose --version
```

### 3. SSH Key Setup

Add Jenkins server's SSH public key to production server:

```bash
# On Jenkins server
ssh-copy-id your-username@your-server-ip

# Test connection
ssh your-username@your-server-ip "echo 'Connection successful'"
```

---

## 🚀 Deployment Pipelines

### Pipeline 1: API Deployment (`Jenkinsfile.api.prod`)

Deploys the FastAPI backend + Celery workers.

**What it does:**
1. ✅ Memory check and Docker cleanup
2. ✅ Checkout code from GitHub
3. ✅ Build Docker image for backend
4. ✅ Push to GitHub Container Registry
5. ✅ **Manual approval step** (waits for confirmation)
6. ✅ Deploy API container
7. ✅ Deploy Celery worker and beat containers
8. ✅ Health checks and verification

**When to use:** When you've made changes to:
- Backend Python code (`backend/`)
- API endpoints
- Celery tasks
- Requirements or dependencies

**How to run:**
```
Jenkins → New Item → Pipeline
- Name: "Serelo API Production"
- Pipeline script from SCM
- Repository: https://github.com/Poolchaos/serelo.git
- Script Path: Jenkinsfile.api.prod
```

---

### Pipeline 2: Web Deployment (`Jenkinsfile.web.prod`)

Deploys the React frontend with Nginx.

**What it does:**
1. ✅ Memory management
2. ✅ Checkout code
3. ✅ Build Docker image (multi-stage with Node.js + Nginx)
4. ✅ Push to registry
5. ✅ **Manual approval step**
6. ✅ Deploy web container
7. ✅ Health checks

**When to use:** When you've made changes to:
- Frontend React code (`frontend/`)
- UI components
- Styling or assets
- Frontend dependencies

**How to run:**
```
Jenkins → New Item → Pipeline
- Name: "Serelo Web Production"
- Pipeline script from SCM
- Repository: https://github.com/Poolchaos/serelo.git
- Script Path: Jenkinsfile.web.prod
```

---

### Pipeline 3: Full Stack Deployment (`Jenkinsfile.fullstack.prod`)

Deploys both API and Web together using Docker Compose.

**What it does:**
1. ✅ System capacity check
2. ✅ Checkout code
3. ✅ Build **both** images in parallel
4. ✅ Push both to registry
5. ✅ Deploy entire stack with `docker-compose.prod.yml`
6. ✅ Comprehensive health checks

**When to use:**
- Initial production setup
- Major releases affecting both frontend and backend
- Infrastructure updates

**Pipeline Parameters:**
- `DEPLOYMENT_TARGET`: Choose `both`, `web`, or `api`
- `SKIP_TESTS`: Skip validation (not recommended)

**How to run:**
```
Jenkins → New Item → Pipeline
- Name: "Serelo Full Stack Production"
- This build is parameterized: ✓
- Pipeline script from SCM
- Repository: https://github.com/Poolchaos/serelo.git
- Script Path: Jenkinsfile.fullstack.prod
```

---

## 📦 Docker Images

Images are built and pushed to GitHub Container Registry:

```
ghcr.io/poolchaos/serelo-api:latest
ghcr.io/poolchaos/serelo-api:<git-commit-sha>

ghcr.io/poolchaos/serelo-web:latest
ghcr.io/poolchaos/serelo-web:<git-commit-sha>
```

### Image Details

**Backend (`serelo-api`)**
- Base: `python:3.11-slim`
- Installs: FastAPI, Celery, MongoDB driver, Redis, S3 client
- Exposes: Port 8000
- Entrypoint: `startup.sh` (runs migrations, then starts uvicorn)

**Frontend (`serelo-web`)**
- Stage 1: `node:20-alpine` (builds React app with Vite)
- Stage 2: `nginx:alpine` (serves static files)
- Exposes: Port 80
- Config: `nginx.conf` with React Router support

---

## 🔄 Deployment Workflow

### Standard Deployment Process

1. **Push code to GitHub main branch**
   ```bash
   git add .
   git commit -m "feat: your feature description"
   git push origin main
   ```

2. **Trigger Jenkins build**
   - Go to Jenkins dashboard
   - Select appropriate pipeline (API, Web, or Full Stack)
   - Click "Build Now" (or "Build with Parameters" for fullstack)

3. **Monitor build progress**
   - Jenkins will show real-time logs
   - Memory checks and build progress
   - Docker image creation

4. **Approve deployment**
   - Pipeline will pause at "Approve Deploy" stage
   - Review build information
   - Choose deployment strategy:
     - **Rolling**: Gradual deployment (safer)
     - **Immediate**: Instant deployment
   - Select backup option (recommended: true)
   - Click "Deploy Now"

5. **Verify deployment**
   - Pipeline runs health checks automatically
   - Check logs in Jenkins console output
   - Verify services are running

### Health Check URLs

Once deployed, verify with:

```bash
# API health check
curl http://your-server-ip:8000/health

# Web health check
curl http://your-server-ip:3000/health

# MongoDB status
docker exec serelo-api-prod mongosh --eval "db.adminCommand('ping')"

# Redis status
docker exec serelo-redis-prod redis-cli ping

# View all containers
docker ps --filter name=serelo
```

---

## 🔍 Monitoring & Logs

### View Container Logs

```bash
# API logs
docker logs -f serelo-api-prod

# Web logs
docker logs -f serelo-web-prod

# Celery worker logs
docker logs -f serelo-celery-worker-prod

# Celery beat logs
docker logs -f serelo-celery-beat-prod

# MongoDB logs
docker logs -f serelo-mongodb-prod
```

### Check Container Status

```bash
# All Serelo containers
docker ps --filter name=serelo

# With docker-compose
cd ~/serelo
docker-compose -f docker-compose.prod.yml ps
```

### System Resources

```bash
# Memory usage
docker stats --no-stream

# Disk usage
docker system df

# Network status
docker network inspect serelo-net
```

---

## 🛠️ Common Operations

### Restart Services

```bash
# Restart API
docker restart serelo-api-prod

# Restart Web
docker restart serelo-web-prod

# Restart all services
cd ~/serelo
docker-compose -f docker-compose.prod.yml restart
```

### Database Backup

```bash
# Create MongoDB backup
docker exec serelo-mongodb-prod mongodump \
  --uri="mongodb://admin:password@localhost:27017" \
  --out=/backups/backup-$(date +%Y%m%d-%H%M%S)

# Copy backup to host
docker cp serelo-mongodb-prod:/backups/backup-YYYYMMDD-HHMMSS ./backups/
```

### Database Restore

```bash
# Restore from backup
docker exec serelo-mongodb-prod mongorestore \
  --uri="mongodb://admin:password@localhost:27017" \
  /backups/backup-YYYYMMDD-HHMMSS
```

### Rollback Deployment

```bash
# Jenkins creates backup tags automatically
# To rollback, pull previous backup image:
docker pull ghcr.io/poolchaos/serelo-api:backup-YYYYMMDD-HHMMSS
docker tag ghcr.io/poolchaos/serelo-api:backup-YYYYMMDD-HHMMSS ghcr.io/poolchaos/serelo-api:latest

# Restart services
docker-compose -f docker-compose.prod.yml up -d
```

---

## 🐛 Troubleshooting

### Build Fails with Memory Error

**Symptom**: `Out of memory` or build hangs

**Solution**:
1. Check available memory: `free -h`
2. Stop unnecessary containers: `docker container prune -f`
3. Increase server RAM or use smaller build settings
4. Build on a more powerful machine and push image

### Container Fails to Start

**Symptom**: Container exits immediately after start

**Solution**:
1. Check logs: `docker logs serelo-api-prod`
2. Verify environment variables are set correctly
3. Check database connectivity: `docker network inspect serelo-net`
4. Ensure MongoDB/Redis are running

### Port Already in Use

**Symptom**: `Port 8000 is already allocated`

**Solution**:
```bash
# Find process using port
sudo lsof -i :8000

# Stop conflicting container
docker stop $(docker ps -q --filter "publish=8000")

# Or change port in docker-compose.prod.yml
```

### Can't Pull from Registry

**Symptom**: `unauthorized: authentication required`

**Solution**:
```bash
# Re-login to GitHub Container Registry
echo $GHCR_TOKEN | docker login ghcr.io -u $GHCR_USERNAME --password-stdin

# Verify token has correct permissions (read:packages)
```

### Health Check Failures

**Symptom**: Container shows as "unhealthy"

**Solution**:
1. Check if application is actually running: `curl localhost:8000/health`
2. Increase health check timeout in docker-compose.prod.yml
3. Check application logs for startup errors

---

## 🔒 Security Best Practices

### 1. Environment Variables
- ✅ Never commit secrets to Git
- ✅ Use Jenkins credentials management
- ✅ Rotate secrets regularly (quarterly)
- ✅ Use strong, unique passwords (32+ characters)

### 2. Network Security
- ✅ Services only bind to `127.0.0.1` (localhost)
- ✅ Use reverse proxy (Nginx/Caddy) for public access
- ✅ Enable HTTPS with Let's Encrypt
- ✅ Configure firewall (ufw/iptables)

### 3. Container Security
- ✅ Run containers as non-root user
- ✅ Keep base images updated (`docker pull` regularly)
- ✅ Scan images for vulnerabilities: `docker scan serelo-api:latest`
- ✅ Use `.dockerignore` to prevent secret leakage

### 4. Database Security
- ✅ Enable MongoDB authentication (`--auth`)
- ✅ Use strong passwords
- ✅ Regular backups (automated with cron)
- ✅ Bind to internal network only

---

## 📊 Performance Optimization

### API Container
```yaml
deploy:
  resources:
    limits:
      memory: 2G
      cpus: '1.0'
    reservations:
      memory: 1G
      cpus: '0.5'
```

### Database Connection Pooling
Already configured in `backend/app/core/db.py`:
- Min connections: 10
- Max connections: 100
- Connection timeout: 30s

### Redis Caching
Enable persistent storage:
```bash
# In docker-compose.prod.yml
command: redis-server --appendonly yes
```

---

## 📞 Support & Maintenance

### Regular Maintenance Schedule

**Weekly:**
- ✅ Check logs for errors
- ✅ Monitor disk usage
- ✅ Review failed jobs in Celery

**Monthly:**
- ✅ Update Docker images
- ✅ Review and rotate secrets
- ✅ Database backup verification
- ✅ Performance review

**Quarterly:**
- ✅ Major version updates
- ✅ Security audit
- ✅ Capacity planning

---

## 📚 Additional Resources

### Internal Documentation
- [Quick Start Guide](./deployment/QUICK_START.md) - Fast deployment reference
- [Deployment Checklist](./deployment/CHECKLIST.md) - Step-by-step setup guide
- [Jenkins Updates Summary](./deployment/JENKINS_UPDATES.md) - Pipeline changes documentation
- [Service Deployment Order](./deployment/SERVICE_ORDER.md) - Service startup dependencies
- [Setup Complete Summary](./deployment/SETUP_COMPLETE.md) - Comprehensive overview

### External Resources
- [Docker Documentation](https://docs.docker.com/)
- [Jenkins Pipeline Syntax](https://www.jenkins.io/doc/book/pipeline/syntax/)
- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/)
- [MongoDB Production Notes](https://docs.mongodb.com/manual/administration/production-notes/)

---

## ✅ Deployment Checklist

Before deploying to production:

- [ ] All environment variables configured in Jenkins
- [ ] SSH access from Jenkins to production server working
- [ ] Docker and Docker Compose installed on server
- [ ] Docker network created (`serelo-net`)
- [ ] MongoDB and Redis accessible
- [ ] S3/MinIO storage configured and accessible
- [ ] DNS/domain pointing to server (if applicable)
- [ ] SSL certificates configured (if using HTTPS)
- [ ] Firewall rules configured
- [ ] Backup strategy in place
- [ ] Monitoring/alerting configured
- [ ] API keys (OpenAI, Paystack) are valid and have credits
- [ ] Test deployment in staging environment first

---

**Last Updated**: October 2025
**Version**: 1.0.0
**Maintainer**: Serelo DevOps Team
