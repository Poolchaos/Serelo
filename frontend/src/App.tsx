import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { useEffect } from 'react';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { ForgotPasswordPage } from './pages/ForgotPasswordPage';
import { ResetPasswordPage } from './pages/ResetPasswordPage';
import { DashboardPage } from './pages/DashboardPage';
import { ProjectsPage } from './pages/ProjectsPage';
import { ProjectDetailPage } from './pages/ProjectDetailPage';
import { PostDetailPage } from './pages/PostDetailPage';
import { BulkGenerationPage } from './pages/BulkGenerationPage';
import { GeneratePage } from './pages/GeneratePage';
import { BillingPage } from './pages/BillingPage';
import { ProfilePage } from './pages/ProfilePage';
import { ProtectedRoute } from './components/ProtectedRoute';
import { ErrorBoundary } from './components/common/ErrorBoundary';
import { AuthProvider } from './contexts/AuthContext';
import { authService } from './services/authService';
import { securityHeadersService } from './services/securityService';
import { useAccessibility } from './hooks/useAccessibility';

function App() {
  // Initialize accessibility features
  useAccessibility({
    skipLinks: true,
    focusManagement: true,
    ariaAnnouncements: true,
    keyboardNavigation: true,
    landmarkRoles: true,
  });

  // Initialize security service on app start
  useEffect(() => {
    securityHeadersService.initialize();
    securityHeadersService.validateSecureContext();
  }, []);

  return (
    <ErrorBoundary>
      <AuthProvider>
        <div id="app-root">
          <BrowserRouter>
            <div id="main-content" role="main">
              <Toaster
                position="top-right"
                toastOptions={{
                  duration: 4000,
                  style: {
                    background: '#363636',
                    color: '#fff',
                  },
                  success: {
                  duration: 3000,
                  iconTheme: {
                    primary: '#10b981',
                    secondary: '#fff',
                  },
                },
                error: {
                  duration: 5000,
                  iconTheme: {
                    primary: '#ef4444',
                    secondary: '#fff',
                  },
                },
              }}
            />
            <Routes>
              {/* Public Routes - Redirect to dashboard if already authenticated */}
              <Route
                path="/login"
                element={
                  authService.isAuthenticated() ? (
                    <Navigate to="/dashboard" replace />
                  ) : (
                    <LoginPage />
                  )
                }
              />
              <Route
                path="/register"
                element={
                  authService.isAuthenticated() ? (
                    <Navigate to="/dashboard" replace />
                  ) : (
                    <RegisterPage />
                  )
                }
              />
              <Route
                path="/forgot-password"
                element={
                  authService.isAuthenticated() ? (
                    <Navigate to="/dashboard" replace />
                  ) : (
                    <ForgotPasswordPage />
                  )
                }
              />
              <Route
                path="/reset-password"
                element={<ResetPasswordPage />}
              />

              {/* Protected Routes */}
              <Route
                path="/dashboard"
                element={
                  <ProtectedRoute>
                    <DashboardPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/projects"
                element={
                  <ProtectedRoute>
                    <ProjectsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/projects/:projectId"
                element={
                  <ProtectedRoute>
                    <ProjectDetailPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/projects/:projectId/bulk"
                element={
                  <ProtectedRoute>
                    <BulkGenerationPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/generate"
                element={
                  <ProtectedRoute>
                    <GeneratePage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/billing"
                element={
                  <ProtectedRoute>
                    <BillingPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/profile"
                element={
                  <ProtectedRoute>
                    <ProfilePage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/posts/:postId"
                element={
                  <ProtectedRoute>
                    <PostDetailPage />
                  </ProtectedRoute>
                }
              />

              {/* Default redirect */}
              <Route
                path="/"
                element={
                  <Navigate to={authService.isAuthenticated() ? "/dashboard" : "/login"} replace />
                }
              />

              {/* 404 Not Found */}
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </div>
        </BrowserRouter>
      </div>
    </AuthProvider>
    </ErrorBoundary>
  );
}

export default App;
