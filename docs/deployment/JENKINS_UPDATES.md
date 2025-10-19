# Jenkins Pipeline Updates - Service Management Summary

## ✅ What Changed

### Updated: `Jenkinsfile.api.prod`

Added **new stage** to automatically deploy infrastructure services:

#### New Stage: "Deploy Infrastructure" (runs before API deployment)
```groovy
stage('Deploy Infrastructure') {
    // Deploys Redis and MinIO automatically
    // Creates Docker network if doesn't exist
    // Runs health checks
}
```

**What it deploys:**

1. **Redis Container**
   - Name: `serelo-redis`
   - Image: `redis:7-alpine`
   - Network: `serelo-net`
   - Storage: Persistent with AOF (`--appendonly yes`)
   - Volume: `serelo-redis-data`

2. **MinIO Container**
   - Name: `serelo-minio`
   - Image: `minio/minio:latest`
   - Ports: `9000` (API), `9001` (Console)
   - Network: `serelo-net`
   - Volume: `serelo-minio-data`
   - Credentials: From Jenkins secrets

#### Updated Stage: "Deploy to Production"
- No changes to API deployment itself
- Just reordered after infrastructure deployment

#### New Stage: "Seed Production Database"
```groovy
stage('Seed Production Database') {
    // Runs after API deployment
    // Executes: docker exec serelo-api python seed_test_data.py
    // Creates subscription plans and initial data
}
```

**What gets seeded:**
- ✅ Subscription Plans: Free, Starter, Pro
- ✅ System configuration
- ✅ Initial test data (if running first time)

---

## 🔄 Complete Pipeline Flow (Updated)

### Jenkinsfile.api.prod - Full Deployment Sequence

```
1. Initial Memory Check & Build Lock
   ├─ Check available memory
   └─ Create build lock file

2. Workspace Setup
   ├─ Git checkout from main branch
   ├─ Generate image tag from commit SHA
   └─ Verify backend structure

3. Docker Build
   ├─ Build API image with Python 3.11
   └─ Tag with commit SHA

4. Push to Registry
   ├─ Login to GitHub Container Registry
   ├─ Push tagged image
   └─ Push as :latest

5. Approve Deploy
   ├─ Capture current state
   ├─ Wait for manual approval
   └─ Choose deployment strategy

6. Deploy Infrastructure ⭐ NEW
   ├─ Create Docker network
   ├─ Deploy Redis container
   ├─ Deploy MinIO container
   └─ Run health checks

7. Deploy to Production
   ├─ Pull new API image
   ├─ Stop old API container
   ├─ Start new API container
   └─ Verify API is running

8. Seed Production Database ⭐ NEW
   ├─ Wait for API to be ready
   ├─ Run seed_test_data.py
   └─ Verify seeding completed

9. Deploy Celery Workers
   ├─ Deploy Celery Worker
   └─ Deploy Celery Beat

10. Post-Deploy Verification
    ├─ Check container status
    ├─ View logs
    └─ Run health checks

11. Post-Build Cleanup
    ├─ Release build lock
    ├─ Prune unused containers
    └─ Clean up images
```

---

## 🗄️ MongoDB Setup (Your Responsibility)

You mentioned you'll manage MongoDB yourself. Here's what you need to do:

### Quick MongoDB Setup

```bash
# On production server
docker volume create serelo-mongodb-data

docker run -d --name serelo-mongodb \
  --restart unless-stopped \
  --network serelo-net \
  -p 127.0.0.1:27017:27017 \
  -e MONGO_INITDB_ROOT_USERNAME=admin \
  -e MONGO_INITDB_ROOT_PASSWORD=ChangeThisPassword123! \
  -e MONGO_INITDB_DATABASE=serelo_prod \
  -v serelo-mongodb-data:/data/db \
  mongo:7.0 --auth

# Verify
docker ps --filter name=serelo-mongodb
docker logs serelo-mongodb
```

### Jenkins Credentials for MongoDB

Add these two credentials in Jenkins:

**Credential ID**: `PROD_MONGODB_URL`
**Value**: `mongodb://admin:ChangeThisPassword123!@serelo-mongodb:27017`

**Credential ID**: `PROD_MONGODB_DB_NAME`
**Value**: `serelo_prod`

---

## 📊 Service Architecture

After running the API pipeline, you'll have:

```
┌─────────────────────────────────────────┐
│         Docker Network                   │
│      serelo-net                 │
│                                          │
│  ┌──────────────┐  ┌──────────────┐    │
│  │   MongoDB    │  │    Redis     │    │
│  │   (YOU)      │  │  (PIPELINE)  │    │
│  │ Port: 27017  │  │ Port: 6379   │    │
│  └──────────────┘  └──────────────┘    │
│                                          │
│  ┌──────────────┐  ┌──────────────┐    │
│  │    MinIO     │  │  Serelo API  │    │
│  │  (PIPELINE)  │  │  (PIPELINE)  │    │
│  │ Port: 9000   │  │ Port: 8000   │    │
│  └──────────────┘  └──────────────┘    │
│                                          │
│  ┌──────────────┐  ┌──────────────┐    │
│  │Celery Worker │  │ Celery Beat  │    │
│  │  (PIPELINE)  │  │  (PIPELINE)  │    │
│  └──────────────┘  └──────────────┘    │
└─────────────────────────────────────────┘
```

Web frontend connects from outside (deployed separately).

---

## 🔑 Updated Jenkins Credentials Needed

### Infrastructure Credentials
```
PROD_REDIS_URL = redis://serelo-redis:6379
PROD_S3_ENDPOINT = http://serelo-minio:9000
PROD_S3_ACCESS_KEY = minioadmin (or custom)
PROD_S3_SECRET_KEY = minioadmin123! (or custom)
```

### MongoDB Credentials (YOU CONFIGURE)
```
PROD_MONGODB_URL = mongodb://admin:password@serelo-mongodb:27017
PROD_MONGODB_DB_NAME = serelo_prod
```

### Everything Else
(Same as before - API keys, OAuth, etc.)

---

## 🚀 Deployment Steps

### 1. Before First Deployment

```bash
# On production server
# Create Docker network
docker network create serelo-net

# Deploy MongoDB (your responsibility)
docker run -d --name serelo-mongodb \
  --restart unless-stopped \
  --network serelo-net \
  -p 127.0.0.1:27017:27017 \
  -e MONGO_INITDB_ROOT_USERNAME=admin \
  -e MONGO_INITDB_ROOT_PASSWORD=YourStrongPassword \
  -e MONGO_INITDB_DATABASE=serelo_prod \
  -v serelo-mongodb-data:/data/db \
  mongo:7.0 --auth

# Verify MongoDB
docker exec serelo-mongodb mongosh --eval "db.adminCommand('ping')"
```

### 2. Update Jenkins Credentials

Add/update these credentials:
- `PROD_MONGODB_URL` - Your MongoDB connection string
- `PROD_MONGODB_DB_NAME` - Database name
- `PROD_REDIS_URL` - `redis://serelo-redis:6379`
- `PROD_S3_ENDPOINT` - `http://serelo-minio:9000`
- `PROD_S3_ACCESS_KEY` - MinIO access key
- `PROD_S3_SECRET_KEY` - MinIO secret key

### 3. Run API Pipeline

1. Go to Jenkins → "Serelo API Production"
2. Click "Build Now"
3. Wait for approval prompt
4. Click "Deploy Now"
5. Pipeline will:
   - ✅ Create network
   - ✅ Deploy Redis
   - ✅ Deploy MinIO
   - ✅ Deploy API
   - ✅ Seed database
   - ✅ Deploy Celery workers

### 4. Verify Everything

```bash
# Check all containers
docker ps --filter name=serelo

# Should show:
# serelo-mongodb        (your container)
# serelo-redis          (deployed by pipeline)
# serelo-minio          (deployed by pipeline)
# serelo-api            (deployed by pipeline)
# serelo-celery-worker  (deployed by pipeline)
# serelo-celery-beat    (deployed by pipeline)

# Test services
docker exec serelo-redis redis-cli PING
curl http://localhost:9000/minio/health/live
curl http://localhost:8000/health

# Check seeded data
docker exec serelo-mongodb mongosh serelo_prod --eval \
  "db.subscription_plans.countDocuments()"
# Should return: 3
```

### 5. Run Web Pipeline (Optional)

If you also want to deploy the frontend:
1. Go to Jenkins → "Serelo Web Production"
2. Click "Build Now"
3. Approve deployment
4. Frontend will be available on port 3000

---

## 🔍 What Gets Created

### Docker Volumes
```
serelo-mongodb-data    (created by you)
serelo-redis-data      (created by pipeline)
serelo-minio-data      (created by pipeline)
```

### Docker Network
```
serelo-net    (created by pipeline)
```

### Docker Containers
```
serelo-mongodb         (created by you)
serelo-redis           (created by pipeline)
serelo-minio           (created by pipeline)
serelo-api             (created by pipeline)
serelo-celery-worker   (created by pipeline)
serelo-celery-beat     (created by pipeline)
serelo-web             (created by web pipeline)
```

---

## 📝 Files Updated in This Session

1. ✅ `Jenkinsfile.api.prod` - Added infrastructure deployment and seeding
2. ✅ `Jenkinsfile.web.prod` - Already complete (no changes needed)
3. ✅ `Jenkinsfile.fullstack.prod` - Already complete (no changes needed)
4. ✅ `docker-compose.prod.yml` - Already complete
5. ✅ `frontend/Dockerfile` - Multi-stage build with Nginx
6. ✅ `frontend/nginx.conf` - Nginx config for React Router
7. ✅ `backend/.dockerignore` - Build optimization
8. ✅ `frontend/.dockerignore` - Build optimization
9. ✅ `docs/PRODUCTION_DEPLOYMENT.md` - Complete guide
10. ✅ `docs/SERVICE_DEPLOYMENT_ORDER.md` - Service startup sequence
11. ✅ `DEPLOYMENT_QUICK_START.md` - Quick reference
12. ✅ `.env.production.template` - Environment variables template

---

## ✅ Ready to Deploy!

You now have everything you need:

- ✅ API pipeline deploys: Redis, MinIO, API, Seeding, Celery
- ✅ Web pipeline deploys: Frontend
- ✅ MongoDB is your responsibility (documented above)
- ✅ All documentation complete
- ✅ All credentials documented

Next steps:
1. Set up MongoDB on your server
2. Update Jenkins credentials
3. Update `PROD_SERVER` in Jenkinsfiles
4. Create Jenkins pipelines
5. Run API deployment!

---

**Questions?** Check:
- `docs/PRODUCTION_DEPLOYMENT.md` - Full deployment guide
- `docs/SERVICE_DEPLOYMENT_ORDER.md` - Service dependencies
- `DEPLOYMENT_QUICK_START.md` - Quick reference
