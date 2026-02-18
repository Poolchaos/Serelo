# Infrastructure, Deployment & Configuration Audit

**Generated**: 2026-02-17

---

## Docker Compose — Development

### Services (9)

| Service | Image/Build | Ports | Memory | Restart |
|---|---|---|---|---|
| frontend | `./frontend/Dockerfile.dev` | 3003:80 | — | unless-stopped |
| api | `./backend/Dockerfile` | 8000:8000 | 2G / 512M | — |
| celery_worker | `./backend/Dockerfile` | — | 2G / 512M | unless-stopped |
| celery_beat | `./backend/Dockerfile` | — | 512M / 256M | unless-stopped |
| mongodb | `mongo:7.0` | 27018:27017 | — | — |
| redis | `redis:7-alpine` | 6379:6379 | — | — |
| minio | `minio/minio:latest` | 9000, 9001 | — | — |
| prometheus | `prom/prometheus:v2.48.0` | 9090:9090 | — | unless-stopped |
| grafana | `grafana/grafana:10.2.2` | 3001:3000 | — | unless-stopped |

### Volumes

`mongodb_data`, `redis_data`, `minio_data`, `prometheus_data`, `grafana_data`

---

## Docker Compose — Production

### Key Differences from Dev

| Aspect | Dev | Production |
|---|---|---|
| Images | Local build | `ghcr.io/poolchaos/serelo-api:latest`, `ghcr.io/poolchaos/serelo-web:latest` |
| Port binding | 0.0.0.0 | 127.0.0.1 (behind reverse proxy) |
| TEST_MODE | true | false |
| Token expiry | 60 min | 15 min |
| Trust & Safety | MONITOR_ONLY=true | MONITOR_ONLY=false |
| CAPTCHA | reCAPTCHA | hCaptcha |
| MongoDB | No auth | --auth with root credentials |
| Redis | Basic | --appendonly yes |
| Network | Default bridge | Custom serelo-net bridge |
| Health checks | None | All services |
| Memory (API) | 512M reservation | 1G reservation |
| Source mounts | Hot-reload | None (baked into image) |
| Monitoring | Prometheus + Grafana in-compose | External |

---

## Backend Dockerfile

- **Base**: python:3.11-slim
- Installs CPU-only PyTorch (~200MB, avoids 4GB CUDA pull)
- Pip cache mount for fast rebuilds
- ENTRYPOINT: `startup.sh` → CMD: `uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`

---

## Frontend Dockerfiles

**Production** (`Dockerfile`): Multi-stage — Node 20 build → nginx:alpine serve. Build args: `VITE_API_URL`, `VITE_PAYSTACK_PUBLIC_KEY`.

**Dev** (`Dockerfile.dev`): Same pattern, uses `nginx.dev.conf`.

---

## Startup Script (`backend/startup.sh`)

Runs on container start:
1. `python download_models.py` — pre-download ML models
2. `python seed_test_data.py` — seed subscription plans + test users
3. `python seed_system_templates.py` — seed content templates
4. `exec "$@"` — start uvicorn

---

## Environment Variables (`backend/app/core/config.py`)

| Category | Variables |
|---|---|
| MongoDB | `MONGODB_URL`, `MONGODB_DB_NAME` |
| Redis | `REDIS_URL` |
| S3/MinIO | `S3_ENDPOINT`, `S3_PUBLIC_ENDPOINT`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_BUCKET_NAME` |
| JWT | `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS` |
| App | `ENVIRONMENT`, `LOG_LEVEL` |
| LLM | `OPENAI_API_KEY`, `OPENAI_DEFAULT_MODEL`, `ANTHROPIC_API_KEY`, `ANTHROPIC_DEFAULT_MODEL`, `GOOGLE_API_KEY`, `GOOGLE_DEFAULT_MODEL`, `LLM_PROVIDER`, `LLM_PROVIDER_FALLBACK_CHAIN` |
| Safeguards | `MAX_PENDING_JOBS`, `JOB_TIMEOUT_MINUTES`, `BULK_GENERATION_RATE_LIMIT`, `MAX_BULK_POSTS_PER_REQUEST` |
| Payments | `PAYSTACK_SECRET_KEY`, `PAYSTACK_PUBLIC_KEY` |
| Email/SMTP | `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `EMAIL_FROM`, `EMAIL_FROM_NAME` |
| Frontend | `FRONTEND_URL` |
| Sentry | `SENTRY_DSN`, `SENTRY_ENVIRONMENT`, `SENTRY_TRACES_SAMPLE_RATE`, `SENTRY_PROFILES_SAMPLE_RATE` |
| PostHog | `POSTHOG_API_KEY`, `POSTHOG_HOST` |
| OAuth (User Auth) | `GOOGLE_AUTH_CLIENT_ID/SECRET`, `GITHUB_AUTH_CLIENT_ID/SECRET`, `MICROSOFT_AUTH_CLIENT_ID/SECRET`, `OAUTH_STATE_SECRET` |
| OAuth (Social) | `SOCIAL_TOKEN_ENCRYPTION_KEY`, `FACEBOOK_APP_ID/SECRET/CLIENT_ID/CLIENT_SECRET/REDIRECT_URI`, `LINKEDIN_CLIENT_ID/SECRET/REDIRECT_URI` |
| Trust & Safety | `TANDS_EMAIL_VALIDATION_*`, `TANDS_CAPTCHA_*`, `RECAPTCHA_SECRET_KEY`, `RECAPTCHA_SCORE_THRESHOLD` |
| Encryption | `ENCRYPTION_KEY` |

---

## CI/CD — Jenkins

### API Pipeline (`Jenkinsfile.api.prod`, 612 lines)

| Stage | Description |
|---|---|
| Memory Check | Assess RAM, Docker cleanup, build lock |
| Workspace Setup | Shallow clone from main |
| Docker Build | Memory-adaptive (600m–1024m), BuildKit, --cache-from latest |
| Push to Registry | `ghcr.io/poolchaos/serelo-api:<sha>` + `:latest` |
| Approve Deploy | Manual gate with strategy choice (rolling/immediate) |
| Deploy Infrastructure | SSH to prod — ensure Redis + MinIO running |
| Deploy to Production | SSH deploy: pull, stop old, docker run with credentials |
| Seed Production DB | Run seed_test_data.py in container |
| Deploy Celery | Worker + beat containers |
| Post-Deploy Verify | Container status, logs, /health check |
| Cleanup | Release lock, prune |

### Web Pipeline (`Jenkinsfile.web.prod`, 311 lines)

Same pattern. Injects `VITE_API_URL` + `VITE_PAYSTACK_PUBLIC_KEY` as build args. Deploys to `127.0.0.1:3001:80`.

**Production server**: `tmsanity_admin@165.73.87.59`
**22 Jenkins credential IDs** used across both pipelines.

---

## Monitoring

### Prometheus (`monitoring/prometheus.yml`)
- Scrape interval: 15s
- Jobs: self-scrape, `serelo_api` at `api:8000/metrics` every 10s
- Alertmanager/exporters commented out (placeholders)

### Application-Level
- **Sentry** — error tracking + performance (FastAPI + Celery SDKs)
- **PostHog** — product analytics (Python + JS SDKs)
- **Prometheus** — metrics via `prometheus-fastapi-instrumentator`
- **Grafana** — provisioning structure exists, admin creds configurable

---

## Operational Scripts (`scripts/`)

| Script | Purpose |
|---|---|
| `activate_venv.bat` | Windows venv activation |
| `add_copyright_headers.py` | Add copyright headers to source files |
| `add_pytestmark.py` | Add pytest markers to test files |
| `docker_build.bat` | Windows Docker build helper |
| `test_template_api.py` | Template API test script |
| `validate_env.py` | Validate .env for OAuth, email, encryption settings |

---

## Test Configuration (`pytest.ini`)

- `asyncio_mode = auto`
- `testpaths = backend/tests`
- `pythonpath = backend`

---

## Key Backend Dependencies

| Category | Packages |
|---|---|
| Web | fastapi 0.109, uvicorn 0.27, pydantic 2.5 |
| Database | motor 3.3 (async MongoDB), pymongo 4.6 |
| Storage | miniopy-async 1.19, minio 7.2 |
| Auth | python-jose, passlib, bcrypt, fastapi-csrf-protect |
| Queue | redis 5.0, celery 5.3 |
| AI/LLM | openai 1.12, anthropic 0.39, google-generativeai 0.8, tiktoken, sentence-transformers |
| Docs | python-docx, pypdf, pandas, chardet |
| Monitoring | sentry-sdk, posthog, prometheus-client |
| Rate Limit | slowapi |

## Key Frontend Dependencies

| Package | Purpose |
|---|---|
| react 18.2 | UI framework |
| react-router-dom 6.20 | Routing |
| zustand 4.4 | State management |
| axios 1.6 | HTTP client |
| tailwindcss 3.3 | Styling |
| recharts 3.2 | Charts |
| react-big-calendar 1.19 | Content scheduling |
| react-dnd 16 | Drag-and-drop |
| docx 9.5, jspdf 3.0 | Client-side export |
| @sentry/react 7.99 | Error tracking |
| posthog-js 1.96 | Product analytics |
| vite 5.0 | Build tool |
| typescript 5.2 | Type system |
| @playwright/test 1.56 | E2E testing |
