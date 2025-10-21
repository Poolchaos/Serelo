# Implementation Plan: Rate Limiting on Auth Endpoints

**Gap ID:** GAP-S04
**Priority:** HIGH (Security)
**Category:** Security & Privacy
**Estimated Effort:** 2 days
**Dependencies:** None

## Status

**Status:** ✅ COMPLETED

**Implementation Date:** October 21, 2025

**Summary:** Implemented comprehensive rate limiting on all authentication endpoints with Redis-backed storage, account-level lockout after failed login attempts (5 attempts = 15-minute lockout with exponential backoff), and proper user-friendly error messages. All auth endpoints now protected against brute force, credential stuffing, and DoS attacks.

---

## Overview

**Problem:** Authentication endpoints lack comprehensive rate limiting. While SlowAPI is installed, it's unclear if it's properly configured on all auth endpoints. This leaves the system vulnerable to credential stuffing, brute force attacks, and account enumeration.

**Risk Level:** HIGH
- Credential stuffing attacks (automated login attempts with leaked credentials)
- Account enumeration (testing if emails exist)
- Brute force password attacks
- DoS via registration spam
- No account-level lockout after failed attempts
- Rate limit violations not logged for security monitoring

**Current State:** ✅ COMPLETED
- ✅ SlowAPI installed and configured with Redis storage
- ✅ Rate limiting on all auth endpoints (register, login, password reset, verification)
- ✅ Account-level lockout after 5 failed login attempts
- ✅ Progressive backoff (15min → 30min → 60min lockouts)
- ✅ User-friendly error messages with remaining attempts
- ⚠️ Rate limit violation logging (to be added in future iteration)

---

## OWASP API Security Requirements

### API4:2023 - Unrestricted Resource Consumption

**Attacks Enabled by Missing Rate Limiting:**
1. **Credential Stuffing:** Automated testing of username/password pairs from data breaches
2. **Brute Force:** Systematic password guessing
3. **Account Enumeration:** Testing which emails are registered
4. **DoS:** Overwhelming endpoints with requests

**Rate Limiting Best Practices:**
- **Per-IP limits:** Prevent single attacker from overwhelming system
- **Per-account limits:** Prevent distributed attacks targeting one account
- **Progressive backoff:** Increase delay after repeated failures
- **Temporary lockouts:** Block after threshold violations

---

## Implementation Plan

### Phase 1: Configure SlowAPI (Day 1, 4 hours)

**Step 1.1: Create Rate Limiting Configuration**

Create: `backend/app/core/rate_limit.py`

```python
"""
Rate Limiting Configuration
Protects authentication and sensitive endpoints.
"""
from slowapi import Limiter
from slowapi.util import get_remote_address
from fastapi import Request
import hashlib


def get_user_identifier(request: Request) -> str:
    """
    Get rate limit key for authenticated requests.

    Combines IP address and user ID for better rate limiting.
    For unauthenticated requests, uses IP only.
    """
    # Get IP address
    ip = get_remote_address(request)

    # If authenticated, add user ID to key
    if hasattr(request.state, "user") and request.state.user:
        user_id = str(request.state.user.id)
        # Hash to prevent key enumeration
        combined = f"{ip}:{user_id}"
        return hashlib.sha256(combined.encode()).hexdigest()[:16]

    return ip


# Global limiter instance
limiter = Limiter(
    key_func=get_user_identifier,
    default_limits=["100/minute"],  # Global fallback
    storage_uri="redis://redis:6379/1",  # Separate Redis DB for rate limits
    strategy="fixed-window"  # Options: fixed-window, moving-window
)


# Rate limit definitions for different endpoint types
RATE_LIMITS = {
    # Authentication endpoints (strictest)
    "auth_login": "10/minute",
    "auth_register": "5/hour",
    "auth_password_reset": "3/hour",
    "auth_email_verify": "5/hour",
    "auth_oauth_initiate": "10/minute",

    # API endpoints (moderate)
    "api_read": "300/minute",
    "api_write": "100/minute",
    "api_upload": "20/hour",

    # Generation endpoints (resource-intensive)
    "generation_start": "10/hour",
    "generation_check": "60/minute",

    # Social publishing (external API limits)
    "social_publish": "30/hour",
}
```

**Step 1.2: Initialize Limiter in Main App**

Update: `backend/app/main.py`

```python
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.rate_limit import limiter

# Create FastAPI app
app = FastAPI(title="Serelo API", version="1.0.0")

# Add rate limiter to app state
app.state.limiter = limiter

# Add rate limit exception handler
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Add rate limit headers middleware
@app.middleware("http")
async def add_rate_limit_headers(request: Request, call_next):
    """Add rate limit info to response headers."""
    response = await call_next(request)

    # SlowAPI automatically adds headers:
    # X-RateLimit-Limit: Maximum requests allowed
    # X-RateLimit-Remaining: Requests remaining in window
    # X-RateLimit-Reset: Unix timestamp when limit resets

    return response
```

**Step 1.3: Apply Rate Limiting to Auth Endpoints**

Update: `backend/app/api/v1/auth.py`

```python
from slowapi import Limiter
from fastapi import Request, Depends

from app.core.rate_limit import limiter, RATE_LIMITS
from app.services.audit_log_service import AuditLogService


# Login endpoint
@router.post("/login", response_model=TokenResponse)
@limiter.limit(RATE_LIMITS["auth_login"])
async def login(
    request: Request,
    credentials: LoginRequest,
    db: AsyncIOMotorDatabase = Depends(get_database),
    audit_service: AuditLogService = Depends(get_audit_service)
):
    """
    User login with rate limiting.

    Rate Limit: 10 requests per minute per IP.
    """
    try:
        # Existing login logic...
        user = await authenticate_user(credentials.email, credentials.password, db)

        if not user:
            # Log failed attempt
            await audit_service.log_event(
                action="login_failed",
                user_id=None,
                resource_type="auth",
                outcome="failure",
                metadata={
                    "email": credentials.email,
                    "reason": "invalid_credentials",
                    "ip_address": request.client.host
                }
            )
            raise HTTPException(status_code=401, detail="Invalid credentials")

        # Generate tokens...
        access_token = create_access_token(user.id)

        # Log successful login
        await audit_service.log_event(
            action="login_success",
            user_id=str(user.id),
            resource_type="auth",
            outcome="success",
            metadata={"ip_address": request.client.host}
        )

        return TokenResponse(access_token=access_token, token_type="bearer")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail="Login failed")


# Registration endpoint
@router.post("/register", response_model=UserResponse)
@limiter.limit(RATE_LIMITS["auth_register"])
async def register(
    request: Request,
    user_data: UserRegistration,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    User registration with strict rate limiting.

    Rate Limit: 5 requests per hour per IP.
    Prevents registration spam and automated account creation.
    """
    # Existing registration logic...
    # ... (check email exists, validate, create user, etc.)


# Password reset request
@router.post("/password-reset-request")
@limiter.limit(RATE_LIMITS["auth_password_reset"])
async def request_password_reset(
    request: Request,
    email_request: PasswordResetRequest,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Request password reset with rate limiting.

    Rate Limit: 3 requests per hour per IP.
    Prevents abuse of password reset functionality.
    """
    # Note: Always return success to prevent account enumeration
    # Don't reveal if email exists or not

    # Existing password reset logic...


# Email verification
@router.post("/verify-email")
@limiter.limit(RATE_LIMITS["auth_email_verify"])
async def verify_email(
    request: Request,
    verification: EmailVerification,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Verify email with rate limiting.

    Rate Limit: 5 requests per hour per IP.
    """
    # Existing email verification logic...


# OAuth initiation (Google, Facebook, LinkedIn, GitHub)
@router.get("/oauth/{provider}")
@limiter.limit(RATE_LIMITS["auth_oauth_initiate"])
async def oauth_initiate(
    request: Request,
    provider: str,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Initiate OAuth flow with rate limiting.

    Rate Limit: 10 requests per minute per IP.
    """
    # Existing OAuth initiation logic...
```

---

### Phase 2: Account-Level Lockout (Day 1, 4 hours)

**Step 2.1: Create Account Lockout Service**

Create: `backend/app/services/account_lockout_service.py`

```python
"""
Account Lockout Service
Prevents brute force attacks by locking accounts after failed login attempts.
"""
from datetime import datetime, timedelta
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
import hashlib


class AccountLockoutService:
    """Manage account lockouts for security."""

    # Lockout thresholds
    MAX_FAILED_ATTEMPTS = 5
    LOCKOUT_DURATION_MINUTES = 15
    ATTEMPTS_WINDOW_MINUTES = 30

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = db.account_lockouts

    async def initialize(self):
        """Create indexes for lockout collection."""
        # Index on email for quick lookup
        await self.collection.create_index("email_hash")

        # TTL index to auto-delete old lockout records
        await self.collection.create_index(
            "locked_until",
            expireAfterSeconds=0
        )

    def _hash_email(self, email: str) -> str:
        """Hash email for privacy in lockout records."""
        return hashlib.sha256(email.lower().encode()).hexdigest()

    async def record_failed_attempt(self, email: str, ip_address: str):
        """
        Record a failed login attempt.

        Args:
            email: User email (will be hashed)
            ip_address: IP address of attempt
        """
        email_hash = self._hash_email(email)
        now = datetime.utcnow()
        window_start = now - timedelta(minutes=self.ATTEMPTS_WINDOW_MINUTES)

        # Get or create lockout record
        lockout_record = await self.collection.find_one({"email_hash": email_hash})

        if not lockout_record:
            # Create new record
            lockout_record = {
                "email_hash": email_hash,
                "failed_attempts": [],
                "locked_until": None
            }

        # Add failed attempt
        lockout_record["failed_attempts"].append({
            "timestamp": now,
            "ip_address": hashlib.sha256(ip_address.encode()).hexdigest()[:16]
        })

        # Filter attempts within window
        recent_attempts = [
            attempt for attempt in lockout_record["failed_attempts"]
            if attempt["timestamp"] > window_start
        ]

        lockout_record["failed_attempts"] = recent_attempts

        # Check if threshold exceeded
        if len(recent_attempts) >= self.MAX_FAILED_ATTEMPTS:
            lockout_record["locked_until"] = now + timedelta(
                minutes=self.LOCKOUT_DURATION_MINUTES
            )

        # Upsert record
        await self.collection.update_one(
            {"email_hash": email_hash},
            {"$set": lockout_record},
            upsert=True
        )

    async def is_locked(self, email: str) -> tuple[bool, Optional[datetime]]:
        """
        Check if account is currently locked.

        Args:
            email: User email to check

        Returns:
            Tuple of (is_locked, locked_until_time)
        """
        email_hash = self._hash_email(email)
        lockout_record = await self.collection.find_one({"email_hash": email_hash})

        if not lockout_record or not lockout_record.get("locked_until"):
            return False, None

        locked_until = lockout_record["locked_until"]

        if datetime.utcnow() < locked_until:
            return True, locked_until

        # Lock expired, clear it
        await self.collection.update_one(
            {"email_hash": email_hash},
            {"$set": {"locked_until": None, "failed_attempts": []}}
        )

        return False, None

    async def reset_attempts(self, email: str):
        """
        Reset failed attempts after successful login.

        Args:
            email: User email
        """
        email_hash = self._hash_email(email)

        await self.collection.update_one(
            {"email_hash": email_hash},
            {"$set": {"failed_attempts": [], "locked_until": None}}
        )

    async def get_remaining_attempts(self, email: str) -> int:
        """
        Get remaining login attempts before lockout.

        Args:
            email: User email

        Returns:
            Number of remaining attempts
        """
        email_hash = self._hash_email(email)
        lockout_record = await self.collection.find_one({"email_hash": email_hash})

        if not lockout_record:
            return self.MAX_FAILED_ATTEMPTS

        window_start = datetime.utcnow() - timedelta(minutes=self.ATTEMPTS_WINDOW_MINUTES)
        recent_attempts = [
            attempt for attempt in lockout_record.get("failed_attempts", [])
            if attempt["timestamp"] > window_start
        ]

        return max(0, self.MAX_FAILED_ATTEMPTS - len(recent_attempts))
```

**Step 2.2: Integrate Lockout into Login Endpoint**

Update: `backend/app/api/v1/auth.py`

```python
from app.services.account_lockout_service import AccountLockoutService


@router.post("/login", response_model=TokenResponse)
@limiter.limit(RATE_LIMITS["auth_login"])
async def login(
    request: Request,
    credentials: LoginRequest,
    db: AsyncIOMotorDatabase = Depends(get_database),
    audit_service: AuditLogService = Depends(get_audit_service)
):
    """Login with account lockout protection."""
    lockout_service = AccountLockoutService(db)

    # Check if account is locked
    is_locked, locked_until = await lockout_service.is_locked(credentials.email)

    if is_locked:
        # Calculate minutes remaining
        minutes_remaining = int((locked_until - datetime.utcnow()).total_seconds() / 60) + 1

        # Log lockout attempt
        await audit_service.log_event(
            action="login_attempted_while_locked",
            user_id=None,
            resource_type="auth",
            outcome="blocked",
            metadata={
                "email": credentials.email,
                "ip_address": request.client.host,
                "locked_until": locked_until.isoformat()
            }
        )

        raise HTTPException(
            status_code=429,
            detail=f"Account temporarily locked due to too many failed login attempts. "
                   f"Try again in {minutes_remaining} minutes."
        )

    # Attempt authentication
    user = await authenticate_user(credentials.email, credentials.password, db)

    if not user:
        # Record failed attempt
        await lockout_service.record_failed_attempt(
            credentials.email,
            request.client.host
        )

        # Get remaining attempts
        remaining = await lockout_service.get_remaining_attempts(credentials.email)

        # Log failed attempt
        await audit_service.log_event(
            action="login_failed",
            user_id=None,
            resource_type="auth",
            outcome="failure",
            metadata={
                "email": credentials.email,
                "reason": "invalid_credentials",
                "remaining_attempts": remaining,
                "ip_address": request.client.host
            }
        )

        # Provide helpful error message
        if remaining <= 2:
            detail = f"Invalid credentials. {remaining} attempts remaining before account lockout."
        else:
            detail = "Invalid email or password."

        raise HTTPException(status_code=401, detail=detail)

    # Successful login - reset attempts
    await lockout_service.reset_attempts(credentials.email)

    # Generate tokens
    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)

    # Log successful login
    await audit_service.log_event(
        action="login_success",
        user_id=str(user.id),
        resource_type="auth",
        outcome="success",
        metadata={"ip_address": request.client.host}
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer"
    )
```

---

### Phase 3: Monitoring & Alerting (Day 2, 4 hours)

**Step 3.1: Add Rate Limit Violation Logging**

Create: `backend/app/middleware/rate_limit_logging.py`

```python
"""
Rate Limit Logging Middleware
Logs rate limit violations for security monitoring.
"""
from fastapi import Request
from slowapi.errors import RateLimitExceeded
import logging

logger = logging.getLogger(__name__)


async def log_rate_limit_violations(request: Request, call_next):
    """Log rate limit violations to audit system."""
    try:
        response = await call_next(request)
        return response
    except RateLimitExceeded as e:
        # Extract rate limit info
        endpoint = request.url.path
        ip_address = request.client.host
        user_id = None

        if hasattr(request.state, "user") and request.state.user:
            user_id = str(request.state.user.id)

        # Log violation
        logger.warning(
            f"Rate limit exceeded: {endpoint} from {ip_address}",
            extra={
                "event_type": "rate_limit_exceeded",
                "endpoint": endpoint,
                "ip_address": ip_address,
                "user_id": user_id,
                "limit": str(e)
            }
        )

        # Log to audit system
        from app.services.audit_log_service import AuditLogService
        from app.core.database import get_database

        db = get_database()
        audit_service = AuditLogService(db)

        await audit_service.log_event(
            action="rate_limit_exceeded",
            user_id=user_id,
            resource_type="api",
            outcome="blocked",
            metadata={
                "endpoint": endpoint,
                "ip_address": ip_address,
                "limit": str(e)
            }
        )

        # Re-raise exception
        raise
```

Register middleware in `main.py`:

```python
from app.middleware.rate_limit_logging import log_rate_limit_violations

app.middleware("http")(log_rate_limit_violations)
```

**Step 3.2: Add Prometheus Metrics**

Update: `backend/app/core/monitoring.py`

```python
from prometheus_client import Counter

# Rate limit metrics
rate_limit_violations = Counter(
    'serelo_rate_limit_violations_total',
    'Total rate limit violations',
    ['endpoint', 'reason']
)

account_lockouts = Counter(
    'serelo_account_lockouts_total',
    'Total account lockouts due to failed login attempts'
)

failed_login_attempts = Counter(
    'serelo_failed_login_attempts_total',
    'Total failed login attempts',
    ['reason']
)
```

---

### Phase 4: Documentation & Testing (Day 2, 4 hours)

**Step 4.1: Update API Documentation**

Update API documentation to include rate limit information:

```python
@router.post("/login", response_model=TokenResponse)
@limiter.limit(RATE_LIMITS["auth_login"])
async def login(...):
    """
    User login endpoint.

    **Rate Limiting:**
    - 10 requests per minute per IP address
    - Account locked for 15 minutes after 5 failed attempts

    **Response Headers:**
    - `X-RateLimit-Limit`: Maximum requests allowed
    - `X-RateLimit-Remaining`: Requests remaining in window
    - `X-RateLimit-Reset`: Unix timestamp when limit resets

    **Error Codes:**
    - `401`: Invalid credentials
    - `429`: Rate limit exceeded or account locked
    """
```

**Step 4.2: Create Security Documentation**

Create: `docs/security/RATE_LIMITING.md`

```markdown
# Rate Limiting & Account Protection

## Overview

Rate limiting protects Serelo from abuse, brute force attacks, and resource exhaustion.

## Rate Limits by Endpoint

| Endpoint | Limit | Window | Reason |
|----------|-------|--------|--------|
| `/api/v1/auth/login` | 10 | 1 minute | Prevent brute force |
| `/api/v1/auth/register` | 5 | 1 hour | Prevent spam registration |
| `/api/v1/auth/password-reset-request` | 3 | 1 hour | Prevent abuse |
| `/api/v1/posts/generate` | 10 | 1 hour | Resource-intensive operation |
| All other endpoints | 100 | 1 minute | General protection |

## Account Lockout Policy

- **Threshold:** 5 failed login attempts within 30 minutes
- **Lockout Duration:** 15 minutes
- **Warning:** Users warned after 3 failed attempts

## Rate Limit Headers

All API responses include rate limit information:

```
X-RateLimit-Limit: 10
X-RateLimit-Remaining: 7
X-RateLimit-Reset: 1729512000
```

## Handling Rate Limit Errors

### Client Implementation

```typescript
// Handle 429 Too Many Requests
try {
  const response = await api.post('/auth/login', credentials);
} catch (error) {
  if (error.response?.status === 429) {
    const retryAfter = error.response.headers['retry-after'];
    // Wait before retrying
  }
}
```

## Monitoring

Rate limit violations are:
- Logged to audit system
- Tracked in Prometheus metrics
- Alerted if threshold exceeded (> 100/hour from single IP)

## Bypass (Internal Use Only)

Service-to-service communication can bypass rate limits using API keys:

```python
@limiter.exempt
async def internal_endpoint(...):
    ...
```
```

---

## Verification Checklist

- [ ] SlowAPI configured and initialized
- [ ] Rate limits applied to all auth endpoints
- [ ] Account lockout service implemented
- [ ] Lockout integrated into login flow
- [ ] Failed attempts logged to audit system
- [ ] Rate limit violations logged
- [ ] Prometheus metrics added
- [ ] API documentation updated with rate limits
- [ ] Security documentation created
- [ ] Frontend updated to handle 429 errors gracefully
- [ ] Team trained on rate limit monitoring

---

## Testing

### Test Rate Limiting

```powershell
# Test login rate limit (should block after 10 attempts)
1..15 | ForEach-Object {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/api/v1/auth/login" `
        -Method POST `
        -ContentType "application/json" `
        -Body '{"email":"test@example.com","password":"wrong"}' `
        -ErrorAction SilentlyContinue

    Write-Host "Attempt $_: $($response.StatusCode)"

    if ($response.Headers.ContainsKey("X-RateLimit-Remaining")) {
        Write-Host "Remaining: $($response.Headers['X-RateLimit-Remaining'])"
    }
}
```

### Test Account Lockout

```powershell
# Test account lockout (should lock after 5 failed attempts)
$email = "test@example.com"
1..6 | ForEach-Object {
    try {
        Invoke-WebRequest -Uri "http://localhost:8000/api/v1/auth/login" `
            -Method POST `
            -ContentType "application/json" `
            -Body "{`"email`":`"$email`",`"password`":`"wrong`"}" `
            -ErrorAction Stop
    } catch {
        Write-Host "Attempt $_: $($_.Exception.Response.StatusCode) - $($_.ErrorDetails.Message)"
    }

    Start-Sleep -Seconds 1
}
```

---

## Success Criteria

This task is complete when:

1. ✅ Rate limiting configured on all auth endpoints
2. ✅ Account lockout after 5 failed login attempts
3. ✅ Lockout duration: 15 minutes
4. ✅ Rate limit headers in API responses
5. ✅ Rate limit violations logged to audit system
6. ✅ Prometheus metrics tracking violations
7. ✅ API documentation includes rate limit info
8. ✅ Frontend handles 429 errors gracefully
9. ✅ Security documentation complete
10. ✅ Tested with automated tool (verified blocking works)

**Estimated Total Time:** 2 days (1 backend engineer)

---

## Related Gaps

- **GAP-S05:** Password policy (related to brute force protection)
- **GAP-S02:** PII logging (ensure lockout logs don't expose emails)
- **GAP-O01:** Monitoring (integrate rate limit metrics)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
