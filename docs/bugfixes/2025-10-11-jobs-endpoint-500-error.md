# Bug Fix: Jobs Endpoint 500 Error

**Date**: October 11, 2025
**Severity**: Critical (blocking page loads)
**Status**: ✅ Fixed

---

## Problem

When loading the project detail page, the frontend was receiving **500 Internal Server Error** responses from the jobs endpoint, causing the page to fail loading.

### Error Messages

**Frontend Console**:
```
GET http://localhost:8000/api/v1/jobs/?project_id=68e9116a13c25ae6fc42a794&status=PENDING
net::ERR_FAILED 500 (Internal Server Error)

Access to XMLHttpRequest at 'http://localhost:8000/api/v1/jobs/...' from origin
'http://localhost:3000' has been blocked by CORS policy
```

**Backend Logs**:
```python
AttributeError: 'str' object has no attribute 'HTTP_400_BAD_REQUEST'
  File "/app/app/api/v1/jobs.py", line 108, in get_jobs
    status_code=status.HTTP_400_BAD_REQUEST,
                ^^^^^^^^^^^^^^^^^^^^^^^^^^^
```

---

## Root Cause

**Variable name shadowing** in `backend/app/api/v1/jobs.py`

The function parameter `status` (line 74) was shadowing the imported FastAPI `status` module:

```python
from fastapi import status  # ← Module import

@router.get("/")
async def get_jobs(
    project_id: str,
    status: str = Query(None, ...),  # ← Parameter shadows the module!
    ...
):
    # When trying to use status.HTTP_400_BAD_REQUEST...
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,  # ← Tries to access attribute on string!
        ...
    )
```

Python was treating `status` as the string parameter instead of the imported module, causing an `AttributeError` when trying to access `HTTP_400_BAD_REQUEST`.

---

## Solution

**Renamed the parameter** from `status` to `job_status` to avoid shadowing:

### Before (❌ Broken)
```python
async def get_jobs(
    project_id: str = Query(...),
    status: str = Query(None, ...),  # Shadows module
    current_user: dict = Depends(get_current_user)
):
    if status:  # String parameter
        if status not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,  # ❌ AttributeError!
                ...
            )
        query["status"] = status
```

### After (✅ Fixed)
```python
async def get_jobs(
    project_id: str = Query(...),
    job_status: str = Query(None, ...),  # No shadowing
    current_user: dict = Depends(get_current_user)
):
    if job_status:  # String parameter
        if job_status not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,  # ✅ Uses module
                ...
            )
        query["status"] = job_status
```

---

## Impact

### Before Fix
- ❌ Project detail page failed to load
- ❌ 500 Internal Server Error on jobs endpoint
- ❌ CORS errors due to failed requests
- ❌ Users couldn't view project details or check active jobs

### After Fix
- ✅ Project detail page loads successfully
- ✅ Jobs endpoint returns proper responses (200 OK or valid errors)
- ✅ Active job restoration works on page refresh
- ✅ Users can see if posts are currently generating

---

## Files Modified

1. **backend/app/api/v1/jobs.py**
   - Lines 71-110: Renamed `status` parameter to `job_status`
   - Updated all references to use `job_status` for query parameter
   - Preserved `status` module import for HTTP status codes

2. **frontend/src/services/jobService.ts** (earlier fix)
   - Added `/api/v1/` prefix to job endpoints
   - Fixed: `/jobs/` → `/api/v1/jobs/`

---

## Testing

### Manual Testing
1. ✅ Navigate to project detail page: `http://localhost:3000/projects/{id}`
2. ✅ Verify no 500 errors in browser console
3. ✅ Check network tab shows successful 200 responses for jobs endpoint
4. ✅ Confirm page loads with sources, posts, and job status

### API Testing
```bash
# Test jobs endpoint with status filter
curl http://localhost:8000/api/v1/jobs/?project_id=68e9116a13c25ae6fc42a794&status=PENDING \
  -H "Authorization: Bearer {token}"

# Expected: 200 OK with empty array or jobs list
# NOT: 500 Internal Server Error
```

---

## Prevention

### Code Review Checklist
- [ ] Check for parameter names that shadow module imports
- [ ] Use descriptive parameter names (`job_status` vs `status`)
- [ ] Run Python linters that detect shadowing (pylint, flake8)

### Common Shadowing Patterns to Avoid
```python
# ❌ DON'T: Shadow common imports
from datetime import datetime
def process(datetime: str):  # Shadows datetime module
    ...

from typing import List
def get_items(list: List[str]):  # Shadows list builtin
    ...

# ✅ DO: Use descriptive names
def process(datetime_str: str):
    ...

def get_items(item_list: List[str]):
    ...
```

---

## Related Issues

- **Frontend**: Jobs endpoint was also missing `/api/v1/` prefix (fixed separately)
- **Active Job Restoration**: Feature now works properly after both fixes

---

## Lessons Learned

1. **Variable Shadowing**: Be careful with parameter names that match module imports
2. **Error Messages**: AttributeError on module access often indicates shadowing
3. **Integration Testing**: Need tests that call endpoints with query parameters
4. **Type Hints**: Even with type hints, Python allows shadowing at runtime

---

**Fixed by**: GitHub Copilot
**Verified by**: Manual testing on project detail page
**Deployed**: Backend container restarted with fix
