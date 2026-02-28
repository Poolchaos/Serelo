/**
 * Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
 * All Rights Reserved
 *
 * This software is the confidential and proprietary information of
 * ARTEMIS INNOVATIONS (PTY) LTD.
 */

import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { useEffect, lazy, Suspense } from 'react';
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

// ============================================================================
// ALPHA-02: React.lazy() code splitting - each page is a separate chunk
// ============================================================================

// Auth pages
const LoginPage = lazy(() => import('./pages/LoginPage').then(m => ({ default: m.LoginPage })));
const RegisterPage = lazy(() => import('./pages/RegisterPage').then(m => ({ default: m.RegisterPage })));
const VerifyEmailPage = lazy(() => import('./pages/VerifyEmailPage').then(m => ({ default: m.VerifyEmailPage })));
const ForgotPasswordPage = lazy(() => import('./pages/ForgotPasswordPage').then(m => ({ default: m.ForgotPasswordPage })));
const ResetPasswordPage = lazy(() => import('./pages/ResetPasswordPage').then(m => ({ default: m.ResetPasswordPage })));
const OAuthCallbackPage = lazy(() => import('./pages/OAuthCallbackPage').then(m => ({ default: m.OAuthCallbackPage })));

// Core app pages
const DashboardPage = lazy(() => import('./pages/DashboardPage').then(m => ({ default: m.DashboardPage })));
const ProjectsPage = lazy(() => import('./pages/ProjectsPage').then(m => ({ default: m.ProjectsPage })));
const PostDetailPage = lazy(() => import('./pages/PostDetailPage').then(m => ({ default: m.PostDetailPage })));
const BillingPage = lazy(() => import('./pages/BillingPage').then(m => ({ default: m.BillingPage })));
const BillingSuccessPage = lazy(() => import('./pages/BillingSuccessPage').then(m => ({ default: m.BillingSuccessPage })));
const BillingCancelledPage = lazy(() => import('./pages/BillingCancelledPage').then(m => ({ default: m.BillingCancelledPage })));
const ProfilePage = lazy(() => import('./pages/ProfilePage').then(m => ({ default: m.ProfilePage })));
const SocialAccountsPage = lazy(() => import('./pages/SocialAccountsPage').then(m => ({ default: m.SocialAccountsPage })));
const WordPressConnectionsPage = lazy(() => import('./pages/WordPressConnectionsPage'));
const CalendarPage = lazy(() => import('./pages/calendar/CalendarPage').then(m => ({ default: m.CalendarPage })));
const PublishingProfilesPage = lazy(() => import('./pages/PublishingProfilesPage'));
const TemplatesPage = lazy(() => import('./pages/TemplatesPage').then(m => ({ default: m.TemplatesPage })));
const PromptTemplatesPage = lazy(() => import('./pages/PromptTemplatesPage').then(m => ({ default: m.PromptTemplatesPage })));

// Project tab components
const ProjectLayout = lazy(() => import('./pages/projects/ProjectLayout').then(m => ({ default: m.ProjectLayout })));
const ProjectOverview = lazy(() => import('./pages/projects/ProjectOverview').then(m => ({ default: m.ProjectOverview })));
const ProjectGenerate = lazy(() => import('./pages/projects/ProjectGenerate').then(m => ({ default: m.ProjectGenerate })));
const ProjectSources = lazy(() => import('./pages/projects/ProjectSources').then(m => ({ default: m.ProjectSources })));
const ProjectPosts = lazy(() => import('./pages/projects/ProjectPosts').then(m => ({ default: m.ProjectPosts })));
const ProjectBulk = lazy(() => import('./pages/projects/ProjectBulk').then(m => ({ default: m.ProjectBulk })));
const ProjectLinks = lazy(() => import('./pages/projects/ProjectLinks').then(m => ({ default: m.ProjectLinks })));

// Organization pages
const OrganizationSettingsPage = lazy(() => import('./pages/organizations/OrganizationSettingsPage'));
const OrganizationBillingPage = lazy(() => import('./pages/OrganizationBillingPage').then(m => ({ default: m.OrganizationBillingPage })));
const MembersManagementPage = lazy(() => import('./pages/organizations/MembersManagementPage'));
const OrganizationActivityPage = lazy(() => import('./pages/organizations/OrganizationActivityPage'));
const InvitationAcceptancePage = lazy(() => import('./pages/InvitationAcceptancePage'));

// Legal / informational pages
const TermsOfServicePage = lazy(() => import('./pages/legal/TermsOfServicePage').then(m => ({ default: m.TermsOfServicePage })));
const PrivacyPolicyPage = lazy(() => import('./pages/legal/PrivacyPolicyPage').then(m => ({ default: m.PrivacyPolicyPage })));
const CookiePolicyPage = lazy(() => import('./pages/legal/CookiePolicyPage').then(m => ({ default: m.CookiePolicyPage })));
const PaiaManualPage = lazy(() => import('./pages/legal/PaiaManualPage').then(m => ({ default: m.PaiaManualPage })));
const HelpPage = lazy(() => import('./pages/HelpPage').then(m => ({ default: m.HelpPage })));
const ContactPage = lazy(() => import('./pages/ContactPage').then(m => ({ default: m.ContactPage })));
const CareersPage = lazy(() => import('./pages/CareersPage').then(m => ({ default: m.CareersPage })));
const SecurityPage = lazy(() => import('./pages/SecurityPage').then(m => ({ default: m.SecurityPage })));
const SecurityPolicyPage = lazy(() => import('./pages/security/SecurityPolicyPage').then(m => ({ default: m.SecurityPolicyPage })));
const SecurityAcknowledgmentsPage = lazy(() => import('./pages/security/SecurityAcknowledgmentsPage').then(m => ({ default: m.SecurityAcknowledgmentsPage })));

// Loading fallback for Suspense boundaries
function PageLoadingFallback() {
  return (
    <div className="flex items-center justify-center min-h-[60vh]" role="status" aria-label="Loading page">
      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600" />
    </div>
  );
}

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
            <Suspense fallback={<PageLoadingFallback />}>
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
            </Suspense>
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
