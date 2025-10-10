# CSRF Protection Integration Guide - Frontend

**Date:** October 10, 2025
**Related Story:** Story 3 (CSRF Protection)
**Breaking Changes:** Yes - State-changing requests require CSRF token
**Status:** Required for production deployment

---

## Table of Contents

1. [Overview](#overview)
2. [What is CSRF](#what-is-csrf)
3. [How CSRF Protection Works](#how-csrf-protection-works)
4. [API Changes](#api-changes)
5. [Implementation Steps](#implementation-steps)
6. [Code Examples](#code-examples)
7. [Testing](#testing)
8. [Common Issues](#common-issues)
9. [Security Considerations](#security-considerations)

---

## Overview

The backend has implemented **CSRF (Cross-Site Request Forgery) protection** using double-submit cookie pattern. This protects users from malicious websites that try to trick them into performing unwanted actions on your site.

### Key Changes

- ✅ **CSRF token required for POST/PUT/PATCH/DELETE requests**
- ✅ **New `/auth/csrf-token` endpoint to generate tokens**
- ✅ **Token must be sent in `X-CSRF-Token` header**
- ✅ **GET/HEAD/OPTIONS requests exempt (no token needed)**

### Who Needs This

**All frontend developers** implementing forms or state-changing operations (create, update, delete).

---

## What is CSRF?

### The Attack Scenario

```
1. User logs into your-app.com (receives auth cookie)
2. User visits evil.com while still logged in
3. evil.com serves malicious HTML:

<form action="https://your-app.com/api/v1/projects/123" method="POST">
  <input type="hidden" name="_method" value="DELETE">
</form>
<script>
  // Automatically submit form
  document.forms[0].submit();
</script>

4. Browser sends request to your-app.com WITH user's auth cookie
5. Your backend thinks it's a legitimate request
6. Project 123 deleted without user's consent!
```

### How CSRF Protection Prevents This

```
1. User logs into your-app.com
2. Frontend fetches CSRF token from /csrf-token
3. Backend generates token pair:
   - csrf_token: "abc123" (plain token)
   - signed_token: "def456" (signed with secret)
4. Backend sets signed_token in HttpOnly cookie
5. Backend returns plain token in JSON
6. Frontend stores plain token and includes in X-CSRF-Token header

When evil.com tries to attack:
- ❌ evil.com doesn't have access to the plain token (different origin)
- ❌ evil.com can't read your cookies (HttpOnly)
- ❌ evil.com can't include X-CSRF-Token header
- ✅ Backend rejects request: 403 CSRF_TOKEN_INVALID
```

---

## How CSRF Protection Works

### Double-Submit Cookie Pattern

```
┌─────────┐                               ┌─────────┐
│ Browser │                               │ Backend │
└────┬────┘                               └────┬────┘
     │                                         │
     │  1. GET /auth/csrf-token                │
     │ ──────────────────────────────────────> │
     │                                         │
     │  2. Generate token pair                 │
     │     - Plain: "abc123"                   │
     │     - Signed: "def456" (HMAC signed)    │
     │                                         │
     │  3. Response:                           │
     │     JSON: {"csrf_token": "abc123"}      │
     │     Cookie: fastapi_csrf_token=def456   │
     │ <────────────────────────────────────── │
     │                                         │
     │  4. Store plain token in memory/state   │
     │                                         │
     │  5. POST /api/v1/projects               │
     │     Header: X-CSRF-Token: abc123        │
     │     Cookie: fastapi_csrf_token=def456   │
     │ ──────────────────────────────────────> │
     │                                         │
     │  6. Validate:                           │
     │     - Extract header token: "abc123"    │
     │     - Extract cookie token: "def456"    │
     │     - Verify: sign("abc123") == "def456"│
     │     ✅ Valid - Process request          │
     │                                         │
     │  7. Response: 200 OK                    │
     │ <────────────────────────────────────── │
     │                                         │
```

### Token Lifecycle

```
1. Token Generation:
   - Frontend calls GET /auth/csrf-token
   - Backend generates random token + signs it
   - Tokens stored: plain in JSON, signed in cookie

2. Token Usage:
   - Frontend includes plain token in X-CSRF-Token header
   - Browser automatically sends cookie (signed token)
   - Backend validates they match

3. Token Refresh:
   - Tokens typically valid for session duration
   - If token expires: GET /auth/csrf-token again
   - Store new token for subsequent requests

4. Token Expiry:
   - Cookie expires with session (no max-age set)
   - If backend returns 403 CSRF_TOKEN_INVALID:
     * Fetch new token
     * Retry original request
```

---

## API Changes

### CSRF Token Endpoint (NEW)

**Endpoint:** `GET /api/v1/auth/csrf-token`

**Request:**
```
No request body
```

**Response:**
```json
{
  "csrf_token": "IjZkMjM4YzVlZDg3MDQ4YmY5NjI1ZWMwYjg3NGU1NWQ0Ig.ZyPQVg.KGxHF_eN2FmE1xKxVZHUQN0EY7I"
}
```

**Response Headers:**
```
Set-Cookie: fastapi-csrf-token=IjZkMjM4YzVlZDg3MDQ4YmY5NjI1ZWMwYjg3NGU1NWQ0Ig.ZyPQVg.KGxHF_eN2FmE1xKxVZHUQN0EY7I; HttpOnly; Path=/; SameSite=Lax
```

**Purpose:**
- Generates CSRF token pair
- Returns plain token in JSON (for header)
- Sets signed token in cookie (for validation)

### Protected Endpoints

**Methods Requiring CSRF Token:**
- POST (create operations)
- PUT (full update operations)
- PATCH (partial update operations)
- DELETE (delete operations)

**Methods Exempt (No Token Needed):**
- GET (read operations)
- HEAD (metadata operations)
- OPTIONS (CORS preflight)

**Error Response (Missing/Invalid Token):**
```json
{
  "detail": "CSRF_TOKEN_INVALID"
}
```
HTTP Status: 403 Forbidden

---

## Implementation Steps

### Step 1: Create CSRF Service

```javascript
// src/services/csrfService.js

class CsrfService {
  constructor() {
    this.apiBaseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
    this.csrfToken = null;
  }

  /**
   * Fetch CSRF token from backend
   * Call this once on app initialization or when token expires
   */
  async fetchToken() {
    try {
      const response = await fetch(`${this.apiBaseUrl}/api/v1/auth/csrf-token`, {
        method: 'GET',
        credentials: 'include'  // Required to receive cookie
      });

      if (!response.ok) {
        throw new Error('Failed to fetch CSRF token');
      }

      const data = await response.json();
      this.csrfToken = data.csrf_token;
      
      console.log('CSRF token fetched successfully');
      return this.csrfToken;
    } catch (error) {
      console.error('Error fetching CSRF token:', error);
      throw error;
    }
  }

  /**
   * Get current CSRF token
   * Fetches new token if not available
   */
  async getToken() {
    if (!this.csrfToken) {
      await this.fetchToken();
    }
    return this.csrfToken;
  }

  /**
   * Clear stored token
   * Call this when token expires or on logout
   */
  clearToken() {
    this.csrfToken = null;
  }

  /**
   * Check if method requires CSRF token
   */
  requiresToken(method) {
    const protectedMethods = ['POST', 'PUT', 'PATCH', 'DELETE'];
    return protectedMethods.includes(method.toUpperCase());
  }
}

// Export singleton instance
export const csrfService = new CsrfService();
```

### Step 2: Update API Client

```javascript
// src/api/client.js

import { csrfService } from '../services/csrfService';

export async function apiRequest(endpoint, options = {}) {
  const url = `${import.meta.env.VITE_API_URL || 'http://localhost:8000'}${endpoint}`;
  
  const config = {
    ...options,
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      ...options.headers
    }
  };

  // Add access token if available
  const accessToken = localStorage.getItem('access_token');
  if (accessToken) {
    config.headers['Authorization'] = `Bearer ${accessToken}`;
  }

  // Add CSRF token for protected methods
  const method = options.method?.toUpperCase() || 'GET';
  if (csrfService.requiresToken(method)) {
    const csrfToken = await csrfService.getToken();
    config.headers['X-CSRF-Token'] = csrfToken;
  }

  let response = await fetch(url, config);

  // Handle CSRF token expiration
  if (response.status === 403) {
    const error = await response.json();
    if (error.detail === 'CSRF_TOKEN_INVALID' && !options._csrfRetry) {
      console.log('CSRF token expired, fetching new token...');
      
      // Fetch new token
      await csrfService.fetchToken();
      
      // Retry request with new token
      const newCsrfToken = await csrfService.getToken();
      config.headers['X-CSRF-Token'] = newCsrfToken;
      
      response = await fetch(url, { ...config, _csrfRetry: true });
    }
  }

  // Handle authentication token expiration
  if (response.status === 401 && !options._authRetry) {
    // Try to refresh token
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      config.headers['Authorization'] = `Bearer ${localStorage.getItem('access_token')}`;
      response = await fetch(url, { ...config, _authRetry: true });
    } else {
      window.location.href = '/login';
    }
  }

  return response;
}
```

### Step 3: Initialize CSRF on App Load

```javascript
// src/main.jsx (React + Vite)

import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import { csrfService } from './services/csrfService';

// Fetch CSRF token on app initialization
csrfService.fetchToken().catch(error => {
  console.error('Failed to initialize CSRF token:', error);
});

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
```

### Step 4: Use in Components

```jsx
// src/components/CreateProject.jsx

import { useState } from 'react';
import { apiRequest } from '../api/client';

export function CreateProject() {
  const [name, setName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      // CSRF token automatically added by apiRequest
      const response = await apiRequest('/api/v1/projects', {
        method: 'POST',
        body: JSON.stringify({ name })
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Failed to create project');
      }

      const project = await response.json();
      console.log('Project created:', project);
      
      // Reset form
      setName('');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit}>
      <input
        type="text"
        value={name}
        onChange={(e) => setName(e.target.value)}
        placeholder="Project name"
        required
      />
      {error && <div className="error">{error}</div>}
      <button type="submit" disabled={loading}>
        {loading ? 'Creating...' : 'Create Project'}
      </button>
    </form>
  );
}
```

---

## Code Examples

### Axios Integration

```javascript
// src/api/axiosClient.js

import axios from 'axios';
import { csrfService } from '../services/csrfService';

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json'
  }
});

// Request interceptor - Add CSRF token
apiClient.interceptors.request.use(
  async (config) => {
    // Add access token
    const accessToken = localStorage.getItem('access_token');
    if (accessToken) {
      config.headers.Authorization = `Bearer ${accessToken}`;
    }

    // Add CSRF token for protected methods
    if (csrfService.requiresToken(config.method)) {
      const csrfToken = await csrfService.getToken();
      config.headers['X-CSRF-Token'] = csrfToken;
    }

    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor - Handle CSRF errors
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // Handle CSRF token expiration
    if (error.response?.status === 403 && 
        error.response?.data?.detail === 'CSRF_TOKEN_INVALID' &&
        !originalRequest._csrfRetry) {
      
      originalRequest._csrfRetry = true;

      // Fetch new CSRF token
      await csrfService.fetchToken();
      const newToken = await csrfService.getToken();
      originalRequest.headers['X-CSRF-Token'] = newToken;

      return apiClient(originalRequest);
    }

    // Handle auth token expiration
    if (error.response?.status === 401 && !originalRequest._authRetry) {
      originalRequest._authRetry = true;
      
      try {
        await refreshAccessToken();
        const accessToken = localStorage.getItem('access_token');
        originalRequest.headers.Authorization = `Bearer ${accessToken}`;
        return apiClient(originalRequest);
      } catch (refreshError) {
        window.location.href = '/login';
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

export default apiClient;
```

### React Hook for CSRF

```javascript
// src/hooks/useCsrf.js

import { useEffect, useState } from 'react';
import { csrfService } from '../services/csrfService';

export function useCsrf() {
  const [token, setToken] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchToken();
  }, []);

  const fetchToken = async () => {
    setLoading(true);
    setError(null);
    try {
      const newToken = await csrfService.fetchToken();
      setToken(newToken);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const refreshToken = () => {
    return fetchToken();
  };

  return { token, loading, error, refreshToken };
}

// Usage in component
function MyComponent() {
  const { token, loading, error } = useCsrf();

  if (loading) return <div>Loading CSRF token...</div>;
  if (error) return <div>Error: {error}</div>;

  return <div>CSRF token loaded: {token ? '✓' : '✗'}</div>;
}
```

### Form Component with CSRF

```jsx
// src/components/DeleteProject.jsx

import { useState } from 'react';
import { apiRequest } from '../api/client';

export function DeleteProject({ projectId, onDeleted }) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleDelete = async () => {
    if (!confirm('Are you sure you want to delete this project?')) {
      return;
    }

    setLoading(true);
    setError('');

    try {
      // CSRF token automatically added by apiRequest
      const response = await apiRequest(`/api/v1/projects/${projectId}`, {
        method: 'DELETE'
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Failed to delete project');
      }

      console.log('Project deleted successfully');
      onDeleted?.();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      {error && <div className="error">{error}</div>}
      <button onClick={handleDelete} disabled={loading}>
        {loading ? 'Deleting...' : 'Delete Project'}
      </button>
    </div>
  );
}
```

### Complete CRUD Example

```javascript
// src/api/projects.js

import { apiRequest } from './client';

export const projectsApi = {
  // GET - No CSRF token needed
  async getAll() {
    const response = await apiRequest('/api/v1/projects', {
      method: 'GET'
    });
    return response.json();
  },

  // GET - No CSRF token needed
  async getById(id) {
    const response = await apiRequest(`/api/v1/projects/${id}`, {
      method: 'GET'
    });
    return response.json();
  },

  // POST - CSRF token automatically added
  async create(data) {
    const response = await apiRequest('/api/v1/projects', {
      method: 'POST',
      body: JSON.stringify(data)
    });
    return response.json();
  },

  // PUT - CSRF token automatically added
  async update(id, data) {
    const response = await apiRequest(`/api/v1/projects/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data)
    });
    return response.json();
  },

  // PATCH - CSRF token automatically added
  async partialUpdate(id, data) {
    const response = await apiRequest(`/api/v1/projects/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data)
    });
    return response.json();
  },

  // DELETE - CSRF token automatically added
  async delete(id) {
    const response = await apiRequest(`/api/v1/projects/${id}`, {
      method: 'DELETE'
    });
    return response.status === 204 ? null : response.json();
  }
};
```

---

## Testing

### Manual Testing

#### 1. Test Token Generation

```bash
# Open browser DevTools (F12)
# Console tab:

// Fetch CSRF token
const response = await fetch('http://localhost:8000/api/v1/auth/csrf-token', {
  credentials: 'include'
});
const data = await response.json();
console.log('CSRF Token:', data.csrf_token);

// Check Application tab → Cookies
// Look for "fastapi-csrf-token" cookie with HttpOnly flag
```

#### 2. Test Protected Request Without Token

```bash
# Should fail with 403
const response = await fetch('http://localhost:8000/api/v1/projects', {
  method: 'POST',
  credentials: 'include',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ name: 'Test Project' })
});

console.log(response.status);  // 403
const error = await response.json();
console.log(error.detail);  // "CSRF_TOKEN_INVALID"
```

#### 3. Test Protected Request With Token

```bash
# Should succeed with 200/201
const tokenResponse = await fetch('http://localhost:8000/api/v1/auth/csrf-token', {
  credentials: 'include'
});
const { csrf_token } = await tokenResponse.json();

const response = await fetch('http://localhost:8000/api/v1/projects', {
  method: 'POST',
  credentials: 'include',
  headers: {
    'Content-Type': 'application/json',
    'X-CSRF-Token': csrf_token
  },
  body: JSON.stringify({ name: 'Test Project' })
});

console.log(response.status);  // 200 or 201
```

### Automated Tests (Jest + Testing Library)

```javascript
// src/services/__tests__/csrfService.test.js

import { csrfService } from '../csrfService';

global.fetch = jest.fn();

describe('CsrfService', () => {
  beforeEach(() => {
    fetch.mockClear();
    csrfService.clearToken();
  });

  test('fetchToken retrieves and stores token', async () => {
    const mockToken = 'test_csrf_token_123';
    
    fetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({ csrf_token: mockToken })
    });

    const token = await csrfService.fetchToken();

    expect(token).toBe(mockToken);
    expect(csrfService.csrfToken).toBe(mockToken);
    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining('/auth/csrf-token'),
      expect.objectContaining({
        method: 'GET',
        credentials: 'include'
      })
    );
  });

  test('getToken fetches if not available', async () => {
    const mockToken = 'test_csrf_token_456';
    
    fetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({ csrf_token: mockToken })
    });

    const token = await csrfService.getToken();

    expect(token).toBe(mockToken);
    expect(fetch).toHaveBeenCalledTimes(1);
  });

  test('getToken returns cached token', async () => {
    csrfService.csrfToken = 'cached_token';

    const token = await csrfService.getToken();

    expect(token).toBe('cached_token');
    expect(fetch).not.toHaveBeenCalled();
  });

  test('requiresToken identifies protected methods', () => {
    expect(csrfService.requiresToken('POST')).toBe(true);
    expect(csrfService.requiresToken('PUT')).toBe(true);
    expect(csrfService.requiresToken('PATCH')).toBe(true);
    expect(csrfService.requiresToken('DELETE')).toBe(true);
    expect(csrfService.requiresToken('GET')).toBe(false);
    expect(csrfService.requiresToken('HEAD')).toBe(false);
    expect(csrfService.requiresToken('OPTIONS')).toBe(false);
  });

  test('clearToken removes stored token', () => {
    csrfService.csrfToken = 'test_token';
    csrfService.clearToken();
    expect(csrfService.csrfToken).toBeNull();
  });
});
```

### Integration Test Example

```javascript
// src/api/__tests__/projects.integration.test.js

import { projectsApi } from '../projects';
import { csrfService } from '../../services/csrfService';

// Mock CSRF service
jest.mock('../../services/csrfService');

describe('Projects API Integration', () => {
  beforeEach(() => {
    csrfService.getToken.mockResolvedValue('test_csrf_token');
    csrfService.requiresToken.mockImplementation((method) =>
      ['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)
    );
    global.fetch = jest.fn();
  });

  test('create project includes CSRF token', async () => {
    fetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({ id: '123', name: 'Test Project' })
    });

    await projectsApi.create({ name: 'Test Project' });

    expect(fetch).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({
        headers: expect.objectContaining({
          'X-CSRF-Token': 'test_csrf_token'
        })
      })
    );
  });

  test('get projects does not include CSRF token', async () => {
    fetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ([])
    });

    await projectsApi.getAll();

    expect(fetch).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({
        headers: expect.not.objectContaining({
          'X-CSRF-Token': expect.any(String)
        })
      })
    );
  });
});
```

---

## Common Issues

### Issue 1: 403 CSRF_TOKEN_INVALID on All Requests

**Symptom:** All POST/PUT/PATCH/DELETE requests return 403 with "CSRF_TOKEN_INVALID".

**Causes:**
- CSRF token not being sent in header
- Header name incorrect (should be `X-CSRF-Token`)
- Token not fetched from backend
- Cookie not being sent (missing `credentials: 'include'`)

**Solutions:**

```javascript
// ✅ Check CSRF token is fetched
const token = await csrfService.getToken();
console.log('CSRF Token:', token);  // Should not be null

// ✅ Check header name is correct
headers: {
  'X-CSRF-Token': token  // Correct (case-sensitive!)
}

// NOT:
headers: {
  'X-Csrf-Token': token,   // ❌ Wrong case
  'CSRF-Token': token,     // ❌ Missing X-
  'csrf_token': token      // ❌ Wrong format
}

// ✅ Check credentials: 'include'
fetch(url, {
  credentials: 'include'  // REQUIRED for cookie
});

// ✅ Check browser DevTools → Application → Cookies
// Verify "fastapi-csrf-token" cookie exists
```

### Issue 2: CORS Errors with CSRF Token

**Symptom:** Browser console shows "CORS policy: Request header field X-CSRF-Token is not allowed".

**Causes:**
- Backend CORS not configured to allow custom headers

**Solutions:**

```python
# backend/app/main.py

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],  # ✅ Allows all headers including X-CSRF-Token
    expose_headers=["*"]
)

# Or explicitly list headers:
allow_headers=["Content-Type", "Authorization", "X-CSRF-Token"]
```

### Issue 3: Token Expires/Invalidates

**Symptom:** CSRF token works initially, then starts failing after some time.

**Causes:**
- Cookie expired (session ended)
- Server restarted (in-memory cookie secret changed)
- Token not refreshed after logout/login

**Solutions:**

```javascript
// ✅ Refresh token after login
async function login(username, password) {
  const response = await authService.login(username, password);
  
  // Fetch new CSRF token after login
  await csrfService.fetchToken();
  
  return response;
}

// ✅ Clear token on logout
async function logout() {
  await authService.logout();
  
  // Clear CSRF token
  csrfService.clearToken();
}

// ✅ Automatic retry on 403 CSRF_TOKEN_INVALID
if (response.status === 403 && error.detail === 'CSRF_TOKEN_INVALID') {
  await csrfService.fetchToken();  // Fetch new token
  // Retry request with new token
}
```

### Issue 4: Token Not Being Sent Automatically

**Symptom:** Manual curl works but browser requests fail.

**Causes:**
- Hardcoded fetch/axios without CSRF integration
- Using different API client instances
- Bypassing centralized apiRequest function

**Solutions:**

```javascript
// ❌ WRONG - Direct fetch without CSRF
async function createProject(data) {
  return fetch('/api/v1/projects', {
    method: 'POST',
    body: JSON.stringify(data)
  });
}

// ✅ CORRECT - Use centralized API client
import { apiRequest } from '../api/client';

async function createProject(data) {
  return apiRequest('/api/v1/projects', {
    method: 'POST',
    body: JSON.stringify(data)
  });
}

// ✅ Or use configured axios instance
import apiClient from '../api/axiosClient';

async function createProject(data) {
  return apiClient.post('/api/v1/projects', data);
}
```

---

## Security Considerations

### 1. Token Storage

**Current:** CSRF token stored in memory (JavaScript variable)

**Alternatives:**
- ✅ Memory (current) - Best for SPAs, cleared on page refresh
- ❌ localStorage - Accessible from all tabs, potential XSS risk
- ❌ sessionStorage - Better than localStorage, but still XSS risk

**Recommendation:** Keep in memory. Fetch new token on page refresh.

### 2. Token Scope

**Current:** Single CSRF token for all requests

**Considerations:**
- ✅ Simple to implement and manage
- ✅ Single round-trip to backend
- ⚠️ Token shared across all operations
- ⚠️ If token leaks, all operations vulnerable

**Future Enhancement:** Per-operation tokens for sensitive actions

```javascript
// Future: Per-operation tokens
async function deleteProject(id) {
  // Fetch fresh token specifically for this delete operation
  const csrfToken = await csrfService.fetchToken({ operation: 'delete_project' });
  
  return apiRequest(`/api/v1/projects/${id}`, {
    method: 'DELETE',
    headers: { 'X-CSRF-Token': csrfToken }
  });
}
```

### 3. Double-Submit vs Synchronizer Token

**Current:** Double-submit cookie pattern

**How It Works:**
- Plain token in JavaScript
- Signed token in cookie
- Backend verifies they match

**Alternative:** Synchronizer token pattern
- Token stored in backend session
- Frontend sends token, backend validates against session

**Why Double-Submit:**
- ✅ Stateless (no server-side session storage needed)
- ✅ Works with JWT authentication
- ✅ Scales horizontally (no session replication)
- ⚠️ Slightly weaker than synchronizer token (if attacker can set cookie)

### 4. SameSite Cookie Attribute

**Current:** `SameSite=Lax` for CSRF token cookie

**Tradeoff:**
- ✅ Provides basic CSRF protection at browser level
- ✅ Compatible with OAuth redirects
- ⚠️ Less strict than `SameSite=Strict`

**Why Lax (not Strict):**
- CSRF token cookie needs to be sent on top-level navigation
- Strict would block external links to your site
- Lax provides good balance of security and usability

---

## Next Steps

1. ✅ Implement CSRF service (`csrfService.js`)
2. ✅ Update API client to include CSRF token in protected requests
3. ✅ Initialize CSRF token on app load
4. ✅ Add automatic retry logic for expired tokens
5. ✅ Test all CRUD operations
6. ✅ Verify CSRF protection with browser DevTools
7. ✅ Update error handling for 403 CSRF_TOKEN_INVALID
8. ✅ Clear CSRF token on logout
9. ✅ Test CORS configuration
10. ✅ Document CSRF flow for team

---

## FAQ

**Q: Do I need CSRF protection if I'm using JWT tokens?**
A: Yes! CSRF protection is complementary to authentication. JWT proves who you are, CSRF proves the request originated from your legitimate frontend.

**Q: Why not just rely on SameSite cookies?**
A: SameSite is a great defense-in-depth measure, but not all browsers support it consistently. Explicit CSRF tokens provide universal protection.

**Q: Can I skip CSRF for GET requests?**
A: Yes, GET requests are exempt because they should be idempotent (read-only). State-changing operations should always use POST/PUT/PATCH/DELETE.

**Q: What if my API is consumed by mobile apps?**
A: Mobile apps typically don't need CSRF protection (no browser, no cookies). Consider adding a bypass mechanism or API key authentication for mobile clients.

**Q: How do I test CSRF protection in development?**
A: Use browser DevTools to verify tokens are being sent. For automated tests, mock the CSRF service to return test tokens.

---

**Document Version:** 1.0
**Last Updated:** October 10, 2025
**Author:** Frontend Integration Team
**Related:** Story 3 (CSRF Protection), HttpOnly Cookies Migration Guide
