# Serelo

> **Content, orchestrated.**

A production-grade content generation platform that turns source documents into publish-ready blog posts using AI — with strict source-first methodology to eliminate hallucinations. Built for content teams and agencies.

[![Tests & Coverage](https://github.com/Poolchaos/serelo/actions/workflows/tests-docs.yml/badge.svg)](https://github.com/Poolchaos/serelo/actions/workflows/tests-docs.yml)
[![Generation Quality](https://github.com/Poolchaos/serelo/actions/workflows/generation-quality.yml/badge.svg)](https://github.com/Poolchaos/serelo/actions/workflows/generation-quality.yml)
[![Frontend E2E](https://github.com/Poolchaos/serelo/actions/workflows/frontend-e2e.yml/badge.svg)](https://github.com/Poolchaos/serelo/actions/workflows/frontend-e2e.yml)
![Coverage](./docs/coverage.svg)
![Python 3.11](https://img.shields.io/badge/python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688)
![React 18](https://img.shields.io/badge/React-18-61dafb)

---

## What it does

1. **Upload your source material** — PDFs, DOCX, Markdown, or CSV files
2. **Generate content** — AI produces SEO-optimised blog posts grounded in your sources (no hallucinations)
3. **Review and publish** — Publish directly to WordPress with one click

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| API | FastAPI (Python 3.11), async throughout |
| Frontend | React 18 + TypeScript + Vite |
| Database | MongoDB 7.0 with Motor async driver |
| Queue | Celery + Redis |
| Storage | MinIO (S3-compatible) |
| AI | OpenAI GPT-4o (provider-agnostic adapter — Anthropic/Google ready) |
| Auth | JWT (HTTPOnly cookies) + Google/GitHub OAuth |
| Billing | Paystack |
| Infra | Docker, Jenkins CI/CD, GitHub Container Registry |
| Monitoring | Sentry, Prometheus + Grafana |

---

## Features

### Core Platform
- **Source-first AI generation** — 3-stage pipeline (Outline → Drafting → Metadata) grounded in uploaded documents
- **Document parsing** — Async Celery workers parse PDF, DOCX, Markdown, and CSV
- **Post generation** — GPT-4o with 4 voice presets (Professional, Casual, Witty, Technical)
- **SEO metadata** — Auto-generated title, description, and slug per post
- **Bulk generation** — CSV-driven batch posting
- **Internal linking** — SEO-aware automatic link suggestions
- **Real-time progress** — Per-section generation progress tracking

### Publishing
- **WordPress integration** — Direct publish via REST API + Application Passwords
- Draft or publish, categories & tags supported
- Organization-wide WordPress connections for agencies

### Platform
- **Multi-tenant organizations** — Teams, invitations, role-based access
- **Subscription billing** — Free / Starter / Pro tiers with word-based quotas
- **Content templates** — Reusable generation briefs
- **Scheduled posts** — Publishing calendar
- **Account management** — Full OAuth, account deletion with GDPR compliance

### Trust & Safety
- **CAPTCHA** — Google reCAPTCHA v3 with bot scoring
- **Content moderation** — OpenAI moderation API (input + output)
- **Email validation** — Format validation + disposable domain detection
- **Audit logging** — Centralized event log with 90-day TTL
- **Prompt injection protection** — Input sanitization layer

---

## Architecture

- **[Content Generation Flow](./docs/diagrams/content-generation-flow.svg)** — Sequence diagram of the full generation pipeline
- **[Trust & Safety Architecture](./docs/diagrams/trust-and-safety-architecture.svg)** — Service layer overview
- **[Service Classes](./docs/diagrams/service-classes.svg)** — Class relationships and structure
- **[Decision Flow](./docs/diagrams/decision-flow.svg)** — Trust & Safety decision tree

---

## Test Coverage

**151/151 tests passing (100%)** across backend, integration, and Trust & Safety services.

| Suite | Tests | Status |
|-------|-------|--------|
| Authentication | 11 | ✅ |
| Projects & Sources | 40 | ✅ |
| AI Generation | 24 | ✅ |
| Trust & Safety | 100 | ✅ |
| WordPress Integration | 15 | ✅ |
| Billing & Subscriptions | 30+ | ✅ |

E2E coverage via Playwright (289 scenarios: auth, generation, billing, accessibility).

---

## Quick Start

### Prerequisites
- Docker Desktop
- Git

### 1. Clone & configure
```bash
git clone https://github.com/Poolchaos/serelo.git
cd serelo
cp .env.example .env
# Edit .env — set JWT_SECRET_KEY and OPENAI_API_KEY at minimum
```

### 2. Start
```bash
docker-compose up --build
```

| Service | URL |
|---------|-----|
| API | http://localhost:8000 |
| Interactive API docs | http://localhost:8000/docs |
| Frontend | http://localhost:3000 |
| Health check | http://localhost:8000/health |

### 3. Run tests
```bash
docker-compose exec api pytest -v
```

---

## Project Structure

```
serelo/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # All API endpoints
│   │   ├── core/            # Config, security, middleware
│   │   ├── db/              # MongoDB connection & queries
│   │   ├── models/          # Data models
│   │   ├── schemas/         # Pydantic request/response schemas
│   │   ├── services/        # Business logic layer
│   │   ├── tasks/           # Celery async tasks
│   │   └── main.py
│   ├── scripts/             # Ops & migration scripts
│   ├── tests/               # Test suite
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/        # API client layer
│   │   └── stores/          # State management
│   ├── e2e/                 # Playwright tests
│   └── Dockerfile
├── docs/                    # API docs, architecture diagrams, guides
├── monitoring/              # Prometheus + Grafana config
├── docker-compose.yml
└── .env.example
```

---

## Environment Variables

See [`.env.example`](./.env.example) for the full list. Minimum required to run locally:

```env
JWT_SECRET_KEY=          # openssl rand -hex 64
OPENAI_API_KEY=          # OpenAI API key
MONGODB_URL=mongodb://localhost:27017
REDIS_URL=redis://localhost:6379/0
```

---

## Security

- JWT with HTTPOnly cookies (XSS-resistant)
- CSRF protection on all mutating endpoints
- bcrypt password hashing (cost factor 12)
- OAuth state parameter HMAC validation
- Input sanitization + prompt injection detection
- Rate limiting per endpoint
- Content moderation on AI inputs and outputs
- All secrets via environment variables — never committed

---

## Documentation

- **[API Reference](./docs/API_DOCUMENTATION.md)** — Full endpoint reference
- **[Development Guide](./docs/DEVELOPMENT_GUIDE.md)** — Local setup, testing, contribution guide
- **[WordPress Integration](./docs/WORDPRESS_INTEGRATION.md)** — Setup and usage
- **[Help Center](./docs/help-center/)** — User-facing articles

---

## License

Copyright (c) 2023-2026 [Phillip-Juan van der Berg](mailto:phillipjuanvanderberg@gmail.com). All rights reserved. See [LICENSE](./LICENSE).
