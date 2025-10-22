# Trust & Safety Testing Plan

**Created:** 2025-10-15
**Status:** Planning Phase
**Priority:** HIGH (Required before enabling enforcement mode)

---

## Executive Summary

This document outlines a comprehensive testing strategy for all Trust & Safety (T&S) features implemented in Serelo. The strategy balances:
- **Unit tests** for service-level logic (fast, isolated, high coverage)
- **Integration tests** for API endpoints (realistic, database interaction)
- **E2E tests** for critical user flows (full stack, most realistic)

**Goal:** Achieve 90%+ test coverage on T&S code before enabling blocking mode.

---

## Testing Philosophy

### Test Pyramid Strategy

```
           ╱╲
          ╱  ╲         E2E Tests (5-10 tests)
         ╱────╲        - Critical user flows
        ╱      ╲       - Full stack validation
       ╱────────╲
      ╱          ╲     Integration Tests (20-30 tests)
     ╱────────────╲    - API endpoint testing
    ╱              ╲   - Database interaction
   ╱────────────────╲
  ╱                  ╲ Unit Tests (50-70 tests)
 ╱──────────────────── - Service logic
╱                      - Edge cases, error handling
```

### Principles

1. **Fast feedback**: Unit tests run in <5s, full suite in <60s
2. **Isolation**: Mock external APIs (OpenAI, hCaptcha) to avoid flakiness
3. **Realistic**: Integration tests use real MongoDB, not mocks
4. **Coverage**: Focus on business logic, edge cases, error paths
5. **Maintainability**: Clear test names, minimal setup, DRY fixtures

---

## Test Coverage Matrix

| Component | Unit | Integration | E2E | Priority |
|-----------|------|-------------|-----|----------|
| **Audit Log Service** | ✅ Yes | ✅ Yes | ⚠️ Indirect | HIGH |
| **Moderation Service** | ✅ Yes | ✅ Yes | ✅ Yes | CRITICAL |
| **Email Validation** | ✅ Yes | ✅ Yes | ✅ Yes | HIGH |
| **CAPTCHA Service** | ✅ Yes | ✅ Yes | ⚠️ Manual | HIGH |
| **Auth Integration** | ⚠️ Minimal | ✅ Yes | ✅ Yes | CRITICAL |
| **Generation Pipeline** | ⚠️ Minimal | ⚠️ Mocked | ✅ Yes | HIGH |

**Legend:**
- ✅ Yes = Full test suite required
- ⚠️ Indirect/Minimal = Covered by other tests or minimal direct testing
- ⚠️ Manual = Requires manual testing (e.g., real CAPTCHA solving)

---

## 1. Unit Tests (50-70 tests)

**Goal:** Test service logic in isolation with mocked dependencies

### 1.1 Audit Log Service (`test_audit_log_service.py`)

**Estimated:** 15 tests

```python
class TestAuditLogService:
    # Basic functionality
    - test_log_event_creates_document()
    - test_log_event_returns_document_id()
    - test_log_event_with_all_fields()
    - test_log_event_with_minimal_fields()

    # Index creation
    - test_ensure_indexes_creates_ttl_index()
    - test_ensure_indexes_creates_compound_indexes()
    - test_ensure_indexes_only_runs_once()

    # Query methods
    - test_get_user_events_filters_correctly()
    - test_get_user_events_pagination()
    - test_get_flagged_events_last_24h()
    - test_get_flagged_events_filters_by_type()
    - test_get_ip_events_returns_all_from_ip()

    # Error handling
    - test_log_event_fails_gracefully_on_db_error()
    - test_get_events_returns_empty_on_error()
    - test_ttl_calculation_correct()
```

**Why unit tests?**
- Fast: No external API calls
- Predictable: Full control over MongoDB state
- Coverage: Test edge cases (empty results, pagination, TTL calculation)

---

### 1.2 Moderation Service (`test_moderation_service.py`)

**Estimated:** 18 tests

```python
class TestModerationService:
    # Initialization
    - test_service_initializes_with_feature_flags()
    - test_service_warns_if_no_api_key()

    # Input moderation
    - test_check_input_allows_clean_content() [MOCK OpenAI]
    - test_check_input_blocks_violent_content() [MOCK OpenAI]
    - test_check_input_blocks_hate_speech() [MOCK OpenAI]
    - test_check_input_monitor_only_allows_flagged() [MOCK OpenAI]
    - test_check_input_with_custom_instructions()

    # Output moderation
    - test_check_output_allows_clean_content() [MOCK OpenAI]
    - test_check_output_blocks_harmful_content() [MOCK OpenAI]
    - test_check_output_monitor_only_allows_flagged() [MOCK OpenAI]

    # Audit logging integration
    - test_input_check_logs_audit_event()
    - test_output_check_logs_audit_event()
    - test_audit_failure_doesnt_break_moderation()

    # Error handling (fail-open policy)
    - test_api_timeout_allows_content()
    - test_api_error_allows_content()
    - test_invalid_response_allows_content()

    # User messages
    - test_get_user_friendly_error_message()
    - test_get_flagged_categories()
```

**Mocking strategy:**
```python
@pytest.fixture
def mock_openai_clean_response():
    return {
        "results": [{
            "flagged": False,
            "categories": {"violence": False, "hate": False, ...},
            "category_scores": {"violence": 0.001, "hate": 0.002, ...}
        }]
    }

@pytest.fixture
def mock_openai_flagged_response():
    return {
        "results": [{
            "flagged": True,
            "categories": {"violence": True, "hate": False, ...},
            "category_scores": {"violence": 0.95, "hate": 0.02, ...}
        }]
    }
```

**Why unit tests?**
- **No OpenAI API calls**: Tests run offline, no cost, no rate limits
- **Deterministic**: Control exact responses to test all branches
- **Fast**: <100ms per test vs 500-1000ms for real API calls

---

### 1.3 Email Validation Service (`test_email_validation_service.py`)

**Estimated:** 12 tests

```python
class TestEmailValidationService:
    # Basic validation
    - test_valid_email_passes()
    - test_invalid_format_fails()
    - test_missing_at_sign_fails()
    - test_domain_extraction()

    # Disposable domain detection
    - test_guerrillamail_blocked()
    - test_10minutemail_blocked()
    - test_tempmail_blocked()
    - test_gmail_allowed()
    - test_outlook_allowed()

    # Monitor-only mode
    - test_monitor_only_logs_but_allows()
    - test_blocking_mode_rejects_disposable()

    # Audit logging
    - test_check_email_logs_audit_event()
```

**Test data:**
```python
DISPOSABLE_EMAILS = [
    "test@guerrillamail.com",
    "user@10minutemail.com",
    "fake@temp-mail.org",
    "spam@mailinator.com",
]

LEGITIMATE_EMAILS = [
    "user@gmail.com",
    "admin@outlook.com",
    "contact@company.com",
    "support@artemisinnovations.co.za",
]
```

**Why unit tests?**
- **No external API**: Pure logic, no network calls
- **Fast**: Run entire suite in <1s
- **Comprehensive**: Test all 500+ disposable domains via sampling

---

### 1.4 CAPTCHA Service (`test_captcha_service.py`)

**Estimated:** 15 tests

```python
class TestCaptchaService:
    # Initialization
    - test_service_initializes_with_feature_flags()
    - test_service_warns_if_no_secret_key()

    # Success scenarios [MOCK hCaptcha API]
    - test_valid_token_passes()
    - test_valid_token_with_ip_passes()
    - test_valid_token_with_hostname_passes()
    - test_success_logs_audit_event()

    # Failure scenarios [MOCK hCaptcha API]
    - test_missing_token_fails()
    - test_invalid_token_fails()
    - test_expired_token_fails()
    - test_hostname_mismatch_fails()

    # Monitor-only mode
    - test_monitor_only_allows_failed_captcha()

    # Error handling (fail-open)
    - test_timeout_allows_in_monitor_mode()
    - test_api_error_allows_in_monitor_mode()
    - test_missing_secret_key_allows_in_monitor_mode()

    # Bot scoring
    - test_low_score_indicates_bot()
    - test_high_score_indicates_human()
```

**Mocking strategy:**
```python
@pytest.fixture
def mock_hcaptcha_success():
    return {
        "success": True,
        "challenge_ts": "2025-10-15T10:00:00Z",
        "hostname": "serelo.com",
        "score": 0.9,  # High score = human-like
    }

@pytest.fixture
def mock_hcaptcha_failure():
    return {
        "success": False,
        "error-codes": ["invalid-input-response"],
        "score": 0.2,  # Low score = bot-like
    }
```

**Why unit tests?**
- **No hCaptcha API calls**: Tests run offline
- **Deterministic**: Control exact scores to test thresholds
- **Fast**: <50ms per test

---

## 2. Integration Tests (20-30 tests)

**Goal:** Test API endpoints with real database, mocked external APIs

### 2.1 Auth Endpoints (`test_trust_and_safety_auth.py`)

**Estimated:** 15 tests

```python
class TestAuthWithTrustAndSafety:
    # Registration with disposable email
    - test_register_with_guerrillamail_blocked()
    - test_register_with_valid_email_succeeds()
    - test_register_with_disposable_email_monitor_mode()
    - test_register_creates_email_validation_audit_log()

    # Registration with CAPTCHA
    - test_register_without_captcha_fails()
    - test_register_with_invalid_captcha_fails()
    - test_register_with_valid_captcha_succeeds() [MOCK hCaptcha]
    - test_register_creates_captcha_audit_log()

    # Login with CAPTCHA
    - test_login_without_captcha_fails()
    - test_login_with_invalid_captcha_fails()
    - test_login_with_valid_captcha_succeeds() [MOCK hCaptcha]
    - test_login_creates_captcha_audit_log()

    # Combined scenarios
    - test_register_disposable_email_and_bad_captcha()
    - test_all_checks_pass_creates_user()
    - test_ip_address_logged_in_audit()
```

**Setup:**
```python
@pytest.fixture
async def client_with_mocked_captcha(test_db):
    """HTTP client with mocked hCaptcha responses"""
    with patch("app.services.captcha_service.httpx.AsyncClient") as mock:
        mock.return_value.__aenter__.return_value.post.return_value.json.return_value = {
            "success": True,
            "hostname": "testserver",
            "score": 0.9
        }
        async with AsyncClient(app=app, base_url="http://test") as client:
            yield client
```

**Why integration tests?**
- **Real database**: Test actual MongoDB writes/reads
- **API layer**: Test FastAPI request/response cycle
- **Audit logs**: Verify logs are actually created in DB

---

### 2.2 Generation Endpoints (`test_trust_and_safety_generation.py`)

**Estimated:** 8 tests

```python
class TestGenerationWithModeration:
    # Input moderation
    - test_generate_with_clean_topic_succeeds() [MOCK OpenAI]
    - test_generate_with_violent_topic_blocked() [MOCK OpenAI]
    - test_generate_with_hate_speech_blocked() [MOCK OpenAI]
    - test_input_moderation_creates_audit_log()

    # Output moderation
    - test_generation_output_clean_saves_post() [MOCK LLM + OpenAI]
    - test_generation_output_flagged_rejects_post() [MOCK LLM + OpenAI]
    - test_output_moderation_creates_audit_log()

    # Monitor-only mode
    - test_monitor_mode_allows_flagged_content()
```

**Why integration tests?**
- **Celery tasks**: Test actual task execution (eager mode)
- **Job status**: Verify job status updates correctly
- **Database**: Check posts are/aren't created based on moderation

---

### 2.3 Audit Log API (`test_audit_log_api.py`)

**Estimated:** 5 tests

```python
class TestAuditLogAPI:
    # Query endpoints (future admin dashboard)
    - test_get_user_audit_logs_requires_auth()
    - test_get_user_audit_logs_returns_correct_events()
    - test_get_flagged_events_admin_only()
    - test_audit_logs_ttl_expires_after_90_days()
    - test_audit_log_indexes_improve_query_performance()
```

**Note:** These tests are for future admin dashboard endpoints (not yet implemented)

---

## 3. E2E Tests (5-10 tests)

**Goal:** Test critical user flows through the full stack

### 3.1 User Registration Flow (`test_e2e_registration.py`)

**Estimated:** 4 tests

```python
class TestE2ERegistration:
    # Happy path
    - test_user_registers_with_valid_email_and_captcha()
    # Validates: Email check passes, CAPTCHA passes, user created, audit logs created

    # Disposable email blocked
    - test_user_cannot_register_with_disposable_email()
    # Validates: Error message shown, user NOT created, audit log created

    # Invalid CAPTCHA blocked
    - test_user_cannot_register_without_captcha()
    # Validates: Error message shown, user NOT created, audit log created

    # Monitor-only mode allows everything
    - test_monitor_mode_allows_disposable_email_with_log()
    # Validates: User created, audit log shows "monitor" action
```

**Setup:**
```python
@pytest.fixture
async def browser(playwright):
    """Playwright browser for E2E tests"""
    browser = await playwright.chromium.launch()
    yield browser
    await browser.close()
```

**Why E2E tests?**
- **User perspective**: Tests exactly what users experience
- **Frontend integration**: Ensures frontend sends CAPTCHA tokens
- **Full validation**: All layers working together

---

### 3.2 Content Generation Flow (`test_e2e_generation.py`)

**Estimated:** 3 tests

```python
class TestE2EGeneration:
    # Clean content succeeds
    - test_generate_post_about_cooking_succeeds()
    # Validates: Post generated, saved to DB, audit log shows "allow"

    # Harmful content blocked (if enforcement enabled)
    - test_generate_post_with_harmful_topic_blocked()
    # Validates: Job fails, error message shown, audit log shows "block"

    # Monitor-only logs but allows
    - test_monitor_mode_logs_harmful_but_generates()
    # Validates: Post generated, audit log shows "monitor" with flagged categories
```

**Why E2E tests?**
- **LLM integration**: Test moderation with real (or mocked) LLM outputs
- **Job status**: Validate SSE updates, job progress, completion
- **User experience**: Ensure error messages are clear

---

## 4. Test Implementation Priority

### Phase 1: Foundation (Week 1)
**Priority: CRITICAL - Required before monitor-only deployment**

1. ✅ **Audit Log Service Unit Tests** (15 tests, ~4 hours)
   - Basic CRUD operations
   - Index creation
   - Query methods

2. ✅ **Email Validation Unit Tests** (12 tests, ~2 hours)
   - Disposable domain detection
   - Format validation
   - Monitor-only mode

3. ✅ **CAPTCHA Service Unit Tests** (15 tests, ~3 hours)
   - Success/failure scenarios
   - Fail-open policy
   - Bot scoring

4. ✅ **Moderation Service Unit Tests** (18 tests, ~4 hours)
   - Input/output checks
   - Monitor-only mode
   - Fail-open policy

**Outcome:** 60 unit tests, ~13 hours, 80% service-level coverage

---

### Phase 2: Integration (Week 1-2)
**Priority: HIGH - Required before enforcement mode**

5. ✅ **Auth Integration Tests** (15 tests, ~4 hours)
   - Register with disposable email
   - Register/login with CAPTCHA
   - Audit log creation

6. ✅ **Generation Integration Tests** (8 tests, ~3 hours)
   - Input moderation
   - Output moderation
   - Job status updates

**Outcome:** 23 integration tests, ~7 hours, 90% API coverage

---

### Phase 3: End-to-End (Week 2)
**Priority: MEDIUM - Nice to have, validates UX**

7. ⚠️ **Registration E2E Tests** (4 tests, ~4 hours)
   - Full registration flow
   - Error handling
   - Frontend integration

8. ⚠️ **Generation E2E Tests** (3 tests, ~3 hours)
   - Full generation flow
   - Moderation UX
   - SSE updates

**Outcome:** 7 E2E tests, ~7 hours, full stack validation

---

## 5. Testing Tools & Setup

### Required Dependencies

```toml
# pyproject.toml or requirements-dev.txt
[tool.poetry.group.dev.dependencies]
pytest = "^7.4.0"
pytest-asyncio = "^0.21.0"
pytest-mock = "^3.11.1"
httpx = "^0.24.1"
playwright = "^1.40.0"  # For E2E tests
pytest-cov = "^4.1.0"   # Coverage reporting
freezegun = "^1.2.2"    # Time mocking for TTL tests
faker = "^19.13.0"      # Fake data generation
```

### Mock Configuration

```python
# tests/conftest.py additions

@pytest.fixture
def mock_openai_moderation():
    """Mock OpenAI Moderation API"""
    with patch("app.services.moderation_service.AsyncOpenAI") as mock:
        yield mock

@pytest.fixture
def mock_hcaptcha_api():
    """Mock hCaptcha verification API"""
    with patch("app.services.captcha_service.httpx.AsyncClient") as mock:
        yield mock

@pytest.fixture
async def test_db_with_audit_logs():
    """Test DB with pre-populated audit logs for querying"""
    db = get_database()
    # Insert sample audit logs
    await db.audit_logs.insert_many([...])
    yield db
    await db.audit_logs.delete_many({})
```

---

## 6. Running Tests

### Local Development

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_audit_log_service.py

# Run with coverage
pytest --cov=app/services --cov-report=html

# Run only unit tests (fast)
pytest -m unit

# Run only integration tests
pytest -m integration

# Run only E2E tests (slow)
pytest -m e2e

# Run in parallel (faster)
pytest -n auto
```

### Docker Environment

```bash
# Build test image
docker-compose -f docker-compose.test.yml build

# Run all tests in Docker
docker-compose -f docker-compose.test.yml run --rm test

# Run with coverage
docker-compose -f docker-compose.test.yml run --rm test pytest --cov

# Interactive shell for debugging
docker-compose -f docker-compose.test.yml run --rm test bash
```

### CI/CD Pipeline

```yaml
# .github/workflows/test-trust-and-safety.yml
name: Trust & Safety Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      mongodb:
        image: mongo:7.0
        ports:
          - 27017:27017
      redis:
        image: redis:7-alpine
        ports:
          - 6379:6379

    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install -r backend/requirements.txt
          pip install pytest pytest-asyncio pytest-cov

      - name: Run unit tests
        run: pytest tests/ -m unit --cov=app/services

      - name: Run integration tests
        run: pytest tests/ -m integration

      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

---

## 7. Success Criteria

### Before Monitor-Only Deployment
- ✅ All Phase 1 unit tests passing (60 tests)
- ✅ Test coverage >80% on service layer
- ✅ No critical bugs in audit logging
- ✅ Feature flags validated

### Before Enforcement Mode
- ✅ All Phase 2 integration tests passing (23 tests)
- ✅ Test coverage >90% on T&S code
- ✅ 7 days of monitor-only telemetry collected
- ✅ False positive rate <0.1%
- ✅ E2E smoke tests passing (manual is OK)

### Production Readiness
- ✅ All tests passing in CI/CD
- ✅ Performance benchmarks met (p95 <200ms overhead)
- ✅ Error rates <0.01%
- ✅ Rollback plan tested
- ✅ Monitoring dashboards configured

---

## 8. Test Maintenance

### Weekly
- Review test failures in CI/CD
- Update mocks if external APIs change
- Add tests for new bugs found in production

### Monthly
- Review test coverage reports
- Identify gaps and add tests
- Refactor flaky tests
- Update test data (disposable domains list)

### Quarterly
- Performance benchmark tests
- Load testing T&S under high traffic
- Security audit of test mocking

---

## 9. Known Limitations

### What We're NOT Testing

1. **Real CAPTCHA solving**: Tests use mocked responses
   - **Manual testing required** for actual hCaptcha widget

2. **Real OpenAI Moderation API**: Tests use mocked responses
   - **Staging environment testing required** with real API calls

3. **TTL expiration**: 90-day TTL not tested in real-time
   - **Use freezegun to simulate time passage** in unit tests

4. **High load scenarios**: Tests don't simulate 1000s of requests
   - **Load testing separately** with tools like Locust

5. **Network failures**: Tests mock network errors but don't simulate real outages
   - **Chaos engineering** in staging environment

---

## 10. Next Steps

### Immediate (This Session)
1. Create `test_audit_log_service.py` with 15 unit tests
2. Create `test_email_validation_service.py` with 12 unit tests
3. Create `test_captcha_service.py` with 15 unit tests
4. Create `test_moderation_service.py` with 18 unit tests

**Total: 60 unit tests, ~13 hours of work**

### This Week
5. Create `test_trust_and_safety_auth.py` with 15 integration tests
6. Create `test_trust_and_safety_generation.py` with 8 integration tests
7. Run all tests in Docker
8. Fix any failures

**Total: 23 additional tests, ~7 hours of work**

### Next Week
9. Deploy to staging with monitor-only mode
10. Collect 7 days of telemetry
11. Analyze false positive rate
12. Create E2E tests if needed (4-7 tests)

**Total: ~10 hours including analysis**

---

## Appendix A: Test Markers

```python
# pytest.ini
[pytest]
markers =
    unit: Unit tests (fast, isolated)
    integration: Integration tests (database, API)
    e2e: End-to-end tests (full stack, slow)
    slow: Tests that take >5s to run
    requires_openai: Tests that need OpenAI API key
    requires_hcaptcha: Tests that need hCaptcha secret key
```

---

## Appendix B: Coverage Goals

| Component | Line Coverage | Branch Coverage |
|-----------|---------------|-----------------|
| audit_log_service.py | >95% | >90% |
| moderation_service.py | >90% | >85% |
| email_validation_service.py | >95% | >90% |
| captcha_service.py | >90% | >85% |
| auth.py (T&S sections) | >85% | >80% |
| generation.py (T&S sections) | >80% | >75% |

**Overall T&S Goal:** >90% line coverage, >85% branch coverage

---

**Document Status:** ✅ Ready for Implementation
**Review Required:** Technical Lead approval
**Est. Total Time:** ~30 hours (Phase 1+2+3)
**Timeline:** 2 weeks for comprehensive coverage
