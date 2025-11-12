# Test Execution Guide

## Test Suite Overview

### Backend Tests
- **Unit Tests:** `tests/test_magic_edit.py` - 16 test cases
- **E2E Tests:** `tests/test_e2e_magic_edit_billing.py` - 10 test cases
- **Integration Tests:** Various existing test files

### Frontend Tests
- **Component Tests:** `src/components/posts/MagicEditToolbar.test.tsx` - 30+ test cases

---

## Running Tests

### Backend Unit Tests

```bash
# Run all Magic Edit unit tests
docker-compose exec api pytest tests/test_magic_edit.py -v

# Run with coverage
docker-compose exec api pytest tests/test_magic_edit.py --cov=app.api.v1.posts --cov-report=html

# Run specific test class
docker-compose exec api pytest tests/test_magic_edit.py::TestMagicEditSecurity -v

# Run specific test
docker-compose exec api pytest tests/test_magic_edit.py::TestMagicEditSecurity::test_rejects_prompt_injection_in_selection -v
```

### Backend E2E Tests

```bash
# Install Playwright first (one-time)
docker-compose exec api pip install playwright pytest-playwright
docker-compose exec api playwright install chromium

# Run E2E tests
docker-compose exec api pytest tests/test_e2e_magic_edit_billing.py -v -m e2e

# Run specific E2E test class
docker-compose exec api pytest tests/test_e2e_magic_edit_billing.py::TestMagicEditE2E -v
```

### Frontend Unit Tests

```bash
cd frontend

# Run all tests
npm test

# Run Magic Edit tests only
npm test -- MagicEditToolbar

# Run with coverage
npm test -- --coverage

# Watch mode
npm test -- --watch
```

---

## Test Categories

### 🔒 Security Tests
**Purpose:** Verify prompt injection and XSS protection

```bash
# Backend security
docker-compose exec api pytest tests/test_magic_edit.py::TestMagicEditSecurity -v

# E2E security
docker-compose exec api pytest tests/test_e2e_magic_edit_billing.py::TestSecurityE2E -v
```

**Expected:** All security validations pass, malicious inputs blocked

---

### 💰 Billing Tests
**Purpose:** Verify quota enforcement and plan handling

```bash
# Quota tests
docker-compose exec api pytest tests/test_magic_edit.py::TestMagicEditQuota -v

# Billing E2E
docker-compose exec api pytest tests/test_e2e_magic_edit_billing.py::TestBillingFlowE2E -v
```

**Expected:** Unlimited plans work, quotas enforced correctly

---

### ✨ Magic Edit Tests
**Purpose:** Verify text generation and replacement

```bash
# Backend unit
docker-compose exec api pytest tests/test_magic_edit.py::TestMagicEditActions -v
docker-compose exec api pytest tests/test_magic_edit.py::TestMagicEditOffsets -v

# Frontend component
cd frontend && npm test -- MagicEditToolbar

# E2E flow
docker-compose exec api pytest tests/test_e2e_magic_edit_billing.py::TestMagicEditE2E -v
```

**Expected:** All actions work, offsets calculated correctly

---

## CI/CD Integration

### GitHub Actions Workflow

```yaml
name: Test Suite

on: [push, pull_request]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Build containers
        run: docker-compose build
      - name: Run unit tests
        run: docker-compose exec -T api pytest tests/ -v --cov
      - name: Upload coverage
        uses: codecov/codecov-action@v3

  frontend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Install dependencies
        run: cd frontend && npm ci
      - name: Run tests
        run: cd frontend && npm test -- --coverage
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

---

## Test Data Setup

### Database Fixtures

Tests use pytest fixtures for database setup:

```python
# In conftest.py
@pytest.fixture
async def test_user_with_subscription(db):
    user_id = ObjectId()
    await db.users.insert_one({
        "_id": user_id,
        "email": "test@example.com",
    })

    await db.subscriptions.insert_one({
        "user_id": user_id,
        "plan_type": "PRO",
        "status": "active",
        "posts_used": 5,
        "posts_limit": 50,
    })

    return user_id
```

### Mock API Responses

```typescript
// Frontend tests
const mockStreamResponse = new ReadableStream({
  start(controller) {
    controller.enqueue(new TextEncoder().encode('data: {"type":"chunk","content":"Text"}\n\n'));
    controller.close();
  }
});
```

---

## Coverage Goals

### Current Coverage
- Backend: ~65%
- Frontend: ~70%

### Target Coverage
- Backend: 80%+
- Frontend: 80%+
- Critical paths: 100%

### Critical Paths (Must be 100%)
1. Security validation (prompt injection)
2. Quota enforcement
3. Payment webhooks
4. Magic Edit apply/accept

---

## Debugging Failed Tests

### View Full Error Output

```bash
# Backend - show full traceback
docker-compose exec api pytest tests/test_magic_edit.py -v --tb=long

# Frontend - verbose mode
cd frontend && npm test -- --verbose
```

### Run Single Test in Debug Mode

```bash
# Backend with pdb
docker-compose exec api pytest tests/test_magic_edit.py::TestName::test_name -v -s --pdb

# Frontend with console logs
cd frontend && npm test -- --no-coverage MagicEditToolbar
```

### Check Test Logs

```bash
# Backend API logs
docker-compose logs api -f

# Test output
docker-compose exec api cat /tmp/pytest.log
```

---

## Performance Testing

### Load Tests

```bash
# Install locust
pip install locust

# Run load test
locust -f tests/load/test_magic_edit_load.py --host=http://localhost:8000
```

### Performance Benchmarks

- Magic Edit generation: < 3 seconds (gpt-4o-mini)
- Apply edit: < 200ms
- Billing usage check: < 100ms
- Frontend render: < 50ms

---

## Test Maintenance

### Adding New Tests

1. **For new endpoints:** Add to `test_magic_edit.py`
2. **For new flows:** Add to `test_e2e_magic_edit_billing.py`
3. **For new components:** Create `Component.test.tsx`

### Updating Tests After Changes

```bash
# Check which tests might be affected
git diff app/api/v1/posts.py

# Run related tests
docker-compose exec api pytest tests/test_magic_edit.py -v

# Update snapshots if needed
cd frontend && npm test -- -u
```

---

## Common Issues

### Issue: "No module named 'playwright'"
**Solution:** Install playwright in Docker container
```bash
docker-compose exec api pip install playwright pytest-playwright
docker-compose exec api playwright install chromium
```

### Issue: Frontend tests fail with "fetch is not defined"
**Solution:** Already mocked in test file, verify vitest config

### Issue: E2E tests timeout
**Solution:** Increase timeout in playwright config
```python
# In test
await page.wait_for_selector('selector', timeout=10000)
```

### Issue: Database state pollution between tests
**Solution:** Use pytest fixtures with cleanup
```python
@pytest.fixture
async def clean_db(db):
    yield
    await db.posts.delete_many({})
    await db.subscriptions.delete_many({})
```

---

## Pre-Deployment Checklist

- [ ] All unit tests pass
- [ ] All E2E tests pass
- [ ] Coverage > 80%
- [ ] No skipped critical tests
- [ ] Manual smoke tests completed
- [ ] Security tests all green
- [ ] Performance benchmarks met
- [ ] No console errors in browser tests
- [ ] No database migrations needed

---

## Continuous Improvement

### Weekly Review
- Check flaky tests
- Update outdated fixtures
- Add tests for bug fixes
- Review coverage reports

### Monthly Audit
- Remove obsolete tests
- Refactor test utilities
- Update documentation
- Optimize slow tests
