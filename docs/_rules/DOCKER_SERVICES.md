# Docker Services Reference

**CRITICAL**: Always use these exact service names when working with docker-compose commands.

## Available Docker Services

| Service Name | Container Name | Image | Purpose | Ports |
|-------------|----------------|-------|---------|-------|
| `api` | serelo_api | serelo-api | FastAPI backend application | 8000:8000 |
| `celery_worker` | serelo_celery_worker | serelo-celery_worker | Celery background task worker | 8000 (internal) |
| `mongodb` | serelo_mongodb | mongo:7.0 | MongoDB database | 27017:27017 |
| `redis` | serelo_redis | redis:7-alpine | Redis cache & message broker | 6379:6379 |
| `minio` | serelo_minio | minio/minio:latest | S3-compatible object storage | 9000-9001:9000-9001 |

## Common Commands

### Logs
```bash
# API logs
docker-compose logs api --tail=50

# Celery worker logs
docker-compose logs celery_worker --tail=50

# MongoDB logs
docker-compose logs mongodb --tail=50

# Redis logs
docker-compose logs redis --tail=50

# All services
docker-compose logs --tail=50
```

### Restart Services
```bash
# Restart API
docker-compose restart api

# Restart Celery worker
docker-compose restart celery_worker

# Restart all
docker-compose restart
```

### Service Status
```bash
# List all running containers
docker-compose ps

# Check specific service
docker-compose ps api
```

### Execute Commands in Containers
```bash
# Python shell in API container
docker-compose exec api python

# MongoDB shell
docker-compose exec mongodb mongosh

# Redis CLI
docker-compose exec redis redis-cli
```

## Service Details

### API (FastAPI Backend)
- **Service**: `api`
- **Purpose**: Main REST API server
- **Logs contain**: HTTP requests, application logic, business rules
- **Restart when**: Code changes applied, configuration updates

### Celery Worker
- **Service**: `celery_worker`
- **Purpose**: Background job processing (post generation, bulk operations)
- **Logs contain**: Task execution, generation progress, AI API calls
- **Restart when**: Task code changes, worker configuration updates

### MongoDB
- **Service**: `mongodb`
- **Purpose**: Primary database
- **Logs contain**: Database operations, connection events
- **Restart when**: Database configuration changes (rare)

### Redis
- **Service**: `redis`
- **Purpose**: Caching, Celery message broker, circuit breaker state
- **Logs contain**: Cache operations, pub/sub messages
- **Restart when**: Cache issues, message broker problems

### MinIO
- **Service**: `minio`
- **Purpose**: File storage for uploaded sources (PDFs, documents)
- **Logs contain**: S3 API calls, file operations
- **Restart when**: Storage configuration changes

## Important Notes

1. **Never guess service names** - Always use the exact names listed above
2. **Celery is NOT called "celery"** - Use `celery_worker`
3. **No "worker" service** - Use `celery_worker`
4. **Check logs before guessing** - Run `docker-compose ps` to verify service names
5. **Frontend is NOT in docker-compose** - Frontend runs via npm/vite separately

## Testing & Debugging

### Check if services are healthy
```bash
docker-compose ps
```

### Follow logs in real-time
```bash
docker-compose logs -f api
docker-compose logs -f celery_worker
```

### Restart specific services after code changes
```bash
# After backend API changes
docker-compose restart api

# After Celery task changes
docker-compose restart celery_worker
```
