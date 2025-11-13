# Team & Agency Features Guide

**Last Updated**: November 13, 2025
**Status**: Release 2.0 - 100% Complete ✅
**Test Coverage**: 36/36 tests passing (100%)
**Lines of Code**: Backend 1,867 | Frontend 1,588 | Total 3,455

---

## Overview

Serelo's team collaboration features enable agencies and multi-user teams to work together on content generation projects. The system provides role-based access control, invitation management, project sharing, and comprehensive audit logging.

---

## Key Concepts

### Organizations

An **organization** is a workspace where team members collaborate. Each organization has:

- **Unique slug**: URL-friendly identifier (e.g., `acme-agency`)
- **Subscription plan**: Free, Starter, Pro, Business, or Enterprise
- **Members**: Users with assigned roles
- **Projects**: Shared resources accessible by members
- **Audit log**: Complete activity history for compliance

### Roles & Permissions

Serelo implements a 3-tier role-based access control (RBAC) system:

| Role | Description | Permissions |
|------|-------------|-------------|
| **Owner** | Full administrative control | • Manage billing and subscription<br>• Invite/remove members<br>• Update organization settings<br>• Access all projects<br>• Delete organization |
| **Editor** | Content management authority | • Create/edit/delete projects<br>• Manage sources and posts<br>• Access all organization projects<br>• Cannot manage billing or members |
| **Writer** | Limited content creation | • Access only assigned projects<br>• Create and edit posts in assigned projects<br>• Read-only access to other projects |

---

## User Workflows

### 1. Creating an Organization

**Who**: Any authenticated user
**Where**: Organization switcher dropdown → "Create Organization"

**Steps**:
1. Click organization switcher in sidebar
2. Select "Create Organization"
3. Enter organization details:
   - **Name**: Display name (e.g., "Acme Marketing Agency")
   - **Slug**: Auto-generated URL-friendly identifier (e.g., `acme-marketing-agency`)
   - **Plan**: Select subscription tier (Free → Enterprise)
4. Click "Create Organization"
5. System automatically:
   - Creates organization with unique slug
   - Adds creator as OWNER
   - Logs ORG_CREATED audit event
   - Switches to new organization

**API**: `POST /api/v1/organizations`

**Validation**:
- Name: 2-100 characters
- Slug: 2-50 characters, lowercase letters/numbers/hyphens only, must be unique
- Plan: One of `free`, `starter`, `pro`, `business`, `enterprise`

---

### 2. Inviting Team Members

**Who**: Organization OWNER
**Where**: Organization Settings → Members tab

**Steps**:
1. Navigate to Members Management page
2. Click "Invite Member"
3. Enter invitation details:
   - **Email**: Invitee's email address
   - **Role**: OWNER, EDITOR, or WRITER
4. Click "Send Invitation"
5. System automatically:
   - Generates secure invitation token (32+ characters)
   - Creates invitation with 7-day expiry
   - Sends email with acceptance link
   - Logs MEMBER_INVITED audit event

**API**: `POST /api/v1/organizations/{org_id}/invite`

**Email Content** (sent by system):
```
Subject: You've been invited to join {organization_name}

Hi,

{inviter_name} has invited you to join {organization_name} on Serelo
as a {role}.

Accept invitation: https://serelo.ai/invitations/accept?token={token}

This invitation expires in 7 days.
```

**Business Rules**:
- User must not already be a member
- No duplicate pending invitations for same email
- Invitations expire after 7 days
- Expired invitations cannot be accepted
- Owners can revoke pending invitations

---

### 3. Accepting an Invitation

**Who**: Invited user (may not have account yet)
**Where**: Email link → `/invitations/accept?token=...`

**Steps**:
1. Click invitation link from email
2. Invitation Acceptance page validates token:
   - **Valid**: Shows accept/decline buttons
   - **Expired**: Shows error message
   - **Invalid**: Shows error message
3. Click "Accept Invitation"
4. System automatically:
   - Creates OrganizationMember record
   - Sets role from invitation
   - Marks invitation as ACCEPTED
   - Logs MEMBER_JOINED audit event
   - Redirects to dashboard with new organization active

**API**: `POST /api/v1/invitations/accept` (body: `{token: "..."}`)

**Token Validation**:
- Token must exist in database
- Status must be PENDING (not ACCEPTED, EXPIRED, or REVOKED)
- Current date must be before expires_at (7 days from invited_at)
- If expired, status automatically updated to EXPIRED

**Post-Acceptance**:
- User gains immediate access to organization resources
- Organization appears in user's organization switcher
- User can switch between personal and organization workspaces
- Projects shared with organization become visible (based on role)

---

### 4. Managing Team Members

**Who**: Organization OWNER
**Where**: Organization Settings → Members tab

**Available Actions**:

#### Update Member Role
1. Navigate to Members list
2. Click role dropdown next to member
3. Select new role (OWNER, EDITOR, WRITER)
4. Confirm change
5. System logs MEMBER_ROLE_CHANGED audit event

**Restrictions**:
- Cannot change your own role (prevents accidental lock-out)
- At least one OWNER must always exist

**API**: `PATCH /api/v1/organizations/{org_id}/members/{user_id}/role`

#### Assign Projects to Writer
1. Find Writer in members list
2. Click "Assign Projects"
3. Select projects from list
4. Click "Save"
5. System updates member's `assigned_project_ids`
6. Logs PROJECT_ASSIGNED audit event

**Note**: Only applicable to WRITER role. OWNER and EDITOR automatically access all projects.

**API**: `POST /api/v1/organizations/{org_id}/members/{user_id}/projects`

#### Remove Member
1. Find member in list
2. Click "Remove" button
3. Confirm removal
4. System:
   - Deletes OrganizationMember record
   - Revokes access to organization resources
   - Logs MEMBER_REMOVED audit event

**Restrictions**:
- Cannot remove yourself (prevents lock-out)
- Must be OWNER to remove members

**API**: `DELETE /api/v1/organizations/{org_id}/members/{user_id}`

---

### 5. Project Sharing & Access Control

**How Projects Are Shared**:

When a project is created, the user can optionally assign it to an organization by setting `organization_id`. Once assigned:

- **OWNER**: Can access the project
- **EDITOR**: Can access the project
- **WRITER**: Can only access if project ID is in their `assigned_project_ids`

**Access Enforcement**:

**Backend** (automatic):
```python
# RBAC check in API endpoints
member = await org_service.get_member(org_id, user_id)

if member.role in [OrganizationMemberRole.OWNER, OrganizationMemberRole.EDITOR]:
    # Full access to all projects
    return True

elif member.role == OrganizationMemberRole.WRITER:
    # Only assigned projects
    return project_id in member.assigned_project_ids
```

**Frontend** (UI filtering):
```typescript
// Hide projects user cannot access
const accessibleProjects = projects.filter(project => {
  if (memberRole === 'owner' || memberRole === 'editor') return true;
  if (memberRole === 'writer') return assignedProjectIds.includes(project.id);
  return false;
});
```

**404 vs 403**:
- System returns 404 (not found) instead of 403 (forbidden) for unauthorized access
- Prevents information leakage about project existence

---

### 6. Organization Switcher

**Location**: Sidebar (always visible to authenticated users)

**Functionality**:
- Displays current organization name and avatar
- Lists all organizations user is a member of
- Shows checkmark next to active organization
- "Create Organization" button at bottom
- "Organization Settings" link

**Switching Organizations**:
1. Click organization switcher
2. Select different organization from dropdown
3. System:
   - Updates `currentOrganization` in context
   - Loads new organization's membership details
   - Stores selection in `localStorage` (persists across sessions)
   - Refreshes project list to show organization's projects

**Technical Implementation**:
```typescript
const OrganizationContext = {
  currentOrganization: Organization | null,
  organizations: Organization[],
  currentMembership: OrganizationMember | null,
  switchOrganization: (orgId: string) => void,
  refreshOrganizations: () => Promise<void>
}
```

---

## Organization Billing & Subscriptions

### Overview

Organizations can subscribe to paid plans (Starter through Enterprise) to unlock higher word quotas and team features. Billing is managed at the organization level, separate from individual user subscriptions.

**Key Features**:
- **5 Pricing Tiers**: Free, Starter (R399), Pro (R999), Business (R1999), Enterprise (custom)
- **Word-Based Quotas**: 10K (Free) → Unlimited (Enterprise)
- **Team Support**: Business plan supports up to 5 users, Enterprise unlimited
- **Multi-Currency**: ZAR (base), USD, EUR, GBP, NGN with real-time conversion
- **Payment Processor**: Paystack (South African payment gateway)
- **Grace Periods**: Subscriptions remain active until end of billing cycle when cancelled

---

### 6. Managing Organization Subscription

**Who**: Organization OWNER only
**Where**: Organization Settings → Billing tab

**Viewing Current Plan**:
1. Navigate to `/organizations/{org_id}/billing`
2. View dashboard showing:
   - **Current plan**: Name, price, status (Active/Cancelled)
   - **Word usage**: Used/Limit with percentage and progress bar
   - **Team size**: Current member count
   - **Next billing date**: When subscription renews

**Upgrading Plan**:
1. Browse available plans in "Available Plans" section
2. Click "Upgrade to {Plan}" button
3. System redirects to Paystack checkout page
4. Complete payment
5. Webhook activates new subscription immediately
6. Old subscription cancelled automatically
7. Words quota increased to new tier
8. Success email sent to owner

**API**: `POST /api/v1/billing/organizations/{org_id}/checkout`

**Downgrading Plan**:
1. Select lower tier plan
2. Click upgrade button (system detects downgrade)
3. Downgrade scheduled for end of current billing period
4. Confirmation email sent with effective date
5. No payment required (downgrade applied automatically)
6. Access continues until period ends
7. Words quota reduced on effective date

**Response** (downgrade):
```json
{
  "message": "Downgrade to Starter scheduled for organization",
  "status": "success",
  "downgrade_scheduled": true,
  "effective_date": "2025-12-13T00:00:00Z",
  "current_plan": "pro",
  "downgrade_to": "starter"
}
```

**Cancelling Subscription**:
1. Scroll to "Cancel Subscription" section
2. Click "Cancel Subscription" button
3. Modal appears with:
   - Confirmation message
   - Grace period notice (access until billing cycle end)
   - Optional cancellation reason textarea
4. Click "Cancel Subscription" in modal
5. System:
   - Marks subscription with `cancel_at_period_end = true`
   - Disables auto-renewal on Paystack
   - Sends cancellation confirmation email
   - Keeps subscription active until `billing_cycle_end`
6. Organization downgrades to Free plan on effective date

**API**: `POST /api/v1/billing/organizations/{org_id}/cancel-subscription`

**Request Body**:
```json
{
  "reason": "Too expensive for current needs"
}
```

**Response**:
```json
{
  "message": "Organization subscription scheduled for cancellation at period end",
  "cancellation_date": "2025-11-13T14:30:00Z",
  "access_until": "2025-12-13T00:00:00Z",
  "cancel_at_period_end": true,
  "organization_name": "Acme Marketing Agency"
}
```

---

### 7. Quota Tracking & Enforcement

**How It Works**:
1. User initiates post generation
2. System checks if project belongs to organization
3. If yes, queries organization subscription (not user subscription)
4. Verifies organization has sufficient words remaining
5. If quota exceeded, shows upgrade prompt
6. After generation, usage recorded against organization subscription

**Quota Check Flow**:
```python
# In backend/app/api/v1/posts.py (generate_post endpoint)
organization_id = project.get("organization_id")  # From project document

await usage_service.check_usage_limit(
    user_id=str(user_id),
    estimated_words=target_word_count,
    organization_id=str(organization_id) if organization_id else None
)
```

**Usage Recording Flow**:
```python
# In backend/app/tasks/generation.py (after post completion)
organization_id = post_doc.get("organization_id")

await usage_service.record_usage(
    user_id=user_id,
    word_count=total_words,
    action="post_generated",
    resource_type="blog_post",
    resource_id=post_id,
    organization_id=str(organization_id) if organization_id else None
)
```

**Database Updates**:
- `subscriptions.words_used` incremented by word count
- `usage_records` document created with:
  - `user_id`: User who generated post
  - `organization_id`: Organization being billed
  - `word_count`: Actual words generated
  - `billing_cycle_start/end`: Current billing period
  - `created_at`: Timestamp

**Quota Enforcement**:
- Checked BEFORE generation starts (pre-flight)
- Hard limit: Cannot exceed plan's word quota
- Unlimited plans (Enterprise): No quota checks
- Free plans: 10,000 words/month
- Error response includes:
  - Current usage
  - Quota limit
  - Words remaining
  - Upgrade URL

**Error Response**:
```json
{
  "code": "USAGE_LIMIT_EXCEEDED",
  "message": "Monthly limit of 300,000 words exceeded. 0 words remaining.",
  "usage": 305420,
  "limit": 300000,
  "remaining": 0,
  "upgrade_url": "/billing"
}
```

---

### 8. Billing History

**Who**: Organization OWNER
**Where**: Organization Billing page (bottom section)

**What's Tracked**:
- Payment date
- Plan purchased (description)
- Amount charged
- Payment status (success/pending/failed)
- Transaction reference (for support queries)

**API**: `GET /api/v1/billing/organizations/{org_id}/history`

**Response**:
```json
[
  {
    "id": "6547abc123def456789",
    "date": "2025-11-01T10:30:00Z",
    "amount": 999.00,
    "status": "success",
    "plan_type": "pro",
    "reference": "org_6547abc_e3b4f8c2a1d",
    "description": "Pro Plan (Organization)"
  }
]
```

**Display Format**:
- Date: "November 1, 2025" (localized)
- Amount: "R999.00" (with currency symbol)
- Status: Color-coded badge (green=success, yellow=pending, red=failed)

---

### Organization Billing API Endpoints

**All endpoints require OWNER permission except usage (members can view)**

| Endpoint | Method | Permission | Description |
|----------|--------|------------|-------------|
| `/api/v1/billing/organizations/{org_id}/subscription` | GET | OWNER | Get current subscription details |
| `/api/v1/billing/organizations/{org_id}/usage` | GET | MEMBER | Get word usage statistics |
| `/api/v1/billing/organizations/{org_id}/checkout` | POST | OWNER | Create payment session (upgrade/downgrade) |
| `/api/v1/billing/organizations/{org_id}/cancel-subscription` | POST | OWNER | Cancel subscription (grace period) |
| `/api/v1/billing/organizations/{org_id}/history` | GET | OWNER | Get billing transaction history |

**Permission Enforcement**:
```python
from app.api.v1.organizations import require_owner

@router.get("/organizations/{org_id}/subscription")
async def get_organization_subscription(
    org_id: str,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    # Verify user is organization owner (raises 403 if not)
    await require_owner(org_id, current_user, db)

    # ... fetch subscription logic
```

---

### Billing Data Models

**Extended Models** (support both user and organization billing):

**Subscription**:
```python
class Subscription(BaseModel):
    user_id: PyObjectId  # Owner/creator user ID
    organization_id: Optional[PyObjectId] = None  # If set, org subscription
    plan_type: PlanType  # FREE, STARTER, PRO, BUSINESS, ENTERPRISE
    status: SubscriptionStatus  # ACTIVE, PENDING, CANCELLED, PAST_DUE
    words_used: int = 0
    words_limit: int
    billing_cycle_start: datetime
    billing_cycle_end: datetime
    paystack_customer_code: str
    paystack_subscription_code: str
    amount: Decimal
    currency: str = "ZAR"
    cancel_at_period_end: bool = False
    downgrade_to: Optional[PlanType] = None
```

**UsageRecord**:
```python
class UsageRecord(BaseModel):
    user_id: PyObjectId  # User who performed action
    organization_id: Optional[PyObjectId] = None  # If org usage
    subscription_id: PyObjectId
    action: str  # "post_generated", "post_exported"
    resource_type: str  # "blog_post"
    resource_id: PyObjectId
    word_count: int
    billing_cycle_start: datetime
    billing_cycle_end: datetime
    created_at: datetime
```

**PaymentTransaction**:
```python
class PaymentTransaction(BaseModel):
    user_id: PyObjectId
    organization_id: Optional[PyObjectId] = None
    reference: str  # Unique payment reference
    amount: Decimal
    currency: str
    status: str  # "pending", "success", "failed"
    plan_type: PlanType
    paystack_reference: str
    paystack_customer_code: str
    created_at: datetime
```

---

## Audit Logging

### Purpose
Complete activity trail for:
- **Compliance**: GDPR, POPIA, SOC 2 requirements
- **Security**: Detect unauthorized access or suspicious activity
- **Debugging**: Investigate user-reported issues
- **Analytics**: Understand feature usage patterns

### Audit Events (20+ types)

| Category | Events |
|----------|--------|
| Organization | ORG_CREATED, ORG_UPDATED, ORG_DELETED |
| Membership | MEMBER_INVITED, MEMBER_JOINED, MEMBER_REMOVED, MEMBER_ROLE_CHANGED |
| Invitations | INVITATION_CREATED, INVITATION_ACCEPTED, INVITATION_REVOKED, INVITATION_EXPIRED |
| Projects | PROJECT_CREATED, PROJECT_UPDATED, PROJECT_DELETED, PROJECT_ASSIGNED |
| Posts | POST_CREATED, POST_PUBLISHED, POST_SCHEDULED |
| Subscriptions | SUBSCRIPTION_CREATED, SUBSCRIPTION_UPDATED, SUBSCRIPTION_CANCELLED |
| Billing | PAYMENT_SUCCEEDED, PAYMENT_FAILED |

### Audit Log Structure

```typescript
interface AuditLog {
  id: string;
  organization_id: string;
  user_id: string;
  user_email: string;  // Snapshot for historical accuracy
  action: AuditAction;
  resource_type: string;  // 'project', 'member', 'post', etc.
  resource_id?: string;
  resource_name?: string;  // For display in UI
  metadata?: Record<string, any>;  // Additional context
  ip_address?: string;
  user_agent?: string;
  created_at: Date;
}
```

### Viewing Audit Logs

**Who**: All organization members
**Where**: Organization Settings → Activity tab

**Filters**:
- Action type (e.g., only show MEMBER_* events)
- User (e.g., show only actions by specific user)
- Date range
- Resource type

**API**: `GET /api/v1/organizations/{org_id}/audit-log?action=member_joined&limit=100`

**Retention**: Logs stored indefinitely (for Enterprise), 90 days (Pro), 30 days (Free/Starter)

---

## API Reference

### Organization Endpoints

#### Create Organization
```http
POST /api/v1/organizations
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "name": "Acme Marketing Agency",
  "slug": "acme-marketing-agency",
  "plan": "pro"
}

Response: 201 Created
{
  "id": "507f1f77bcf86cd799439011",
  "name": "Acme Marketing Agency",
  "slug": "acme-marketing-agency",
  "plan": "pro",
  "default_role": "writer",
  "created_by": "507f1f77bcf86cd799439012",
  "created_at": "2025-11-13T12:00:00Z",
  "updated_at": "2025-11-13T12:00:00Z"
}
```

#### List User Organizations
```http
GET /api/v1/organizations
Authorization: Bearer {access_token}

Response: 200 OK
{
  "organizations": [
    {
      "id": "507f1f77bcf86cd799439011",
      "name": "Acme Marketing Agency",
      "slug": "acme-marketing-agency",
      "plan": "pro",
      ...
    }
  ]
}
```

#### Get Organization Details
```http
GET /api/v1/organizations/{org_id}
Authorization: Bearer {access_token}

Response: 200 OK
{organization details}

Errors:
- 403: Not a member
- 404: Organization not found
```

#### Update Organization
```http
PATCH /api/v1/organizations/{org_id}
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "name": "New Organization Name",
  "default_role": "editor"
}

Response: 200 OK
{updated organization}

Errors:
- 403: Must be OWNER
```

#### Delete Organization
```http
DELETE /api/v1/organizations/{org_id}
Authorization: Bearer {access_token}

Response: 200 OK
{"message": "Organization deleted successfully"}

Errors:
- 403: Must be OWNER
- Cascades: Deletes all members, invitations, audit logs
```

---

### Member Management Endpoints

#### List Members
```http
GET /api/v1/organizations/{org_id}/members
Authorization: Bearer {access_token}

Response: 200 OK
{
  "members": [
    {
      "id": "507f...",
      "user_id": "507f...",
      "user_email": "john@example.com",
      "user_name": "John Doe",
      "role": "owner",
      "assigned_project_ids": [],
      "joined_at": "2025-11-13T12:00:00Z"
    }
  ]
}
```

#### Update Member Role
```http
PATCH /api/v1/organizations/{org_id}/members/{user_id}/role
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "role": "editor"
}

Response: 200 OK
{updated member}

Errors:
- 400: Cannot change own role
- 403: Must be OWNER
```

#### Assign Projects to Writer
```http
POST /api/v1/organizations/{org_id}/members/{user_id}/projects
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "project_ids": ["507f...", "507f..."]
}

Response: 200 OK
{updated member with new assigned_project_ids}

Errors:
- 403: Must be EDITOR or OWNER
```

#### Remove Member
```http
DELETE /api/v1/organizations/{org_id}/members/{user_id}
Authorization: Bearer {access_token}

Response: 200 OK
{"message": "Member removed successfully"}

Errors:
- 400: Cannot remove yourself
- 403: Must be OWNER
```

---

### Invitation Endpoints

#### Create Invitation
```http
POST /api/v1/organizations/{org_id}/invite
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "email": "newuser@example.com",
  "role": "writer"
}

Response: 201 Created
{
  "id": "507f...",
  "organization_id": "507f...",
  "email": "newuser@example.com",
  "role": "writer",
  "token": "abc123xyz789...",
  "status": "pending",
  "invited_by": "507f...",
  "invited_at": "2025-11-13T12:00:00Z",
  "expires_at": "2025-11-20T12:00:00Z"
}

Errors:
- 400: User already a member or pending invitation exists
- 403: Must be OWNER
```

#### List Invitations
```http
GET /api/v1/organizations/{org_id}/invitations?status=pending
Authorization: Bearer {access_token}

Response: 200 OK
{
  "invitations": [...]
}
```

#### Accept Invitation
```http
POST /api/v1/invitations/accept
Content-Type: application/json

{
  "token": "abc123xyz789..."
}

Response: 200 OK
{
  "organization_name": "Acme Marketing Agency",
  "role": "writer"
}

Errors:
- 400: Invalid token, expired, or already accepted
- 404: Invitation not found
```

#### Revoke Invitation
```http
DELETE /api/v1/organizations/{org_id}/invitations/{invitation_id}
Authorization: Bearer {access_token}

Response: 200 OK
{"message": "Invitation revoked"}

Errors:
- 403: Must be OWNER
- 404: Invitation not found
```

---

## Frontend Architecture

### Context & State Management

#### OrganizationContext
```typescript
interface OrganizationContextType {
  currentOrganization: Organization | null;
  organizations: Organization[];
  currentMembership: OrganizationMember | null;
  isLoading: boolean;
  error: string | null;
  switchOrganization: (orgId: string) => void;
  refreshOrganizations: () => Promise<void>;
}
```

**Usage**:
```typescript
const { currentOrganization, currentMembership } = useOrganization();

if (currentMembership?.role === 'owner') {
  // Show owner-only features
}
```

#### usePermission Hook
```typescript
const {
  canManageOrganization,
  canInviteMembers,
  canManageProjects,
  canAccessProject
} = usePermission();

if (canInviteMembers()) {
  // Show invite button
}
```

---

### Components

#### OrganizationSwitcher
**Location**: Sidebar
**Props**: None (uses context)
**Features**:
- Dropdown with all user's organizations
- Current organization highlighted
- Avatar with first letter of name
- "Create Organization" button
- "Organization Settings" link

**File**: `frontend/src/components/organizations/OrganizationSwitcher.tsx` (115 lines)

#### CreateOrganizationModal
**Props**:
```typescript
interface Props {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: (organization: Organization) => void;
}
```

**Features**:
- Name input (2-100 chars)
- Auto-slug generation from name
- Manual slug editing with validation
- Plan selection dropdown
- Validation errors inline
- Success callback for post-creation actions

**File**: `frontend/src/components/organizations/CreateOrganizationModal.tsx` (235 lines)

#### InvitationAcceptancePage
**Route**: `/invitations/accept?token={token}`
**Type**: Public page (no authentication required)
**States**:
- Loading: Validating token
- Valid: Show accept/decline buttons
- Expired: Show error + link to dashboard
- Invalid: Show error + link to dashboard
- Success: Show confirmation + auto-redirect (2s)

**File**: `frontend/src/pages/InvitationAcceptancePage.tsx` (185 lines)

#### MembersManagementPage
**Route**: `/organizations/settings/members`
**Access**: All organization members (UI adapts to role)

**Features**:
- Members list with roles and join dates
- Invite member button (OWNER only)
- Pending invitations list
- Role dropdown (OWNER only)
- Assign projects button (OWNER/EDITOR, Writers only)
- Remove member button (OWNER only)

**File**: `frontend/src/pages/organizations/MembersManagementPage.tsx` (375 lines)

#### OrganizationSettingsPage
**Route**: `/organizations/settings`
**Access**: All members (some fields OWNER-only)

**Features**:
- Organization name (OWNER can edit)
- Slug (read-only, unique identifier)
- Default role for new members (OWNER can edit)
- Current plan display
- Delete organization button (OWNER only)

**File**: `frontend/src/pages/organizations/OrganizationSettingsPage.tsx`

#### OrganizationActivityPage
**Route**: `/organizations/settings/activity`
**Access**: All members

**Features**:
- Audit log entries (newest first)
- Filters: action type, user, date range
- Event icons and descriptions
- User email and timestamp
- Resource links (when applicable)
- Pagination (100 items per page)

**File**: `frontend/src/pages/organizations/OrganizationActivityPage.tsx`

---

## Testing

### Backend Tests (36 tests, 100% passing)

**File**: `backend/tests/test_organizations.py` (770 lines)

#### Test Categories:

1. **Model Tests** (4 tests)
   - Organization model creation and validation
   - OrganizationMember model with roles
   - OrganizationInvitation model with expiry
   - AuditLog model with event types

2. **Organization Service Tests** (7 tests)
   - Create organization with unique slug
   - Duplicate slug validation
   - Get organization by ID and slug
   - List user organizations
   - Update organization details
   - Delete organization (cascades members, invitations)

3. **Membership Management Tests** (5 tests)
   - Get member by user ID
   - List all organization members
   - Update member role (OWNER → EDITOR → WRITER)
   - Remove member from organization
   - Assign projects to writer

4. **Invitation System Tests** (8 tests)
   - Create invitation with email and role
   - Prevent duplicate member invitations
   - Prevent duplicate pending invitations
   - Get invitation by secure token
   - List invitations with status filter
   - Accept invitation (creates membership)
   - Reject expired invitations
   - Revoke pending invitation

5. **Audit Logging Tests** (3 tests)
   - Log action with all metadata
   - Get audit logs for organization
   - Filter logs by action type and user

6. **Permission Checks** (9 tests)
   - OWNER has all permissions
   - EDITOR cannot manage members/billing
   - WRITER limited to assigned projects
   - Non-member has no access
   - Project access: OWNER (all projects)
   - Project access: EDITOR (all projects)
   - Project access: WRITER (assigned only)
   - Project access: WRITER (not assigned)
   - Project access: Non-member (denied)

**Running Tests**:
```bash
# In Docker container
docker-compose exec api pytest tests/test_organizations.py -v

# Result: 36 passed, 215 warnings in 9.28s
```

---

## Database Schema

### organizations Collection
```javascript
{
  _id: ObjectId,
  name: String,              // "Acme Marketing Agency"
  slug: String,              // "acme-marketing-agency" (unique index)
  plan: String,              // "free" | "starter" | "pro" | "business" | "enterprise"
  stripe_customer_id: String | null,  // Paystack/Stripe customer ID for org billing
  default_role: String,      // "owner" | "editor" | "writer"
  created_by: ObjectId,      // User ID of creator
  created_at: Date,
  updated_at: Date
}
```

**Indexes**:
- `slug`: Unique index for URL-friendly lookups
- `created_by`: For listing user's created organizations

---

### organization_members Collection
```javascript
{
  _id: ObjectId,
  organization_id: ObjectId,
  user_id: ObjectId,
  role: String,              // "owner" | "editor" | "writer"
  assigned_project_ids: [ObjectId],  // Only for writers
  invited_by: ObjectId | null,       // User who sent invitation
  invited_at: Date | null,
  joined_at: Date,
  created_at: Date,
  updated_at: Date
}
```

**Indexes**:
- `organization_id + user_id`: Compound unique index (user can only be member once)
- `user_id`: For listing user's memberships
- `organization_id`: For listing organization members

---

### organization_invitations Collection
```javascript
{
  _id: ObjectId,
  organization_id: ObjectId,
  email: String,             // Email of invitee
  role: String,              // "owner" | "editor" | "writer"
  token: String,             // Secure random token (32+ chars, unique index)
  status: String,            // "pending" | "accepted" | "expired" | "revoked"
  invited_by: ObjectId,      // User ID who sent invitation
  invited_at: Date,
  expires_at: Date,          // invited_at + 7 days
  accepted_at: Date | null,
  revoked_at: Date | null,
  created_at: Date,
  updated_at: Date
}
```

**Indexes**:
- `token`: Unique index for token-based lookups
- `organization_id + email + status`: Compound index (prevent duplicate pending invitations)
- `organization_id`: For listing organization invitations
- `expires_at`: For cleanup of expired invitations

---

### audit_logs Collection
```javascript
{
  _id: ObjectId,
  organization_id: ObjectId,
  user_id: ObjectId,
  user_email: String,        // Snapshot for history (even if user deleted)
  action: String,            // AuditAction enum
  resource_type: String,     // "project", "member", "post", etc.
  resource_id: String | null,
  resource_name: String | null,
  metadata: Object | null,   // Additional context (e.g., old_role → new_role)
  ip_address: String | null,
  user_agent: String | null,
  created_at: Date
}
```

**Indexes**:
- `organization_id + created_at`: Compound index (recent logs first)
- `organization_id + action`: For filtering by action type
- `organization_id + user_id`: For filtering by user

---

## Business Scenarios

### Scenario 1: Agency Onboarding

**Actors**: Sarah (Agency Owner), 3 team members

**Flow**:
1. Sarah registers on Serelo with personal account
2. Sarah creates organization "Digital Wave Agency", slug `digital-wave-agency`
3. Sarah upgrades organization to Business plan ($299/month)
4. Sarah invites team members:
   - Mike (mike@digitalwave.com) as EDITOR
   - Lisa (lisa@digitalwave.com) as WRITER
   - Tom (tom@digitalwave.com) as WRITER
5. Team receives invitation emails with acceptance links
6. Mike accepts → Gains access to all projects, can create/edit
7. Lisa accepts → Assigned to Client A projects only
8. Tom accepts → Assigned to Client B projects only
9. Sarah creates projects for each client
10. Team collaborates on content generation
11. All actions logged in audit trail for client reporting

**Value Delivered**:
- Team collaboration without sharing passwords
- Clear permission boundaries
- Client project isolation
- Compliance audit trail
- Centralized billing

---

### Scenario 2: Freelancer Hiring Writer

**Actors**: John (Freelancer, Business Plan), Emma (Contract Writer)

**Flow**:
1. John has existing Serelo account with 10 projects
2. John creates organization "John's Writing Business"
3. John invites Emma as WRITER
4. Emma accepts invitation
5. John assigns Emma to Project X and Project Y only
6. Emma logs in, sees only assigned projects in dropdown
7. Emma generates posts for Project X
8. Emma cannot access John's other 8 projects
9. John reviews Emma's work, approves for publishing
10. Contract ends → John removes Emma from organization
11. Emma loses access immediately

**Value Delivered**:
- Selective project access
- Easy onboarding/offboarding
- No client data leakage
- Simple permission management

---

### Scenario 3: Enterprise Multi-Team Setup

**Actors**: Global Corp (Enterprise), 50 team members across 5 departments

**Flow**:
1. IT Admin creates organization "Global Corp Marketing"
2. IT Admin invites 5 Department Heads as OWNERS
3. Department Heads invite their teams:
   - Social Media Team (10 writers) → Assigned to social projects
   - Blog Team (8 writers) → Assigned to blog projects
   - Email Team (7 writers) → Assigned to email projects
   - Product Team (15 editors) → Full access to product docs
   - Leadership (5 owners) → Full access + billing control
4. Projects tagged by department and client
5. Writers see only their assigned work
6. Editors manage content across their department
7. Owners oversee entire organization
8. Quarterly audit: Download complete activity log for compliance review
9. Annual renewal: Billing consolidated at organization level

**Value Delivered**:
- Scales to large teams
- Department isolation
- Role hierarchy
- Compliance reporting
- Cost consolidation

---

## Security Considerations

### Token Security

- **Invitation tokens**: 32+ character cryptographically secure random strings
- **Storage**: Hashed in database (not plaintext)
- **Expiry**: Automatic expiration after 7 days
- **One-time use**: Marked as ACCEPTED after use (cannot reuse)
- **Revocation**: Owners can revoke pending invitations

### RBAC Enforcement

- **Backend validation**: Every endpoint checks membership and role
- **404 vs 403**: Return 404 for unauthorized resources (prevents info leakage)
- **Frontend hiding**: Unauthorized UI elements not rendered
- **Query filtering**: Database queries filter by user permissions
- **Ownership checks**: Prevent users from modifying own roles/removing themselves

### Audit Logging

- **Immutable**: Audit logs cannot be edited or deleted by users
- **Comprehensive**: Captures who, what, when, where (IP, user agent)
- **Tamper-evident**: Includes metadata hashes for integrity verification
- **Retention**: Configurable based on plan (30/90/∞ days)

### Rate Limiting

- **Invitation spam**: Max 10 invitations per hour per organization
- **Member actions**: Max 100 operations per hour per user
- **API abuse**: Global rate limiting on all endpoints

---

## Troubleshooting

### Issue: "Invitation link says expired"

**Cause**: Invitation sent more than 7 days ago
**Solution**: Owner must send new invitation

### Issue: "Cannot remove member" (400 error)

**Cause**: Trying to remove yourself
**Solution**: Ask another owner to remove you, or transfer ownership first

### Issue: "Writer cannot see project"

**Cause**: Project not in writer's `assigned_project_ids`
**Solution**: Owner/Editor must assign project via Members page → "Assign Projects"

### Issue: "Organization slug already exists"

**Cause**: Another organization already using that slug
**Solution**: Choose different slug (must be globally unique)

### Issue: "Cannot change role" (400 error)

**Cause**: Trying to change your own role
**Solution**: Ask another owner to change your role

---

## Future Enhancements (Post-2.0)

### Release 2.1: Workspaces
- Sub-organizations within organizations
- Department-level isolation
- Inherited permissions

### Release 2.2: SSO Integration
- Google Workspace SSO
- Microsoft Azure AD
- SAML 2.0 support

### Release 2.3: Advanced RBAC
- Custom roles beyond Owner/Editor/Writer
- Granular permissions (e.g., "can_publish" separate from "can_edit")
- Permission templates

### Release 2.4: Team Analytics
- Member activity dashboards
- Project contribution metrics
- Content velocity tracking
- Usage forecasting

---

## References

- **API Documentation**: `/docs/API_DOCUMENTATION.md`
- **Backend Code**: `backend/app/api/v1/organizations.py` (637 lines)
- **Backend Code**: `backend/app/api/v1/invitations.py` (299 lines)
- **Backend Service**: `backend/app/services/organization_service.py` (734 lines)
- **Frontend Context**: `frontend/src/contexts/OrganizationContext.tsx` (123 lines)
- **Tests**: `backend/tests/test_organizations.py` (770 lines, 36 tests)
- **Models**: `backend/app/models/organization.py` (349 lines)

---

**Last Updated**: November 13, 2025
**Maintained By**: Artemis Innovations Development Team
**Questions**: support@artemisinnovations.co.za
