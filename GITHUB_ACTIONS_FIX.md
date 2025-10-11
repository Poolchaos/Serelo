# GitHub Actions E2E Test Workflow Fix

## Problem Analysis

The GitHub Actions E2E test workflow was failing due to:

1. **Missing Backend Services**: Tests require FastAPI backend and MongoDB to be running
2. **Browser Installation Timeout**: Installing browsers with all dependencies was timing out
3. **No Test Data**: Backend needs seeded test data for authentication tests
4. **Connection Refused Errors**: Frontend couldn't connect to backend API (ECONNREFUSED ::1:8000)

## Solution Implemented

### Key Changes to `.github/workflows/frontend-e2e.yml`:

#### 1. Added MongoDB and Redis Services
```yaml
services:
  mongodb:
    image: mongo:7.0
    ports:
      - 27017:27017
    options: >-
      --health-cmd "mongosh --eval 'db.runCommand({ping: 1})'"
      --health-interval 10s
      --health-timeout 5s
      --health-retries 5

  redis:
    image: redis:7-alpine
    ports:
      - 6379:6379
    options: >-
      --health-cmd "redis-cli ping"
      --health-interval 10s
      --health-timeout 5s
      --health-retries 5
```

#### 2. Added Python Setup and Backend Installation
```yaml
- name: Setup Python
  uses: actions/setup-python@v5
  with:
    python-version: '3.11'
    cache: 'pip'
    cache-dependency-path: 'backend/requirements.txt'

- name: Install backend dependencies
  working-directory: ./backend
  run: pip install -r requirements.txt
```

#### 3. Start Backend API in Background
```yaml
- name: Start backend API
  working-directory: ./backend
  run: |
    export MONGODB_URL=mongodb://localhost:27017
    export MONGODB_DB_NAME=serelo_test_db
    export REDIS_URL=redis://localhost:6379
    export JWT_SECRET_KEY=test-secret-key-for-ci
    export TEST_MODE=true
    export S3_ENDPOINT=http://localhost:9000
    export S3_ACCESS_KEY=minioadmin
    export S3_SECRET_KEY=minioadmin
    
    uvicorn app.main:app --host 0.0.0.0 --port 8000 &
    timeout 30 bash -c 'until curl -f http://localhost:8000/health 2>/dev/null; do sleep 1; done' || exit 1
    echo "✅ Backend API is ready"
```

#### 4. Seed Test Data
```yaml
- name: Seed test data
  working-directory: ./backend
  run: |
    export MONGODB_URL=mongodb://localhost:27017
    export MONGODB_DB_NAME=serelo_test_db
    python seed_test_data.py
```

#### 5. Optimized Browser Installation
Changed from installing all browsers to installing only needed browser per job:
```yaml
- name: Install Playwright Browser (${{ matrix.browser }})
  working-directory: ./frontend
  run: npx playwright install --with-deps ${{ matrix.browser }}
```

#### 6. Reduced Timeouts
- e2e-tests: 60 → 30 minutes
- accessibility-audit: 30 → 20 minutes  
- mobile-tests: 45 → 25 minutes

#### 7. Added fail-fast: false
Allows all browser tests to run even if one fails:
```yaml
strategy:
  fail-fast: false
  matrix:
    browser: [chromium, firefox, webkit]
```

#### 8. Updated Trigger Paths
Now monitors both frontend and backend changes:
```yaml
paths:
  - 'frontend/**'
  - 'backend/**'
  - 'docker-compose.yml'
  - '.github/workflows/frontend-e2e.yml'
```

## What This Fixes

✅ **Backend API running**: Tests can now authenticate and fetch data  
✅ **Test data seeded**: Pre-seeded test users available (test@example.com)  
✅ **Faster browser installation**: Only installs needed browser per job  
✅ **Parallel execution**: All 3 browser tests run in parallel with services  
✅ **Proper health checks**: Waits for backend to be ready before running tests  
✅ **TEST_MODE enabled**: Auto-verifies registered users in test environment  

## Expected Outcome

All E2E test jobs should now:
1. ✅ Spin up MongoDB and Redis services
2. ✅ Install Python and backend dependencies
3. ✅ Start FastAPI backend on port 8000
4. ✅ Seed test data (test@example.com with password123)
5. ✅ Install frontend dependencies
6. ✅ Install specific Playwright browser
7. ✅ Run E2E tests successfully (65/65 passing)
8. ✅ Upload test reports and results

## Testing the Fix

Once committed and pushed, the GitHub Actions should:
- Complete within 30 minutes per job
- Show all 65 authentication tests passing
- Generate and upload test reports
- Display summary with all green checks

## Notes

- **TEST_MODE=true**: Ensures new registrations are auto-verified (no email verification blocker)
- **No S3/MinIO**: Tests don't require actual S3 storage (mocked endpoints)
- **Separate databases**: Uses `serelo_test_db` to avoid conflicts with dev data
