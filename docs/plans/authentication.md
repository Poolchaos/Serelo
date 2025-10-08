### **Document 1: Authentication & Authorization Specification**

*   **Project:** Artemis Post Generator
*   **Version:** 1.0
*   **Purpose:** To define user identity, access control, roles, and security policies for the application.

#### **1. Identity & Authentication Methods**

This section defines how users prove who they are.

**1.1. MVP Scope (Initial Launch):**

*   **Primary Method: Email & Password**
    *   **Registration:** Users sign up using a unique, valid email address and a password. Email verification (via a sent link) will be required to activate the account.
    *   **Login:** Standard email and password login form.
    *   **Password Reset:** A "Forgot Password" flow that sends a time-sensitive, single-use link to the user's registered email.
*   **Session Management:**
    *   Upon successful login, the API will issue a **JSON Web Token (JWT)**.
    *   The JWT will be a short-lived **access token** (e.g., expires in 15 minutes) and a long-lived **refresh token** (e.g., expires in 30 days).
    *   The client application will be responsible for securely storing these tokens and using the refresh token to silently request a new access token when the old one expires.

**1.2. Phase Two (Post-MVP Enhancements):**

*   **Social Logins (OAuth 2.0):**
    *   Allow users to register and log in using third-party providers.
    *   **Priority Providers:** Google (for broad appeal) and GitHub (for technical/SaaS users).
*   **Single Sign-On (SSO) for Enterprise:**
    *   Support for **SAML 2.0** and/or **OIDC** to allow large organizations to manage authentication through their own identity providers (e.g., Okta, Azure AD). This will be a key feature for an "Enterprise" plan.

#### **2. Authorization & User Roles**

This section defines what authenticated users are allowed to do.

**2.1. MVP Scope: Single-User Account Model**

To simplify the initial build, the MVP will operate on a single-user-per-account model. There will be one primary role:

*   **Role: `Owner`**
    *   **Description:** The individual who created and pays for the account.
    *   **Permissions:**
        *   **Full CRUD (Create, Read, Update, Delete) on all personal resources:** Projects, Sources, Posts, Bulk Jobs.
        *   **Full access to Billing:** Can subscribe, upgrade, downgrade, cancel plans, and view invoices via the Stripe portal.
        *   **Account Management:** Can change their email/password and delete their own account.

**2.2. Phase Two: Team & Agency Model (Multi-User Accounts)**

To support agencies and larger content teams, a Role-Based Access Control (RBAC) system will be introduced.

*   **Role: `Owner`**
    *   **Permissions:** As above, plus the ability to invite/remove users and assign them roles. Manages all billing for the organization.
*   **Role: `Editor`**
    *   **Permissions:**
        *   Full CRUD on Projects and their associated content (Sources, Posts).
        *   Can view all content within the organization.
        *   **CANNOT** manage billing or invite/remove users.
*   **Role: `Writer`**
    *   **Permissions:**
        *   Can create and edit posts within projects they have been assigned to.
        *   Can view sources within their assigned projects.
        *   **CANNOT** create new projects, delete projects, manage billing, or manage users.

