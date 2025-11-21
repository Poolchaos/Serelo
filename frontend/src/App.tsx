/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { useEffect } from 'react';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { VerifyEmailPage } from './pages/VerifyEmailPage';
import { ForgotPasswordPage } from './pages/ForgotPasswordPage';
import { ResetPasswordPage } from './pages/ResetPasswordPage';
import { DashboardPage } from './pages/DashboardPage';
import { ProjectsPage } from './pages/ProjectsPage';
import { PostDetailPage } from './pages/PostDetailPage';
import { BillingPage } from './pages/BillingPage';
import { BillingSuccessPage } from './pages/BillingSuccessPage';
import { BillingCancelledPage } from './pages/BillingCancelledPage';
import { ProfilePage } from './pages/ProfilePage';
import { SocialAccountsPage } from './pages/SocialAccountsPage';
import WordPressConnectionsPage from './pages/WordPressConnectionsPage';
import { CalendarPage } from './pages/calendar/CalendarPage';
import PublishingProfilesPage from './pages/PublishingProfilesPage';
import { TemplatesPage } from './pages/TemplatesPage';
import { PromptTemplatesPage } from './pages/PromptTemplatesPage';
import { OAuthCallbackPage } from './pages/OAuthCallbackPage';
import { TermsOfServicePage } from './pages/legal/TermsOfServicePage';
import { PrivacyPolicyPage } from './pages/legal/PrivacyPolicyPage';
import { CookiePolicyPage } from './pages/legal/CookiePolicyPage';
import { PaiaManualPage } from './pages/legal/PaiaManualPage';
import { HelpPage } from './pages/HelpPage';
import { ContactPage } from './pages/ContactPage';
import { CareersPage } from './pages/CareersPage';
import { SecurityPage } from './pages/SecurityPage';
import { SecurityPolicyPage } from './pages/security/SecurityPolicyPage';
import { SecurityAcknowledgmentsPage } from './pages/security/SecurityAcknowledgmentsPage';
import { ProtectedRoute } from './components/ProtectedRoute';
import { PublicRoute } from './components/PublicRoute';
import { ErrorBoundary } from './components/common/ErrorBoundary';
import { ScrollToTop } from './components/common/ScrollToTop';
import { AuthProvider } from './contexts/AuthContext';
import { OrganizationProvider } from './contexts/OrganizationContext';
import { securityHeadersService } from './services/securityService';
import { useAccessibility } from './hooks/useAccessibility';
import { useAuth } from './hooks/useAuth';
import { ConsentProvider, CookieBanner, CookieSettingsModal } from './components/cookie/ConsentContext';

// New project tab components
import { ProjectLayout } from './pages/projects/ProjectLayout';
import { ProjectOverview } from './pages/projects/ProjectOverview';
import { ProjectGenerate } from './pages/projects/ProjectGenerate';
import { ProjectSources } from './pages/projects/ProjectSources';
import { ProjectPosts } from './pages/projects/ProjectPosts';
import { ProjectBulk } from './pages/projects/ProjectBulk';
import { ProjectLinks } from './pages/projects/ProjectLinks';

// Organization pages
import OrganizationSettingsPage from './pages/organizations/OrganizationSettingsPage';
import { OrganizationBillingPage } from './pages/OrganizationBillingPage';
import MembersManagementPage from './pages/organizations/MembersManagementPage';
import OrganizationActivityPage from './pages/organizations/OrganizationActivityPage';
import InvitationAcceptancePage from './pages/InvitationAcceptancePage';

// Root redirect component that uses auth context
function RootRedirect() {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return null;
  }

  return <Navigate to={isAuthenticated ? "/dashboard" : "/login"} replace />;
}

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
        <OrganizationProvider>
          <ConsentProvider>
            <div id="app-root">
              <BrowserRouter>
            <ScrollToTop />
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
                  <PublicRoute>
                    <LoginPage />
                  </PublicRoute>
                }
              />
              <Route
                path="/register"
                element={
                  <PublicRoute>
                    <RegisterPage />
                  </PublicRoute>
                }
              />
              <Route
                path="/verify-email"
                element={
                  <PublicRoute>
                    <VerifyEmailPage />
                  </PublicRoute>
                }
              />
              <Route
                path="/forgot-password"
                element={
                  <PublicRoute>
                    <ForgotPasswordPage />
                  </PublicRoute>
                }
              />
              <Route
                path="/reset-password"
                element={<ResetPasswordPage />}
              />

              {/* Invitation Acceptance - Public Route */}
              <Route
                path="/invitations/accept"
                element={<InvitationAcceptancePage />}
              />

              {/* Legal Pages - Public Routes */}
              <Route
                path="/legal/terms"
                element={<TermsOfServicePage />}
              />
              <Route
                path="/legal/privacy"
                element={<PrivacyPolicyPage />}
              />
              <Route
                path="/legal/cookies"
                element={<CookiePolicyPage />}
              />
              <Route
                path="/legal/paia-manual"
                element={<PaiaManualPage />}
              />

              {/* Informational Pages - Public Routes */}
              <Route
                path="/help"
                element={<HelpPage />}
              />
              <Route
                path="/contact"
                element={<ContactPage />}
              />
              <Route
                path="/careers"
                element={<CareersPage />}
              />

              {/* Security Pages - Public Routes */}
              <Route
                path="/security"
                element={<SecurityPage />}
              />
              <Route
                path="/security/policy"
                element={<SecurityPolicyPage />}
              />
              <Route
                path="/security/acknowledgments"
                element={<SecurityAcknowledgmentsPage />}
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

              {/* Nested Project Routes with Tab Navigation */}
              <Route
                path="/projects/:projectId"
                element={
                  <ProtectedRoute>
                    <ProjectLayout />
                  </ProtectedRoute>
                }
              >
                <Route index element={<ProjectOverview />} />
                <Route path="posts" element={<ProjectPosts />} />
                <Route path="generate" element={<ProjectGenerate />} />
                <Route path="sources" element={<ProjectSources />} />
                <Route path="bulk" element={<ProjectBulk />} />
                <Route path="links" element={<ProjectLinks />} />
              </Route>
              <Route
                path="/generate"
                element={<Navigate to="/projects" replace />}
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
                path="/billing/success"
                element={
                  <ProtectedRoute>
                    <BillingSuccessPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/billing/cancelled"
                element={
                  <ProtectedRoute>
                    <BillingCancelledPage />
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
                path="/social-accounts"
                element={
                  <ProtectedRoute>
                    <SocialAccountsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/wordpress-connections"
                element={
                  <ProtectedRoute>
                    <WordPressConnectionsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/publishing-profiles"
                element={
                  <ProtectedRoute>
                    <PublishingProfilesPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/calendar"
                element={
                  <ProtectedRoute>
                    <CalendarPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/templates"
                element={
                  <ProtectedRoute>
                    <TemplatesPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/prompt-templates"
                element={
                  <ProtectedRoute>
                    <PromptTemplatesPage />
                  </ProtectedRoute>
                }
              />

              {/* Organization Routes */}
              <Route
                path="/organizations/settings"
                element={
                  <ProtectedRoute>
                    <OrganizationSettingsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/organizations/settings/general"
                element={
                  <ProtectedRoute>
                    <OrganizationSettingsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/organizations/settings/members"
                element={
                  <ProtectedRoute>
                    <MembersManagementPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/organizations/:orgId/billing"
                element={
                  <ProtectedRoute>
                    <OrganizationBillingPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/organizations/settings/activity"
                element={
                  <ProtectedRoute>
                    <OrganizationActivityPage />
                  </ProtectedRoute>
                }
              />

              {/* Explicit routes for OAuth callbacks to ensure matching */}
              <Route
                path="/auth/google/callback"
                element={<OAuthCallbackPage />}
              />
              <Route
                path="/auth/github/callback"
                element={<OAuthCallbackPage />}
              />
              <Route
                path="/auth/microsoft/callback"
                element={<OAuthCallbackPage />}
              />
              {/* Fallback for other platforms (e.g. facebook, linkedin) */}
              <Route
                path="/auth/:platform/callback"
                element={<OAuthCallbackPage />}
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
                element={<RootRedirect />}
              />

              {/* 404 Not Found */}
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </div>
          <CookieBanner />
          <CookieSettingsModal />
        </BrowserRouter>
      </div>
    </ConsentProvider>
    </OrganizationProvider>
    </AuthProvider>
    </ErrorBoundary>
  );
}

export default App;
