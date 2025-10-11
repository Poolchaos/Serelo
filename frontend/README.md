# Artemis Innovations - Frontend

Modern, secure React frontend built with Vite, TypeScript, and Tailwind CSS.

## 🚀 Tech Stack

- **React 18.2.0** - UI framework
- **Vite 5.0.8** - Build tool and dev server
- **TypeScript 5.2.2** - Type safety
- **React Router 6.20.0** - Client-side routing
- **Axios 1.6.2** - HTTP client
- **Zustand 4.4.7** - State management
- **Tailwind CSS 3.3.6** - Utility-first CSS

## 🔒 Security Features

- **HttpOnly Cookies**: Refresh tokens stored in secure, HTTP-only cookies (never accessible to JavaScript)
- **CSRF Protection**: Double-submit cookie pattern with automatic token injection
- **Automatic Token Refresh**: Access tokens refreshed every 14 minutes
- **Protected Routes**: Authentication required for sensitive pages
- **Secure API Client**: Axios interceptors handle token management and error recovery

## 📋 Prerequisites

- Node.js 18+ and npm 9+
- Backend API running on `http://localhost:8000` (see `../backend/README.md`)

## 🛠️ Installation

1. **Install dependencies:**
   ```bash
   npm install
   ```

2. **Configure environment:**
   ```bash
   # Copy the example environment file
   cp .env.example .env.development

   # Edit .env.development if needed (default settings work for local development)
   ```

## 🚀 Development

1. **Start the development server:**
   ```bash
   npm run dev
   ```

   The app will be available at `http://localhost:3000`

2. **Backend proxy:**
   - All `/api/*` requests are automatically proxied to `http://localhost:8000`
   - No CORS issues in development!

3. **Available scripts:**
   ```bash
   npm run dev         # Start dev server with hot reload
   npm run build       # Build for production
   npm run preview     # Preview production build
   npm run lint        # Run ESLint
   npm run type-check  # Check TypeScript types
   ```

## 📁 Project Structure

```
frontend/
├── src/
│   ├── components/      # Reusable UI components
│   │   └── ProtectedRoute.tsx
│   ├── pages/          # Page components
│   │   ├── LoginPage.tsx
│   │   ├── RegisterPage.tsx
│   │   └── DashboardPage.tsx
│   ├── services/       # API and business logic
│   │   ├── apiClient.ts    # Axios instance with interceptors
│   │   ├── authService.ts  # Authentication management
│   │   └── csrfService.ts  # CSRF token handling
│   ├── App.tsx         # Main app component with routing
│   ├── main.tsx        # Application entry point
│   └── index.css       # Global styles
├── index.html          # HTML template
├── vite.config.ts      # Vite configuration
├── tsconfig.json       # TypeScript configuration
└── tailwind.config.js  # Tailwind CSS configuration
```

## 🔐 Security Implementation

### CSRF Protection

The `csrfService` handles CSRF tokens:
- Fetches token from `GET /api/v1/auth/csrf-token` on app initialization
- Automatically injects `X-CSRF-Token` header on POST/PUT/PATCH/DELETE requests
- Handles token refresh on `403 CSRF_TOKEN_INVALID` errors

### Authentication Flow

The `authService` manages authentication:
1. **Login**: POST to `/api/v1/auth/login`
   - Access token stored in localStorage (15-minute expiry)
   - Refresh token stored in HttpOnly cookie (30-day expiry)
   - Automatic refresh starts (14-minute interval)

2. **Token Refresh**: POST to `/api/v1/auth/refresh`
   - Refresh token sent automatically via HttpOnly cookie
   - New access token returned and stored
   - Happens every 14 minutes while user is active

3. **Logout**: POST to `/api/v1/auth/logout`
   - Clears access token from localStorage
   - Backend clears refresh token cookie
   - Stops automatic refresh interval

### API Client

The `apiClient` (Axios instance) includes interceptors:
- **Request Interceptor**: Adds `Authorization: Bearer <token>` and `X-CSRF-Token` headers
- **Response Interceptor**: Handles errors:
  - `403 CSRF_TOKEN_INVALID`: Fetches new CSRF token and retries
  - `401 Unauthorized`: Refreshes access token and retries, or redirects to login

All requests use `withCredentials: true` to include cookies.

## 🧪 Testing the Security Features

1. **Start backend and frontend:**
   ```bash
   # Terminal 1: Backend
   cd ../backend
   source venv/bin/activate  # or venv\Scripts\activate on Windows
   uvicorn app.main:app --reload

   # Terminal 2: Frontend
   cd frontend
   npm run dev
   ```

2. **Test authentication flow:**
   - Navigate to `http://localhost:3000`
   - Register a new account
   - Login with credentials
   - Check browser DevTools:
     - Application → Cookies: See `refresh_token` cookie (HttpOnly, Secure if HTTPS)
     - Console: See CSRF token logs
     - Network: See automatic token refresh every 14 minutes

3. **Test CSRF protection:**
   - Login and open DevTools Network tab
   - Create a project or make any POST request
   - Check request headers: `X-CSRF-Token` should be present
   - Backend will validate the token

4. **Test token refresh:**
   - Login and wait 14 minutes (or manually call `authService.refreshAccessToken()` in console)
   - Check Network tab: POST to `/api/v1/auth/refresh`
   - Access token in localStorage should be updated

5. **Test protected routes:**
   - Navigate to `/dashboard` without logging in
   - Should redirect to `/login`
   - Login and navigate to `/dashboard`
   - Should display dashboard

## 🐛 Troubleshooting

### "Cannot find module" errors
- Run `npm install` to install dependencies
- Check that `node_modules/` exists

### CSRF token errors (403)
- Backend must be running on `http://localhost:8000`
- Check browser console for CSRF logs
- Verify backend endpoint: `GET /api/v1/auth/csrf-token`

### Authentication not working
- Check backend is running
- Verify environment variables in `.env.development`
- Check browser DevTools → Application → Cookies for `refresh_token`
- Check browser console for error logs

### Token refresh not working
- Check browser console for refresh logs (every 14 minutes)
- Verify access token in localStorage is being updated
- Check Network tab for POST to `/api/v1/auth/refresh`

### CORS issues
- Vite proxy should handle this automatically
- Verify `vite.config.ts` has proxy configuration:
  ```typescript
  server: {
    proxy: {
      '/api': 'http://localhost:8000'
    }
  }
  ```

## 🔄 Environment Variables

Copy `.env.example` to `.env.development` and configure:

```bash
# Backend API URL (proxied by Vite dev server)
VITE_API_URL=http://localhost:8000

# Environment name
VITE_ENV=development
```

For production, create `.env.production`:
```bash
VITE_API_URL=https://your-production-api.com
VITE_ENV=production
```

## 📦 Building for Production

1. **Build the app:**
   ```bash
   npm run build
   ```

2. **Preview the build:**
   ```bash
   npm run preview
   ```

3. **Deploy:**
   - Build output is in `dist/`
   - Serve with any static file server (Nginx, Apache, Vercel, Netlify, etc.)
   - Ensure backend CORS settings allow your production domain

## 🚢 Docker Deployment

See `../docker-compose.yml` for containerized deployment with Nginx reverse proxy.

## 📚 Documentation

- [Backend API Documentation](../backend/README.md)
- [HTTPS Deployment Guide](../docs/Story%206/HTTPS_DEPLOYMENT.md)
- [HttpOnly Cookies Migration](../docs/Story%204/HTTPONLY_COOKIES_MIGRATION.md)
- [CSRF Integration Guide](../docs/Story%203/CSRF_INTEGRATION_GUIDE.md)

## 🤝 Contributing

1. Follow TypeScript strict mode
2. Use Tailwind CSS for styling (avoid inline styles)
3. Keep components small and focused
4. Add proper error handling
5. Test security features thoroughly

## 📝 License

MIT License - see LICENSE file for details
