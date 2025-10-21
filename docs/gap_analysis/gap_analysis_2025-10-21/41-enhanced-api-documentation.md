# Implementation Plan 41: Enhanced API Documentation

**Target Gap:** GAP-D03
**Priority:** MEDIUM - Documentation
**Estimated Effort:** 1 week (backend engineer + technical writer)
**Owner:** Backend team + Documentation specialist

## Overview

Enhance FastAPI auto-generated documentation with real-world examples, authentication flow guides, error code references, and usage patterns to improve developer experience for API consumers.

## Objectives

1. Add request/response examples to all OpenAPI schemas
2. Create comprehensive authentication documentation
3. Document all error codes with context
4. Provide rate limit details per endpoint
5. Create Postman collection for testing
6. Write end-to-end workflow guides

## Current State

**Existing Documentation:**
- ✅ FastAPI auto-generates OpenAPI schema at `/docs` (Swagger UI)
- ✅ Alternative ReDoc UI at `/redoc`
- ❌ No request/response examples with real data
- ❌ Authentication flow not documented
- ❌ Error responses lack context
- ❌ No workflow guides (e.g., "How to generate and publish a post")

## Implementation

### Phase 1: Enhance Pydantic Schemas with Examples (2 days)

Add `Config.schema_extra` examples to all request/response models.

**File:** `backend/app/schemas/post.py`

```python
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class PostGenerateRequest(BaseModel):
    topic: str = Field(
        ...,
        example="10 Best Practices for API Security",
        description="The main topic for the generated post"
    )
    source_ids: List[str] = Field(
        default=[],
        example=["507f1f77bcf86cd799439011", "507f1f77bcf86cd799439012"],
        description="List of Source document IDs to use as reference material"
    )
    voice: str = Field(
        default="professional",
        example="casual",
        description="Voice tone: professional, casual, enthusiastic, educational"
    )
    target_platform: Optional[str] = Field(
        None,
        example="linkedin",
        description="Target platform for optimization: linkedin, twitter, facebook, instagram"
    )

    class Config:
        schema_extra = {
            "example": {
                "topic": "10 Best Practices for API Security",
                "source_ids": ["507f1f77bcf86cd799439011"],
                "voice": "professional",
                "target_platform": "linkedin"
            }
        }

class PostGenerateResponse(BaseModel):
    id: str = Field(example="507f1f77bcf86cd799439099")
    title: str = Field(example="10 Best Practices for API Security")
    body_md: str = Field(example="# Introduction\n\nAPI security is critical...")
    seo_score: float = Field(example=85.5, description="SEO quality score (0-100)")
    status: str = Field(example="draft", description="Post status: draft, scheduled, published")
    created_at: datetime = Field(example="2024-01-15T10:30:00Z")
    estimated_cost_usd: float = Field(example=0.15, description="OpenAI API cost")

    class Config:
        schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439099",
                "title": "10 Best Practices for API Security",
                "body_md": "# Introduction\n\nAPI security is critical for protecting your data...\n\n## 1. Use API Keys\n\nAlways require API keys...",
                "seo_score": 85.5,
                "status": "draft",
                "created_at": "2024-01-15T10:30:00Z",
                "estimated_cost_usd": 0.15
            }
        }
```

**File:** `backend/app/schemas/social_account.py`

```python
class SocialAccountConnect(BaseModel):
    platform: str = Field(example="twitter", description="Platform: facebook, twitter, linkedin, instagram")
    oauth_code: str = Field(example="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...", description="OAuth authorization code")

class SocialAccountResponse(BaseModel):
    id: str = Field(example="507f1f77bcf86cd799439013")
    platform: str = Field(example="twitter")
    account_name: str = Field(example="@mycompany")
    is_active: bool = Field(example=True)
    connected_at: datetime = Field(example="2024-01-10T08:00:00Z")
```

Repeat for all schemas in:
- `backend/app/schemas/user.py`
- `backend/app/schemas/source.py`
- `backend/app/schemas/subscription.py`
- `backend/app/schemas/linking.py`

### Phase 2: Create Authentication Documentation (1 day)

**File:** `docs/api/AUTHENTICATION.md`

```markdown
# API Authentication

## Overview

Serelo API uses **JWT (JSON Web Token)** authentication. All protected endpoints require a valid JWT in the `Authorization` header.

## Registration Flow

### 1. Register a New User

**Endpoint:** `POST /api/v1/auth/register`

**Request:**
\`\`\`json
{
  "email": "developer@example.com",
  "password": "SecurePassword123!",
  "name": "Jane Developer"
}
\`\`\`

**Response (201 Created):**
\`\`\`json
{
  "id": "507f1f77bcf86cd799439011",
  "email": "developer@example.com",
  "name": "Jane Developer",
  "subscription_tier": "free",
  "created_at": "2024-01-15T10:00:00Z"
}
\`\`\`

**Errors:**
- `400 Bad Request` - Validation error (weak password, invalid email)
- `409 Conflict` - Email already registered

---

## Login Flow

### 2. Login to Get JWT Token

**Endpoint:** `POST /api/v1/auth/login`

**Request:**
\`\`\`json
{
  "email": "developer@example.com",
  "password": "SecurePassword123!"
}
\`\`\`

**Response (200 OK):**
\`\`\`json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoiNTA3ZjFmNzdiY2Y4NmNkNzk5NDM5MDExIiwiZXhwIjoxNzA1MzI2MDAwfQ.TJVA95OrM7E2cBab30RMHrHDcEfxjoYZgeFONFh7HgQ",
  "token_type": "bearer",
  "expires_in": 86400
}
\`\`\`

**Errors:**
- `401 Unauthorized` - Invalid credentials
- `429 Too Many Requests` - Rate limit exceeded (5 attempts per 15 minutes)

### 3. Use Access Token

Include token in `Authorization` header for all protected endpoints:

\`\`\`http
GET /api/v1/posts HTTP/1.1
Host: api.serelo.com
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
\`\`\`

**Token Expiration:**
- Access tokens expire after **24 hours**
- If expired, you'll receive `401 Unauthorized` with error code `TOKEN_EXPIRED`
- Re-authenticate to get a new token

---

## Token Refresh (Future Enhancement)

Currently, re-authentication is required after token expiration.
**Planned:** Refresh token mechanism in v2.

---

## Example: Complete Workflow

\`\`\`bash
# 1. Register
curl -X POST https://api.serelo.com/api/v1/auth/register \\
  -H "Content-Type: application/json" \\
  -d '{"email":"dev@example.com","password":"SecurePass123!","name":"Dev User"}'

# 2. Login
TOKEN=$(curl -X POST https://api.serelo.com/api/v1/auth/login \\
  -H "Content-Type: application/json" \\
  -d '{"email":"dev@example.com","password":"SecurePass123!"}' \\
  | jq -r '.access_token')

# 3. Generate Post (authenticated)
curl -X POST https://api.serelo.com/api/v1/posts/generate \\
  -H "Authorization: Bearer $TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{"topic":"API Security Best Practices","voice":"professional"}'
\`\`\`

---

## Security Best Practices

1. **Store Tokens Securely:**
   - Use `httpOnly` cookies (if web app)
   - Use secure storage on mobile (Keychain, Keystore)
   - Never log tokens

2. **HTTPS Only:**
   - Always use HTTPS in production
   - Tokens sent over HTTP can be intercepted

3. **Token Rotation:**
   - Re-authenticate after token expiration
   - Do not hardcode tokens in source code

4. **Rate Limiting:**
   - Login endpoint limited to 5 attempts per 15 minutes
   - If locked out, wait 15 minutes or contact support
```

### Phase 3: Document Error Codes (1 day)

**File:** `docs/api/ERROR_CODES.md`

```markdown
# API Error Codes

## HTTP Status Codes

| Code | Name | Description | Common Causes |
|------|------|-------------|---------------|
| 200 | OK | Request succeeded | - |
| 201 | Created | Resource created | POST /posts, POST /sources |
| 204 | No Content | Delete succeeded | DELETE /posts/{id} |
| 400 | Bad Request | Invalid input | Missing required fields, validation errors |
| 401 | Unauthorized | Authentication failed | Missing token, expired token, invalid token |
| 403 | Forbidden | Insufficient permissions | Accessing another user's resource, quota exceeded |
| 404 | Not Found | Resource doesn't exist | Invalid ID, deleted resource |
| 409 | Conflict | Duplicate resource | Email already exists, duplicate account connection |
| 422 | Unprocessable Entity | Semantic error | Logical validation failure |
| 429 | Too Many Requests | Rate limit exceeded | Too many login attempts, API quota exceeded |
| 500 | Internal Server Error | Server error | Database error, OpenAI API failure |
| 503 | Service Unavailable | Temporary outage | Maintenance mode, dependency failure |

---

## Error Response Format

All errors return JSON with consistent structure:

\`\`\`json
{
  "detail": "Human-readable error message",
  "error_code": "MACHINE_READABLE_CODE",
  "context": {
    "field": "email",
    "constraint": "unique"
  }
}
\`\`\`

---

## Authentication Errors (401)

### TOKEN_MISSING
**HTTP Status:** 401 Unauthorized
**Cause:** No `Authorization` header provided
**Solution:** Include `Authorization: Bearer <token>` header

\`\`\`json
{
  "detail": "Authorization header missing",
  "error_code": "TOKEN_MISSING"
}
\`\`\`

### TOKEN_EXPIRED
**HTTP Status:** 401 Unauthorized
**Cause:** JWT token expired (>24 hours old)
**Solution:** Re-authenticate to get new token

\`\`\`json
{
  "detail": "Token has expired",
  "error_code": "TOKEN_EXPIRED",
  "context": {
    "expired_at": "2024-01-15T10:00:00Z"
  }
}
\`\`\`

### INVALID_CREDENTIALS
**HTTP Status:** 401 Unauthorized
**Cause:** Incorrect email or password
**Solution:** Check credentials, use forgot password if needed

\`\`\`json
{
  "detail": "Invalid email or password",
  "error_code": "INVALID_CREDENTIALS"
}
\`\`\`

---

## Validation Errors (400)

### VALIDATION_ERROR
**HTTP Status:** 400 Bad Request
**Cause:** Field validation failed (type, length, format)
**Solution:** Fix input data according to schema

\`\`\`json
{
  "detail": "Validation error",
  "error_code": "VALIDATION_ERROR",
  "context": {
    "errors": [
      {
        "field": "email",
        "message": "Invalid email format"
      },
      {
        "field": "password",
        "message": "Password must be at least 8 characters"
      }
    ]
  }
}
\`\`\`

---

## Quota Errors (403)

### QUOTA_EXCEEDED
**HTTP Status:** 403 Forbidden
**Cause:** Monthly post generation quota exceeded
**Solution:** Upgrade subscription or wait for quota reset

\`\`\`json
{
  "detail": "Monthly post quota exceeded",
  "error_code": "QUOTA_EXCEEDED",
  "context": {
    "tier": "free",
    "limit": 10,
    "used": 10,
    "resets_at": "2024-02-01T00:00:00Z"
  }
}
\`\`\`

---

## Resource Errors (404)

### RESOURCE_NOT_FOUND
**HTTP Status:** 404 Not Found
**Cause:** Requested resource doesn't exist or was deleted
**Solution:** Verify ID is correct

\`\`\`json
{
  "detail": "Post not found",
  "error_code": "RESOURCE_NOT_FOUND",
  "context": {
    "resource_type": "Post",
    "resource_id": "507f1f77bcf86cd799439099"
  }
}
\`\`\`

---

## Rate Limit Errors (429)

### RATE_LIMIT_EXCEEDED
**HTTP Status:** 429 Too Many Requests
**Cause:** Too many requests in time window
**Solution:** Wait for retry-after period

\`\`\`json
{
  "detail": "Rate limit exceeded",
  "error_code": "RATE_LIMIT_EXCEEDED",
  "context": {
    "limit": 100,
    "window": "1 hour",
    "retry_after": 3600
  }
}
\`\`\`

**Headers:**
\`\`\`http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1705327200
Retry-After: 3600
\`\`\`

---

## Server Errors (500)

### OPENAI_API_ERROR
**HTTP Status:** 500 Internal Server Error
**Cause:** OpenAI API failed or rate limited
**Solution:** Retry after a few seconds, contact support if persists

\`\`\`json
{
  "detail": "AI generation service unavailable",
  "error_code": "OPENAI_API_ERROR",
  "context": {
    "provider": "OpenAI",
    "status_code": 503
  }
}
\`\`\`

### DATABASE_ERROR
**HTTP Status:** 500 Internal Server Error
**Cause:** MongoDB connection or query failure
**Solution:** Contact support

\`\`\`json
{
  "detail": "Database operation failed",
  "error_code": "DATABASE_ERROR"
}
\`\`\`
```

### Phase 4: Rate Limit Documentation (1 day)

**File:** `docs/api/RATE_LIMITS.md`

```markdown
# API Rate Limits

## Overview

Rate limits prevent abuse and ensure fair resource allocation.

## Global Limits

| Tier | Requests/Hour | Requests/Day | Burst |
|------|---------------|--------------|-------|
| Free | 100 | 1,000 | 20/min |
| Pro | 500 | 10,000 | 100/min |
| Business | 2,000 | 50,000 | 500/min |

## Endpoint-Specific Limits

### Authentication Endpoints

| Endpoint | Limit | Window | Reason |
|----------|-------|--------|--------|
| POST /auth/register | 3 | 1 hour | Prevent spam registrations |
| POST /auth/login | 5 | 15 min | Brute-force protection |
| POST /auth/forgot-password | 3 | 1 hour | Email flooding prevention |

### Post Generation

| Endpoint | Free | Pro | Business |
|----------|------|-----|----------|
| POST /posts/generate | 10/month | 100/month | Unlimited |
| POST /posts/publish | 10/month | 100/month | Unlimited |

**Note:** Monthly quotas reset on the 1st of each month at 00:00 UTC.

### Read Operations

| Endpoint | Limit | Window |
|----------|-------|--------|
| GET /posts | 100 | 1 hour |
| GET /sources | 100 | 1 hour |
| GET /accounts | 100 | 1 hour |

## Rate Limit Headers

Every response includes rate limit headers:

\`\`\`http
HTTP/1.1 200 OK
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1705327200
\`\`\`

## Handling Rate Limits

### Example: Exponential Backoff

\`\`\`python
import time
import requests

def api_call_with_retry(url, headers, data, max_retries=3):
    for attempt in range(max_retries):
        response = requests.post(url, headers=headers, json=data)

        if response.status_code == 429:
            retry_after = int(response.headers.get('Retry-After', 60))
            print(f"Rate limited. Retrying after {retry_after}s...")
            time.sleep(retry_after)
            continue

        return response

    raise Exception("Max retries exceeded")
\`\`\`
```

### Phase 5: Workflow Guides (2 days)

**File:** `docs/api/POST_GENERATION_WORKFLOW.md`

```markdown
# Post Generation Workflow

Complete end-to-end guide for generating and publishing a post.

## Workflow Steps

1. Authenticate
2. Upload source materials (optional)
3. Generate post
4. Review and edit
5. Connect social accounts
6. Publish to platforms

---

## Step-by-Step Example

### 1. Authenticate

\`\`\`bash
TOKEN=$(curl -X POST https://api.serelo.com/api/v1/auth/login \\
  -H "Content-Type: application/json" \\
  -d '{"email":"user@example.com","password":"password"}' \\
  | jq -r '.access_token')
\`\`\`

### 2. Upload Source Material

\`\`\`bash
SOURCE_ID=$(curl -X POST https://api.serelo.com/api/v1/sources \\
  -H "Authorization: Bearer $TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{
    "title": "API Security Whitepaper",
    "content": "# Introduction\n\nAPI security is critical...",
    "tags": ["security", "api"]
  }' | jq -r '.id')
\`\`\`

### 3. Generate Post

\`\`\`bash
POST_ID=$(curl -X POST https://api.serelo.com/api/v1/posts/generate \\
  -H "Authorization: Bearer $TOKEN" \\
  -H "Content-Type: application/json" \\
  -d "{
    \"topic\": \"10 Best Practices for API Security\",
    \"source_ids\": [\"$SOURCE_ID\"],
    \"voice\": \"professional\",
    \"target_platform\": \"linkedin\"
  }" | jq -r '.id')
\`\`\`

### 4. Review Generated Post

\`\`\`bash
curl -X GET "https://api.serelo.com/api/v1/posts/$POST_ID" \\
  -H "Authorization: Bearer $TOKEN"
\`\`\`

**Response:**
\`\`\`json
{
  "id": "507f1f77bcf86cd799439099",
  "title": "10 Best Practices for API Security",
  "body_md": "# Introduction...",
  "seo_score": 85.5,
  "status": "draft"
}
\`\`\`

### 5. Connect LinkedIn Account

\`\`\`bash
# Step 1: Get OAuth URL
AUTH_URL=$(curl -X GET "https://api.serelo.com/api/v1/social/linkedin/auth-url" \\
  -H "Authorization: Bearer $TOKEN" | jq -r '.auth_url')

# Step 2: User authorizes in browser (manual step)
echo "Visit: $AUTH_URL"

# Step 3: Exchange code for connection
curl -X POST https://api.serelo.com/api/v1/social/linkedin/callback \\
  -H "Authorization: Bearer $TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{"code":"OAUTH_CODE_FROM_CALLBACK"}'
\`\`\`

### 6. Publish Post

\`\`\`bash
curl -X POST "https://api.serelo.com/api/v1/posts/$POST_ID/publish" \\
  -H "Authorization: Bearer $TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{
    "platforms": ["linkedin"],
    "schedule_at": null
  }'
\`\`\`

**Response:**
\`\`\`json
{
  "post_id": "507f1f77bcf86cd799439099",
  "publications": [
    {
      "platform": "linkedin",
      "status": "published",
      "platform_post_id": "urn:li:share:1234567890",
      "published_at": "2024-01-15T10:30:00Z"
    }
  ]
}
\`\`\`

---

## Error Handling

### Quota Exceeded

\`\`\`json
{
  "detail": "Monthly post quota exceeded",
  "error_code": "QUOTA_EXCEEDED",
  "context": {
    "tier": "free",
    "limit": 10,
    "used": 10,
    "resets_at": "2024-02-01T00:00:00Z"
  }
}
\`\`\`

**Solution:** Upgrade subscription:
\`\`\`bash
curl -X POST https://api.serelo.com/api/v1/subscriptions/upgrade \\
  -H "Authorization: Bearer $TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{"tier":"pro"}'
\`\`\`

### Social Account Not Connected

\`\`\`json
{
  "detail": "No LinkedIn account connected",
  "error_code": "ACCOUNT_NOT_CONNECTED",
  "context": {
    "platform": "linkedin"
  }
}
\`\`\`

**Solution:** Connect account (see Step 5)
```

### Phase 6: Postman Collection (1 day)

Create Postman collection with pre-configured requests.

**File:** `docs/api/Serelo_API_Collection.postman_collection.json`

```json
{
  "info": {
    "name": "Serelo API",
    "description": "Complete API collection for Serelo content generation platform",
    "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
  },
  "auth": {
    "type": "bearer",
    "bearer": [
      {
        "key": "token",
        "value": "{{access_token}}",
        "type": "string"
      }
    ]
  },
  "item": [
    {
      "name": "Authentication",
      "item": [
        {
          "name": "Register",
          "request": {
            "method": "POST",
            "header": [{"key": "Content-Type", "value": "application/json"}],
            "url": "{{base_url}}/api/v1/auth/register",
            "body": {
              "mode": "raw",
              "raw": "{\n  \"email\": \"test@example.com\",\n  \"password\": \"SecurePass123!\",\n  \"name\": \"Test User\"\n}"
            }
          }
        },
        {
          "name": "Login",
          "event": [
            {
              "listen": "test",
              "script": {
                "exec": [
                  "const response = pm.response.json();",
                  "pm.environment.set('access_token', response.access_token);"
                ]
              }
            }
          ],
          "request": {
            "method": "POST",
            "header": [{"key": "Content-Type", "value": "application/json"}],
            "url": "{{base_url}}/api/v1/auth/login",
            "body": {
              "mode": "raw",
              "raw": "{\n  \"email\": \"test@example.com\",\n  \"password\": \"SecurePass123!\"\n}"
            }
          }
        }
      ]
    },
    {
      "name": "Posts",
      "item": [
        {
          "name": "Generate Post",
          "request": {
            "method": "POST",
            "header": [{"key": "Content-Type", "value": "application/json"}],
            "url": "{{base_url}}/api/v1/posts/generate",
            "body": {
              "mode": "raw",
              "raw": "{\n  \"topic\": \"10 Best Practices for API Security\",\n  \"source_ids\": [],\n  \"voice\": \"professional\",\n  \"target_platform\": \"linkedin\"\n}"
            }
          }
        },
        {
          "name": "List Posts",
          "request": {
            "method": "GET",
            "url": {
              "raw": "{{base_url}}/api/v1/posts?limit=10&offset=0",
              "host": ["{{base_url}}"],
              "path": ["api", "v1", "posts"],
              "query": [
                {"key": "limit", "value": "10"},
                {"key": "offset", "value": "0"}
              ]
            }
          }
        },
        {
          "name": "Get Post",
          "request": {
            "method": "GET",
            "url": "{{base_url}}/api/v1/posts/{{post_id}}"
          }
        },
        {
          "name": "Publish Post",
          "request": {
            "method": "POST",
            "header": [{"key": "Content-Type", "value": "application/json"}],
            "url": "{{base_url}}/api/v1/posts/{{post_id}}/publish",
            "body": {
              "mode": "raw",
              "raw": "{\n  \"platforms\": [\"linkedin\"],\n  \"schedule_at\": null\n}"
            }
          }
        }
      ]
    }
  ],
  "variable": [
    {
      "key": "base_url",
      "value": "https://api.serelo.com",
      "type": "string"
    },
    {
      "key": "access_token",
      "value": "",
      "type": "string"
    },
    {
      "key": "post_id",
      "value": "",
      "type": "string"
    }
  ]
}
```

**Usage Instructions:**
1. Import collection into Postman
2. Set environment variable `base_url` to `https://api.serelo.com`
3. Run "Login" request (automatically saves token)
4. Use other requests (token auto-injected)

## Testing

### Documentation Review Checklist

- [ ] All schemas have realistic examples
- [ ] Authentication flow documented with curl examples
- [ ] All error codes documented with causes and solutions
- [ ] Rate limits documented per endpoint
- [ ] Workflow guide covers end-to-end use case
- [ ] Postman collection includes all major endpoints
- [ ] Links to `/docs` and `/redoc` work

### Developer Testing

- [ ] Developer can authenticate using docs alone
- [ ] Developer can generate post using docs alone
- [ ] Error messages match documented error codes
- [ ] Postman collection requests work without modification

## Rollout

1. **Phase 1:** Enhance schemas with examples (2 days) - Deploy with next backend release
2. **Phase 2-5:** Create documentation (4 days) - Publish to docs site
3. **Phase 6:** Postman collection (1 day) - Host on docs site for download

## Success Criteria

- ✅ All request/response schemas have examples in `/docs`
- ✅ Authentication, errors, and rate limits fully documented
- ✅ End-to-end workflow guide published
- ✅ Postman collection available for download
- ✅ Developer feedback: "Easy to integrate"

## Estimated Time

- **Total:** 1 week
  - Schema enhancement: 2 days
  - Documentation writing: 4 days
  - Postman collection: 1 day

## Dependencies

- Backend codebase access for schema updates
- Technical writer for documentation polish
- Postman for collection creation

## Future Enhancements

1. **Interactive API Playground:** Embedded in docs (try requests without Postman)
2. **SDK Generation:** Auto-generate Python/TypeScript clients from OpenAPI schema
3. **Webhooks Documentation:** Event-driven integration guide
4. **GraphQL Alternative:** Consider GraphQL API for complex queries
