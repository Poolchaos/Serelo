# Serelo

> **Content, orchestrated.**

A production-grade content generation platform that eliminates AI hallucinations through strict source-first methodology and comprehensive link validation.

[![Tests & Coverage](https://github.com/Poolchaos/serelo/actions/workflows/tests-docs.yml/badge.svg)](https://github.com/Poolchaos/serelo/actions/workflows/tests-docs.yml)
[![Generation Quality](https://github.com/Poolchaos/serelo/actions/workflows/generation-quality.yml/badge.svg)](https://github.com/Poolchaos/serelo/actions/workflows/generation-quality.yml)
[![Frontend E2E](https://github.com/Poolchaos/serelo/actions/workflows/frontend-e2e.yml/badge.svg)](https://github.com/Poolchaos/serelo/actions/workflows/frontend-e2e.yml)
![Coverage](./docs/coverage.svg)
![Python 3.11](https://img.shields.io/badge/python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688)
![React 18](https://img.shields.io/badge/React-18-61dafb)

## 📊 Architecture & Documentation

- **[Trust & Safety Architecture](./docs/diagrams/trust-and-safety-architecture.svg)** - Complete service architecture
- **[Content Generation Flow](./docs/diagrams/content-generation-flow.svg)** - Sequence diagram showing user flows
- **[Service Classes](./docs/diagrams/service-classes.svg)** - Class relationships and structure
- **[Decision Flow](./docs/diagrams/decision-flow.svg)** - Trust & Safety decision tree
- **[API Documentation](./docs/)** - Full API reference and guides

## 🎯 Project Status

**Current Phase:** Release 0.4 Complete - Document Parsing Engine
**Version:** 1.0.0 (MVP Development)

### ✅ Completed Features
- **Release 0.1:** Authentication Foundation
  - JWT-based authentication (email/password)
  - User registration and login
  - Token refresh flow
  - Protected API endpoints

- **Release 0.2:** MongoDB Schema & Project CRUD
  - Complete database schema (6 collections)
  - Project CRUD with ownership validation
  - Compound indexes for performance
  - User isolation and security
  - 20 comprehensive tests

- **Release 0.3:** Source File Management
  - S3/MinIO integration for file storage
  - File upload (DOCX, PDF, MD, CSV)
  - Source listing with filtering
  - Source retrieval and deletion
  - Ownership-based access control
  - 20 comprehensive tests

- **Release 0.4:** Document Parsing Engine
  - **Status:** ✅ Complete (January 2025)
  - Celery async task processing with Redis
  - PDF parsing (pypdf) with image-only detection
  - DOCX parsing (python-docx)
  - Markdown parsing with encoding detection (chardet)
  - CSV parsing and summary generation (pandas)
  - Job status tracking API (GET /jobs/{job_id})
  - Word count extraction for all file types
  - Dockerized Celery worker with retry logic
  - 9 comprehensive integration tests

- **Release 0.5:** AI-Powered Post Generation (MVP Core)
  - **Status:** ✅ Complete (October 2025) - First Revenue-Ready Feature
  - OpenAI GPT-4o integration with async API calls
  - 3-stage generation pipeline (Outline → Drafting → Metadata)
  - 4 voice presets: Professional, Casual, Witty, Technical
  - Provider-agnostic LLM adapter pattern (extensible to Anthropic, Google)
  - Versioned prompt engineering system (v1_0 active)
  - [NEEDS_INPUT] quality detection prevents hallucinations
  - Real-time progress tracking per-section
  - Comprehensive cost controls (~$0.08/article with GPT-4o)
  - SEO metadata generation (title, description, slug)
  - 24 comprehensive tests (11 integration + 13 unit)

- **Trust & Safety Services** 🛡️
  - **Status:** ✅ Complete (October 2025) - 100/100 tests passing
  - **Audit Log Service** - Centralized event logging with TTL (26 tests)
  - **CAPTCHA Service** - Google reCAPTCHA v3 integration with bot scoring (24 tests)
  - **Email Validation** - Format validation & disposable domain detection (24 tests)
  - **Moderation Service** - OpenAI content moderation for harmful content (26 tests)
  - Monitor-only mode for all services (log without blocking)
  - Fail-open policy ensures availability over security
  - Comprehensive audit trail for compliance
  - [View Architecture Diagram](./docs/diagrams/trust-and-safety-architecture.svg)

- **Infrastructure:**
  - MongoDB integration with Motor (async)
  - MinIO/S3 for object storage
  - Redis broker for Celery task queue
  - Docker Compose development environment (5 services)
  - **184/184 tests passing** (100 Trust & Safety + 84 existing)
  - Automated test coverage reporting

### 📋 Upcoming Features
- **Release 0.6:** Multi-Provider Support & Custom Voice Presets
- **Release 0.7:** Publishing Integrations (WordPress, Shopify, Webflow)
- **Release 1.0:** Billing & Public Launch
- SEO metadata generation
- Internal linking & URL validation
- Originality checks (SimHash/Copyscape)

---

## 🚀 Quick Start

### Prerequisites
- Docker Desktop installed and running
- Git

### 1. Clone the Repository
```powershell
git clone <repository-url>
cd serelo
```

### 2. Configure Environment
```powershell
# Copy example environment file
Copy-Item .env.example .env

# Generate a secure JWT secret
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Update JWT_SECRET_KEY in .env with the generated value
```

### 3. Start the Application
```powershell
docker-compose up --build
```

The API will be available at:
- **API Endpoint:** http://localhost:8000
- **Interactive Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/health

### 4. Verify Installation
```powershell
# Check health endpoint
curl http://localhost:8000/health

# Expected response:
# {"status":"healthy","mongodb":true,"redis":false}
```

---

## 📚 API Documentation

### Authentication Endpoints

#### Register a New User
```bash
POST /api/v1/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "SecurePass123!"
}

Response: 201 Created
{
  "message": "Account created successfully",
  "user_id": "507f1f77bcf86cd799439011"
}
```

#### Login
```bash
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "SecurePass123!"
}

Response: 200 OK
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

#### Get Current User
```bash
GET /api/v1/users/me
Authorization: Bearer <access_token>

Response: 200 OK
{
  "id": "507f1f77bcf86cd799439011",
  "email": "user@example.com",
  "plan": "free",
  "created_at": "2025-10-08T12:00:00"
}
```

#### Refresh Access Token
```bash
POST /api/v1/auth/refresh
Content-Type: application/json

{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}

Response: 200 OK
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### 📁 Project Management

#### Create Project
```bash
POST /api/v1/projects
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "My SaaS Blog",
  "description": "Technical blog for our SaaS product"
}

Response: 201 Created
{
  "id": "507f1f77bcf86cd799439011",
  "user_id": "507f1f77bcf86cd799439012",
  "name": "My SaaS Blog",
  "description": "Technical blog for our SaaS product",
  "created_at": "2025-10-08T12:00:00.000000",
  "updated_at": "2025-10-08T12:00:00.000000"
}
```

#### List Projects
```bash
GET /api/v1/projects
Authorization: Bearer <access_token>

Response: 200 OK
{
  "projects": [
    {
      "id": "507f1f77bcf86cd799439011",
      "user_id": "507f1f77bcf86cd799439012",
      "name": "My SaaS Blog",
      "description": "Technical blog",
      "created_at": "2025-10-08T12:00:00.000000",
      "updated_at": "2025-10-08T12:00:00.000000"
    }
  ],
  "total": 1
}
```

#### Get Project
```bash
GET /api/v1/projects/{project_id}
Authorization: Bearer <access_token>

Response: 200 OK
{
  "id": "507f1f77bcf86cd799439011",
  "user_id": "507f1f77bcf86cd799439012",
  "name": "My SaaS Blog",
  "description": "Technical blog",
  "created_at": "2025-10-08T12:00:00.000000",
  "updated_at": "2025-10-08T12:00:00.000000"
}
```

#### Delete Project
```bash
DELETE /api/v1/projects/{project_id}
Authorization: Bearer <access_token>

Response: 200 OK
{
  "message": "Project deleted successfully",
  "deleted_id": "507f1f77bcf86cd799439011"
}
```

### 📄 Source File Management

#### Upload Source File
```bash
POST /api/v1/sources/projects/{project_id}/sources
Authorization: Bearer <access_token>
Content-Type: multipart/form-data

file=@document.pdf

Response: 201 Created
{
  "id": "507f1f77bcf86cd799439012",
  "project_id": "507f1f77bcf86cd799439011",
  "user_id": "507f1f77bcf86cd799439013",
  "filename": "document.pdf",
  "file_type": "pdf",
  "file_size": 1048576,
  "s3_key": "sources/507f.../abc123-document.pdf",
  "status": "uploaded",
  "created_at": "2025-10-09T10:30:00Z"
}
```

**Supported File Types:** DOCX, PDF, Markdown (.md), CSV
**Max File Size:** 20MB

#### List Project Sources
```bash
GET /api/v1/sources/projects/{project_id}/sources?status=uploaded&file_type=pdf
Authorization: Bearer <access_token>

Response: 200 OK
{
  "sources": [
    {
      "id": "507f1f77bcf86cd799439012",
      "project_id": "507f1f77bcf86cd799439011",
      "user_id": "507f1f77bcf86cd799439013",
      "filename": "document.pdf",
      "file_type": "pdf",
      "file_size": 1048576,
      "s3_key": "sources/507f.../abc123-document.pdf",
      "status": "uploaded",
      "parsed_text": null,
      "error_message": null,
      "created_at": "2025-10-09T10:30:00Z"
    }
  ],
  "total": 1
}
```

**Query Filters:**
- `status`: uploaded, parsing, parsed, failed
- `file_type`: docx, pdf, markdown, csv

#### Get Source Details
```bash
GET /api/v1/sources/sources/{source_id}
Authorization: Bearer <access_token>

Response: 200 OK
{
  "id": "507f1f77bcf86cd799439012",
  "project_id": "507f1f77bcf86cd799439011",
  "user_id": "507f1f77bcf86cd799439013",
  "filename": "document.pdf",
  "file_type": "pdf",
  "file_size": 1048576,
  "s3_key": "sources/507f.../abc123-document.pdf",
  "status": "parsed",
  "parsed_text": "Extracted text content...",
  "error_message": null,
  "created_at": "2025-10-09T10:30:00Z"
}
```

#### Delete Source
```bash
DELETE /api/v1/sources/sources/{source_id}
Authorization: Bearer <access_token>

Response: 200 OK
{
  "message": "Source file deleted successfully",
  "deleted_id": "507f1f77bcf86cd799439012"
}
```

---

## 🧪 Running Tests

### Run All Tests
```powershell
docker exec artemis_api pytest
```

### Run with Verbose Output
```powershell
docker exec serelo_api pytest -v
```

### Run Specific Test File
```powershell
docker exec serelo_api pytest tests/test_auth.py -v
docker exec serelo_api pytest tests/test_projects.py -v
docker exec serelo_api pytest tests/test_sources.py -v
```

### Test Summary
- **Total Tests:** 51
  - Authentication: 11 tests
  - Projects: 20 tests
  - Sources: 20 tests
- **Status:** ✅ All passing

---

## 🛠️ Development

### Project Structure
```
serelo/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # API endpoints
│   │   ├── core/            # Config, security, strings
│   │   ├── db/              # Database connections
│   │   ├── models/          # Data models
│   │   ├── schemas/         # Request/response schemas
│   │   └── main.py          # FastAPI app
│   ├── requirements.txt
│   ├── Dockerfile
│   └── pyproject.toml
├── tests/                   # Test suite
├── docs/                    # Documentation
├── docker-compose.yml
├── .env.example
└── README.md
```

### Code Quality

#### Run Linter
```powershell
docker-compose exec api ruff check app/ tests/
```

#### Auto-format Code
```powershell
docker-compose exec api black app/ tests/
```

#### Type Checking (Future)
```powershell
docker-compose exec api mypy app/
```

---

## 🔒 Security

### Best Practices Implemented
- ✅ **Password Hashing:** bcrypt with cost factor 12
- ✅ **JWT Security:** Short-lived access tokens (15 min), long-lived refresh tokens (30 days)
- ✅ **No Plaintext Secrets:** All credentials in environment variables
- ✅ **Input Validation:** Pydantic schemas with strict validation
- ✅ **Email Validation:** EmailStr type enforcement
- ✅ **Unique Constraints:** Email uniqueness enforced at database level

### Environment Variables
Never commit `.env` files. Always use `.env.example` as a template.

### Production Checklist
- [ ] Generate strong `JWT_SECRET_KEY` (32+ bytes)
- [ ] Configure specific CORS origins (not `*`)
- [ ] Use MongoDB with authentication enabled
- [ ] Enable HTTPS/TLS
- [ ] Set up proper logging and monitoring
- [ ] Implement rate limiting
- [ ] Use secrets management service (AWS Secrets Manager, HashiCorp Vault)

---

## 📊 Database Schema

### Users Collection
```javascript
{
  "_id": ObjectId,
  "email": string,              // unique, indexed
  "hashed_password": string,    // bcrypt hash
  "plan": string,               // "free" | "starter" | "pro"
  "created_at": datetime,
  "updated_at": datetime
}
```

---

## 🐛 Troubleshooting

### MongoDB Connection Failed
```powershell
# Check if MongoDB container is running
docker ps | Select-String mongodb

# View MongoDB logs
docker-compose logs mongodb

# Restart services
docker-compose restart mongodb api
```

### Import Errors in IDE
The lint errors about unresolved imports are expected during development. They will resolve once dependencies are installed in the Docker container. The application runs correctly despite these warnings.

### Port Already in Use
```powershell
# Check what's using port 8000
netstat -ano | Select-String "8000"

# Stop the service or change port in docker-compose.yml
```

---

## 📖 Documentation

- **API Rules:** `docs/_rules/ai-rulebook.md`
- **Style Guide:** `docs/_rules/styleguide.md`
- **Project Blueprint:** `docs/plans/blueprint.md`
- **Feature Specs:** `docs/plans/features.md`
- **Authentication Spec:** `docs/plans/authentication.md`
- **Pricing & Limits:** `docs/plans/pland-pricing-limits.md`

---

## 🎯 Roadmap

### Week 0 ✅ (Current)
- [x] Project scaffolding
- [x] Docker Compose setup
- [x] FastAPI foundation
- [x] JWT authentication
- [x] MongoDB integration
- [x] Test suite

### Week 1 (Next)
- [ ] Project CRUD endpoints
- [ ] File upload to S3/MinIO
- [ ] Source parsing (DOCX, PDF, MD, CSV)
- [ ] Source management UI

### Weeks 2-6
See `docs/plans/blueprint.md` for complete 6-week MVP roadmap.

---

## 🤝 Contributing

This project follows strict coding standards outlined in `docs/_rules/`:

1. **No guessing** - Evidence-first approach
2. **One feature at a time** - To Done before moving on
3. **Test-driven** - Tests are part of the feature, not afterthought
4. **World-class standards** - SOLID, KISS, clean code principles
5. **No hardcoded strings** - Centralized resources for i18n

---

## 📝 License

[License TBD]

---

## 📞 Support

For issues and questions:
- **Documentation:** `/docs` directory
- **API Docs:** http://localhost:8000/docs
- **Health Status:** http://localhost:8000/health

---

**Built with ❤️ following world-class engineering standards.**
