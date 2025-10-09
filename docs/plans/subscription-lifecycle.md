### **Document 3: Subscription Lifecycle & State Management**

*   **Why It's Critical:** The "Plans" document defines static tiers. This document defines the dynamic, real-world events of a subscription. Handling billing failures correctly is crucial for revenue retention.
*   **Key Contents:**
    1.  **Subscription State Machine Diagram:** A visual diagram showing all possible subscription statuses (`trialing`, `active`, `past_due`, `canceled`, `free`) and the events that trigger transitions between them (e.g., `payment.succeeded`, `payment.failed`, `customer.subscription.deleted`).
    2.  **Stripe Webhook Handling Logic:** Precise instructions for how the backend should respond to critical webhooks from Stripe:
        *   `invoice.payment_failed`: "Send 'Payment Failed' email to the user. Set subscription status to `past_due`. Retry payment according to Stripe's Smart Retries schedule. Restrict access to generation features after 3 failed retries."
        *   `invoice.payment_succeeded`: "Set subscription status to `active`. Reset user's monthly credits. Send 'Receipt' email."
        *   `customer.subscription.deleted`: "At the end of the billing period, set subscription status to `canceled`. Downgrade the user to the `Free` plan and its associated limits. Revoke access to Pro features."
    3.  **Proration & Plan Change Logic:** Rules for what happens when a user upgrades or downgrades mid-cycle (e.g., "Upgrades are effective immediately and prorated. Downgrades are effective at the end of the current billing cycle.").
