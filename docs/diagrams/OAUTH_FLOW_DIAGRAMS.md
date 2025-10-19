# OAuth 2.0 Flow Diagrams for Serelo

## 1. New User Registration Flow

```
┌─────────┐                 ┌──────────┐                 ┌────────┐                 ┌─────────┐
│ Browser │                 │   API    │                 │ Google │                 │ MongoDB │
└────┬────┘                 └────┬─────┘                 └───┬────┘                 └────┬────┘
     │                           │                           │                           │
     │ 1. GET /auth/oauth/google │                           │                           │
     │──────────────────────────>│                           │                           │
     │                           │                           │                           │
     │                           │ 2. Generate PKCE pair     │                           │
     │                           │    (verifier, challenge)  │                           │
     │                           │                           │                           │
     │                           │ 3. Generate state token   │                           │
     │                           │    Store in Redis         │                           │
     │                           │                           │                           │
     │ 4. 302 Redirect to Google │                           │                           │
     │<──────────────────────────│                           │                           │
     │                           │                           │                           │
     │ 5. Authorization request with PKCE challenge          │                           │
     │──────────────────────────────────────────────────────>│                           │
     │                           │                           │                           │
     │                           │                           │ 6. User authenticates     │
     │                           │                           │    and approves scopes    │
     │                           │                           │                           │
     │ 7. 302 Redirect to callback with code & state         │                           │
     │<──────────────────────────────────────────────────────│                           │
     │                           │                           │                           │
     │ 8. Frontend extracts code & state from URL             │                           │
     │                           │                           │                           │
     │ 9. GET /auth/oauth/google/callback?code=xxx&state=xxx │                           │
     │──────────────────────────>│                           │                           │
     │                           │                           │                           │
     │                           │ 10. Validate state (Redis)│                           │
     │                           │     Check HMAC signature  │                           │
     │                           │                           │                           │
     │                           │ 11. Exchange code for token with PKCE verifier        │
     │                           │───────────────────────────>│                           │
     │                           │                           │                           │
     │                           │ 12. Access token          │                           │
     │                           │<───────────────────────────│                           │
     │                           │                           │                           │
     │                           │ 13. Get user profile      │                           │
     │                           │───────────────────────────>│                           │
     │                           │                           │                           │
     │                           │ 14. User info (email, name)│                          │
     │                           │<───────────────────────────│                           │
     │                           │                           │                           │
     │                           │ 15. Check if user exists  │                           │
     │                           │───────────────────────────────────────────────────────>│
     │                           │                           │                           │
     │                           │ 16. User not found        │                           │
     │                           │<───────────────────────────────────────────────────────│
     │                           │                           │                           │
     │                           │ 17. Create new user       │                           │
     │                           │     hashed_password: None │                           │
     │                           │     social_connections: [google]                      │
     │                           │───────────────────────────────────────────────────────>│
     │                           │                           │                           │
     │                           │ 18. Initialize subscription (FREE plan)               │
     │                           │───────────────────────────────────────────────────────>│
     │                           │                           │                           │
     │                           │ 19. Generate JWT tokens   │                           │
     │                           │                           │                           │
     │ 20. Response: tokens + user info                      │                           │
     │<──────────────────────────│                           │                           │
     │                           │                           │                           │
     │ 21. Store tokens          │                           │                           │
     │     Redirect to dashboard │                           │                           │
```

---

## 2. Existing User Login Flow

```
┌─────────┐                 ┌──────────┐                 ┌────────┐                 ┌─────────┐
│ Browser │                 │   API    │                 │ Google │                 │ MongoDB │
└────┬────┘                 └────┬─────┘                 └───┬────┘                 └────┬────┘
     │                           │                           │                           │
     │ Steps 1-14: Same as New User Registration             │                           │
     │                           │                           │                           │
     │                           │ 15. Check if user exists  │                           │
     │                           │     with Google connection│                           │
     │                           │───────────────────────────────────────────────────────>│
     │                           │                           │                           │
     │                           │ 16. User found with       │                           │
     │                           │     matching provider_id  │                           │
     │                           │<───────────────────────────────────────────────────────│
     │                           │                           │                           │
     │                           │ 17. Update last_login_at  │                           │
     │                           │───────────────────────────────────────────────────────>│
     │                           │                           │                           │
     │                           │ 18. Generate JWT tokens   │                           │
     │                           │                           │                           │
     │ 19. Response: tokens + user info                      │                           │
     │<──────────────────────────│                           │                           │
     │                           │                           │                           │
     │ 20. Store tokens          │                           │                           │
     │     Redirect to dashboard │                           │                           │
```

---

## 3. Link Google to Existing Password Account

```
┌─────────┐                 ┌──────────┐                 ┌────────┐                 ┌─────────┐
│ Browser │                 │   API    │                 │ Google │                 │ MongoDB │
└────┬────┘                 └────┬─────┘                 └───┬────┘                 └────┬────┘
     │                           │                           │                           │
     │ 1. User already logged in │                           │                           │
     │    with password          │                           │                           │
     │                           │                           │                           │
     │ 2. GET /auth/oauth/google?linking=true                │                           │
     │    Authorization: Bearer <token>                      │                           │
     │──────────────────────────>│                           │                           │
     │                           │                           │                           │
     │                           │ 3. Verify JWT token       │                           │
     │                           │    Extract user_id        │                           │
     │                           │                           │                           │
     │                           │ 4. Generate PKCE + state  │                           │
     │                           │    Store with user_id     │                           │
     │                           │    linking_mode: true     │                           │
     │                           │                           │                           │
     │ 5-14: Same OAuth flow with Google                     │                           │
     │                           │                           │                           │
     │                           │ 15. Check if Google account│                          │
     │                           │     already linked        │                           │
     │                           │───────────────────────────────────────────────────────>│
     │                           │                           │                           │
     │                           │ 16. Not linked to any user│                           │
     │                           │<───────────────────────────────────────────────────────│
     │                           │                           │                           │
     │                           │ 17. Add to social_connections array                   │
     │                           │     for user_id from state│                           │
     │                           │───────────────────────────────────────────────────────>│
     │                           │                           │                           │
     │ 18. Response: success     │                           │                           │
     │     (no new tokens)       │                           │                           │
     │<──────────────────────────│                           │                           │
     │                           │                           │                           │
     │ 19. Show success message  │                           │                           │
     │     User can now login    │                           │                           │
     │     with Google or password│                          │                           │
```

---

## 4. Account Already Exists (Require Explicit Linking)

```
┌─────────┐                 ┌──────────┐                 ┌────────┐                 ┌─────────┐
│ Browser │                 │   API    │                 │ Google │                 │ MongoDB │
└────┬────┘                 └────┬─────┘                 └───┬────┘                 └────┬────┘
     │                           │                           │                           │
     │ Steps 1-14: Standard OAuth flow                       │                           │
     │                           │                           │                           │
     │                           │ 15. Check if user exists  │                           │
     │                           │     with email            │                           │
     │                           │───────────────────────────────────────────────────────>│
     │                           │                           │                           │
     │                           │ 16. User found with       │                           │
     │                           │     hashed_password (not OAuth)                       │
     │                           │<───────────────────────────────────────────────────────│
     │                           │                           │                           │
     │                           │ 17. Return error:         │                           │
     │                           │     action_required:      │                           │
     │                           │     "login_and_link"      │                           │
     │                           │                           │                           │
     │ 18. Response: error       │                           │                           │
     │<──────────────────────────│                           │                           │
     │                           │                           │                           │
     │ 19. Show message:         │                           │                           │
     │     "Account exists.      │                           │                           │
     │      Please login with    │                           │                           │
     │      password and link    │                           │                           │
     │      Google account."     │                           │                           │
     │                           │                           │                           │
     │ 20. Redirect to login     │                           │                           │
```

---

## 5. PKCE Flow Detail

```
PKCE (Proof Key for Code Exchange) prevents authorization code interception attacks

┌─────────────────────────────────────────────────────────────────────────────┐
│                          Client (Serelo API)                                │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ 1. Generate code_verifier
                                    │    Random string (128 chars)
                                    │    Example: "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
                                    │
                                    ▼
                                    │ 2. Generate code_challenge
                                    │    SHA256(code_verifier)
                                    │    Base64URL encode
                                    │    Example: "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"
                                    │
                                    ▼
                                    │ 3. Store code_verifier in Redis
                                    │    Key: oauth_state:{state_token}
                                    │    TTL: 10 minutes
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    Authorization Request (to Google)                        │
│                                                                             │
│  GET https://accounts.google.com/o/oauth2/v2/auth                          │
│    ?client_id=xxxxx                                                         │
│    &redirect_uri=https://app.serelo...                                     │
│    &response_type=code                                                      │
│    &scope=openid email profile                                             │
│    &state=random_state_token                                               │
│    &code_challenge=E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM            │
│    &code_challenge_method=S256                                             │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ 4. Google stores code_challenge
                                    │    User authenticates
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    Authorization Response (from Google)                     │
│                                                                             │
│  302 Redirect to: https://app.serelo.../auth/callback/google               │
│    ?code=4/0AX4XfWh...authorization_code                                   │
│    &state=random_state_token                                               │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ 5. Retrieve code_verifier from Redis
                                    │    using state_token
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Token Request (to Google)                            │
│                                                                             │
│  POST https://oauth2.googleapis.com/token                                   │
│    client_id=xxxxx                                                          │
│    client_secret=xxxxx                                                      │
│    code=4/0AX4XfWh...authorization_code                                    │
│    code_verifier=dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk              │
│    grant_type=authorization_code                                            │
│    redirect_uri=https://app.serelo...                                      │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ 6. Google verifies:
                                    │    SHA256(code_verifier) == code_challenge
                                    │    If match: issue access token
                                    │    If no match: reject
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Token Response (from Google)                         │
│                                                                             │
│  {                                                                          │
│    "access_token": "ya29.a0AfH6SMBx...",                                   │
│    "expires_in": 3599,                                                      │
│    "token_type": "Bearer",                                                  │
│    "scope": "openid email profile",                                        │
│    "id_token": "eyJhbGciOiJSUzI1NiI..."                                    │
│  }                                                                          │
└─────────────────────────────────────────────────────────────────────────────┘

Security Benefits:
✅ Even if authorization code is intercepted, attacker cannot exchange it
✅ code_verifier never sent to Google (only SHA256 hash)
✅ Protects against MITM attacks on redirect
```

---

## 6. State Parameter Security

```
State Parameter Flow (CSRF Protection)

┌─────────────────────────────────────────────────────────────────────────────┐
│                              Generate State                                 │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ 1. Generate random state token
                                    │    secrets.token_urlsafe(32)
                                    │    Example: "xyzABC123..."
                                    │
                                    ▼
                                    │ 2. Sign with HMAC-SHA256
                                    │    HMAC(OAUTH_STATE_SECRET, state_token)
                                    │    Signature: "abc123def456..."
                                    │
                                    ▼
                                    │ 3. Store in Redis
                                    │    Key: oauth_state:xyzABC123...
                                    │    Value: {
                                    │      signature: "abc123def456...",
                                    │      code_verifier: "...",
                                    │      provider: "google",
                                    │      linking_mode: false,
                                    │      user_id: null,
                                    │      created_at: "2025-10-19T..."
                                    │    }
                                    │    TTL: 10 minutes
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                      Send to Google with state param                        │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ 4. Google includes state in redirect
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            Validate State                                   │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ 5. Retrieve from Redis
                                    │    Key: oauth_state:xyzABC123...
                                    │
                                    ▼
                                    │ 6. Verify HMAC signature
                                    │    Expected: HMAC(SECRET, state_token)
                                    │    Actual: signature from Redis
                                    │    If mismatch: REJECT
                                    │
                                    ▼
                                    │ 7. Check expiry
                                    │    If > 10 minutes: REJECT
                                    │
                                    ▼
                                    │ 8. Delete state (one-time use)
                                    │    CSRF protection complete
                                    │
                                    ▼
                                Continue with token exchange

Security Benefits:
✅ Prevents CSRF attacks
✅ State cannot be forged (HMAC signature)
✅ State expires after 10 minutes
✅ One-time use (deleted after validation)
✅ Stores additional context (linking mode, user_id)
```

---

## Key Security Features

| Feature | Implementation | Protection Against |
|---------|----------------|---------------------|
| **PKCE** | SHA256 code challenge | Authorization code interception |
| **State Parameter** | HMAC-signed, Redis-stored | CSRF attacks |
| **TTL** | 10-minute expiry | Replay attacks |
| **One-Time Use** | Deleted after validation | Replay attacks |
| **HTTPS** | TLS 1.2+ required | MITM attacks |
| **Secret Rotation** | Environment variables | Credential compromise |

---

## Error Handling Flows

```
Common Error Scenarios

1. User Cancels OAuth
   Google redirects with: ?error=access_denied
   → Show friendly message: "Sign in cancelled"
   → Redirect to login page

2. Invalid State Token
   State not found in Redis or HMAC mismatch
   → Return 400: "Invalid or expired OAuth state"
   → User must restart OAuth flow

3. Email Not Provided
   Google doesn't return email (user denied)
   → Return 400: "Email not provided by OAuth provider"
   → User must allow email access

4. Account Already Linked
   Try to link Google account already linked to different user
   → Return 400: "This Google account is already linked"
   → User must use different Google account

5. Token Exchange Failed
   Google rejects code or code_verifier
   → Return 500: "OAuth authentication failed"
   → Log error, user retries
```

---

**Legend:**
- `→` : Data flow
- `│` : Vertical flow
- `▼` : Process step
- `✅` : Security feature
