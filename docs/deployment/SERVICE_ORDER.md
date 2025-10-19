# Serelo Production Deployment - Service Startup Order

## 🔄 Complete Deployment Sequence

When you run the Jenkins pipelines, services will be deployed in this order:

### Infrastructure Layer (Deployed First)
1. **Docker Network** - `serelo-net` (created if doesn't exist)
2. **MongoDB** - You deploy manually (external to Jenkins)
3. **Redis** - Deployed by API pipeline
4. **MinIO** - Deployed by API pipeline

### Application Layer (Deployed Second)
5. **Serelo API** - FastAPI backend
6. **Database Seeding** - Subscription plans & initial data
7. **Celery Worker** - Background task processing
8. **Celery Beat** - Scheduled tasks

### Frontend Layer (Deployed Last)
9. **Serelo Web** - React + Nginx frontend

---

## 📋 Updated API Pipeline Steps

The `Jenkinsfile.api.prod` pipeline now includes:

### Stage 1: Infrastructure Deployment
```bash
✅ Create Docker network (serelo-net)
✅ Deploy Redis container
✅ Deploy MinIO container
✅ Health checks for both services
```

**What gets deployed:**
- **Redis** (`serelo-redis`):
  - Port: Internal only (within Docker network)
  - Volume: `serelo-redis-data`
  - Command: `redis-server --appendonly yes` (persistent storage)

- **MinIO** (`serelo-minio`):
  - Ports: `127.0.0.1:9000` (API), `127.0.0.1:9001` (Console)
  - Volume: `serelo-minio-data`
  - Credentials: From `PROD_S3_ACCESS_KEY` / `PROD_S3_SECRET_KEY`

### Stage 2: API Deployment
```bash
✅ Pull latest API image
✅ Deploy Serelo API container
✅ Connect to Redis, MinIO, MongoDB
```

### Stage 3: Database Seeding (NEW!)
```bash
✅ Wait for API to be ready (15 seconds)
✅ Run seed_test_data.py in container
✅ Creates subscription plans (Free, Starter, Pro)
✅ Creates initial test users (if needed)
```

**Seeding command:**
```bash
docker exec serelo-api python seed_test_data.py
```

### Stage 4: Celery Workers
```bash
✅ Deploy Celery Worker (parsing, generation, maintenance queues)
✅ Deploy Celery Beat (scheduled tasks)
```

---

## 🗄️ MongoDB Setup (Your Responsibility)

Since you're managing MongoDB separately, ensure it's running **before** deploying the API:

### Option 1: MongoDB in Docker Container
```bash
# Create volume
docker volume create serelo-mongodb-data

# Run MongoDB
docker run -d --name serelo-mongodb \
  --restart unless-stopped \
  --network serelo-net \
  -p 127.0.0.1:27017:27017 \
  -e MONGO_INITDB_ROOT_USERNAME=admin \
  -e MONGO_INITDB_ROOT_PASSWORD=your_strong_password \
  -e MONGO_INITDB_DATABASE=serelo_prod \
  -v serelo-mongodb-data:/data/db \
  mongo:7.0 --auth

# Verify it's running
docker ps --filter name=serelo-mongodb
docker logs serelo-mongodb
```

### Option 2: External MongoDB
If using MongoDB Atlas or external server, update Jenkins credential:
```
PROD_MONGODB_URL = mongodb+srv://username:password@cluster.mongodb.net/serelo_prod
```

### MongoDB Connection URLs

Set these Jenkins credentials based on your MongoDB setup:

**Docker Container (same network):**
```
PROD_MONGODB_URL = mongodb://admin:password@serelo-mongodb:27017
PROD_MONGODB_DB_NAME = serelo_prod
```

**Docker Container (with host access):**
```
PROD_MONGODB_URL = mongodb://admin:password@localhost:27017
PROD_MONGODB_DB_NAME = serelo_prod
```

**External/Atlas:**
```
PROD_MONGODB_URL = mongodb+srv://user:pass@cluster.mongodb.net/serelo_prod
PROD_MONGODB_DB_NAME = serelo_prod
```

---

## 🌐 Service URLs

After deployment, services will be available at:

| Service | Internal URL (Docker Network) | External URL (Host) |
|---------|------------------------------|---------------------|
| MongoDB | `mongodb://serelo-mongodb:27017` | `localhost:27017` |
| Redis | `redis://serelo-redis:6379` | `localhost:6379` |
| MinIO | `http://serelo-minio:9000` | `localhost:9000` |
| MinIO Console | `http://serelo-minio:9001` | `localhost:9001` |
| API | `http://serelo-api:8000` | `localhost:8000` |
| Web | `http://serelo-web:80` | `localhost:3000` |

---

## 🔗 Service Dependencies

```
MongoDB (YOU)
  ↓
Redis & MinIO (Pipeline Stage 1)
  ↓
API (Pipeline Stage 2)
  ↓
Database Seeding (Pipeline Stage 3)
  ↓
Celery Worker & Beat (Pipeline Stage 4)
  ↓
Web Frontend (Separate Pipeline)
```

---

## ✅ Pre-Deployment Checklist

### Before Running API Pipeline:

- [ ] MongoDB is running and accessible
- [ ] MongoDB credentials configured in Jenkins
- [ ] Test MongoDB connection:
  ```bash
  mongosh "mongodb://admin:password@localhost:27017"
  ```
- [ ] Jenkins credentials for S3 configured:
  - `PROD_S3_ACCESS_KEY`
  - `PROD_S3_SECRET_KEY`
  - `PROD_S3_ENDPOINT`
- [ ] Redis URL credential configured:
  - `PROD_REDIS_URL` = `redis://serelo-redis:6379`

---

## 🔍 Verification Commands

After deployment, verify all services:

```bash
# Check all containers are running
docker ps --filter name=serelo

# Expected output:
# serelo-mongodb       (if managed by you)
# serelo-redis         ✓ Deployed by pipeline
# serelo-minio         ✓ Deployed by pipeline
# serelo-api           ✓ Deployed by pipeline
# serelo-celery-worker ✓ Deployed by pipeline
# serelo-celery-beat   ✓ Deployed by pipeline
# serelo-web           ✓ Deployed by web pipeline

# Test MongoDB
docker exec serelo-mongodb mongosh --eval "db.adminCommand('ping')"

# Test Redis
docker exec serelo-redis redis-cli PING
# Should return: PONG

# Test MinIO
curl -f http://localhost:9000/minio/health/live
# Should return: OK

# Test API
curl -f http://localhost:8000/health
# Should return: {"status":"healthy"}

# Test Web
curl -f http://localhost:3000/health
# Should return: OK

# Check database seeding
docker exec serelo-api python -c "
from app.core.db import get_database
import asyncio

async def check():
    db = await get_database()
    count = await db.subscription_plans.count_documents({})
    print(f'Subscription plans: {count}')

asyncio.run(check())
"
# Should show: Subscription plans: 3 (Free, Starter, Pro)
```

---

## 🐛 Troubleshooting

### Redis Connection Failed
```bash
# Check Redis is running
docker ps --filter name=serelo-redis

# Check logs
docker logs serelo-redis

# Test connection
docker exec serelo-redis redis-cli PING

# Verify network
docker network inspect serelo-net | grep serelo-redis
```

### MinIO Connection Failed
```bash
# Check MinIO is running
docker ps --filter name=serelo-minio

# Check logs
docker logs serelo-minio

# Access console
open http://localhost:9001
# Login with S3_ACCESS_KEY / S3_SECRET_KEY

# Test API
curl http://localhost:9000/minio/health/live
```

### API Can't Connect to MongoDB
```bash
# Check MongoDB is on same network
docker network inspect serelo-net | grep mongodb

# Test connection from API container
docker exec serelo-api python -c "
from pymongo import MongoClient
client = MongoClient('YOUR_MONGODB_URL')
print(client.admin.command('ping'))
"

# Check MongoDB logs
docker logs serelo-mongodb | tail -20
```

### Seeding Failed
```bash
# Check API logs during seeding
docker logs -f serelo-api

# Manually run seeding
docker exec serelo-api python seed_test_data.py

# Check if data was created
docker exec serelo-mongodb mongosh serelo_prod --eval "
  db.subscription_plans.find().pretty()
"
```

---

## 📞 Next Steps

1. **Set up MongoDB** on your server (Docker or external)
2. **Update Jenkins credentials** with MongoDB connection details
3. **Update Redis URL credential**: `PROD_REDIS_URL=redis://serelo-redis:6379`
4. **Update S3 endpoint credential**: `PROD_S3_ENDPOINT=http://serelo-minio:9000`
5. **Run API Pipeline** - This will deploy Redis, MinIO, API, seeding, and workers
6. **Run Web Pipeline** - This will deploy the frontend
7. **Verify** all services with commands above

---

**Updated**: October 2025
**Pipeline Version**: 2.0 with Infrastructure Management
