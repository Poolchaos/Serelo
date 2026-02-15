# Serelo Production Setup - Quick Reference

## 📁 Files Created/Updated

### Jenkins Pipelines
- ✅ `Jenkinsfile.api.prod` - Backend API deployment
- ✅ `Jenkinsfile.web.prod` - Frontend web deployment
- ✅ `Jenkinsfile.fullstack.prod` - Full stack deployment

### Docker Configuration
- ✅ `docker-compose.prod.yml` - Production services configuration
- ✅ `frontend/Dockerfile` - Multi-stage React + Nginx build
- ✅ `frontend/nginx.conf` - Nginx configuration for React Router
- ✅ `backend/.dockerignore` - Backend build exclusions
- ✅ `frontend/.dockerignore` - Frontend build exclusions

### Documentation
- ✅ `docs/PRODUCTION_DEPLOYMENT.md` - Complete deployment guide

---

## 🚀 Quick Start Commands

### 1. Update Server Details
Edit all three Jenkinsfiles and update:
```groovy
PROD_SERVER = 'your-username@your-server-ip'
```

### 2. Configure Jenkins Credentials
Add these credentials in Jenkins (ID must match exactly):
- `GHCR_USERNAME` / `GHCR_TOKEN` - GitHub Container Registry
- `PROD_MONGODB_URL` / `PROD_MONGODB_DB_NAME` - Database
- `PROD_REDIS_URL` - Cache
- `PROD_S3_*` - Object storage (3 credentials)
- `PROD_JWT_SECRET_KEY` - Auth
- `PROD_OPENAI_API_KEY` - AI generation
- `PROD_PAYSTACK_*` - Payments (2 credentials)
- `PROD_SOCIAL_TOKEN_ENCRYPTION_KEY` - OAuth encryption

### 3. Server Setup
```bash
# On production server
mkdir -p ~/serelo
docker network create serelo-net
```

### 4. Create Jenkins Pipelines
1. Jenkins → New Item → Pipeline
2. **Name**: "Serelo API Production"
3. **Pipeline script from SCM**:
   - Repository: `https://github.com/Poolchaos/serelo.git`
   - Credentials: `github-repo-access`
   - Branch: `*/main`
   - Script Path: `Jenkinsfile.api.prod`

Repeat for Web (use `Jenkinsfile.web.prod`) and Full Stack (use `Jenkinsfile.fullstack.prod`).

---

## 🎯 Which Pipeline to Use?

| Changes Made | Pipeline to Run | Deploy Time |
|-------------|----------------|-------------|
| Backend code only | **Serelo API Production** | ~15 min |
| Frontend code only | **Serelo Web Production** | ~10 min |
| Both + infrastructure | **Serelo Full Stack Production** | ~25 min |
| First time setup | **Serelo Full Stack Production** | ~30 min |

---

## 🔑 Required Environment Variables (Jenkins Credentials)

| Category | Credentials | Count |
|----------|------------|-------|
| Registry | GHCR_USERNAME, GHCR_TOKEN | 2 |
| Database | PROD_MONGODB_URL, PROD_MONGODB_DB_NAME, MONGO_ROOT_USERNAME, MONGO_ROOT_PASSWORD | 4 |
| Cache | PROD_REDIS_URL | 1 |
| Storage | PROD_S3_ENDPOINT, PROD_S3_ACCESS_KEY, PROD_S3_SECRET_KEY | 3 |
| Auth | PROD_JWT_SECRET_KEY, PROD_SOCIAL_TOKEN_ENCRYPTION_KEY | 2 |
| AI | PROD_OPENAI_API_KEY | 1 |
| Payments | PROD_PAYSTACK_SECRET_KEY, PROD_PAYSTACK_PUBLIC_KEY | 2 |
| Security | RECAPTCHA_SECRET_KEY | 1 |
| OAuth (Optional) | PROD_FACEBOOK_*, PROD_LINKEDIN_*, PROD_*_REDIRECT_URI | 6 |
| **TOTAL** | | **22 credentials** |

---

## 📦 Services Deployed

When you run the full stack pipeline, these containers will be created:

```
serelo-web-prod          → Frontend (React + Nginx)      Port 3000
serelo-api-prod          → Backend API (FastAPI)         Port 8000
serelo-celery-worker-prod → Background tasks             Internal
serelo-celery-beat-prod   → Scheduled tasks              Internal
serelo-mongodb-prod       → Database (MongoDB 7)         Port 27017
serelo-redis-prod         → Cache (Redis 7)              Port 6379
serelo-minio-prod         → Storage (MinIO)              Ports 9000, 9001
```

All on network: `serelo-net`

---

## 🔍 Health Checks

After deployment, verify with:

```bash
# API health
curl http://your-server:8000/health

# Web health
curl http://your-server:3000/health

# All containers
docker ps --filter name=serelo

# Logs
docker logs -f serelo-api-prod
docker logs -f serelo-web-prod
```

---

## 🛠️ Common Operations

### View Logs
```bash
docker logs -f serelo-api-prod
docker logs -f serelo-web-prod
docker logs -f serelo-celery-worker-prod
```

### Restart Service
```bash
docker restart serelo-api-prod
docker restart serelo-web-prod
```

### Database Backup
```bash
docker exec serelo-mongodb-prod mongodump \
  --uri="mongodb://admin:password@localhost:27017" \
  --out=/backups/backup-$(date +%Y%m%d)
```

### Check Resources
```bash
docker stats --no-stream
docker system df
free -h
```

---

## 🔥 Troubleshooting

| Problem | Solution |
|---------|----------|
| Build fails with "Out of memory" | Stop containers: `docker container prune -f` |
| Container won't start | Check logs: `docker logs serelo-api-prod` |
| Port already in use | Find process: `sudo lsof -i :8000` |
| Can't pull image | Re-login: `echo $TOKEN \| docker login ghcr.io -u $USER --password-stdin` |
| Health check fails | Check app: `curl localhost:8000/health` |

---

## 📊 Image Details

### Backend Image (serelo-api)
```dockerfile
FROM python:3.11-slim
Installs: FastAPI, Celery, MongoDB, Redis, S3 client
Exposes: Port 8000
Size: ~500MB
```

### Frontend Image (serelo-web)
```dockerfile
Stage 1: node:20-alpine (builds app)
Stage 2: nginx:alpine (serves static files)
Exposes: Port 80
Size: ~50MB
```

---

## ✅ Pre-Deployment Checklist

- [ ] Update `PROD_SERVER` in all 3 Jenkinsfiles
- [ ] Add all 22 credentials to Jenkins
- [ ] SSH key from Jenkins to server configured
- [ ] Docker network created on server
- [ ] Test SSH connection: `ssh user@server "echo OK"`
- [ ] Verify Docker on server: `docker --version`
- [ ] GitHub PAT has `read:packages` and `write:packages` permissions
- [ ] Production URLs/domains configured
- [ ] API keys valid and funded (OpenAI, Paystack)

---

## 📞 Next Steps

1. **Review the full deployment guide**: `docs/PRODUCTION_DEPLOYMENT.md`
2. **Update server details** in all Jenkinsfiles
3. **Add Jenkins credentials** (all 22 required)
4. **Create Jenkins pipelines** (3 pipelines)
5. **Run initial deployment** with Full Stack pipeline
6. **Configure reverse proxy** (Nginx/Caddy) for HTTPS
7. **Set up monitoring** and backups

---

## 🔒 Security Notes

- All services bind to `127.0.0.1` (localhost only)
- Use reverse proxy for public access
- Enable HTTPS with Let's Encrypt
- Rotate secrets quarterly
- Regular backups (automated with cron)
- Monitor logs weekly

---

**For detailed instructions, see**: `docs/PRODUCTION_DEPLOYMENT.md`

**Questions?** Check the troubleshooting section or review container logs.
