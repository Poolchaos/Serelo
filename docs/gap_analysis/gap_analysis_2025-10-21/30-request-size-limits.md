# Implementation Plan: Request Size Limits

**Gap ID:** GAP-S10
**Priority:** MEDIUM (Security)
**Category:** Security & Performance
**Estimated Effort:** 1 day
**Dependencies:** None

---

## Overview

**Problem:** No limits on request body sizes, allowing attackers to:
- Upload extremely large files (DoS attack)
- Overwhelm server memory
- Exhaust disk space
- Slow down API for all users
- Cause database overload with huge documents

**Risk Level:** MEDIUM
- **DoS Attack:** Single user can crash the service
- **Resource Exhaustion:** Memory/disk space filled
- **Cost Impact:** Excessive bandwidth charges
- **Performance Degradation:** Slow API for all users

**Current State:**
```python
# No size limits configured
@app.post("/posts")
async def create_post(data: dict):  # Accepts unlimited size
    ...

# File uploads accept any size
@app.post("/upload")
async def upload_file(file: UploadFile):  # No size check
    ...
```

**Attack Scenarios:**
```bash
# 1. Memory exhaustion
curl -X POST https://app.serelo.artemisinnovations.co.za//api/v1/posts \
    -d @10GB_file.json

# 2. Disk space exhaustion
for i in {1..1000}; do
    curl -X POST https://app.serelo.artemisinnovations.co.za//api/v1/upload \
        -F "file=@100MB_image.jpg"
done

# 3. Database overload
curl -X POST https://app.serelo.artemisinnovations.co.za//api/v1/posts/bulk \
    -d "[{...}, {...}, ... ]"  # 100,000 posts
```

---

## Recommended Size Limits

| Endpoint Type | Limit | Reasoning |
|---------------|-------|-----------|
| **JSON API requests** | 1 MB | Typical posts are <10 KB |
| **Image uploads** | 10 MB | High-quality images ~5 MB |
| **Bulk operations** | 100 items | Prevent database overload |
| **File uploads (MinIO)** | 50 MB | Videos/large media |
| **WebSocket messages** | 256 KB | Real-time data |

---

## Implementation Plan

### Phase 1: FastAPI Request Size Limits (3 hours)

**Step 1.1: Configure Global Request Size Limit**

Update: `backend/app/main.py`

```python
"""
FastAPI application with request size limits.
"""
from fastapi import FastAPI, Request, HTTPException, status
from fastapi.exceptions import RequestValidationError
from starlette.middleware.base import BaseHTTPMiddleware
import logging

logger = logging.getLogger(__name__)

# Global configuration
MAX_REQUEST_SIZE = 1 * 1024 * 1024  # 1 MB default


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware to enforce request size limits.

    Prevents memory exhaustion from large requests.
    """

    def __init__(self, app, max_size: int = MAX_REQUEST_SIZE):
        super().__init__(app)
        self.max_size = max_size

    async def dispatch(self, request: Request, call_next):
        """Check request size before processing."""

        # Get Content-Length header
        content_length = request.headers.get("content-length")

        if content_length:
            content_length = int(content_length)

            if content_length > self.max_size:
                logger.warning(
                    f"Request size {content_length} exceeds limit {self.max_size}",
                    extra={
                        "path": request.url.path,
                        "client": request.client.host if request.client else "unknown"
                    }
                )

                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"Request size {content_length} bytes exceeds maximum {self.max_size} bytes"
                )

        response = await call_next(request)
        return response


# Create app
app = FastAPI(
    title="Serelo API",
    version="1.0.0"
)

# Add request size limit middleware
app.add_middleware(RequestSizeLimitMiddleware, max_size=MAX_REQUEST_SIZE)
```

---

### Phase 2: Endpoint-Specific Limits (3 hours)

**Step 2.1: Create Size Limit Dependency**

Create: `backend/app/dependencies/size_limits.py`

```python
"""
Request size limit dependencies for specific endpoints.
"""
from fastapi import Request, HTTPException, status
from typing import Callable


def size_limit(max_size: int) -> Callable:
    """
    Dependency to enforce size limit on specific endpoint.

    Usage:
        @app.post("/upload", dependencies=[Depends(size_limit(10_000_000))])
        async def upload_file(file: UploadFile):
            ...
    """
    async def check_size(request: Request):
        content_length = request.headers.get("content-length")

        if content_length:
            content_length = int(content_length)

            if content_length > max_size:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail={
                        "error": "Request too large",
                        "max_size": max_size,
                        "your_size": content_length,
                        "max_size_mb": round(max_size / 1024 / 1024, 2),
                        "your_size_mb": round(content_length / 1024 / 1024, 2)
                    }
                )

    return check_size


# Common size limits
SIZE_1MB = 1 * 1024 * 1024
SIZE_10MB = 10 * 1024 * 1024
SIZE_50MB = 50 * 1024 * 1024
SIZE_100MB = 100 * 1024 * 1024
```

**Step 2.2: Apply to Specific Endpoints**

Update: `backend/app/api/v1/posts/posts.py`

```python
from fastapi import Depends
from app.dependencies.size_limits import size_limit, SIZE_1MB, SIZE_10MB

# Regular post creation (1 MB limit)
@router.post("", dependencies=[Depends(size_limit(SIZE_1MB))])
async def create_post(
    post_data: PostCreate,
    current_user: User = Depends(get_current_user)
):
    """Create a post (max 1 MB)."""
    ...


# Bulk post creation (10 MB limit, but also item count limit)
@router.post("/bulk", dependencies=[Depends(size_limit(SIZE_10MB))])
async def create_bulk_posts(
    posts: List[PostCreate],
    current_user: User = Depends(get_current_user)
):
    """
    Create multiple posts (max 10 MB, max 100 posts).
    """
    # Enforce item count limit
    if len(posts) > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum 100 posts per bulk request (received {len(posts)})"
        )

    ...
```

Update: `backend/app/api/v1/uploads/uploads.py`

```python
from app.dependencies.size_limits import size_limit, SIZE_50MB

# Image upload (10 MB limit)
@router.post("/image", dependencies=[Depends(size_limit(10 * 1024 * 1024))])
async def upload_image(
    file: UploadFile,
    current_user: User = Depends(get_current_user)
):
    """Upload image (max 10 MB)."""

    # Validate file type
    allowed_types = ["image/jpeg", "image/png", "image/webp", "image/gif"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type. Allowed: {', '.join(allowed_types)}"
        )

    # Additional in-memory size check (as files are streamed)
    max_size = 10 * 1024 * 1024
    size = 0
    chunks = []

    async for chunk in file.file:
        size += len(chunk)
        if size > max_size:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File size exceeds {max_size // 1024 // 1024} MB"
            )
        chunks.append(chunk)

    content = b''.join(chunks)

    # Upload to MinIO
    ...


# Video upload (50 MB limit)
@router.post("/video", dependencies=[Depends(size_limit(SIZE_50MB))])
async def upload_video(
    file: UploadFile,
    current_user: User = Depends(get_current_user)
):
    """Upload video (max 50 MB)."""
    ...
```

---

### Phase 3: Nginx Request Size Limits (2 hours)

**Step 3.1: Configure Nginx Limits**

Update: `nginx/serelo.conf`

```nginx
http {
    # Global limit (applies to all requests)
    client_max_body_size 10M;  # Default 10 MB

    # Reject requests with no Content-Length
    client_body_in_single_buffer on;

    # Timeout for slow clients
    client_body_timeout 60s;

    server {
        listen 443 ssl http2;
        server_name serelo.com;

        # API endpoints (strict limit)
        location /api/v1/ {
            client_max_body_size 1M;  # API requests limited to 1 MB
            proxy_pass http://localhost:8000;
        }

        # Image uploads (larger limit)
        location /api/v1/uploads/image {
            client_max_body_size 10M;

            # Streaming upload (don't buffer to disk)
            proxy_request_buffering off;

            proxy_pass http://localhost:8000;
        }

        # Video uploads (even larger)
        location /api/v1/uploads/video {
            client_max_body_size 50M;

            # Increase timeouts for large uploads
            proxy_read_timeout 300s;
            proxy_send_timeout 300s;

            proxy_request_buffering off;
            proxy_pass http://localhost:8000;
        }

        # Frontend assets (very small)
        location / {
            client_max_body_size 0;  # No POST allowed
            root /var/www/serelo/frontend/dist;
            try_files $uri $uri/ /index.html;
        }
    }
}
```

**Benefits of Nginx Limits:**
- Blocks oversized requests before reaching application
- Saves CPU/memory resources
- Returns 413 error immediately
- Protects against large file upload DoS

---

### Phase 4: Validation & Pagination (2 hours)

**Step 4.1: Collection Size Limits**

Create: `backend/app/validators/collection_size.py`

```python
"""
Validators for collection sizes (arrays, lists).
"""
from pydantic import BaseModel, Field, field_validator
from typing import List, TypeVar, Generic

T = TypeVar('T')


class LimitedList(BaseModel, Generic[T]):
    """
    Generic list with size limit.

    Usage:
        class BulkPostRequest(BaseModel):
            posts: Annotated[List[PostCreate], Field(max_length=100)]
    """
    items: List[T] = Field(..., max_length=100)

    @field_validator("items")
    @classmethod
    def check_size(cls, v: List[T]) -> List[T]:
        if len(v) > 100:
            raise ValueError(f"Maximum 100 items allowed (received {len(v)})")
        return v


# Common collection limits
MAX_BULK_POSTS = 100
MAX_BULK_ACCOUNTS = 10
MAX_KEYWORDS = 20
MAX_HASHTAGS = 30
```

**Step 4.2: Pagination for Large Results**

Update: `backend/app/api/v1/posts/posts.py`

```python
from fastapi import Query

@router.get("")
async def list_posts(
    page: int = Query(1, ge=1, le=1000, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_user)
):
    """
    List posts with pagination.

    Limits:
    - Max page: 1000
    - Max page_size: 100
    """
    # Enforce maximum result set
    skip = (page - 1) * page_size
    limit = min(page_size, 100)  # Cap at 100

    posts = await post_service.list_posts(
        user_id=current_user.id,
        skip=skip,
        limit=limit
    )

    total = await post_service.count_posts(user_id=current_user.id)

    return {
        "data": posts,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "pages": (total + page_size - 1) // page_size
        }
    }
```

---

### Phase 5: Rate Limiting (Complement to Size Limits) (2 hours)

**Note:** Rate limiting was covered in Plan 11, but ensure it's coordinated with size limits:

```python
# Combine size limits with rate limits
from app.dependencies.rate_limit import rate_limit
from app.dependencies.size_limits import size_limit, SIZE_10MB

@router.post(
    "/uploads/image",
    dependencies=[
        Depends(rate_limit("upload", max_requests=10, window=3600)),  # 10/hour
        Depends(size_limit(SIZE_10MB))  # 10 MB max
    ]
)
async def upload_image(file: UploadFile):
    """
    Upload image with:
    - Rate limit: 10 uploads per hour
    - Size limit: 10 MB per file
    """
    ...
```

---

## Monitoring & Alerting

Create: `backend/app/monitoring/size_limits.py`

```python
"""
Metrics for request size monitoring.
"""
from prometheus_client import Counter, Histogram

# Request size metrics
request_size_bytes = Histogram(
    'serelo_request_size_bytes',
    'Size of HTTP requests in bytes',
    ['endpoint', 'method'],
    buckets=[1_000, 10_000, 100_000, 1_000_000, 10_000_000, 50_000_000]
)

request_size_rejected = Counter(
    'serelo_request_size_rejected_total',
    'Number of requests rejected due to size',
    ['endpoint', 'limit_mb']
)


# In middleware
async def dispatch(self, request: Request, call_next):
    content_length = request.headers.get("content-length")

    if content_length:
        content_length = int(content_length)

        # Record size
        request_size_bytes.labels(
            endpoint=request.url.path,
            method=request.method
        ).observe(content_length)

        # Check limit
        if content_length > self.max_size:
            request_size_rejected.labels(
                endpoint=request.url.path,
                limit_mb=self.max_size // 1024 // 1024
            ).inc()

            raise HTTPException(status_code=413, detail="...")

    return await call_next(request)
```

**Alert Rules:**

```yaml
# Prometheus alerts
- alert: LargeRequestsIncreasing
  expr: rate(serelo_request_size_bytes_sum[5m]) > 100000000  # >100 MB/s
  annotations:
    summary: "High volume of large requests"

- alert: SizeLimitRejectionsHigh
  expr: rate(serelo_request_size_rejected_total[5m]) > 10
  annotations:
    summary: "Many requests being rejected for size"
```

---

## Testing

### Manual Tests

```powershell
# Test 1: Reject oversized JSON request
$largeJson = '{"data": "' + ('x' * 2000000) + '"}'
Invoke-WebRequest -Uri "https://app.serelo.artemisinnovations.co.za//api/v1/posts" `
    -Method POST `
    -Body $largeJson `
    -ContentType "application/json"
# Expected: 413 Request Entity Too Large

# Test 2: Reject oversized file upload
# Create 15 MB file
$file = New-Item -Path "test_large.jpg" -ItemType File
[System.IO.File]::WriteAllBytes("test_large.jpg", (New-Object byte[] 15000000))

# Upload
curl -X POST "https://app.serelo.artemisinnovations.co.za//api/v1/uploads/image" `
    -H "Authorization: Bearer $token" `
    -F "file=@test_large.jpg"
# Expected: 413 Request Entity Too Large

# Test 3: Accept valid size
curl -X POST "https://app.serelo.artemisinnovations.co.za//api/v1/posts" `
    -H "Authorization: Bearer $token" `
    -H "Content-Type: application/json" `
    -d '{"content": "Valid post", "tone": "professional"}'
# Expected: 201 Created

# Test 4: Reject too many bulk items
$bulkPosts = @(1..150 | ForEach-Object { @{ content = "Post $_" } })
Invoke-WebRequest -Uri "https://app.serelo.artemisinnovations.co.za//api/v1/posts/bulk" `
    -Method POST `
    -Body ($bulkPosts | ConvertTo-Json) `
    -ContentType "application/json"
# Expected: 400 Bad Request (max 100 items)
```

### Automated Tests

Create: `backend/tests/test_size_limits.py`

```python
"""
Test request size limits.
"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_reject_oversized_json(client: AsyncClient, auth_headers):
    """Test that oversized JSON is rejected."""

    # Create 2 MB JSON (exceeds 1 MB limit)
    large_data = {"data": "x" * 2_000_000}

    response = await client.post(
        "/api/v1/posts",
        json=large_data,
        headers=auth_headers
    )

    assert response.status_code == 413
    assert "exceeds maximum" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_reject_oversized_file(client: AsyncClient, auth_headers):
    """Test that oversized file is rejected."""

    # Create 15 MB file (exceeds 10 MB limit)
    large_file = b"x" * 15_000_000

    response = await client.post(
        "/api/v1/uploads/image",
        files={"file": ("large.jpg", large_file, "image/jpeg")},
        headers=auth_headers
    )

    assert response.status_code == 413


@pytest.mark.asyncio
async def test_accept_valid_size(client: AsyncClient, auth_headers):
    """Test that valid size is accepted."""

    response = await client.post(
        "/api/v1/posts",
        json={"content": "Valid post", "tone": "professional"},
        headers=auth_headers
    )

    assert response.status_code == 201


@pytest.mark.asyncio
async def test_reject_too_many_bulk_items(client: AsyncClient, auth_headers):
    """Test that bulk operations respect item limits."""

    # Create 150 posts (exceeds 100 limit)
    posts = [{"content": f"Post {i}"} for i in range(150)]

    response = await client.post(
        "/api/v1/posts/bulk",
        json={"posts": posts},
        headers=auth_headers
    )

    assert response.status_code == 400
    assert "maximum 100" in response.json()["detail"].lower()
```

Run tests:
```powershell
pytest backend/tests/test_size_limits.py -v
```

---

## Verification Checklist

- [ ] Global request size limit middleware added
- [ ] Nginx request size limits configured
- [ ] Endpoint-specific limits configured
- [ ] File upload size validation implemented
- [ ] Bulk operation item count limits enforced
- [ ] Pagination limits enforced (max 100 items/page)
- [ ] Proper error messages (413 with size details)
- [ ] Metrics tracking request sizes
- [ ] Alerts for size limit violations
- [ ] Tests passing (oversized rejected, valid accepted)
- [ ] Documentation updated
- [ ] Error handling tested

---

## Success Criteria

1. ✅ Global 1 MB limit for API requests
2. ✅ 10 MB limit for image uploads
3. ✅ 50 MB limit for video uploads
4. ✅ 100 item limit for bulk operations
5. ✅ Pagination capped at 100 items/page
6. ✅ 413 error returned for oversized requests
7. ✅ Error messages include size details
8. ✅ Metrics show request size distribution
9. ✅ No memory exhaustion under load test
10. ✅ Performance maintained (size checks <1ms)

**Estimated Total Time:** 1 day (1 backend engineer)

---

## Related Gaps

- **GAP-S04:** Rate limiting (complement to size limits)
- **GAP-S09:** Input sanitization (validate content, not just size)
- **GAP-O06:** Performance testing (include size limit tests)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
