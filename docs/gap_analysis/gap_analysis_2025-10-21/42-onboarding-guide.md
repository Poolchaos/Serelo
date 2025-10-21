# Implementation Plan 42: Onboarding Guide for New Engineers

**Target Gap:** GAP-D05
**Priority:** MEDIUM - Documentation
**Estimated Effort:** 1 week (Engineering Manager + Senior Dev)
**Owner:** Engineering Manager

## Overview

Create comprehensive onboarding documentation to help new engineers get productive quickly. Currently, tribal knowledge and ad-hoc explanations slow down onboarding.

## Objectives

1. Document local development setup (all services)
2. Explain architecture and design decisions
3. Create contribution guidelines
4. Document testing procedures
5. Provide troubleshooting guide
6. List key resources and contacts

## Current State

**Existing Documentation:**
- ✅ `README.md` - Basic project overview
- ✅ `DEVELOPMENT_GUIDE.md` - Some setup instructions
- ❌ No architecture overview
- ❌ No contribution workflow
- ❌ No debugging/troubleshooting guide
- ❌ No explanation of design decisions

## Implementation

### Phase 1: Development Environment Setup (2 days)

**File:** `docs/onboarding/DEVELOPMENT_SETUP.md`

```markdown
# Development Environment Setup

## Prerequisites

### Required Tools
- **Python 3.11+** - Backend runtime
- **Node.js 18+** - Frontend build tool
- **Docker Desktop** - For MongoDB, Redis, MinIO
- **Git** - Version control
- **VS Code** - Recommended IDE (extensions listed below)

### Recommended VS Code Extensions
- Python (Microsoft)
- Pylance (Python language server)
- ESLint (JavaScript/TypeScript linting)
- Prettier (Code formatting)
- Docker (Container management)
- Thunder Client (API testing)

---

## Step-by-Step Setup

### 1. Clone Repository

\`\`\`bash
git clone https://github.com/Poolchaos/serelo.git
cd serelo
\`\`\`

### 2. Backend Setup (Python/FastAPI)

\`\`\`bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\\Scripts\\activate
# Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install development dependencies
pip install -r requirements-dev.txt  # pytest, black, mypy, etc.
\`\`\`

### 3. Start Docker Services

\`\`\`bash
# From project root
docker-compose up -d

# Verify services are running
docker ps

# Should see: mongodb, redis, minio
\`\`\`

**Service Ports:**
- MongoDB: `localhost:27017`
- Redis: `localhost:6379`
- MinIO: `localhost:9000` (console at `localhost:9001`)

### 4. Configure Environment Variables

\`\`\`bash
# Backend
cp backend/.env.example backend/.env

# Edit backend/.env with your values:
# - OPENAI_API_KEY (get from team lead)
# - MONGODB_URI=mongodb://localhost:27017/serelo_dev
# - REDIS_URL=redis://localhost:6379
# - JWT_SECRET=your-dev-secret-key
\`\`\`

**Required Secrets (ask team lead):**
- `OPENAI_API_KEY` - AI content generation
- `FACEBOOK_APP_ID` + `FACEBOOK_APP_SECRET` - OAuth
- `TWITTER_API_KEY` + `TWITTER_API_SECRET` - OAuth
- `LINKEDIN_CLIENT_ID` + `LINKEDIN_CLIENT_SECRET` - OAuth
- `PAYSTACK_SECRET_KEY` - Payment processing (test mode)

### 5. Run Database Migrations

\`\`\`bash
cd backend
python -m app.scripts.run_migrations

# Verify tables/collections created
python backend/check_user.py  # Should show empty user list
\`\`\`

### 6. Seed Test Data (Optional)

\`\`\`bash
cd backend
python seed_test_data.py

# Creates:
# - Test user (test@example.com / password123)
# - Sample sources
# - Sample posts
\`\`\`

### 7. Start Backend Server

\`\`\`bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# API available at:
# - http://localhost:8000
# - Swagger docs: http://localhost:8000/docs
# - ReDoc: http://localhost:8000/redoc
\`\`\`

### 8. Frontend Setup (React/Vite)

\`\`\`bash
# In a new terminal
cd frontend

# Install dependencies
npm install

# Configure environment
cp .env.example .env.local

# Edit .env.local:
# VITE_API_URL=http://localhost:8000/api/v1
# VITE_RECAPTCHA_SITE_KEY=6LeIxAcTAAAAAJcZVRqyHh71UMIEGNQ_MXjiZKhI  # Test key
\`\`\`

### 9. Start Frontend Dev Server

\`\`\`bash
cd frontend
npm run dev

# Frontend available at: http://localhost:5173
\`\`\`

### 10. Verify Setup

**Checklist:**
- [ ] Backend API responding at `http://localhost:8000/health` (returns `{"status": "ok"}`)
- [ ] Frontend loading at `http://localhost:5173`
- [ ] Login page renders
- [ ] Can register test account
- [ ] Can login (redirects to dashboard)
- [ ] Docker services healthy: `docker ps` shows all services Up

---

## Common Setup Issues

### Issue: "ModuleNotFoundError: No module named 'app'"

**Cause:** Virtual environment not activated or dependencies not installed

**Solution:**
\`\`\`bash
cd backend
source venv/bin/activate  # or venv\\Scripts\\activate on Windows
pip install -r requirements.txt
\`\`\`

### Issue: "MongoDB connection refused"

**Cause:** Docker containers not running

**Solution:**
\`\`\`bash
docker-compose up -d
docker ps  # Verify mongodb is running
\`\`\`

### Issue: "OpenAI API key not found"

**Cause:** Missing `.env` file or `OPENAI_API_KEY` not set

**Solution:**
1. Ask team lead for API key
2. Add to `backend/.env`:
   \`\`\`
   OPENAI_API_KEY=sk-...
   \`\`\`

### Issue: "Frontend shows CORS error"

**Cause:** Backend not running or wrong API URL

**Solution:**
1. Verify backend running: `curl http://localhost:8000/health`
2. Check `frontend/.env.local` has `VITE_API_URL=http://localhost:8000/api/v1`

---

## Next Steps

After setup complete:
1. Read [Architecture Overview](ARCHITECTURE.md)
2. Review [Contributing Guide](CONTRIBUTING.md)
3. Pick a "good first issue" from GitHub
4. Join team Slack channel for questions
```

### Phase 2: Architecture Overview (2 days)

**File:** `docs/onboarding/ARCHITECTURE.md`

```markdown
# System Architecture

## High-Level Overview

Serelo is a **full-stack web application** for AI-powered social media content generation.

\`\`\`
┌─────────────┐      ┌─────────────┐      ┌─────────────┐
│   React     │─────>│   FastAPI   │─────>│   MongoDB   │
│  Frontend   │ HTTP │   Backend   │      │   (Data)    │
│  (Vite)     │<─────│  (Python)   │      └─────────────┘
└─────────────┘      └─────────────┘
                            │
                            │
                  ┌─────────┼─────────┐
                  │         │         │
              ┌───▼───┐ ┌───▼───┐ ┌──▼────┐
              │ Redis │ │OpenAI │ │ MinIO │
              │(Cache)│ │  API  │ │ (S3)  │
              └───────┘ └───────┘ └───────┘
                            │
                  ┌─────────┴─────────┐
                  │                   │
              ┌───▼───┐         ┌─────▼─────┐
              │ Celery│         │  Social   │
              │Workers│         │Platforms  │
              └───────┘         │(FB/TW/LI) │
                                └───────────┘
\`\`\`

---

## Component Deep Dive

### Frontend (React + TypeScript)

**Tech Stack:**
- React 18 (UI library)
- TypeScript (Type safety)
- Vite (Build tool)
- React Router (Navigation)
- TanStack Query (Server state management)
- react-i18next (Internationalization)
- Material-UI (Component library)

**Directory Structure:**
\`\`\`
frontend/src/
├── components/       # Reusable UI components
│   ├── forms/        # Form inputs, validation
│   ├── layout/       # Sidebar, header, footer
│   └── social/       # Social account connections
├── pages/            # Route-level pages
│   ├── auth/         # Login, register
│   ├── dashboard/    # Main dashboard
│   ├── posts/        # Post generation, list
│   └── settings/     # User settings
├── services/         # API client functions
├── hooks/            # Custom React hooks
├── contexts/         # React Context providers
├── i18n/             # Translation files
└── utils/            # Helper functions
\`\`\`

**Key Patterns:**
- **API Layer:** `services/api.ts` - Axios instance with auth headers
- **Query Hooks:** `hooks/usePosts.ts` - TanStack Query wrappers
- **Error Handling:** Global error boundary + toast notifications

---

### Backend (FastAPI + Python)

**Tech Stack:**
- FastAPI (Web framework)
- Pydantic (Data validation)
- Motor (Async MongoDB driver)
- Redis (Caching + Celery broker)
- Celery (Background tasks)
- OpenAI Python SDK (AI generation)

**Directory Structure:**
\`\`\`
backend/app/
├── api/              # API endpoints (routers)
│   └── v1/
│       ├── auth.py   # Login, register
│       ├── posts.py  # Post CRUD, generation
│       ├── sources.py# Source material management
│       └── social.py # OAuth connections
├── models/           # MongoDB document models
├── schemas/          # Pydantic request/response schemas
├── services/         # Business logic
│   ├── auth_service.py
│   ├── post_generator.py  # AI generation
│   └── social_publisher.py
├── core/             # Configuration, dependencies
│   ├── config.py     # Environment variables
│   ├── database.py   # MongoDB connection
│   └── security.py   # JWT, password hashing
├── middleware/       # Request processing
└── scripts/          # Management scripts
\`\`\`

**Key Patterns:**
- **Dependency Injection:** `Depends()` for services, DB sessions
- **Service Layer:** Business logic separated from API routes
- **Async/Await:** All I/O operations are async (MongoDB, Redis, HTTP)

---

### Database (MongoDB)

**Collections:**
- `users` - User accounts, authentication
- `posts` - Generated posts, drafts, published
- `sources` - User-uploaded source materials
- `social_accounts` - OAuth connections to platforms
- `subscriptions` - Payment/subscription data
- `quotas` - Usage tracking

**Why MongoDB?**
- Flexible schema (AI-generated content varies)
- Embedded documents (post metadata, SEO analysis)
- Fast writes (high volume of AI generations)

---

### Caching (Redis)

**Use Cases:**
1. **Session Store:** JWT token blacklist (logout)
2. **Rate Limiting:** Track API request counts
3. **Celery Broker:** Task queue for background jobs
4. **Exchange Rates:** Cache currency conversions (1 hour TTL)

---

### AI Generation (OpenAI GPT-4o)

**Flow:**
1. User submits topic + voice tone
2. Backend constructs prompt (system + user messages)
3. OpenAI API generates post content
4. Backend parses response (Markdown + metadata)
5. SEO analysis performed (keyword density, readability)
6. Post saved to MongoDB as draft

**Prompt Engineering:**
- System message defines role (SEO copywriter)
- User message includes topic, source materials, voice
- Temperature: 0.7 (balanced creativity/consistency)
- Max tokens: 2048 (long-form content)

---

### Background Tasks (Celery)

**Tasks:**
- `publish_to_social_platforms()` - Async publishing
- `generate_og_images()` - Open Graph image creation
- `send_email_notifications()` - Email delivery
- `cleanup_expired_sessions()` - Session garbage collection

**Why Celery?**
- Non-blocking API responses (publish takes 10-30 seconds)
- Retry logic for failed social platform posts
- Scheduled tasks (daily quota resets)

---

### Storage (MinIO/S3)

**Stored Files:**
- User-uploaded images (post featured images)
- Generated Open Graph images
- Source material PDFs/documents

**Organization:**
\`\`\`
buckets/
└── serelo-prod/
    ├── posts/
    │   └── {post_id}/
    │       ├── featured_image.jpg
    │       └── og_image.png
    └── sources/
        └── {source_id}/
            └── document.pdf
\`\`\`

---

## Key Design Decisions

### Why FastAPI?
- **Performance:** ASGI-based (async), benchmarks 2-3x faster than Flask
- **Auto-docs:** Swagger/ReDoc generated automatically from Pydantic schemas
- **Type Safety:** Python type hints enforced at runtime
- **Modern:** Native async/await support

### Why MongoDB over PostgreSQL?
- **Schema Flexibility:** AI-generated content structure varies
- **Embedded Documents:** Post metadata (SEO analysis, AI details) stored together
- **Horizontal Scaling:** Easier to shard as user base grows

### Why React over Vue/Angular?
- **Ecosystem:** Largest component library selection (MUI, Ant Design)
- **Team Expertise:** Most developers familiar with React
- **Hiring:** Easier to find React developers

### Why TanStack Query?
- **Caching:** Auto-caches API responses, reduces backend load
- **Optimistic Updates:** UI updates before API call completes
- **Devtools:** Excellent debugging experience

---

## Data Flow Example: Generate Post

1. **User Action:** Clicks "Generate Post" button
   \`\`\`typescript
   // frontend/src/hooks/usePosts.ts
   const { mutate } = useMutation(postService.generate);
   mutate({ topic: "API Security", voice: "professional" });
   \`\`\`

2. **API Request:** POST `/api/v1/posts/generate`
   \`\`\`python
   # backend/app/api/v1/posts.py
   @router.post("/generate")
   async def generate_post(
       request: PostGenerateRequest,
       current_user: User = Depends(get_current_user),
       generator: PostGenerator = Depends(get_post_generator)
   ):
       post = await generator.generate(request, current_user)
       return post
   \`\`\`

3. **Service Layer:** AI generation logic
   \`\`\`python
   # backend/app/services/post_generator.py
   async def generate(self, request, user):
       # Check quota
       await self.check_quota(user)

       # Build prompt
       prompt = self.build_prompt(request)

       # Call OpenAI
       response = await openai.ChatCompletion.acreate(
           model="gpt-4o",
           messages=prompt
       )

       # Parse + save
       post = await self.save_post(response, user)
       return post
   \`\`\`

4. **Database:** Save to MongoDB
   \`\`\`python
   post_doc = {
       "user_id": user.id,
       "title": parsed_title,
       "body_md": parsed_body,
       "seo_score": seo_analysis.score,
       "status": "draft",
       "created_at": datetime.utcnow()
   }
   await db.posts.insert_one(post_doc)
   \`\`\`

5. **Response:** Return to frontend
   \`\`\`json
   {
     "id": "507f...",
     "title": "10 Best Practices for API Security",
     "body_md": "# Introduction\\n\\n...",
     "seo_score": 85.5
   }
   \`\`\`

6. **UI Update:** TanStack Query caches + renders
   \`\`\`typescript
   // Auto-refetches posts list, shows new draft
   \`\`\`

---

## Security Architecture

**Authentication:**
- JWT tokens (24-hour expiration)
- Bcrypt password hashing (12 rounds)
- Rate limiting (5 login attempts per 15 min)

**Authorization:**
- User can only access their own resources
- `get_current_user()` dependency enforces ownership

**Data Protection:**
- HTTPS enforced in production
- MongoDB encryption at rest (AWS KMS)
- Secrets in AWS Secrets Manager (not in code)

**Third-Party APIs:**
- OAuth 2.0 for social platforms (no password storage)
- OpenAI API key in environment variables
- Paystack webhook signature verification

---

## Deployment Architecture

**Production Environment:**
\`\`\`
Internet
   │
   └─> Nginx (Reverse proxy + SSL termination)
         │
         ├─> Frontend (S3 + CloudFront CDN)
         │
         └─> Backend (ECS Fargate containers)
               │
               ├─> MongoDB Atlas (Managed database)
               ├─> Redis Cloud (Managed cache)
               └─> MinIO/S3 (Object storage)
\`\`\`

**CI/CD Pipeline:**
1. Push to `main` branch
2. Jenkins builds Docker images
3. Run tests (pytest, Jest)
4. Deploy to ECS (rolling update)
5. Health check verification
6. Rollback if health checks fail

---

## Monitoring & Observability

**Logging:**
- Structlog (JSON logs)
- CloudWatch Logs (centralized)
- Log levels: DEBUG (dev), INFO (prod)

**Metrics:**
- Prometheus (custom metrics)
- Grafana (dashboards)
- Key metrics: Request latency, error rate, OpenAI cost

**Alerting:**
- PagerDuty (critical alerts)
- Slack (warnings)
- Alerts: High error rate, API down, quota exceeded

**Error Tracking:**
- Sentry (exception monitoring)
- Source maps for frontend stack traces

---

## Performance Considerations

**Backend:**
- Async I/O (Motor for MongoDB)
- Connection pooling (10-50 connections)
- Redis caching (hot data, 1-hour TTL)
- Celery for long-running tasks (offload from API)

**Frontend:**
- Code splitting (React.lazy)
- Image optimization (WebP + lazy loading)
- TanStack Query caching (5-minute stale time)
- CDN for static assets (CloudFront)

**Database:**
- Indexes on: `user_id`, `status`, `created_at`
- Compound index: `(user_id, created_at)` for pagination
- Avoid N+1 queries (aggregate pipelines)

---

## Testing Strategy

**Backend:**
- Unit tests: `pytest` (services, utilities)
- Integration tests: TestClient (API endpoints + DB)
- Coverage goal: >80%

**Frontend:**
- Unit tests: Vitest (components, hooks)
- Integration tests: React Testing Library
- E2E tests: Playwright (critical user flows)

**Manual QA:**
- Smoke tests after deployment
- Cross-browser testing (Chrome, Safari, Firefox)
- Mobile responsiveness

---

## Further Reading

- [Contributing Guide](CONTRIBUTING.md) - How to submit PRs
- [Testing Guide](TESTING.md) - How to write tests
- [API Documentation](../api/) - Endpoint reference
- [Troubleshooting](TROUBLESHOOTING.md) - Common issues
```

### Phase 3: Contributing Guide (1 day)

**File:** `docs/onboarding/CONTRIBUTING.md`

```markdown
# Contributing to Serelo

## Getting Started

1. Read [Development Setup](DEVELOPMENT_SETUP.md)
2. Read [Architecture Overview](ARCHITECTURE.md)
3. Pick an issue from GitHub (look for `good first issue` label)
4. Comment on issue: "I'd like to work on this"
5. Wait for maintainer assignment

---

## Branching Strategy

### Branch Naming Convention

\`\`\`
<type>/<ticket-id>-<short-description>

Examples:
- feature/SERE-123-add-instagram-support
- bugfix/SERE-456-fix-login-redirect
- docs/SERE-789-update-api-docs
\`\`\`

**Types:**
- `feature/` - New functionality
- `bugfix/` - Bug fixes
- `refactor/` - Code refactoring (no behavior change)
- `docs/` - Documentation updates
- `test/` - Test additions/updates
- `chore/` - Dependency updates, build config

### Workflow

\`\`\`bash
# 1. Create feature branch from main
git checkout main
git pull origin main
git checkout -b feature/SERE-123-add-instagram-support

# 2. Make changes, commit frequently
git add .
git commit -m "Add Instagram OAuth configuration"

# 3. Push to origin
git push origin feature/SERE-123-add-instagram-support

# 4. Open Pull Request on GitHub
\`\`\`

---

## Commit Message Format

Follow **Conventional Commits** specification:

\`\`\`
<type>(<scope>): <subject>

<body>

<footer>
\`\`\`

**Examples:**
\`\`\`
feat(social): add Instagram OAuth support

- Configure Instagram Basic Display API
- Add OAuth callback handler
- Update frontend connection flow

Closes #123
\`\`\`

\`\`\`
fix(auth): prevent login redirect loop

Users were stuck in infinite redirect when session expired.
Added proper 401 handling in API interceptor.

Fixes #456
\`\`\`

**Types:**
- `feat` - New feature
- `fix` - Bug fix
- `docs` - Documentation
- `style` - Code style (formatting, no logic change)
- `refactor` - Code refactoring
- `test` - Test additions/updates
- `chore` - Build, dependencies, CI/CD

---

## Code Style

### Backend (Python)

**Formatter:** Black (line length 100)
\`\`\`bash
black backend/
\`\`\`

**Linter:** Flake8
\`\`\`bash
flake8 backend/
\`\`\`

**Type Checking:** Mypy
\`\`\`bash
mypy backend/
\`\`\`

**Naming Conventions:**
- Functions/variables: `snake_case`
- Classes: `PascalCase`
- Constants: `UPPER_SNAKE_CASE`
- Private methods: `_leading_underscore`

### Frontend (TypeScript/React)

**Formatter:** Prettier
\`\`\`bash
npm run format
\`\`\`

**Linter:** ESLint
\`\`\`bash
npm run lint
\`\`\`

**Naming Conventions:**
- Components: `PascalCase` (e.g., `PostCard.tsx`)
- Hooks: `use` prefix (e.g., `usePosts.ts`)
- Utilities: `camelCase` (e.g., `formatDate.ts`)
- Constants: `UPPER_SNAKE_CASE`

---

## Pull Request Process

### Before Submitting PR

**Checklist:**
- [ ] Code follows style guide (run formatters)
- [ ] All tests pass (`pytest` + `npm test`)
- [ ] New functionality has tests (unit + integration)
- [ ] Documentation updated (if API/behavior changed)
- [ ] No console.log or debug statements
- [ ] Secrets not committed (.env in .gitignore)

### PR Template

When opening PR, fill out template:

\`\`\`markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Related Issue
Closes #123

## Testing
- Unit tests added for X
- Integration test updated for Y
- Manual testing: Verified on Chrome/Firefox

## Screenshots (if UI change)
[Attach screenshots]

## Checklist
- [ ] Code follows style guide
- [ ] Tests pass
- [ ] Documentation updated
\`\`\`

### Review Process

1. **Automated Checks:** CI runs tests, linting (must pass)
2. **Code Review:** 1-2 maintainers review code
3. **Approval:** Maintainer approves PR
4. **Merge:** Squash and merge to `main`

**Review Turnaround:** Expect feedback within 24-48 hours

---

## Testing Requirements

### Backend

**Unit Tests:**
\`\`\`python
# tests/unit/test_post_generator.py
import pytest
from app.services.post_generator import PostGenerator

@pytest.mark.asyncio
async def test_generate_post_success():
    generator = PostGenerator()
    post = await generator.generate(...)
    assert post.title is not None
    assert post.seo_score > 0
\`\`\`

**Integration Tests:**
\`\`\`python
# tests/integration/test_posts_api.py
def test_generate_post_api(test_client, auth_headers):
    response = test_client.post(
        "/api/v1/posts/generate",
        json={"topic": "Test", "voice": "professional"},
        headers=auth_headers
    )
    assert response.status_code == 201
\`\`\`

### Frontend

**Component Tests:**
\`\`\`typescript
// tests/components/PostCard.test.tsx
import { render, screen } from '@testing-library/react';
import { PostCard } from '@/components/posts/PostCard';

test('renders post title', () => {
  render(<PostCard post={mockPost} />);
  expect(screen.getByText('Test Post')).toBeInTheDocument();
});
\`\`\`

**Run Tests:**
\`\`\`bash
# Backend
cd backend
pytest

# Frontend
cd frontend
npm test
\`\`\`

---

## Common Tasks

### Add New API Endpoint

1. Define Pydantic schema (`backend/app/schemas/`)
2. Create router endpoint (`backend/app/api/v1/`)
3. Add service logic (`backend/app/services/`)
4. Write tests (`tests/integration/`)
5. Update API docs (examples in schema)

### Add New Frontend Page

1. Create page component (`frontend/src/pages/`)
2. Add route (`frontend/src/App.tsx`)
3. Create API service function (`frontend/src/services/`)
4. Add query hook (`frontend/src/hooks/`)
5. Write tests (`tests/pages/`)

### Add New Background Task

1. Define Celery task (`backend/app/tasks/`)
2. Register task in `celery_app.py`
3. Trigger from API/service (`task.delay(...)`)
4. Add error handling + retries
5. Test with `celery -A app.celery_app worker --loglevel=info`

---

## Getting Help

**Stuck? Ask for help:**
- Slack: `#serelo-dev` channel
- GitHub Discussions: For design questions
- Pair Programming: Schedule with senior dev

**Resources:**
- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [React Docs](https://react.dev/)
- [MongoDB Docs](https://docs.mongodb.com/)
- [OpenAI API Docs](https://platform.openai.com/docs/)

---

## Code Review Guidelines

**As a Reviewer:**
- Be kind and constructive
- Explain why, not just what
- Suggest improvements, don't demand
- Approve if minor issues (can fix in follow-up PR)

**As an Author:**
- Respond to all comments
- Ask clarifying questions
- Don't take feedback personally
- Make requested changes or explain why not

---

## Release Process

**Versioning:** Semantic Versioning (MAJOR.MINOR.PATCH)

**Release Branches:**
- `main` - Production-ready code
- `develop` - Integration branch (future)

**Deployment:**
- Merge to `main` triggers automatic deployment
- Rollback available if issues detected

**Changelog:**
- Update `CHANGELOG.md` with PR summaries
- Group by: Features, Bug Fixes, Breaking Changes
```

### Phase 4: Troubleshooting Guide (1 day)

**File:** `docs/onboarding/TROUBLESHOOTING.md`

```markdown
# Troubleshooting Guide

## Backend Issues

### Error: "Database connection failed"

**Symptoms:**
\`\`\`
pymongo.errors.ServerSelectionTimeoutError: localhost:27017: [Errno 111] Connection refused
\`\`\`

**Causes:**
1. MongoDB Docker container not running
2. Wrong connection string in `.env`

**Solutions:**
\`\`\`bash
# Check if MongoDB running
docker ps | grep mongodb

# If not running, start containers
docker-compose up -d

# Verify connection string in backend/.env
MONGODB_URI=mongodb://localhost:27017/serelo_dev
\`\`\`

---

### Error: "OpenAI API key not found"

**Symptoms:**
\`\`\`
openai.error.AuthenticationError: No API key provided
\`\`\`

**Solution:**
\`\`\`bash
# Add to backend/.env
OPENAI_API_KEY=sk-your-key-here

# Ask team lead for key if you don't have one
\`\`\`

---

### Error: "JWT token expired"

**Symptoms:**
API returns 401 Unauthorized with message "Token has expired"

**Solution:**
\`\`\`bash
# Re-login to get new token
curl -X POST http://localhost:8000/api/v1/auth/login \\
  -H "Content-Type: application/json" \\
  -d '{"email":"test@example.com","password":"password123"}'
\`\`\`

---

### Slow API Responses

**Causes:**
1. MongoDB not indexed
2. Redis not caching
3. Too many OpenAI API calls

**Solutions:**
\`\`\`bash
# Check indexes
python backend/app/scripts/check_indexes.py

# Verify Redis working
redis-cli ping  # Should return "PONG"

# Check OpenAI rate limits in logs
docker logs <backend_container_id>
\`\`\`

---

## Frontend Issues

### Error: "Network Error" or "CORS"

**Symptoms:**
Frontend shows "Network Error" in browser console

**Causes:**
1. Backend not running
2. Wrong API URL in `.env.local`
3. CORS misconfiguration

**Solutions:**
\`\`\`bash
# 1. Verify backend running
curl http://localhost:8000/health
# Should return: {"status": "ok"}

# 2. Check frontend/.env.local
VITE_API_URL=http://localhost:8000/api/v1

# 3. Verify CORS origins in backend/app/main.py
# Should include "http://localhost:5173"
\`\`\`

---

### Build Errors: "Module not found"

**Symptoms:**
\`\`\`
Cannot find module '@/components/PostCard'
\`\`\`

**Solution:**
\`\`\`bash
# Reinstall dependencies
cd frontend
rm -rf node_modules package-lock.json
npm install
\`\`\`

---

### Hot Reload Not Working

**Symptoms:**
Changes to frontend code don't reflect in browser

**Solutions:**
\`\`\`bash
# 1. Restart dev server
npm run dev

# 2. Clear browser cache (Ctrl+Shift+R)

# 3. Check Vite config has HMR enabled
# frontend/vite.config.ts should have:
server: { hmr: true }
\`\`\`

---

## Docker Issues

### Containers Exit Immediately

**Symptoms:**
\`\`\`bash
docker ps  # Shows no containers
docker ps -a  # Shows containers with "Exited (1)"
\`\`\`

**Solution:**
\`\`\`bash
# Check logs for error
docker logs <container_id>

# Common fix: Remove old volumes
docker-compose down -v
docker-compose up -d
\`\`\`

---

### Port Already in Use

**Symptoms:**
\`\`\`
Error: bind: address already in use
\`\`\`

**Solution:**
\`\`\`bash
# Find process using port 8000 (backend)
lsof -i :8000

# Kill process
kill -9 <PID>

# Or change port in docker-compose.yml
\`\`\`

---

## Test Failures

### Tests Pass Locally, Fail in CI

**Causes:**
1. Race conditions (async timing)
2. Environment differences
3. Missing test fixtures

**Solutions:**
\`\`\`bash
# 1. Add delays to flaky tests
await asyncio.sleep(0.1)

# 2. Check CI environment variables
# GitHub Actions secrets may be missing

# 3. Run tests with same conditions as CI
pytest --maxfail=1 --disable-warnings
\`\`\`

---

## OAuth Issues

### Social Account Connection Fails

**Symptoms:**
"Invalid OAuth redirect URI" or "Unauthorized"

**Solutions:**
\`\`\`bash
# 1. Verify redirect URI in platform developer console
# Must match: http://localhost:5173/social/callback/{platform}

# 2. Check OAuth credentials in backend/.env
FACEBOOK_APP_ID=...
FACEBOOK_APP_SECRET=...

# 3. Verify platform app is in "development mode" (allows localhost)
\`\`\`

---

## Still Stuck?

1. **Search GitHub Issues:** Someone may have had same problem
2. **Ask in Slack:** `#serelo-dev` channel
3. **Create GitHub Discussion:** For complex issues
4. **Pair with Senior Dev:** Schedule 30-min session
```

### Phase 5: Onboarding Checklist (1 day)

**File:** `docs/onboarding/ONBOARDING_CHECKLIST.md`

```markdown
# New Engineer Onboarding Checklist

## Day 1: Environment Setup

- [ ] Laptop/workstation set up with required tools
- [ ] GitHub access granted
- [ ] Slack workspace joined (`#serelo-dev`, `#general`)
- [ ] Clone repository
- [ ] Install prerequisites (Python, Node.js, Docker)
- [ ] Run backend locally
- [ ] Run frontend locally
- [ ] Verify full stack works (login, generate post)
- [ ] Meet team (intro call)

## Day 2-3: Codebase Exploration

- [ ] Read [Architecture Overview](ARCHITECTURE.md)
- [ ] Read [Contributing Guide](CONTRIBUTING.md)
- [ ] Explore backend code (`app/api`, `app/services`)
- [ ] Explore frontend code (`pages`, `components`)
- [ ] Run test suite (backend + frontend)
- [ ] Review open GitHub issues
- [ ] Shadow senior dev (pair on code review)

## Day 4-5: First Contribution

- [ ] Pick "good first issue" from GitHub
- [ ] Ask questions in Slack
- [ ] Create feature branch
- [ ] Implement solution
- [ ] Write tests
- [ ] Open Pull Request
- [ ] Respond to code review feedback
- [ ] Merge PR (celebrate! 🎉)

## Week 2: Domain Knowledge

- [ ] Learn OAuth flow (social account connections)
- [ ] Understand AI generation (OpenAI integration)
- [ ] Explore payment flow (Paystack subscription)
- [ ] Review SEO analysis logic
- [ ] Understand quota system
- [ ] Read compliance docs (GDPR, POPIA)

## Week 3-4: Deeper Contributions

- [ ] Take on medium-complexity issue
- [ ] Participate in sprint planning
- [ ] Review other engineers' PRs
- [ ] Suggest improvement (refactor, optimization)
- [ ] Write documentation (if gap identified)

## Ongoing Learning

- [ ] Subscribe to repo notifications
- [ ] Attend weekly standups
- [ ] Read release notes (stay updated)
- [ ] Contribute to tech discussions
- [ ] Mentor next new engineer

---

## Resources

- **Architecture:** [ARCHITECTURE.md](ARCHITECTURE.md)
- **Setup:** [DEVELOPMENT_SETUP.md](DEVELOPMENT_SETUP.md)
- **Contributing:** [CONTRIBUTING.md](CONTRIBUTING.md)
- **Troubleshooting:** [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- **API Docs:** [../api/](../api/)

---

## Key Contacts

- **Engineering Manager:** @manager-slack-handle
- **Tech Lead:** @tech-lead-slack-handle
- **DevOps:** @devops-slack-handle
- **Product Manager:** @pm-slack-handle

---

## Success Metrics (30 Days)

- ✅ Merged at least 3 PRs
- ✅ Can explain system architecture
- ✅ Can debug common issues independently
- ✅ Comfortable with development workflow
- ✅ Actively participating in code reviews
```

## Testing

### Documentation Review Checklist

- [ ] All setup steps tested on clean machine
- [ ] Architecture diagrams accurate
- [ ] Contributing guide covers all scenarios
- [ ] Troubleshooting guide has solutions for common issues
- [ ] Onboarding checklist comprehensive

### New Engineer Testing

- [ ] Give docs to new hire, observe onboarding
- [ ] Track time to first PR (goal: <5 days)
- [ ] Collect feedback on missing/unclear docs
- [ ] Iterate based on feedback

## Rollout

1. **Phase 1-3:** Write documentation (5 days) - Publish to docs repo
2. **Phase 4:** Troubleshooting guide (1 day) - Publish
3. **Phase 5:** Onboarding checklist (1 day) - Publish
4. **Test:** Next new hire uses docs, provides feedback
5. **Iterate:** Update docs based on feedback

## Success Criteria

- ✅ New engineer can set up dev environment without help (<4 hours)
- ✅ New engineer understands architecture after reading docs
- ✅ Time to first PR: <5 days (from start date)
- ✅ Reduced Slack questions about setup/architecture
- ✅ Positive feedback from new hires

## Estimated Time

- **Total:** 1 week (Engineering Manager + Senior Dev)
  - Development setup: 2 days
  - Architecture overview: 2 days
  - Contributing guide: 1 day
  - Troubleshooting: 1 day
  - Onboarding checklist: 1 day

## Dependencies

- Access to production architecture diagrams
- Feedback from recent new hires
- Engineering Manager's time for writing

## Future Enhancements

1. **Video Walkthroughs:** Screen recordings of setup process
2. **Interactive Tutorial:** Guided tour of codebase in IDE
3. **Onboarding Automation:** Scripts to automate setup steps
4. **Knowledge Base:** Searchable docs with examples
