### **Document 2: Plans, Pricing & Limits Specification**

*   **Project:** Artemis Post Generator
*   **Version:** 1.0
*   **Purpose:** To provide a definitive guide to the commercial tiers, their specific features, usage limits, and policies for billing and integrations.

#### **1. Pricing Tiers & Feature Matrix**

| Feature | Free | Starter | Pro |
| :--- | :--- | :--- | :--- |
| **Price** | **$0 / month** | **$29 / month** | **$99 / month** |
| **Target Audience** | Individuals, Trial Users | Solopreneurs, Small Blogs | Agencies, Content Teams |
| --- | --- | --- | --- |
| **Core Usage Limits** | | | |
| **Post Credits / Month** | 10 | 150 | 1,000 |
| **Max Bulk Job Size (Rows)** | 20 | 200 | 1,000 |
| **Job Concurrency** | 1 | 3 | 10 |
| **URL Checks / Post** | 30 | 80 | 150 |
| **Projects** | 1 | 5 | Unlimited |
| --- | --- | --- | --- |
| **Features** | | | |
| **Source-Grounded Generation** | ✅ | ✅ | ✅ |
| **Core SEO Metadata** | ✅ | ✅ | ✅ |
| **Bulk Generation (CSV)** | ✅ | ✅ | ✅ |
| **Internal Link Graph** | ✅ | ✅ | ✅ |
| **Real-Data URL Validation** | ✅ | ✅ | ✅ |
| **SimHash Originality Check** | ✅ | ✅ | ✅ |
| **Copyscape Integration** | ❌ | 1 pass / post | 2 passes / post |
| --- | --- | --- | --- |
| **Support & Integrations** | | | |
| **Support Level** | Community | Email Support | Priority Email Support |
| **API Access** | ❌ | ❌ | ✅ (Phase Two) |
| **Direct CMS Integrations** | ❌ | ❌ | ✅ (Phase Two) |

#### **2. Core Metric Definitions**

*   **Post Credit:** One credit is consumed upon the **successful generation** of a single article. Failed jobs (due to `[NEEDS_INPUT]`, source errors, etc.) will **not** consume a credit. Credits reset on the monthly billing anniversary and do not roll over.
*   **Job Concurrency:** The maximum number of generation tasks (Celery workers) that can run simultaneously for a single user account. A Pro user's bulk job of 1,000 rows will process 10 posts at a time.
*   **Max Bulk Job Size:** The maximum number of rows the system will accept in a single CSV upload.

#### **3. Overage & Upgrade Policy**

*   **Policy:** For the MVP, all limits are **hard limits**.
*   **User Experience:** When a user attempts an action that would exceed their plan's limit (e.g., generating their 11th post on the Free plan), the action will be blocked. The UI will display a clear, non-intrusive message explaining the limit has been reached and present a call-to-action to upgrade their plan.

#### **4. Integrations Roadmap**

Integrations are a key driver for upgrades and will be a primary focus post-MVP.

*   **MVP Scope (Exports Only):** The only way to extract data is via `.md`, `.html`, and `.csv` exports. This is the baseline for all plans.
*   **Phase Two (Native Integrations - Pro Plan Feature):**
    *   **Priority 1: WordPress:** Direct publishing of posts, including metadata and featured images.
    *   **Priority 2: Shopify:** Generation and publishing of product descriptions and collection pages.
    *   **Priority 3: Webflow:** Direct creation of CMS items.
*   **Phase Three (API & Automation - Pro/Enterprise Feature):**
    *   **Public REST API:** Provide API access for programmatic content generation, allowing integration into any custom workflow.
    *   **Zapier Integration:** Allow users to connect Artemis to thousands of other apps without writing code.

#### **5. Billing & Subscription Management**

*   **Provider:** **Stripe** will be the exclusive payment processor.
*   **User Flow:**
    *   Users can manage their subscription through a self-service **Stripe Customer Portal**.
    *   This portal allows users to:
        *   Upgrade or downgrade their plan at any time.
        *   Update their payment method.
        *   View and download past invoices.
        *   Cancel their subscription.
    *   Proration for upgrades/downgrades will be handled automatically by Stripe.