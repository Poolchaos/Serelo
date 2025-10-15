# Trust & Safety Test Fixes Required

## Test Run Results Summary
- **100 tests collected**
- **28 tests PASSED** (Audit Log Service core tests)
- **50 tests FAILED** (API mismatches, return type issues)
- **22 tests ERROR** (Missing OPENAI_API_KEY, fixture issues)

## Critical Issues Found

### 1. EmailValidationResult is a Dataclass, Not a Dict ❌
**Problem**: Tests use dictionary access `result["is_valid"]` but service returns dataclass
**Affected Tests**: 24 email validation tests
**Fix**: Change from `result["field"]` to `result.field`

```python
# ❌ WRONG
assert result["is_valid"] is True
assert result["is_disposable"] is False

# ✅ CORRECT
assert result.is_valid is True
assert result.is_disposable is False
```

### 2. CaptchaService Parameter Name Mismatch ❌
**Problem**: Tests use `remote_ip` but actual parameter is `user_ip`
**Affected Tests**: 24 CAPTCHA tests
**Fix**: Change parameter name in all test calls

```python
# ❌ WRONG
result = await captcha_service.verify_captcha(
    token="test_token",
    remote_ip="192.168.1.1"
)

# ✅ CORRECT
result = await captcha_service.verify_captcha(
    token="test_token",
    user_ip="192.168.1.1"
)
```

### 3. ModerationService Requires OPENAI_API_KEY ❌
**Problem**: Service initialization fails without API key, even in tests
**Affected Tests**: 26 moderation tests
**Fix**: Mock the API key in fixtures

```python
# ✅ CORRECT - Add to conftest.py or test fixtures
@pytest.fixture
def mock_openai_key(monkeypatch):
    """Mock OPENAI_API_KEY for tests"""
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-key-12345")

# Then use in test fixtures
@pytest.fixture
async def moderation_service(mock_openai_key):
    return ModerationService()
```

### 4. Audit Log Service get_database Mock Issue ❌
**Problem**: Tests try to mock `audit_log_service.get_database` but it doesn't exist there
**Affected Tests**: 2 singleton tests
**Fix**: Mock from correct module `app.db.mongodb.get_database`

```python
# ❌ WRONG
@patch("app.services.audit_log_service.get_database")

# ✅ CORRECT
@patch("app.db.mongodb.get_database")
```

## Systematic Fix Plan

### Phase 1: Fix Email Validation Tests (24 tests)
File: `tests/test_email_validation_service.py`

**Changes Required**:
1. Replace all `result["is_valid"]` with `result.is_valid`
2. Replace all `result["is_disposable"]` with `result.is_disposable`
3. Replace all `result["should_block"]` with `result.should_block`
4. Replace all `result["domain"]` with `result.domain`
5. Replace all `"field" in result` with `hasattr(result, "field")`

**Example Fix**:
```python
# Line ~79
# OLD: assert result["is_valid"] is True
# NEW: assert result.is_valid is True

# Line ~96
# OLD: assert result["is_valid"] is False
# NEW: assert result.is_valid is False

# Line ~119
# OLD: assert result["is_disposable"] is True
# NEW: assert result.is_disposable is True
```

### Phase 2: Fix CAPTCHA Tests (24 tests)
File: `tests/test_captcha_service.py`

**Changes Required**:
1. Replace all `remote_ip=` with `user_ip=` in verify_captcha() calls
2. Verify all tests have correct parameter name

**Example Fix**:
```python
# Line ~103, ~122, ~141, ~169, ~191, etc.
# OLD: remote_ip="192.168.1.1"
# NEW: user_ip="192.168.1.1"
```

### Phase 3: Fix Moderation Tests (26 tests)
File: `tests/test_moderation_service.py`

**Changes Required**:
1. Add `mock_openai_key` fixture to conftest.py
2. Update all moderation service fixtures to use the mock
3. Ensure OPENAI_API_KEY is set before service initialization

**Example Fix**:
```python
# In conftest.py - ADD NEW FIXTURE
@pytest.fixture(autouse=True)
def mock_openai_key_for_moderation(monkeypatch):
    """Auto-mock OPENAI_API_KEY for all tests"""
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-mock-key-12345")
    yield

# In test_moderation_service.py
# Lines 39-45: Update fixture
@pytest.fixture
async def moderation_service(mock_test_db, mock_openai):
    """Fixture for ModerationService with mocked OpenAI"""
    return ModerationService()  # Now safe because key is mocked
```

### Phase 4: Fix Audit Log Tests (2 tests)
File: `tests/test_audit_log_service.py`

**Changes Required**:
1. Fix import path in @patch decorators
2. Change from `audit_log_service.get_database` to `app.db.mongodb.get_database`

**Example Fix**:
```python
# Lines with singleton tests (~line 339, 349)
# OLD: @patch("app.services.audit_log_service.get_database")
# NEW: @patch("app.db.mongodb.get_database")
```

## Expected Results After Fixes

### Test Coverage Goals
- ✅ **Audit Log Service**: 26/26 tests passing (100%)
- ✅ **Email Validation Service**: 24/24 tests passing (100%)
- ✅ **CAPTCHA Service**: 24/24 tests passing (100%)
- ✅ **Moderation Service**: 26/26 tests passing (100%)

### Total Phase 1 Results
- **100 tests** → **100 PASSED** ✅
- **0 failures**
- **0 errors**
- **>80% service-level code coverage**

## Next Steps
1. Apply fixes systematically (one file at a time)
2. Run tests after each file fix to validate
3. Commit fixes with message: "fix(tests): correct T&S test API signatures and mocks"
4. Proceed to Phase 2 integration tests

## Additional Notes

### Why These Errors Occurred
1. **Dataclass vs Dict**: Created tests before examining actual service return types
2. **Parameter Names**: Inconsistency between planned API and actual implementation
3. **Mock Setup**: Didn't anticipate OpenAI client initialization check in `__init__`

### Prevention for Phase 2
1. ✅ Read actual service implementation before writing tests
2. ✅ Use existing test patterns from `test_auth.py` as template
3. ✅ Ensure all fixtures properly mock external dependencies
4. ✅ Run tests incrementally (after each test class)
