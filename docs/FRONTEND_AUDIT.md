# Serelo Frontend Audit — Complete Inventory

> Generated: 2026-02-17

---

## 1. Routes (from App.tsx)

| Route Path | Component | Type | Notes |
|---|---|---|---|
| `/` | `RootRedirect` | Redirect | Redirects to `/dashboard` (auth) or `/login` (unauth) |
| `/login` | `LoginPage` | Public | Redirects to dashboard if already authenticated |
| `/register` | `RegisterPage` | Public | Redirects to dashboard if already authenticated |
| `/verify-email` | `VerifyEmailPage` | Public | Redirects to dashboard if already authenticated |
| `/forgot-password` | `ForgotPasswordPage` | Public | Redirects to dashboard if already authenticated |
| `/reset-password` | `ResetPasswordPage` | Public (no guard) | Token-based, no PublicRoute wrapper |
| `/invitations/accept` | `InvitationAcceptancePage` | Public (no guard) | Token-based org invitation acceptance |
| `/legal/terms` | `TermsOfServicePage` | Public (no guard) | |
| `/legal/privacy` | `PrivacyPolicyPage` | Public (no guard) | |
| `/legal/cookies` | `CookiePolicyPage` | Public (no guard) | |
| `/legal/paia-manual` | `PaiaManualPage` | Public (no guard) | SA PAIA compliance |
| `/help` | `HelpPage` | Public (no guard) | |
| `/contact` | `ContactPage` | Public (no guard) | |
| `/careers` | `CareersPage` | Public (no guard) | |
| `/security` | `SecurityPage` | Public (no guard) | |
| `/security/policy` | `SecurityPolicyPage` | Public (no guard) | |
| `/security/acknowledgments` | `SecurityAcknowledgmentsPage` | Public (no guard) | |
| `/dashboard` | `DashboardPage` | Protected | |
| `/projects` | `ProjectsPage` | Protected | |
| `/projects/:projectId` | `ProjectLayout` (outlet) | Protected | Nested routes below |
| `/projects/:projectId` (index) | `ProjectOverview` | Protected (nested) | Default tab |
| `/projects/:projectId/posts` | `ProjectPosts` | Protected (nested) | |
| `/projects/:projectId/generate` | `ProjectGenerate` | Protected (nested) | |
| `/projects/:projectId/sources` | `ProjectSources` | Protected (nested) | |
| `/projects/:projectId/bulk` | `ProjectBulk` | Protected (nested) | |
| `/projects/:projectId/links` | `ProjectLinks` | Protected (nested) | |
| `/generate` | Redirect → `/projects` | Redirect | Legacy redirect |
| `/billing` | `BillingPage` | Protected | |
| `/billing/success` | `BillingSuccessPage` | Protected | Paystack callback |
| `/billing/cancelled` | `BillingCancelledPage` | Protected | |
| `/profile` | `ProfilePage` | Protected | |
| `/social-accounts` | `SocialAccountsPage` | Protected | |
| `/wordpress-connections` | `WordPressConnectionsPage` | Protected | |
| `/publishing-profiles` | `PublishingProfilesPage` | Protected | |
| `/calendar` | `CalendarPage` | Protected | |
| `/templates` | `TemplatesPage` | Protected | |
| `/prompt-templates` | `PromptTemplatesPage` | Protected | |
| `/organizations/settings` | `OrganizationSettingsPage` | Protected | |
| `/organizations/settings/general` | `OrganizationSettingsPage` | Protected | Same component |
| `/organizations/settings/members` | `MembersManagementPage` | Protected | |
| `/organizations/:orgId/billing` | `OrganizationBillingPage` | Protected | |
| `/organizations/settings/activity` | `OrganizationActivityPage` | Protected | |
| `/auth/google/callback` | `OAuthCallbackPage` | No guard | |
| `/auth/github/callback` | `OAuthCallbackPage` | No guard | |
| `/auth/microsoft/callback` | `OAuthCallbackPage` | No guard | |
| `/auth/:platform/callback` | `OAuthCallbackPage` | No guard | Fallback for facebook, linkedin, etc. |
| `/posts/:postId` | `PostDetailPage` | Protected | |
| `*` | Redirect → `/` | Catch-all 404 | |

---

## 2. Pages

### Top-level pages (`src/pages/`)

| File | Component | Route | Description |
|---|---|---|---|
| [AnalyticsPage.tsx](../frontend/src/pages/AnalyticsPage.tsx) | `AnalyticsPage` | *(not routed — orphaned)* | Displays usage analytics dashboard with quotas and projections |
| [BillingCancelledPage.tsx](../frontend/src/pages/BillingCancelledPage.tsx) | `BillingCancelledPage` | `/billing/cancelled` | Shown when payment is cancelled or declined |
| [BillingPage.tsx](../frontend/src/pages/BillingPage.tsx) | `BillingPage` | `/billing` | Plan selection, payment processing, and subscription management |
| [BillingSuccessPage.tsx](../frontend/src/pages/BillingSuccessPage.tsx) | `BillingSuccessPage` | `/billing/success` | Handles successful Paystack payment verification callback |
| [BulkGenerationPage.tsx](../frontend/src/pages/BulkGenerationPage.tsx) | `BulkGenerationPage` | *(not routed — orphaned)* | Standalone bulk CSV generation page (replaced by ProjectBulk) |
| [CalendarPage.tsx](../frontend/src/pages/CalendarPage.tsx) | `CalendarPage` | *(not directly imported in App)* | Basic calendar / scheduled posts list view |
| [CareersPage.tsx](../frontend/src/pages/CareersPage.tsx) | `CareersPage` | `/careers` | Job opportunities at Artemis Innovations |
| [ContactPage.tsx](../frontend/src/pages/ContactPage.tsx) | `ContactPage` | `/contact` | Contact form and company information |
| [DashboardPage.tsx](../frontend/src/pages/DashboardPage.tsx) | `DashboardPage` | `/dashboard` | Main landing page with recent projects, stats, quick actions, and org state |
| [ForgotPasswordPage.tsx](../frontend/src/pages/ForgotPasswordPage.tsx) | `ForgotPasswordPage` | `/forgot-password` | Sends password reset email |
| [GeneratePage.tsx](../frontend/src/pages/GeneratePage.tsx) | `GeneratePage` | *(not routed — orphaned)* | Standalone content generation page (replaced by ProjectGenerate) |
| [HelpPage.tsx](../frontend/src/pages/HelpPage.tsx) | `HelpPage` | `/help` | Help center with documentation and support resources |
| [InvitationAcceptancePage.tsx](../frontend/src/pages/InvitationAcceptancePage.tsx) | `InvitationAcceptancePage` | `/invitations/accept` | Accepts organization invitations via token |
| [LinkLibraryPage.tsx](../frontend/src/pages/LinkLibraryPage.tsx) | `LinkLibraryPage` | *(not routed — orphaned)* | Standalone link library page (replaced by ProjectLinks) |
| [LoginPage.tsx](../frontend/src/pages/LoginPage.tsx) | `LoginPage` | `/login` | Email/password + OAuth login with reCAPTCHA |
| [OAuthCallbackPage.tsx](../frontend/src/pages/OAuthCallbackPage.tsx) | `OAuthCallbackPage` | `/auth/:platform/callback` | Handles OAuth redirects for auth and social publishing |
| [OrganizationBillingPage.tsx](../frontend/src/pages/OrganizationBillingPage.tsx) | `OrganizationBillingPage` | `/organizations/:orgId/billing` | Organization-level billing (owner only) |
| [PostDetailPage.tsx](../frontend/src/pages/PostDetailPage.tsx) | `PostDetailPage` | `/posts/:postId` | Full post view with editing, SEO analysis, publishing, and version history |
| [ProfilePage.tsx](../frontend/src/pages/ProfilePage.tsx) | `ProfilePage` | `/profile` | User account settings, password change, connected accounts, account deletion |
| [ProjectDetailPage.tsx](../frontend/src/pages/ProjectDetailPage.tsx) | `ProjectDetailPage` | *(not routed — orphaned)* | Legacy monolithic project detail page (replaced by ProjectLayout+tabs) |
| [ProjectsPage.tsx](../frontend/src/pages/ProjectsPage.tsx) | `ProjectsPage` | `/projects` | Lists all user projects with CRUD |
| [PromptTemplatesPage.tsx](../frontend/src/pages/PromptTemplatesPage.tsx) | `PromptTemplatesPage` | `/prompt-templates` | Manage custom prompt templates for multi-LLM generation |
| [PublishingProfilesPage.tsx](../frontend/src/pages/PublishingProfilesPage.tsx) | `PublishingProfilesPage` | `/publishing-profiles` | Create and manage publishing profiles (grouped social accounts) |
| [RegisterPage.tsx](../frontend/src/pages/RegisterPage.tsx) | `RegisterPage` | `/register` | User registration with password strength, OAuth, and reCAPTCHA |
| [ResetPasswordPage.tsx](../frontend/src/pages/ResetPasswordPage.tsx) | `ResetPasswordPage` | `/reset-password` | Token-based password reset form |
| [SecurityPage.tsx](../frontend/src/pages/SecurityPage.tsx) | `SecurityPage` | `/security` | Security hub with links to policy and acknowledgments |
| [SocialAccountsPage.tsx](../frontend/src/pages/SocialAccountsPage.tsx) | `SocialAccountsPage` | `/social-accounts` | Connect/disconnect social media accounts (Facebook, LinkedIn) |
| [TemplatesPage.tsx](../frontend/src/pages/TemplatesPage.tsx) | `TemplatesPage` | `/templates` | Browse and manage content templates (system and custom) |
| [VerifyEmailPage.tsx](../frontend/src/pages/VerifyEmailPage.tsx) | `VerifyEmailPage` | `/verify-email` | Token-based email verification with resend option |
| [WordPressConnectionsPage.tsx](../frontend/src/pages/WordPressConnectionsPage.tsx) | `WordPressConnectionsPage` | `/wordpress-connections` | Manage WordPress site connections for direct publishing |

### Legal pages (`src/pages/legal/`)

| File | Component | Route | Description |
|---|---|---|---|
| [CookiePolicyPage.tsx](../frontend/src/pages/legal/CookiePolicyPage.tsx) | `CookiePolicyPage` | `/legal/cookies` | Cookie usage policy (compliance) |
| [PaiaManualPage.tsx](../frontend/src/pages/legal/PaiaManualPage.tsx) | `PaiaManualPage` | `/legal/paia-manual` | South African PAIA manual with print support |
| [PrivacyPolicyPage.tsx](../frontend/src/pages/legal/PrivacyPolicyPage.tsx) | `PrivacyPolicyPage` | `/legal/privacy` | Privacy policy |
| [TermsOfServicePage.tsx](../frontend/src/pages/legal/TermsOfServicePage.tsx) | `TermsOfServicePage` | `/legal/terms` | Terms of service |

### Security pages (`src/pages/security/`)

| File | Component | Route | Description |
|---|---|---|---|
| [SecurityAcknowledgmentsPage.tsx](../frontend/src/pages/security/SecurityAcknowledgmentsPage.tsx) | `SecurityAcknowledgmentsPage` | `/security/acknowledgments` | Hall of fame for security researchers |
| [SecurityPolicyPage.tsx](../frontend/src/pages/security/SecurityPolicyPage.tsx) | `SecurityPolicyPage` | `/security/policy` | Vulnerability disclosure policy |

### Organization pages (`src/pages/organizations/`)

| File | Component | Route | Description |
|---|---|---|---|
| [MembersManagementPage.tsx](../frontend/src/pages/organizations/MembersManagementPage.tsx) | `MembersManagementPage` | `/organizations/settings/members` | Manage org members and invitations (invite, remove, change roles) |
| [OrganizationActivityPage.tsx](../frontend/src/pages/organizations/OrganizationActivityPage.tsx) | `OrganizationActivityPage` | `/organizations/settings/activity` | Audit log of organization actions |
| [OrganizationSettingsPage.tsx](../frontend/src/pages/organizations/OrganizationSettingsPage.tsx) | `OrganizationSettingsPage` | `/organizations/settings` | General org settings with tab navigation |

### Project tab pages (`src/pages/projects/`)

| File | Component | Route | Description |
|---|---|---|---|
| [ProjectLayout.tsx](../frontend/src/pages/projects/ProjectLayout.tsx) | `ProjectLayout` | `/projects/:projectId` | Shared layout with tab navigation, loads project data into outlet context |
| [ProjectOverview.tsx](../frontend/src/pages/projects/ProjectOverview.tsx) | `ProjectOverview` | `/projects/:projectId` (index) | Project stats, description, recent posts, and quick-action cards |
| [ProjectGenerate.tsx](../frontend/src/pages/projects/ProjectGenerate.tsx) | `ProjectGenerate` | `/projects/:projectId/generate` | AI content generation form with template/voice/linking configuration |
| [ProjectSources.tsx](../frontend/src/pages/projects/ProjectSources.tsx) | `ProjectSources` | `/projects/:projectId/sources` | Upload and manage project source files |
| [ProjectPosts.tsx](../frontend/src/pages/projects/ProjectPosts.tsx) | `ProjectPosts` | `/projects/:projectId/posts` | View and manage generated posts with CSV export |
| [ProjectBulk.tsx](../frontend/src/pages/projects/ProjectBulk.tsx) | `ProjectBulk` | `/projects/:projectId/bulk` | Bulk CSV generation (requires Starter+ plan) |
| [ProjectLinks.tsx](../frontend/src/pages/projects/ProjectLinks.tsx) | `ProjectLinks` | `/projects/:projectId/links` | Internal link library management for the project |

### Calendar sub-page (`src/pages/calendar/`)

| File | Component | Route | Description |
|---|---|---|---|
| [CalendarPage.tsx](../frontend/src/pages/calendar/CalendarPage.tsx) | `CalendarPage` | `/calendar` | Full interactive calendar (react-big-calendar) with drag & drop rescheduling |
| CalendarPage.css | — | — | Styles for the calendar page |

---

## 3. Components

### Top-level components (`src/components/`)

| File | Component(s) | Type | Description |
|---|---|---|---|
| [accessibility.ts](../frontend/src/components/accessibility.ts) | *(barrel export)* | Barrel | Re-exports all accessibility components, hooks, and services |
| [AccessibleButton.tsx](../frontend/src/components/AccessibleButton.tsx) | `AccessibleButton`, `AccessibleIconButton`, `AccessibleBreadcrumbs`, `AccessiblePagination`, `AccessibleSkipLink` | Reusable UI | ARIA-compliant button and navigation components |
| [AccessibleForm.tsx](../frontend/src/components/AccessibleForm.tsx) | `AccessibleInput`, `AccessibleTextarea`, `AccessibleSelect`, `AccessibleCheckbox`, `AccessibleRadioGroup` | Reusable UI | ARIA-compliant form input components |
| [AccessibleModal.tsx](../frontend/src/components/AccessibleModal.tsx) | `AccessibleModal`, `AccessibleDropdown`, `AccessibleMenuItem`, `AccessibleTabs` | Reusable UI | ARIA-compliant modal, dropdown, tabs |
| [AlertModal.tsx](../frontend/src/components/AlertModal.tsx) | `AlertModal` | Reusable UI | Simple alert dialog modal |
| [AnalyticsDashboard.tsx](../frontend/src/components/AnalyticsDashboard.tsx) | `AnalyticsDashboard` | Feature | Usage analytics dashboard with charts and quotas |
| [AppLayout.tsx](../frontend/src/components/AppLayout.tsx) | `AppLayout`, `PageHeader`, `StatusMessage` | Layout | Accessible page layout wrapper with header and status message |
| [BulkGenerationComponent.tsx](../frontend/src/components/BulkGenerationComponent.tsx) | `BulkGenerationComponent` | Feature | CSV-based bulk content generation form and progress |
| [ConfirmationModal.tsx](../frontend/src/components/ConfirmationModal.tsx) | `ConfirmationModal` | Reusable UI | Confirm/cancel action modal |
| [ConnectedAccounts.tsx](../frontend/src/components/ConnectedAccounts.tsx) | `ConnectedAccounts` | Feature | Manages OAuth provider connections (Google, GitHub) on profile |
| [CreateProjectModal.tsx](../frontend/src/components/CreateProjectModal.tsx) | `CreateProjectModal` | Feature | Modal form to create a new project |
| [DisconnectAccountModal.tsx](../frontend/src/components/DisconnectAccountModal.tsx) | `DisconnectAccountModal` | Feature | Confirmation dialog before disconnecting a social media account |
| [OAuthButton.tsx](../frontend/src/components/OAuthButton.tsx) | `OAuthButtonGroup`, `OAuthDivider` | Reusable UI | OAuth provider login buttons (Google, GitHub) |
| [ProtectedRoute.tsx](../frontend/src/components/ProtectedRoute.tsx) | `ProtectedRoute` | Router guard | Redirects to login if unauthenticated |
| [PublicRoute.tsx](../frontend/src/components/PublicRoute.tsx) | `PublicRoute` | Router guard | Redirects to dashboard if already authenticated |
| [SessionWarningModal.tsx](../frontend/src/components/SessionWarningModal.tsx) | `SessionWarningModal` | Feature | Warns user 60s before session token expires |
| [StatusBanner.tsx](../frontend/src/components/StatusBanner.tsx) | `StatusBanner` | Feature | Displays system service status (OpenAI, etc.) |

### `auth/` — Authentication UI

| File | Component(s) | Type | Description |
|---|---|---|---|
| [AuthCard.tsx](../frontend/src/components/auth/AuthCard.tsx) | `AuthCard` | Reusable UI | Card wrapper for auth forms |
| [AuthFormField.tsx](../frontend/src/components/auth/AuthFormField.tsx) | `AuthFormField` | Reusable UI | Form field styled for auth pages |
| [AuthLayout.tsx](../frontend/src/components/auth/AuthLayout.tsx) | `AuthLayout` | Layout | Full-page layout for auth (login, register, etc.) |
| [PasswordStrengthMeter.tsx](../frontend/src/components/auth/PasswordStrengthMeter.tsx) | `PasswordStrengthMeter` | Reusable UI | Visual password strength indicator |
| [SocialProofBadge.tsx](../frontend/src/components/auth/SocialProofBadge.tsx) | `SocialProofBadge` | Reusable UI | Trust badges shown on auth pages |
| [index.ts](../frontend/src/components/auth/index.ts) | *(barrel)* | Barrel | Re-exports auth components |

### `billing/` — Billing UI

| File | Component(s) | Type | Description |
|---|---|---|---|
| [CancelSubscriptionModal.tsx](../frontend/src/components/billing/CancelSubscriptionModal.tsx) | `CancelSubscriptionModal` | Feature | Multi-step subscription cancellation flow |

### `bulk/` — Bulk Generation Support

| File | Component(s) | Type | Description |
|---|---|---|---|
| [CSVErrorModal.tsx](../frontend/src/components/bulk/CSVErrorModal.tsx) | `CSVErrorModal` | Feature | Displays CSV validation errors after bulk upload |
| [ErrorSummaryCard.tsx](../frontend/src/components/bulk/ErrorSummaryCard.tsx) | `ErrorSummaryCard` | Reusable UI | Summary card of error counts |
| [ErrorTable.tsx](../frontend/src/components/bulk/ErrorTable.tsx) | `ErrorTable` | Reusable UI | Tabular error display for CSV rows |

### `calendar/` — Calendar Components

| File | Component(s) | Type | Description |
|---|---|---|---|
| [CalendarToolbar.tsx](../frontend/src/components/calendar/CalendarToolbar.tsx) | `CalendarToolbar` | Reusable UI | Month/week/day navigation toolbar |
| [DayCell.tsx](../frontend/src/components/calendar/DayCell.tsx) | `DayCell` | Reusable UI | Custom day cell rendering for calendar |
| [EditPostModal.tsx](../frontend/src/components/calendar/EditPostModal.tsx) | `EditPostModal` | Feature | Modal to edit a scheduled post |
| [PostDetailModal.tsx](../frontend/src/components/calendar/PostDetailModal.tsx) | `PostDetailModal` | Feature | Modal showing scheduled post details |
| [PostEvent.tsx](../frontend/src/components/calendar/PostEvent.tsx) | `PostEvent` | Reusable UI | Calendar event rendering for a scheduled post |
| [RescheduleConfirmModal.tsx](../frontend/src/components/calendar/RescheduleConfirmModal.tsx) | `RescheduleConfirmModal` | Feature | Confirmation modal for drag-and-drop rescheduling |

### `common/` — Shared UI Primitives

| File | Component(s) | Type | Description |
|---|---|---|---|
| [BackToTopButton.tsx](../frontend/src/components/common/BackToTopButton.tsx) | `BackToTopButton` | Reusable UI | Floating scroll-to-top button |
| [Banner.tsx](../frontend/src/components/common/Banner.tsx) | `Banner` | Reusable UI | Info/warning/error banner messages |
| [Breadcrumb.tsx](../frontend/src/components/common/Breadcrumb.tsx) | `Breadcrumb` | Reusable UI | Breadcrumb navigation |
| [Card.tsx](../frontend/src/components/common/Card.tsx) | `Card` | Reusable UI | Generic card container |
| [ConfirmDialog.tsx](../frontend/src/components/common/ConfirmDialog.tsx) | `ConfirmDialog` | Reusable UI | Inline confirm/cancel dialog |
| [CookieConsentBanner.tsx](../frontend/src/components/common/CookieConsentBanner.tsx) | `CookieConsentBanner` | Feature | GDPR cookie consent banner |
| [ErrorBoundary.tsx](../frontend/src/components/common/ErrorBoundary.tsx) | `ErrorBoundary` | Reusable UI | React error boundary with fallback |
| [FormField.tsx](../frontend/src/components/common/FormField.tsx) | `FormField` | Reusable UI | Labeled form field wrapper |
| [GenerationLoader.tsx](../frontend/src/components/common/GenerationLoader.tsx) | `GenerationLoader` | Reusable UI | Animated loading state for content generation |
| [GradientBackground.tsx](../frontend/src/components/common/GradientBackground.tsx) | `GradientBackground` | Reusable UI | Decorative gradient background |
| [Modal.tsx](../frontend/src/components/common/Modal.tsx) | `Modal` | Reusable UI | Base modal component |
| [ScrollToTop.tsx](../frontend/src/components/common/ScrollToTop.tsx) | `ScrollToTop` | Utility | Scrolls to top on route change |
| [Skeleton.tsx](../frontend/src/components/common/Skeleton.tsx) | `Skeleton`, `SkeletonStatCard`, `SkeletonProjectCard`, `SkeletonListItem`, `SkeletonChart`, `SkeletonInput`, `SkeletonButton` | Reusable UI | Loading skeleton variants |
| [ThemeToggle.tsx](../frontend/src/components/common/ThemeToggle.tsx) | `ThemeToggle` | Reusable UI | Dark/light mode toggle |
| [UpgradePrompt.tsx](../frontend/src/components/common/UpgradePrompt.tsx) | `UpgradePrompt` | Reusable UI | CTA prompt to upgrade plan |
| [UsageGate.tsx](../frontend/src/components/common/UsageGate.tsx) | `UsageGate` | Feature | Blocks access when usage quota exceeded |
| [index.ts](../frontend/src/components/common/index.ts) | *(barrel)* | Barrel | Re-exports common components |

### `cookie/` — Cookie Consent

| File | Component(s) | Type | Description |
|---|---|---|---|
| [ConsentContext.tsx](../frontend/src/components/cookie/ConsentContext.tsx) | `ConsentProvider`, `CookieBanner`, `CookieSettingsModal` | Feature | Cookie consent context, banner, and settings modal |

### `dashboard/` — Dashboard Widgets

| File | Component(s) | Type | Description |
|---|---|---|---|
| [PostsChart.tsx](../frontend/src/components/dashboard/PostsChart.tsx) | `PostsChart` | Feature | Posts-over-time chart for the dashboard |

### `generation/` — Content Generation UI

| File | Component(s) | Type | Description |
|---|---|---|---|
| [GenerationBlockingModal.tsx](../frontend/src/components/generation/GenerationBlockingModal.tsx) | `GenerationBlockingModal` | Feature | Modal blocking generation when quota exceeded |
| [GenerationProgress.tsx](../frontend/src/components/generation/GenerationProgress.tsx) | `GenerationProgress` | Feature | Real-time generation progress indicator |
| [LinkingConfigForm.tsx](../frontend/src/components/generation/LinkingConfigForm.tsx) | `LinkingConfigForm` | Feature | Configuration form for internal linking during generation |
| [PostGenerationSuccessModal.tsx](../frontend/src/components/generation/PostGenerationSuccessModal.tsx) | `PostGenerationSuccessModal` | Feature | Success modal after post generation |

### `layout/` — App Layout

| File | Component(s) | Type | Description |
|---|---|---|---|
| [Footer.tsx](../frontend/src/components/layout/Footer.tsx) | `Footer` | Layout | App footer with links |
| [Header.tsx](../frontend/src/components/layout/Header.tsx) | `Header` | Layout | App top navigation header |
| [Layout.tsx](../frontend/src/components/layout/Layout.tsx) | `Layout` | Layout | Main page layout wrapper (header + content + footer) |

### `links/` — Link Library UI

| File | Component(s) | Type | Description |
|---|---|---|---|
| [AddLinkModal.tsx](../frontend/src/components/links/AddLinkModal.tsx) | `AddLinkModal` | Feature | Modal to add a new internal link |
| [CSVImportModal.tsx](../frontend/src/components/links/CSVImportModal.tsx) | `CSVImportModal` | Feature | Modal to import links via CSV |
| [EditLinkModal.tsx](../frontend/src/components/links/EditLinkModal.tsx) | `EditLinkModal` | Feature | Modal to edit an existing link |
| [LinkLibraryTable.tsx](../frontend/src/components/links/LinkLibraryTable.tsx) | `LinkLibraryTable` | Feature | Sortable/filterable table of internal links |

### `organizations/` — Organization UI

| File | Component(s) | Type | Description |
|---|---|---|---|
| [CreateOrganizationModal.tsx](../frontend/src/components/organizations/CreateOrganizationModal.tsx) | `CreateOrganizationModal` | Feature | Modal to create a new organization |
| [EmptyOrganizationState.tsx](../frontend/src/components/organizations/EmptyOrganizationState.tsx) | `EmptyOrganizationState` | Reusable UI | Placeholder shown when user has no organization |
| [OrganizationSwitcher.tsx](../frontend/src/components/organizations/OrganizationSwitcher.tsx) | `OrganizationSwitcher` | Feature | Dropdown to switch between organizations |

### `permissions/` — Permission Guards

| File | Component(s) | Type | Description |
|---|---|---|---|
| [PermissionGuard.tsx](../frontend/src/components/permissions/PermissionGuard.tsx) | `PermissionGuard` | Guard | Renders children only if user has required permission |

### `posts/` — Post Components

| File | Component(s) | Type | Description |
|---|---|---|---|
| [BriefFirstBanner.tsx](../frontend/src/components/posts/BriefFirstBanner.tsx) | `BriefFirstBanner` | Feature | Banner prompting user to add a brief before generating |
| [BrokenLinkIndicator.tsx](../frontend/src/components/posts/BrokenLinkIndicator.tsx) | `BrokenLinkIndicator` | Reusable UI | Visual indicator for broken links in a post |
| [GenerationConfigDisplay.tsx](../frontend/src/components/posts/GenerationConfigDisplay.tsx) | `GenerationConfigDisplay` | Feature | Displays the config used to generate a post |
| [LinkHealthPanel.tsx](../frontend/src/components/posts/LinkHealthPanel.tsx) | `LinkHealthPanel` | Feature | Panel showing link health checks for a post |
| [MagicEditToolbar.tsx](../frontend/src/components/posts/MagicEditToolbar.tsx) | `MagicEditToolbar` | Feature | Floating toolbar for AI-powered text editing on selection |
| [NeedsInputBanner.tsx](../frontend/src/components/posts/NeedsInputBanner.tsx) | `NeedsInputBanner` | Feature | Banner indicating post content needs human input |
| [NeedsInputList.tsx](../frontend/src/components/posts/NeedsInputList.tsx) | `NeedsInputList` | Feature | Lists all [NEEDS INPUT] markers in a post |
| [NeedsInputMarker.tsx](../frontend/src/components/posts/NeedsInputMarker.tsx) | `NeedsInputMarker` | Reusable UI | Highlights a [NEEDS INPUT] marker inline |
| [PostActionSidebar.tsx](../frontend/src/components/posts/PostActionSidebar.tsx) | `PostActionSidebar` | Feature | Sidebar with post actions (publish, export, delete, etc.) |
| [PostContentViewer.tsx](../frontend/src/components/posts/PostContentViewer.tsx) | `PostContentViewer` | Feature | Renders post content (markdown → HTML) |
| [PostsList.tsx](../frontend/src/components/posts/PostsList.tsx) | `PostsList` | Feature | Paginated list of posts with status and actions |
| [PostTitleCard.tsx](../frontend/src/components/posts/PostTitleCard.tsx) | `PostTitleCard` | Feature | Editable post title card |
| [RegeneratePostModal.tsx](../frontend/src/components/posts/RegeneratePostModal.tsx) | `RegeneratePostModal` | Feature | Modal to regenerate a post with adjusted settings |
| [VersionHistoryPanel.tsx](../frontend/src/components/posts/VersionHistoryPanel.tsx) | `VersionHistoryPanel` | Feature | Post version history with restore |
| GenerationConfigDisplay.test.tsx | *(test)* | Test | — |
| MagicEditToolbar.test.tsx | *(test)* | Test | — |
| RegeneratePostModal.test.tsx | *(test)* | Test | — |

### `projects/` — Project Components

| File | Component(s) | Type | Description |
|---|---|---|---|
| [ProjectCard.tsx](../frontend/src/components/projects/ProjectCard.tsx) | `ProjectCard` | Reusable UI | Card displaying project summary |
| [ProjectsList.tsx](../frontend/src/components/projects/ProjectsList.tsx) | `ProjectsList` | Feature | Grid/list of project cards with actions |
| [ProjectTabNavigation.tsx](../frontend/src/components/projects/ProjectTabNavigation.tsx) | `ProjectTabNavigation` | Reusable UI | Tab bar for project sub-pages |

### `promptTemplates/` — Prompt Template UI

| File | Component(s) | Type | Description |
|---|---|---|---|
| [PromptTemplateEditorModal.tsx](../frontend/src/components/promptTemplates/PromptTemplateEditorModal.tsx) | `PromptTemplateEditorModal` | Feature | Create/edit prompt templates with variable configuration |
| [PromptTemplateRenderModal.tsx](../frontend/src/components/promptTemplates/PromptTemplateRenderModal.tsx) | `PromptTemplateRenderModal` | Feature | Preview rendered prompt with substituted variables |

### `seo/` — SEO Analysis

| File | Component(s) | Type | Description |
|---|---|---|---|
| [PremiumSEOAuditButton.tsx](../frontend/src/components/seo/PremiumSEOAuditButton.tsx) | `PremiumSEOAuditButton` | Feature | Button to trigger premium SEO audit (paid feature) |
| [SEOAnalysisPanel.tsx](../frontend/src/components/seo/SEOAnalysisPanel.tsx) | `SEOAnalysisPanel` | Feature | Displays SEO analysis results for a post |
| [SEOMetadataEditor.tsx](../frontend/src/components/seo/SEOMetadataEditor.tsx) | `SEOMetadataEditor` | Feature | Editable SEO metadata fields (title, description, keywords) |

### `social/` — Social Media Publishing

| File | Component(s) | Type | Description |
|---|---|---|---|
| [DestinationChooserModal.tsx](../frontend/src/components/social/DestinationChooserModal.tsx) | `DestinationChooserModal` | Feature | Choose Facebook/LinkedIn pages to connect during OAuth |
| [PublisherModal.tsx](../frontend/src/components/social/PublisherModal.tsx) | `PublisherModal` | Feature | Multi-platform social media publishing modal |

### `sources/` — Source File Management

| File | Component(s) | Type | Description |
|---|---|---|---|
| [SourcesList.tsx](../frontend/src/components/sources/SourcesList.tsx) | `SourcesList` | Feature | Upload, list, and manage project source files |

### `templates/` — Content Templates

| File | Component(s) | Type | Description |
|---|---|---|---|
| [DynamicVariableForm.tsx](../frontend/src/components/templates/DynamicVariableForm.tsx) | `DynamicVariableForm` | Feature | Renders dynamic input fields for template variables |
| [TemplateCard.tsx](../frontend/src/components/templates/TemplateCard.tsx) | `TemplateCard` | Reusable UI | Card displaying a template summary |
| [TemplateEditorModal.tsx](../frontend/src/components/templates/TemplateEditorModal.tsx) | `TemplateEditorModal` | Feature | Create/edit content templates |
| [TemplateSelector.tsx](../frontend/src/components/templates/TemplateSelector.tsx) | `TemplateSelector` | Feature | Dropdown to select and apply a template during generation |
| [index.ts](../frontend/src/components/templates/index.ts) | *(barrel)* | Barrel | Re-exports template components |

### `wordpress/` — WordPress Publishing

| File | Component(s) | Type | Description |
|---|---|---|---|
| [ConnectWordPressModal.tsx](../frontend/src/components/wordpress/ConnectWordPressModal.tsx) | `ConnectWordPressModal` | Feature | Modal form to add a WordPress connection |
| [PublishToWordPressModal.tsx](../frontend/src/components/wordpress/PublishToWordPressModal.tsx) | `PublishToWordPressModal` | Feature | Modal to publish a post to WordPress |

### Empty directories

| Directory | Notes |
|---|---|
| `components/legal/` | Empty |
| `components/profile/` | Empty |

---

## 4. Services (`src/services/`)

| File | Singleton / Functions | APIs Called | Key Exports |
|---|---|---|---|
| [a11yDevTools.ts](../frontend/src/services/a11yDevTools.ts) | `createA11yDevTools()` | None (local) | Dev-only accessibility testing tools for console |
| [accessibilityAuditor.ts](../frontend/src/services/accessibilityAuditor.ts) | `accessibilityAuditor` | None (DOM analysis) | Audits DOM elements for accessibility issues |
| [accessibilityService.ts](../frontend/src/services/accessibilityService.ts) | `accessibilityService` | None (local) | Skip links, focus management, ARIA announcements, keyboard navigation |
| [AccountService.ts](../frontend/src/services/AccountService.ts) | `accountService` | `DELETE /account`, `GET /account/deletion-status`, `POST /account/cancel-deletion` | `requestDeletion`, `getDeletionStatus`, `cancelDeletion` |
| [analytics.ts](../frontend/src/services/analytics.ts) | Functions | PostHog | `initPostHog`, `identifyUser`, `trackEvent`, `resetUser`, `isFeatureEnabled`, `trackPageView`, `startSessionRecording` |
| [analyticsService.ts](../frontend/src/services/analyticsService.ts) | `analyticsService`, `trackNavigation` | None (wraps PostHog/logging) | Navigation tracking, event categorization |
| [apiClient.ts](../frontend/src/services/apiClient.ts) | `apiClient` (default) | Base Axios instance | Configured Axios client with auth interceptors, CSRF, and retry logic |
| [auditLogger.ts](../frontend/src/services/auditLogger.ts) | `AuditLogger` class | None (local storage/memory) | Typed audit logging for auth, content, billing, security, performance events; export to JSON |
| [authService.ts](../frontend/src/services/authService.ts) | `authService` | `POST /auth/login`, `POST /auth/register`, `POST /auth/logout`, `POST /auth/refresh`, `POST /auth/forgot-password`, `POST /auth/reset-password`, `GET /auth/me`, `POST /auth/change-password` | `login`, `register`, `logout`, `refreshToken`, `forgotPassword`, `resetPassword`, `getCurrentUser`, `changePassword` |
| [csrfService.ts](../frontend/src/services/csrfService.ts) | `csrfService` | `GET /auth/csrf-token` | Fetches and manages CSRF tokens for state-changing requests |
| [httpClient.ts](../frontend/src/services/httpClient.ts) | `httpClient` | Generic HTTP | Lower-level HTTP client with retry, token refresh, and error typing (`HttpError`, `TokenExpiredError`) |
| [jobService.ts](../frontend/src/services/jobService.ts) | `jobService` | `GET /jobs/:id`, `GET /jobs/:id/status` | `getJob`, `getJobStatus`, `pollJobUntilComplete` |
| [linkService.ts](../frontend/src/services/linkService.ts) | `linkService` | `GET/POST/PUT/DELETE /projects/:id/links`, `POST /projects/:id/links/import-csv`, `POST /projects/:id/links/validate`, `GET /posts/:id/link-health` | CRUD for internal links, CSV import, link validation, post link health |
| [oauthService.ts](../frontend/src/services/oauthService.ts) | `oauthService` | `GET /auth/oauth/:provider/url`, `POST /auth/oauth/:provider/callback`, `GET /auth/social-connections`, `DELETE /auth/social-connections/:provider` | `initiateLogin`, `handleCallback`, `getSocialConnections`, `disconnectProvider` |
| [postService.ts](../frontend/src/services/postService.ts) | `postService` | `GET/POST/PUT/DELETE /projects/:id/posts`, `POST /posts/generate`, `GET /posts/:id/versions`, `POST /posts/:id/restore-version`, `PUT /posts/:id/seo-metadata`, `POST /posts/:id/magic-edit`, `POST /posts/:id/regenerate` | CRUD for posts, generation, version history, SEO metadata, magic edit, regeneration |
| [projectService.ts](../frontend/src/services/projectService.ts) | `projectService` | `GET/POST/PUT/DELETE /projects` | `list`, `get`, `create`, `update`, `delete` |
| [promptTemplateService.ts](../frontend/src/services/promptTemplateService.ts) | `promptTemplateService` | `GET/POST/PUT/DELETE /prompt-templates`, `POST /prompt-templates/:id/render` | CRUD for prompt templates, render with variable substitution |
| [publishingProfileService.ts](../frontend/src/services/publishingProfileService.ts) | Functions | `GET/POST/PUT/DELETE /publishing-profiles` | `createPublishingProfile`, `listPublishingProfiles`, `updatePublishingProfile`, `deletePublishingProfile`, helper functions |
| [recaptchaService.ts](../frontend/src/services/recaptchaService.ts) | `recaptchaService` | Google reCAPTCHA v3 | Loads reCAPTCHA script, executes token generation |
| [retryExamples.ts](../frontend/src/services/retryExamples.ts) | Functions | Various (example code) | Example patterns for using the retry utility |
| [scheduledPostService.ts](../frontend/src/services/scheduledPostService.ts) | Functions | `GET/POST/PUT/DELETE /scheduled-posts` | `createScheduledPost`, `listScheduledPosts`, `updateScheduledPost`, `cancelScheduledPost`, date-range queries |
| [securityService.ts](../frontend/src/services/securityService.ts) | `securityHeadersService` | None (local) | CSP meta tag injection, secure context validation, referrer policy |
| [sentry.ts](../frontend/src/services/sentry.ts) | Functions | Sentry | `initSentry`, `setUserContext`, `captureMessage`, `captureException`, `addBreadcrumb` |
| [socialMediaService.ts](../frontend/src/services/socialMediaService.ts) | Functions | `GET/POST/DELETE /social/*`, `/social/oauth/init`, `/social/oauth/callback`, `/social/accounts` | `initiateOAuth`, `handleOAuthCallback`, `chooseDestination`, `listConnectedAccounts`, `verifyConnectedAccount`, `disconnectAccount`, `getQuotaStatus` |
| [sourceService.ts](../frontend/src/services/sourceService.ts) | `sourceService` | `GET/POST/DELETE /projects/:id/sources` | `list`, `upload`, `delete` |
| [templateService.ts](../frontend/src/services/templateService.ts) | `templateService` | `GET/POST/PUT/DELETE /templates` | CRUD for content templates |
| [usageAnalyticsService.ts](../frontend/src/services/usageAnalyticsService.ts) | Functions | `GET /analytics/usage`, `GET /analytics/tier-statistics`, `GET /analytics/usage-spike` | `getUsageAnalytics`, `getTierStatistics`, `checkUsageSpike` |
| [userService.ts](../frontend/src/services/userService.ts) | `userService` | `GET /users/profile`, `PUT /users/profile`, `GET /users/activity`, `GET /users/stats`, `POST /users/change-password`, `POST /users/api-key` | `getProfile`, `updateProfile`, `getActivity`, `getStats`, `changePassword`, `regenerateApiKey` |
| [wordpressService.ts](../frontend/src/services/wordpressService.ts) | `wordpressService` | `GET/POST/DELETE /wordpress/connections`, `POST /wordpress/connections/:id/test`, `POST /wordpress/publish` | CRUD for WP connections, test connection, publish to WordPress |

---

## 5. Contexts (`src/contexts/`)

| File | Exports | Description |
|---|---|---|
| [AuthContext.tsx](../frontend/src/contexts/AuthContext.tsx) | `AuthProvider`, `AuthContext`, `User`, `AuthContextType` | Global auth state: user, tokens, login/logout/register, token refresh, session management |
| [OrganizationContext.tsx](../frontend/src/contexts/OrganizationContext.tsx) | `OrganizationProvider`, `useOrganization` | Global organization state: current org, org list, switch org, refresh |

---

## 6. Hooks (`src/hooks/`)

| File | Hook(s) | Description |
|---|---|---|
| [useAccessibility.ts](../frontend/src/hooks/useAccessibility.ts) | `useAccessibility`, `useKeyboardNavigation`, `useAriaAttributes`, `useFocusManagement` | Initializes accessibility features (skip links, focus traps, ARIA announcements, keyboard nav) |
| [useAlert.ts](../frontend/src/hooks/useAlert.ts) | `useAlert` | State management for showing/hiding alert modals |
| [useAuditLogger.ts](../frontend/src/hooks/useAuditLogger.ts) | `useAuditLogger` | Hook wrapping AuditLogger with convenience methods (`logPageView`, `logAction`, etc.) |
| [useAuth.ts](../frontend/src/hooks/useAuth.ts) | `useAuth` | Convenience hook to consume `AuthContext` |
| [useCalendarPosts.ts](../frontend/src/hooks/useCalendarPosts.ts) | `useCalendarPosts` | Fetches and manages scheduled posts for a date range |
| [useConfirmation.ts](../frontend/src/hooks/useConfirmation.ts) | `useConfirmation` | State management for confirmation modals |
| [useCookieConsent.ts](../frontend/src/hooks/useCookieConsent.ts) | `useCookieConsent`, `DEFAULT_PREFERENCES` | Manages cookie consent preferences (necessary, analytics, marketing) |
| [useEventSource.ts](../frontend/src/hooks/useEventSource.ts) | `useEventSource` | SSE (Server-Sent Events) hook for real-time job progress updates |
| [useFeatureAccess.ts](../frontend/src/hooks/useFeatureAccess.ts) | `useFeatureAccess`, `useBulkGenerationLimit`, `useWhiteLabelAccess`, `useCurrentPlan` | Plan-gated feature access checks |
| [useOAuth.ts](../frontend/src/hooks/useOAuth.ts) | `useOAuth` | Handles OAuth login flow initiation and callback handling |
| [usePermission.ts](../frontend/src/hooks/usePermission.ts) | `usePermission` | Checks organization-level permissions (owner, editor, writer) |
| [useSessionWarning.ts](../frontend/src/hooks/useSessionWarning.ts) | `useSessionWarning` | Tracks session expiry countdown and triggers warning modal |
| [useSseJobProgress.ts](../frontend/src/hooks/useSseJobProgress.ts) | `useSseJobProgress` | SSE hook specifically for bulk generation job progress |
| [useTextSelection.ts](../frontend/src/hooks/useTextSelection.ts) | `useTextSelection`, `useSetSelection` | Tracks text selection in a container for magic edit toolbar |
| [useUserPlan.ts](../frontend/src/hooks/useUserPlan.ts) | `useUserPlan` | Fetches current user subscription, usage, and quota data |

---

## 7. Utilities (`src/utils/`)

| File | Key Exports | Description |
|---|---|---|
| [currency.ts](../frontend/src/utils/currency.ts) | `getUserCurrency`, `setUserCurrency`, `clearUserCurrency`, `getCurrencySymbol` | Detects and manages user's preferred currency (ZAR, USD, etc.) for billing display |
| [logger.ts](../frontend/src/utils/logger.ts) | `logger`, `Logger`, `LogLevel` | Structured logging with levels, child loggers, and component tagging |
| [postExportUtils.ts](../frontend/src/utils/postExportUtils.ts) | `stripMarkdownForSocial`, `copyContent`, `downloadMarkdown`, `downloadHTML`, `downloadTXT`, `copyPlainText`, `copyHTML`, `downloadPDF`, `downloadDOCX` | Post export utilities (copy, download in MD/HTML/TXT/PDF/DOCX) |
| [retry.ts](../frontend/src/utils/retry.ts) | `withRetry`, `withRetryWrapper`, `RetryPresets`, `retryFetch` | Generic retry utility with exponential backoff and presets |

---

## 8. Types (`src/types/`)

| File | Key Exports | Description |
|---|---|---|
| [template.ts](../frontend/src/types/template.ts) | `Template`, `TemplateVariable`, `TemplateStructure`, `CreateTemplateData`, `UpdateTemplateData`, `TemplateCategory`, `VariableValues` | Type definitions for content templates |
| [promptTemplate.ts](../frontend/src/types/promptTemplate.ts) | `PromptTemplate`, `PromptVariable`, `CreatePromptTemplateData`, `UpdatePromptTemplateData`, `LLMProvider`, `PromptTemplateScope`, `RenderTemplateRequest` | Type definitions for prompt templates (multi-LLM) |

---

## 9. Config (`src/config/`)

| File | Key Exports | Description |
|---|---|---|
| [site.ts](../frontend/src/config/site.ts) | `siteConfig` | App-wide site configuration (product name, URLs, etc.) |
| [voices.ts](../frontend/src/config/voices.ts) | `VoicePreset`, `VOICE_METADATA`, `getVoiceOptions`, `getAvailableVoices`, `requiresUpgrade` | Voice/tone presets for content generation, plan-gated |

---

## 10. Other Source Files

| File | Description |
|---|---|
| [main.tsx](../frontend/src/main.tsx) | App entry point — renders `<App />` |
| [index.css](../frontend/src/index.css) | Global CSS / Tailwind imports |
| [vite-env.d.ts](../frontend/src/vite-env.d.ts) | Vite environment type declarations |
| [styles/auth.css](../frontend/src/styles/auth.css) | Auth page-specific CSS |

---

## 11. Orphaned / Legacy Pages (not routed in App.tsx)

| Page | Status | Replaced By |
|---|---|---|
| `AnalyticsPage.tsx` | Orphaned — no route defined | *(unused — Analytics dashboard component is available but page is not wired)* |
| `BulkGenerationPage.tsx` | Orphaned — no route defined | `ProjectBulk` (nested under `/projects/:id/bulk`) |
| `CalendarPage.tsx` (top-level) | Not imported — the `calendar/CalendarPage.tsx` is used | `pages/calendar/CalendarPage.tsx` |
| `GeneratePage.tsx` | Orphaned — route `/generate` redirects to `/projects` | `ProjectGenerate` (nested under `/projects/:id/generate`) |
| `LinkLibraryPage.tsx` | Orphaned — no route defined | `ProjectLinks` (nested under `/projects/:id/links`) |
| `ProjectDetailPage.tsx` | Orphaned — no route defined | `ProjectLayout` + tab pages |
