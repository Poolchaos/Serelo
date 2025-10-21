# Implementation Plan: Backend Unit Test Coverage Improvement

**Gap ID:** GAP-T02
**Priority:** MEDIUM
**Category:** Testing & Quality Assurance
**Estimated Effort:** 3 weeks
**Dependencies:** None

---

## Overview

**Problem:** The backend codebase has some unit tests (`pytest`), but the coverage is unknown and likely inconsistent. Key areas such as business logic in services, complex data models, and error handling paths are probably not well-tested.

**Risk Level:** MEDIUM
- **Regressions:** Changes in one area can unknowingly break another.
- **Code Quality:** Untested code is often harder to maintain and reason about.
- **Security:** Edge cases in authentication, authorization, and data validation may be missed.

**Current State:**
- **Framework:** `pytest` is used.
- **Coverage:** Unknown. No coverage measurement is configured.
- **CI/CD:** Tests run, but without coverage checks, so there's no quality gate.

**Target State:**
- **Coverage Measurement:** `pytest-cov` installed and configured.
- **Test Coverage:** Achieve and maintain >85% unit test coverage.
- **CI/CD:** Fail PRs that decrease overall test coverage.

---

## Implementation Plan

### Phase 1: Setup Coverage Reporting (Day 1, 4 hours)

**Step 1.1: Install `pytest-cov`**

Add `pytest-cov` to the `[tool.poetry.group.dev.dependencies]` section of `backend/pyproject.toml`.

```toml
[tool.poetry.group.dev.dependencies]
pytest = "^7.4.0"
pytest-asyncio = "^0.21.0"
# ... other dev dependencies
pytest-cov = "^4.1.0"
```

Then install it:
```powershell
cd d:\Workspace\Artemis-Innovations\serelo\backend
poetry install
```

**Step 1.2: Configure `pytest.ini`**

Update `pytest.ini` to configure the coverage report.

```ini
[pytest]
testpaths = tests
python_files = tests/*.py tests/**/*.py
addopts =
    --cov=app
    --cov-report=term-missing
    --cov-report=html
    --cov-fail-under=85
norecursedirs = .venv
```
- `--cov=app`: Measure coverage for the `app` directory.
- `--cov-report=term-missing`: Show missing lines in the terminal.
- `--cov-report=html`: Generate a detailed HTML report in `htmlcov/`.
- `--cov-fail-under=85`: Fail the test suite if coverage is below 85%. (We'll start with a lower value and increase it).

**Step 1.3: Initial Coverage Run**

First, set `--cov-fail-under=0` to get a baseline without failing the build.

```powershell
cd d:\Workspace\Artemis-Innovations\serelo\backend
pytest
```

This will generate the first coverage report in `htmlcov/`. Analyze this report to identify the most critical untested areas.

---

### Phase 2: Improve Core Services Coverage (Day 2-7)

**Goal:** Focus on the most critical business logic first.

**Step 2.1: Test User Service**

Create `backend/tests/services/test_user_service.py`.

```python
import pytest
from app.services.user_service import UserService
from app.models.user import UserCreate

@pytest.mark.asyncio
async def test_create_user(db_session):
    user_service = UserService(db_session)
    user_in = UserCreate(email="test@example.com", password="password123")
    user = await user_service.create_user(user_in)

    assert user.email == "test@example.com"
    assert user.hashed_password != "password123"

    # Test for duplicate user
    with pytest.raises(ValueError):
        await user_service.create_user(user_in)

@pytest.mark.asyncio
async def test_get_user_by_email(db_session):
    user_service = UserService(db_session)
    user_in = UserCreate(email="getuser@example.com", password="password123")
    await user_service.create_user(user_in)

    user = await user_service.get_user_by_email("getuser@example.com")
    assert user is not None
    assert user.email == "getuser@example.com"

    non_existent_user = await user_service.get_user_by_email("nouser@example.com")
    assert non_existent_user is None
```

**Step 2.2: Test Post Generation Service**

Create `backend/tests/services/test_post_generator_service.py`.

```python
import pytest
from unittest.mock import AsyncMock, patch
from app.services.post_generator_service import PostGeneratorService

@pytest.mark.asyncio
async def test_generate_posts_from_source(db_session):
    # Mock the AI service
    with patch('app.services.ai_service.generate_posts_from_text', new_callable=AsyncMock) as mock_ai_generate:
        mock_ai_generate.return_value = [{"title": "Mock Post", "content": "This is a mock post."}]

        post_generator = PostGeneratorService(db_session)

        # Assume a source document exists
        source_id = "some_source_id"
        user_id = "some_user_id"

        # This requires setting up a mock source in the db
        # ...

        # generated_posts = await post_generator.generate_from_source(source_id, user_id)

        # assert len(generated_posts) == 1
        # assert generated_posts[0].title == "Mock Post"
        # mock_ai_generate.assert_called_once()
        pass # Placeholder for full implementation
```

**Step 2.3: Test Authentication Logic**

Create `backend/tests/core/test_auth.py`.

```python
from datetime import timedelta
from app.core.auth import create_access_token, verify_token
from app.core.security import verify_password, get_password_hash

def test_password_hashing():
    password = "mypassword"
    hashed_password = get_password_hash(password)
    assert verify_password(password, hashed_password)
    assert not verify_password("wrongpassword", hashed_password)

def test_jwt_token_creation_and_verification():
    token_data = {"sub": "test@example.com"}
    access_token = create_access_token(data=token_data, expires_delta=timedelta(minutes=15))

    payload = verify_token(access_token)
    assert payload is not None
    assert payload.get("sub") == "test@example.com"

    # Test expired token
    # ...
```

---

### Phase 3: CI/CD Integration with Coverage Check (Day 8)

**Step 3.1: Update GitHub Actions Workflow**

Modify `.github/workflows/backend-ci.yml` to fail on low coverage.

```yaml
name: Backend CI

on:
  push:
    branches: [ main ]
    paths:
      - 'backend/**'
  pull_request:
    branches: [ main ]
    paths:
      - 'backend/**'

jobs:
  test:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: ./backend

    steps:
    - uses: actions/checkout@v3

    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'

    - name: Install Poetry
      run: pip install poetry

    - name: Install dependencies
      run: poetry install

    - name: Run Tests with Coverage
      run: poetry run pytest --cov=app --cov-fail-under=85 # Enforce coverage
```

**Step 3.2: Gradually Increase Coverage Target**
1.  **Start:** Set `--cov-fail-under=50` in `pytest.ini`.
2.  **Sprint 1:** Increase to `65`.
3.  **Sprint 2:** Increase to `75`.
4.  **Sprint 3:** Increase to `85`.

This gradual approach prevents the build from being blocked for a long time while allowing the team to incrementally improve coverage.

---

### Phase 4: Documentation & Best Practices (Day 9-10)

**Step 4.1: Create Backend Testing Guide**

Create `docs/guides/BACKEND_TESTING_GUIDE.md`.

```markdown
# Backend Testing Guide

This guide provides best practices for writing unit and integration tests for the backend using `pytest`.

## Running Tests

- **Run all tests:** `poetry run pytest`
- **Run tests with coverage:** `poetry run pytest --cov=app`
- **View HTML coverage report:** Open `htmlcov/index.html` in your browser after running tests.

## Writing Tests

### Test Structure
Tests for `app/services/my_service.py` should be located in `tests/services/test_my_service.py`.

### Database Fixtures
Use the `db_session` fixture for tests that require database access. This fixture sets up and tears down a test database for you.

```python
import pytest

@pytest.mark.asyncio
async def test_something_with_db(db_session):
    # db_session is a mock or test database session
    result = await db_session.execute(...)
    assert result
```

### Mocking External Services
Use `unittest.mock.patch` to mock external services like the AI service or payment gateways.

```python
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_with_mocked_service():
    with patch('app.services.external.api_call', new_callable=AsyncMock) as mock_api:
        mock_api.return_value = {"status": "success"}
        # ... your test logic
```

### Coverage Goal
All new code submitted for pull requests must be accompanied by tests and must not lower the overall test coverage. The target coverage is **85%**.
```

---

## Verification Checklist

- [ ] `pytest-cov` is installed and configured.
- [ ] `pytest.ini` is updated with coverage settings.
- [ ] An initial coverage report has been generated and analyzed.
- [ ] Unit tests for `UserService` have been added/improved.
- [ ] Unit tests for `PostGeneratorService` have been added/improved.
- [ ] Unit tests for `auth` functions have been added/improved.
- [ ] CI pipeline fails if coverage drops below the configured threshold.
- [ ] `BACKEND_TESTING_GUIDE.md` is created.

---

## Success Criteria

1. ✅ `poetry run pytest --cov=app` runs successfully.
2. ✅ The CI build fails when a PR reduces test coverage below the target.
3. ✅ Test coverage for `app/services` and `app/core` is above 80%.
4. ✅ The team has a clear guide on how to write effective backend tests.

---

**Status:** � In Progress
**Assigned To:** Backend Team
**Started:** 2025-10-21
**Completed:** [DATE]
**Verified By:** [TBD]
