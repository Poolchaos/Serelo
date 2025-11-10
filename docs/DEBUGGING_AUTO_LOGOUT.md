# Debugging Auto-Logout Issues

## Overview
This document explains how to debug unexpected auto-logout behavior using the enhanced logging added to the authentication system.

## Log Prefixes

All authentication-related logs use specific prefixes for easy filtering:

- **`[AUTH-LOGOUT]`** - Logout operations (initiated, completed)
- **`[AUTH-REFRESH]`** - Token refresh attempts and results
- **`[API-AUTH]`** - API client 401 handling (apiClient.ts)
- **`[HTTP-AUTH]`** - HTTP client 401 handling (httpClient.ts)

## Normal Flow (Token Refresh Success)

When working correctly, you'll see this sequence:

```
[API-AUTH] 401 received at 2025-11-08T15:30:00.000Z { endpoint: '/api/v1/jobs/xyz', method: 'GET', silentMode: true, hasAuthHeader: true }
[API-AUTH] Attempting token refresh...
[AUTH-REFRESH] Starting token refresh at 2025-11-08T15:30:00.100Z
[AUTH-REFRESH] Response received at 2025-11-08T15:30:00.250Z { status: 200, ok: true, statusText: 'OK' }
[AUTH-REFRESH] ✓ SUCCESS at 2025-11-08T15:30:00.300Z { tokenType: 'bearer', expiresIn: 900 }
[API-AUTH] ✓ Token refresh successful, retrying request
```

## Auto-Logout Trigger (Refresh Failed)

When auto-logout is triggered, you'll see:

```
[API-AUTH] 401 received at 2025-11-08T15:30:00.000Z { endpoint: '/api/v1/users/me', method: 'GET', silentMode: false, hasAuthHeader: true }
[API-AUTH] Attempting token refresh...
[AUTH-REFRESH] Starting token refresh at 2025-11-08T15:30:00.100Z
[AUTH-REFRESH] Response received at 2025-11-08T15:30:00.250Z { status: 401, ok: false, statusText: 'Unauthorized' }
[AUTH-REFRESH] ✗ FAILED at 2025-11-08T15:30:00.300Z { status: 401, statusText: 'Unauthorized', errorDetail: 'Refresh token expired', hasCookies: false }
[API-AUTH] ✗ Token refresh FAILED at 2025-11-08T15:30:00.350Z { endpoint: '/api/v1/users/me', silentMode: false }
[API-AUTH] 🚪 TRIGGERING AUTO-LOGOUT at 2025-11-08T15:30:00.400Z { reason: 'Token refresh returned false', endpoint: '/api/v1/users/me', userInitiated: false }
[AUTH-LOGOUT] Logout initiated at 2025-11-08T15:30:00.450Z { caller: 'at apiClient.interceptors.response ...', hasAccessToken: true, hasRefreshCookie: false }
[AUTH-LOGOUT] Backend logout successful at 2025-11-08T15:30:00.600Z
[AUTH-LOGOUT] ✓ Logout complete at 2025-11-08T15:30:00.650Z - all tokens cleared
```

## Silent Mode (Polling Requests)

Polling requests during generation use `silentMode: true` to prevent auto-logout:

```
[API-AUTH] 401 received at 2025-11-08T15:30:00.000Z { endpoint: '/api/v1/jobs/xyz', method: 'GET', silentMode: true, hasAuthHeader: true }
[API-AUTH] Attempting token refresh...
[AUTH-REFRESH] ✗ FAILED at 2025-11-08T15:30:00.300Z { ... }
[API-AUTH] ✗ Token refresh FAILED at 2025-11-08T15:30:00.350Z { endpoint: '/api/v1/jobs/xyz', silentMode: true }
[API-AUTH] Silent mode: NOT triggering logout
```

## Common Causes of Auto-Logout

### 1. **Refresh Token Expired (30 days)**
**Symptom:**
```
[AUTH-REFRESH] ✗ FAILED ... { status: 401, errorDetail: 'Refresh token expired', hasCookies: false }
```
**Cause:** User hasn't logged in for 30+ days
**Solution:** User needs to log in again

### 2. **Refresh Token Cookie Missing**
**Symptom:**
```
[AUTH-REFRESH] ✗ FAILED ... { hasCookies: false }
```
**Cause:** Cookie was cleared by browser, logout on another tab, or domain mismatch
**Solution:** Check FRONTEND_URL and cookie domain settings

### 3. **Backend Refresh Endpoint Error**
**Symptom:**
```
[AUTH-REFRESH] ✗ FAILED ... { status: 500, errorDetail: 'Internal server error' }
```
**Cause:** Backend database connection issue, Redis down, etc.
**Solution:** Check backend logs for errors in `/auth/refresh` endpoint

### 4. **Network/CORS Issues**
**Symptom:**
```
[AUTH-REFRESH] ✗ EXCEPTION ... { errorType: 'TypeError', message: 'Failed to fetch' }
```
**Cause:** Network connectivity, CORS misconfiguration, ad blocker
**Solution:** Check network tab, CORS headers, browser extensions

### 5. **Access Token Expired During Long Operation**
**Symptom:**
- User generates a post (5-10 minutes)
- After 15 minutes, gets logged out
**Cause:** Access token expires (15 min), but automatic refresh is only triggered on API requests
**Solution:** Proactive token refresh (see Enhancement below)

## How to Debug in Console

### Filter for Auth Logs
```javascript
// In browser DevTools Console, filter for:
/AUTH/
```

### Check Current Token State
```javascript
// Access token (expires in 15 min)
localStorage.getItem('access_token')

// Refresh token cookie (expires in 30 days)
document.cookie.includes('refresh_token')

// Check if authenticated
authService.isAuthenticated()
```

### Force a Token Refresh
```javascript
// Manually trigger refresh
authService.refreshAccessToken().then(success => console.log('Refresh success:', success))
```

## Enhancement: Proactive Token Refresh

**Current Behavior:**
- Access token expires after 15 minutes
- Refresh only happens when an API call returns 401
- If user is idle (no API calls), token expires silently

**Future Enhancement:**
- Proactively refresh token every 12-13 minutes during active sessions
- Especially important during long-running operations (generation, bulk processing)
- Implementation in `frontend/src/components/generation/GenerationBlockingModal.tsx`

## Timestamps in Logs

All log entries include ISO 8601 timestamps for correlation:
- `2025-11-08T15:30:00.000Z` - UTC time
- Allows tracking exact sequence of events
- Can correlate with backend logs (backend uses UTC too)

## Next Steps When Debugging

1. **Open DevTools Console** (`F12`)
2. **Filter for `/AUTH/`** to see only auth-related logs
3. **Reproduce the issue**
4. **Look for the 🚪 emoji** - that's where auto-logout was triggered
5. **Check the `reason` field** in the logout log
6. **Trace backwards** to see what caused the refresh failure
7. **Check `hasCookies`** field - `false` means refresh token is missing
8. **Correlate with backend logs** if needed using timestamps

## Backend Correlation

If you see auto-logout in frontend logs, check backend logs for:
```
POST /api/v1/auth/refresh - 401 (or 500)
```

Backend will log the specific reason (expired token, invalid token, Redis error, etc.)
