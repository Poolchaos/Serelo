# Serelo Documentation

Welcome to the Serelo documentation hub! This page provides quick access to all technical documentation, architecture diagrams, and guides.

## 📊 Architecture Diagrams

All diagrams are auto-generated from Mermaid source files on every push to `main`.

### Trust & Safety Services

#### 🏗️ [System Architecture](./diagrams/trust-and-safety-architecture.svg)
Complete overview of the Trust & Safety service layer, showing:
- 4 core services (Audit Log, CAPTCHA, Email Validation, Moderation)
- External API integrations (Google reCAPTCHA v3, OpenAI)
- Data flow and audit logging
- Service relationships

**Test Coverage:** 100/100 tests passing (100%)

#### 🔄 [Content Generation Flow](./diagrams/content-generation-flow.svg)
Sequence diagram showing the complete user journey:
- User sign-up with CAPTCHA verification
- Email validation and disposable domain detection
- Content generation request flow
- Input and output moderation checks
- Audit logging at every step

#### 📦 [Service Classes](./diagrams/service-classes.mmd)
Entity-Relationship diagram showing:
- Service class structures
- Result dataclasses
- Method signatures
- External dependencies
- Test coverage metrics

#### 🌳 [Decision Flow](./diagrams/decision-flow.svg)
Decision tree for Trust & Safety checks:
- CAPTCHA verification logic
- Email validation steps
- Content moderation decision points
- Monitor mode vs enforcement mode
- Fail-open policy implementation

#### 🔗 [Dependency Graph](./diagrams/trust-and-safety-dependencies.svg)
Service dependency visualization (auto-generated):
- Inter-service dependencies
- External package dependencies
- Module relationships

---

## 🧪 Test Coverage

### Current Status: **100/100 tests passing (100%)**

| Service | Tests | Status |
|---------|-------|--------|
| **Audit Log Service** | 26/26 | ✅ 100% |
| **CAPTCHA Service** | 24/24 | ✅ 100% |
| **Email Validation** | 24/24 | ✅ 100% |
| **Moderation Service** | 26/26 | ✅ 100% |

**Total:** 100 tests across 4 services

### Coverage Reports

- **[HTML Coverage Report](https://poolchaos.github.io/serelo/coverage/)** - Detailed line-by-line coverage
- **[Coverage Badge](./coverage.svg)** - Latest coverage percentage

---

## 📚 Service Documentation

### Audit Log Service
**Purpose:** Centralized event logging with automatic TTL expiration

**Key Features:**
- MongoDB-based event storage
- 90-day TTL on audit entries
- User, IP, and event-type filtering
- Flagged event queries for compliance
- Compound indexes for performance

**[Test Documentation](../tests/test_audit_log_service.py)**

---

### CAPTCHA Service
**Purpose:** Bot detection and prevention using Google reCAPTCHA v3

**Key Features:**
- Google reCAPTCHA v3 API integration
- Bot scoring (0-1 scale, <0.5 = likely bot)
- Hostname validation
- Fail-open policy on errors
- Monitor-only mode

**Configuration:**
```python
RECAPTCHA_SECRET_KEY=your_secret_key
TANDS_CAPTCHA_ENABLED=true
TANDS_CAPTCHA_MONITOR_ONLY=false  # Set true to log without blocking
```

**[Test Documentation](../tests/test_captcha_service.py)**

---

### Email Validation Service
**Purpose:** Validate email format and detect disposable domains

**Key Features:**
- RFC-compliant email format validation
- 100+ disposable domain detection
- Case-insensitive matching
- Enforcement vs monitor mode
- Audit logging integration

**Known Disposable Domains:** guerrillamail.com, 10minutemail.com, mailinator.com, tempmail.com, throwaway.email, and 95+ more

**Configuration:**
```python
TANDS_EMAIL_VALIDATION_ENABLED=true
TANDS_EMAIL_VALIDATION_MONITOR_ONLY=false
TANDS_EMAIL_VALIDATION_BLOCK_DISPOSABLE=true
```

**[Test Documentation](../tests/test_email_validation_service.py)**

---

### Moderation Service
**Purpose:** Content safety using OpenAI Moderation API

**Key Features:**
- Input and output moderation
- 11 content categories (violence, hate, harassment, etc.)
- Decision modes: allow, block, review
- Monitor-only mode
- Fail-open on API errors

**Categories Detected:**
- Violence, Violence/Graphic
- Hate, Hate/Threatening
- Harassment, Harassment/Threatening
- Self-Harm, Self-Harm/Intent, Self-Harm/Instructions
- Sexual, Sexual/Minors

**Configuration:**
```python
TANDS_MODERATION_INPUT=true
TANDS_MODERATION_OUTPUT=true
TANDS_MODERATION_MONITOR_ONLY=false
```

**[Test Documentation](../tests/test_moderation_service.py)**

---

## 🚀 Quick Start Guide

### Running Tests Locally

```bash
# All Trust & Safety tests
docker-compose exec api pytest tests/test_audit_log_service.py \
                                tests/test_captcha_service.py \
                                tests/test_email_validation_service.py \
                                tests/test_moderation_service.py \
                                -v

# With coverage
docker-compose exec api pytest tests/test_*_service.py \
                                --cov=app/services \
                                --cov-report=html \
                                --cov-report=term-missing
```

### Viewing Coverage Report

```bash
# Generate and open coverage report
cd backend
coverage html
start htmlcov/index.html  # Windows
open htmlcov/index.html   # macOS
xdg-open htmlcov/index.html  # Linux
```

---

## 🔧 Development Guides

### Adding a New Trust & Safety Service

1. **Create Service Class** in `backend/app/services/`
2. **Define Result Dataclass** for return values
3. **Implement Core Logic** with error handling
4. **Add Audit Logging** integration
5. **Create Test Suite** in `tests/`
6. **Update Architecture Diagram** in `docs/diagrams/`

**Example Service Structure:**
```python
from dataclasses import dataclass
from app.services.audit_log_service import get_audit_service

@dataclass
class YourServiceResult:
    success: bool
    reason: str
    should_block: bool

class YourService:
    def __init__(self):
        self.enabled = os.getenv("YOUR_SERVICE_ENABLED", "false").lower() == "true"
        self.monitor_only = os.getenv("YOUR_SERVICE_MONITOR_ONLY", "false").lower() == "true"

    async def check_something(self, data: str, user_id: str = None) -> YourServiceResult:
        if not self.enabled:
            return YourServiceResult(success=True, reason="Service disabled", should_block=False)

        # Your logic here
        result = self._perform_check(data)

        # Audit logging
        await self._log_check(result, user_id)

        return result
```

### Monitor Mode vs Enforcement Mode

**Monitor Mode** (`MONITOR_ONLY=true`):
- All checks are performed
- Results are logged to audit trail
- **No requests are blocked**
- Use for: Testing, data collection, gradual rollout

**Enforcement Mode** (`MONITOR_ONLY=false`):
- All checks are performed
- Results are logged
- **Violations are blocked**
- Use for: Production enforcement

---

## 📈 CI/CD Pipeline

### GitHub Actions Workflows

1. **[Tests & Coverage](../.github/workflows/tests-docs.yml)**
   - Runs all Trust & Safety tests
   - Generates coverage reports
   - Auto-generates diagrams
   - Deploys coverage to GitHub Pages

2. **[Generation Quality](../.github/workflows/generation-quality.yml)**
   - Tests content generation pipeline
   - Validates prompt quality
   - Ensures LLM adapter reliability

3. **[Frontend E2E](../.github/workflows/frontend-e2E.yml)**
   - Full end-to-end testing
   - Cross-browser testing (Chromium, Firefox, WebKit)
   - Integration with backend services

### Automated Diagram Generation

Diagrams are automatically regenerated on every push to `main`:
1. Mermaid CLI converts `.mmd` files to `.svg`
2. SVG files are committed back to repo
3. README and docs are updated
4. GitHub Pages deployment

---

## 🤝 Contributing

### Test Coverage Requirements
- All new services must have >90% test coverage
- Edge cases must be covered
- Monitor mode must be tested
- Fail-open behavior must be verified

### Documentation Requirements
- Update architecture diagrams
- Add service documentation
- Include configuration examples
- Document all environment variables

---

## 📞 Support

- **Issues:** [GitHub Issues](https://github.com/Poolchaos/serelo/issues)
- **Discussions:** [GitHub Discussions](https://github.com/Poolchaos/serelo/discussions)
- **Email:** support@artemisinnovations.co.za

---

## 📜 License

[Your License Here]

---

**Last Updated:** October 16, 2025
**Version:** 1.0.0
**Test Status:** 184/184 passing (100%)
