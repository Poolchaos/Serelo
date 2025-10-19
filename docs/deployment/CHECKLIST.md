# Serelo Production Deployment Checklist

## 📋 Pre-Deployment Checklist

### 1. Server Setup
- [ ] Production server is running (Ubuntu 20.04+ or similar)
- [ ] Server has at least 4GB RAM, 2 CPU cores, 50GB storage
- [ ] Docker installed: `docker --version` (20.10+)
- [ ] Docker Compose installed: `docker-compose --version` (2.0+)
- [ ] SSH access configured from Jenkins to server

### 2. MongoDB Setup (Your Responsibility)
```bash
# Run these commands on production server:

# Create network
docker network create serelo-net

# Create MongoDB
docker run -d --name serelo-mongodb \
  --restart unless-stopped \
  --network serelo-net \
  -p 127.0.0.1:27017:27017 \
  -e MONGO_INITDB_ROOT_USERNAME=admin \
  -e MONGO_INITDB_ROOT_PASSWORD=CHANGE_THIS_PASSWORD \
  -e MONGO_INITDB_DATABASE=serelo_prod \
  -v serelo-mongodb-data:/data/db \
  mongo:7.0 --auth

# Test it
docker exec serelo-mongodb mongosh --eval "db.adminCommand('ping')"
```

- [ ] MongoDB container running
- [ ] MongoDB accessible on network
- [ ] MongoDB credentials saved securely

### 3. Update Jenkinsfiles
- [ ] Open `Jenkinsfile.api.prod`
- [ ] Update line 5: `PROD_SERVER = 'your-user@your-server-ip'`
- [ ] Open `Jenkinsfile.web.prod`
- [ ] Update line 5: `PROD_SERVER = 'your-user@your-server-ip'`
- [ ] Open `Jenkinsfile.fullstack.prod`
- [ ] Update line 15: `PROD_SERVER = 'your-user@your-server-ip'`

### 4. Jenkins Credentials (22 Total)

#### Registry (2)
- [ ] `github-repo-access` - GitHub username/PAT for repo
- [ ] `GHCR_USERNAME` - GitHub username
- [ ] `GHCR_TOKEN` - GitHub PAT with `read:packages`, `write:packages`

#### MongoDB (2)
- [ ] `PROD_MONGODB_URL` = `mongodb://admin:password@serelo-mongodb:27017`
- [ ] `PROD_MONGODB_DB_NAME` = `serelo_prod`

#### Redis (1)
- [ ] `PROD_REDIS_URL` = `redis://serelo-redis:6379`

#### Storage - MinIO (3)
- [ ] `PROD_S3_ENDPOINT` = `http://serelo-minio:9000`
- [ ] `PROD_S3_ACCESS_KEY` = `minioadmin` (or custom)
- [ ] `PROD_S3_SECRET_KEY` = `minioadmin123!` (or custom)

#### Security (2)
- [ ] `PROD_JWT_SECRET_KEY` - Generate: `openssl rand -base64 32`
- [ ] `PROD_SOCIAL_TOKEN_ENCRYPTION_KEY` - Generate: `openssl rand -base64 32`

#### AI Services (1)
- [ ] `PROD_OPENAI_API_KEY` - Your OpenAI API key

#### Payments (2)
- [ ] `PROD_PAYSTACK_SECRET_KEY` - Paystack secret
- [ ] `PROD_PAYSTACK_PUBLIC_KEY` - Paystack public key

#### Bot Protection (1)
- [ ] `HCAPTCHA_SECRET_KEY` - hCaptcha secret

#### OAuth - Facebook (3) - Optional
- [ ] `PROD_FACEBOOK_APP_ID`
- [ ] `PROD_FACEBOOK_APP_SECRET`
- [ ] `PROD_FACEBOOK_REDIRECT_URI`

#### OAuth - LinkedIn (3) - Optional
- [ ] `PROD_LINKEDIN_CLIENT_ID`
- [ ] `PROD_LINKEDIN_CLIENT_SECRET`
- [ ] `PROD_LINKEDIN_REDIRECT_URI`

### 5. Create Jenkins Pipelines

#### Pipeline 1: Serelo API Production
- [ ] Jenkins → New Item → Pipeline
- [ ] Name: `Serelo API Production`
- [ ] Pipeline script from SCM
- [ ] Repository: `https://github.com/Poolchaos/serelo.git`
- [ ] Credentials: `github-repo-access`
- [ ] Branch: `*/main`
- [ ] Script Path: `Jenkinsfile.api.prod`
- [ ] Save

#### Pipeline 2: Serelo Web Production
- [ ] Jenkins → New Item → Pipeline
- [ ] Name: `Serelo Web Production`
- [ ] Pipeline script from SCM
- [ ] Repository: `https://github.com/Poolchaos/serelo.git`
- [ ] Credentials: `github-repo-access`
- [ ] Branch: `*/main`
- [ ] Script Path: `Jenkinsfile.web.prod`
- [ ] Save

#### Pipeline 3: Serelo Full Stack Production (Optional)
- [ ] Jenkins → New Item → Pipeline
- [ ] Name: `Serelo Full Stack Production`
- [ ] ✓ This build is parameterized
- [ ] Pipeline script from SCM
- [ ] Repository: `https://github.com/Poolchaos/serelo.git`
- [ ] Credentials: `github-repo-access`
- [ ] Branch: `*/main`
- [ ] Script Path: `Jenkinsfile.fullstack.prod`
- [ ] Save

---

## 🚀 Deployment Execution

### First Time Deployment

1. **Run API Pipeline**
   - [ ] Go to Jenkins → "Serelo API Production"
   - [ ] Click "Build Now"
   - [ ] Monitor build progress
   - [ ] When prompted, click "Deploy Now"
   - [ ] Wait for completion (~15-20 minutes)

2. **Verify API Deployment**
   ```bash
   # Check containers
   docker ps --filter name=serelo

   # Should show:
   # serelo-mongodb        ✓
   # serelo-redis          ✓
   # serelo-minio          ✓
   # serelo-api            ✓
   # serelo-celery-worker  ✓
   # serelo-celery-beat    ✓

   # Test services
   curl http://localhost:8000/health
   docker exec serelo-redis redis-cli PING
   curl http://localhost:9000/minio/health/live
   ```

3. **Run Web Pipeline**
   - [ ] Go to Jenkins → "Serelo Web Production"
   - [ ] Click "Build Now"
   - [ ] When prompted, click "Deploy Now"
   - [ ] Wait for completion (~10 minutes)

4. **Verify Web Deployment**
   ```bash
   # Check web container
   docker ps --filter name=serelo-web

   # Test web
   curl http://localhost:3000/health
   ```

5. **Verify Database Seeding**
   ```bash
   # Check subscription plans
   docker exec serelo-mongodb mongosh serelo_prod --eval \
     "db.subscription_plans.countDocuments()"
   # Should return: 3
   ```

---

## ✅ Post-Deployment Verification

### Health Checks
- [ ] API health: `curl http://your-server:8000/health`
- [ ] Web health: `curl http://your-server:3000/health`
- [ ] Redis: `docker exec serelo-redis redis-cli PING`
- [ ] MinIO: `curl http://localhost:9000/minio/health/live`
- [ ] MongoDB: `docker exec serelo-mongodb mongosh --eval "db.adminCommand('ping')"`

### Check Logs
- [ ] API logs: `docker logs serelo-api | tail -20`
- [ ] Worker logs: `docker logs serelo-celery-worker | tail -20`
- [ ] Web logs: `docker logs serelo-web | tail -10`
- [ ] Check for errors in logs

### Test Basic Functionality
- [ ] Can register new user via API
- [ ] Can login via API
- [ ] Can access web interface
- [ ] Can create project
- [ ] Can generate content

### Check Resources
- [ ] `docker stats --no-stream` - Check memory usage
- [ ] `df -h` - Check disk space
- [ ] `free -h` - Check available RAM

---

## 🔒 Security Hardening (After Initial Deploy)

- [ ] Configure firewall (ufw/iptables)
- [ ] Set up reverse proxy (Nginx/Caddy) for HTTPS
- [ ] Enable SSL with Let's Encrypt
- [ ] Configure domain/DNS
- [ ] Set up monitoring (optional)
- [ ] Configure automated backups
- [ ] Review and rotate secrets

---

## 📊 What Gets Deployed by API Pipeline

The API pipeline now automatically deploys:

✅ **Infrastructure**
- Docker network (`serelo-net`)
- Redis container (`serelo-redis`)
- MinIO container (`serelo-minio`)

✅ **Application**
- Serelo API (`serelo-api`)
- Database seeding (subscription plans)
- Celery Worker (`serelo-celery-worker`)
- Celery Beat (`serelo-celery-beat`)

✅ **You Deploy Manually**
- MongoDB container (`serelo-mongodb`)

✅ **Web Pipeline Deploys**
- Frontend (`serelo-web`)

---

## 🐛 Quick Troubleshooting

### Build fails with memory error
```bash
docker container prune -f
docker image prune -f
free -h
```

### Container won't start
```bash
docker logs <container-name>
docker inspect <container-name>
```

### Can't connect to MongoDB
```bash
docker network inspect serelo-net | grep mongodb
docker exec serelo-api ping -c 3 serelo-mongodb
```

### Seeding failed
```bash
docker exec serelo-api python seed_test_data.py
docker logs serelo-api | grep -i error
```

---

## 📞 Support Resources

- **Full Guide**: `docs/PRODUCTION_DEPLOYMENT.md`
- **Service Order**: `docs/SERVICE_DEPLOYMENT_ORDER.md`
- **Quick Start**: `DEPLOYMENT_QUICK_START.md`
- **Updates Summary**: `JENKINS_UPDATES_SUMMARY.md`
- **Env Template**: `.env.production.template`

---

## ✨ You're Ready!

Once you complete this checklist:
- ✅ MongoDB is running
- ✅ Jenkins credentials configured
- ✅ Jenkins pipelines created
- ✅ Jenkinsfiles updated with your server

Just run the API pipeline and everything will be deployed automatically!

**Good luck with your deployment! 🚀**
