# Implementation Plan 59: API Request Size Limits

**Target Gap:** GAP-S10
**Priority:** MEDIUM - Security
**Estimated Effort:** 1 day
**Owner:** Backend Engineer

## Overview

Configure global request size limits to prevent DoS attacks via large payloads.

## Objectives

1. Set maximum request body size (10MB)
2. Set maximum file upload size (20MB per file, 100MB total)
3. Implement middleware to check content-length
4. Return proper 413 Payload Too Large errors
5. Configure limits per endpoint type

## Current State

**Problems:**
- ❌ No global request size limits
- ⚠️ File upload has 20MB limit (per source), but no total limit
- ❌ JSON payloads could be gigabytes
- ❌ Vulnerable to DoS via memory exhaustion

## Implementation

### Middleware Approach

**File:** `backend/app/middleware/request_size.py`

```python
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware

class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Enforce request size limits to prevent DoS."""

    def __init__(self, app, max_size: int = 10_000_000):  # 10MB default
        super().__init__(app)
        self.max_size = max_size

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")

        if content_length:
            try:
                content_length = int(content_length)
            except ValueError:
                raise HTTPException(400, "Invalid Content-Length header")

            if content_length > self.max_size:
                raise HTTPException(
                    413,
                    detail={
                        "error": "Request payload too large",
                        "max_size": self.max_size,
                        "received_size": content_length
                    }
                )

        response = await call_next(request)
        return response
```

**File:** `backend/app/main.py`

```python
from app.middleware.request_size import RequestSizeLimitMiddleware

app = FastAPI(title="Serelo API")

# Add request size limit middleware (10MB)
app.add_middleware(RequestSizeLimitMiddleware, max_size=10_000_000)
```

### Per-Endpoint Limits

**File:** `backend/app/dependencies/validation.py`

```python
from fastapi import Request, HTTPException

async def check_request_size(request: Request, max_size: int):
    """Dependency to check request size per endpoint."""
    content_length = request.headers.get("content-length")

    if content_length and int(content_length) > max_size:
        raise HTTPException(
            413,
            detail=f"Request too large. Maximum: {max_size} bytes"
        )
```

**Usage in routes:**

```python
from app.dependencies.validation import check_request_size

@router.post("/sources/upload")
async def upload_source(
    file: UploadFile,
    _: None = Depends(lambda req: check_request_size(req, max_size=20_000_000))  # 20MB
):
    """Upload source file (20MB limit)."""
    # ... upload logic
```

### File Upload Limits

**File:** `backend/app/routers/sources.py`

```python
from fastapi import UploadFile, File, HTTPException

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB per file
MAX_TOTAL_SIZE = 100 * 1024 * 1024  # 100MB total per request

@router.post("/bulk-upload")
async def bulk_upload_sources(
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_user)
):
    """Upload multiple source files."""

    # Check total size
    total_size = sum(file.size for file in files if file.size)

    if total_size > MAX_TOTAL_SIZE:
        raise HTTPException(
            413,
            detail=f"Total upload size exceeds limit. Maximum: {MAX_TOTAL_SIZE / 1024 / 1024}MB"
        )

    # Check individual file sizes
    for file in files:
        if file.size and file.size > MAX_FILE_SIZE:
            raise HTTPException(
                413,
                detail=f"File '{file.filename}' exceeds limit. Maximum: {MAX_FILE_SIZE / 1024 / 1024}MB"
            )

    # Process uploads
    # ...
```

### Nginx Configuration (Production)

**File:** `nginx/nginx.conf`

```nginx
http {
    # Global limit
    client_max_body_size 10m;

    server {
        listen 443 ssl;
        server_name api.serelo.com;

        # Specific endpoint overrides
        location /sources/upload {
            client_max_body_size 20m;
        }

        location /sources/bulk-upload {
            client_max_body_size 100m;
        }

        location / {
            proxy_pass http://api:8000;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }
    }
}
```

### Environment Configuration

**File:** `backend/app/core/config.py`

```python
class Settings(BaseSettings):
    # ... existing settings

    # Request size limits
    MAX_REQUEST_SIZE: int = 10_000_000  # 10MB (general API calls)
    MAX_FILE_UPLOAD_SIZE: int = 20_000_000  # 20MB per file
    MAX_BULK_UPLOAD_SIZE: int = 100_000_000  # 100MB total

    class Config:
        env_file = ".env"

settings = Settings()
```

**Update middleware:**

```python
from app.core.config import settings

app.add_middleware(
    RequestSizeLimitMiddleware,
    max_size=settings.MAX_REQUEST_SIZE
)
```

### Error Response Format

```json
{
  "detail": {
    "error": "Request payload too large",
    "max_size": 10000000,
    "received_size": 15000000,
    "max_size_human": "10.0 MB",
    "received_size_human": "15.0 MB"
  }
}
```

### Frontend Handling

**File:** `frontend/src/utils/fileUpload.ts`

```typescript
const MAX_FILE_SIZE = 20 * 1024 * 1024; // 20MB
const MAX_TOTAL_SIZE = 100 * 1024 * 1024; // 100MB

export function validateFileSize(file: File): string | null {
  if (file.size > MAX_FILE_SIZE) {
    return `File "${file.name}" is too large. Maximum size: 20 MB`;
  }
  return null;
}

export function validateTotalSize(files: File[]): string | null {
  const totalSize = files.reduce((sum, f) => sum + f.size, 0);

  if (totalSize > MAX_TOTAL_SIZE) {
    return `Total upload size exceeds 100 MB limit`;
  }
  return null;
}

// Usage in upload component
function handleFileSelect(files: File[]) {
  // Validate before upload
  for (const file of files) {
    const error = validateFileSize(file);
    if (error) {
      toast.error(error);
      return;
    }
  }

  const totalError = validateTotalSize(files);
  if (totalError) {
    toast.error(totalError);
    return;
  }

  // Proceed with upload
  uploadFiles(files);
}
```

## Configuration Summary

| Endpoint | Limit | Reason |
|----------|-------|--------|
| General API | 10 MB | JSON payloads (posts, projects, etc.) |
| File upload (single) | 20 MB | PDF/DOCX/TXT source files |
| Bulk upload | 100 MB | Multiple files at once |
| Image upload | 5 MB | User avatars, post images |

## Testing

### Manual Tests

1. **Test general limit:**
   ```bash
   # Send 15MB JSON payload (should fail)
   dd if=/dev/zero bs=1M count=15 | curl -X POST \
     -H "Content-Type: application/json" \
     --data-binary @- \
     http://localhost:8000/posts
   ```

2. **Test file upload limit:**
   ```bash
   # Upload 25MB file (should fail)
   dd if=/dev/zero of=large.pdf bs=1M count=25
   curl -F "file=@large.pdf" http://localhost:8000/sources/upload
   ```

3. **Test bulk upload limit:**
   ```bash
   # Upload 5x 25MB files = 125MB (should fail)
   curl -F "files=@file1.pdf" -F "files=@file2.pdf" ... \
     http://localhost:8000/sources/bulk-upload
   ```

### Automated Tests

**File:** `backend/tests/test_request_limits.py`

```python
import pytest
from fastapi.testclient import TestClient

def test_request_too_large(client: TestClient):
    """Test that large requests are rejected."""
    # Create 15MB payload
    large_payload = {"data": "x" * 15_000_000}

    response = client.post("/posts", json=large_payload)

    assert response.status_code == 413
    assert "too large" in response.json()["detail"]["error"].lower()

def test_file_upload_too_large(client: TestClient):
    """Test file upload size limit."""
    # Create 25MB file
    large_file = b"x" * 25_000_000

    response = client.post(
        "/sources/upload",
        files={"file": ("large.pdf", large_file, "application/pdf")}
    )

    assert response.status_code == 413
```

### Validation Checklist

- [ ] Global 10MB limit enforced
- [ ] File upload 20MB limit enforced
- [ ] Bulk upload 100MB limit enforced
- [ ] Proper 413 errors returned
- [ ] Nginx limits configured
- [ ] Frontend validates before upload

## Rollout

**Phase 1:** Backend middleware (2 hours)
- Implement RequestSizeLimitMiddleware
- Add to FastAPI app

**Phase 2:** Per-endpoint limits (2 hours)
- Configure file upload limits
- Add validation dependencies

**Phase 3:** Nginx configuration (1 hour)
- Update nginx.conf
- Deploy to staging

**Phase 4:** Frontend validation (2 hours)
- Add client-side size checks
- Improve error messages

**Phase 5:** Testing & Monitoring (2 hours)
- Run automated tests
- Monitor 413 errors in production

## Success Criteria

- ✅ Large requests rejected with 413
- ✅ No memory exhaustion from large payloads
- ✅ Proper error messages displayed
- ✅ Frontend validates before upload
- ✅ Nginx enforces limits

## Dependencies

None (uses built-in FastAPI/Starlette features)

## Future Enhancements

1. Dynamic limits based on user tier (Pro users get higher limits)
2. Streaming upload for large files (chunked)
3. Resume upload for interrupted transfers
4. Compression before upload (gzip)
