# Serelo Backend — Complete API Endpoint Audit

> Generated from `backend/app/api/v1/` (24 files) + `backend/app/routers/` (1 file)
>
> **Total endpoints: 139**

---

## Table of Contents

1. [auth.py](#authpy) — 12 endpoints
2. [billing.py](#billingpy) — 16 endpoints + 4 internal webhook handlers
3. [posts.py](#postspy) — 28 endpoints
4. [projects.py](#projectspy) — 5 endpoints
5. [templates.py (api/v1)](#templatespy-apiv1) — 6 endpoints
6. [prompt_templates.py](#prompt_templatespy) — 6 endpoints
7. [sources.py](#sourcespy) — 6 endpoints
8. [wordpress.py](#wordpresspy) — 8 endpoints
9. [social.py](#socialpy) — 19 endpoints
10. [organizations.py](#organizationspy) — 12 endpoints
11. [invitations.py](#invitationspy) — 4 endpoints
12. [users.py](#userspy) — 12 endpoints
13. [analytics.py](#analyticspy) — 3 endpoints
14. [admin_bulk.py](#admin_bulkpy) — 9 endpoints
15. [advanced_rag.py](#advanced_ragpy) — 6 endpoints
16. [citations.py](#citationspy) — 4 endpoints
17. [events.py](#eventspy) — 1 endpoint
18. [health.py](#healthpy) — 3 endpoints
19. [incidents.py](#incidentspy) — 11 endpoints
20. [jobs.py](#jobspy) — 3 endpoints
21. [links.py](#linkspy) — 7 endpoints
22. [status.py](#statuspy) — 1 endpoint
23. [white_label.py](#white_labelpy) — 10 endpoints
24. [test.py](#testpy) — 2 endpoints
25. [routers/templates.py](#routerstemplatespy) — 5 endpoints (duplicate router — see note)

---

## auth.py

**Router prefix:** `/auth` &nbsp;|&nbsp; **File:** 1 469 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `POST` | `/auth/register` | `register` | Register a new user account | No | `@limiter.limit("10/hour")` |
| 2 | `POST` | `/auth/login` | `login` | Login with email & password, returns JWT tokens via cookies | No | `@limiter.limit("20/minute")` |
| 3 | `POST` | `/auth/refresh` | `refresh_token` | Refresh access token using refresh-token cookie | No | `@limiter.limit("30/minute")` |
| 4 | `POST` | `/auth/logout` | `logout` | Clear refresh token cookie | No | — |
| 5 | `GET` | `/auth/csrf-token` | `get_csrf_token` | Get CSRF token for state-changing requests | No | — |
| 6 | `POST` | `/auth/verify-email` | `verify_email` | Verify email address with token | No | `@limiter.limit("10/hour")` |
| 7 | `POST` | `/auth/resend-verification` | `resend_verification` | Resend email verification link | No | `@limiter.limit("5/hour")` |
| 8 | `POST` | `/auth/password-reset/request` | `request_password_reset` | Request a password reset email | No | `@limiter.limit("5/hour")` |
| 9 | `POST` | `/auth/password-reset/confirm` | `confirm_password_reset` | Confirm password reset with token | No | `@limiter.limit("10/hour")` |
| 10 | `POST` | `/auth/password-strength` | `check_password_strength` | Check password strength (requires CSRF) | No | — |
| 11 | `GET` | `/auth/oauth/{provider}` | `initiate_oauth` | Initiate OAuth flow (Google/GitHub) | Optional | — |
| 12 | `GET` | `/auth/oauth/{provider}/callback` | `oauth_callback` | Handle OAuth provider callback | No | — |

---

## billing.py

**Router prefix:** `/billing` &nbsp;|&nbsp; **File:** 1 888 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `GET` | `/billing/exchange-rates` | `get_exchange_rates` | Get currency exchange rates (ZAR → USD/GBP/EUR) | No | — |
| 2 | `GET` | `/billing/plans` | `get_plans` | Get available subscription plans with pricing | No | — |
| 3 | `GET` | `/billing/subscription` | `get_subscription` | Get current user's subscription info | Yes | — |
| 4 | `GET` | `/billing/usage` | `get_usage` | Get current plan usage (posts, words, storage) | Yes | — |
| 5 | `POST` | `/billing/checkout` | `create_checkout` | Create a Paystack checkout session for plan purchase | Yes | — |
| 6 | `POST` | `/billing/verify-payment/{reference}` | `verify_payment` | Verify a Paystack payment by reference | Yes | — |
| 7 | `GET` | `/billing/history` | `get_billing_history` | Get payment/transaction history | Yes | — |
| 8 | `POST` | `/billing/cancel-subscription` | `cancel_subscription` | Cancel user's active subscription at period end | Yes | — |
| 9 | `POST` | `/billing/cancel-downgrade` | `cancel_downgrade` | Cancel a scheduled downgrade | Yes | — |
| 10 | `POST` | `/billing/reactivate-subscription` | `reactivate_subscription` | Reactivate a cancelled (but not expired) subscription | Yes | — |
| 11 | `GET` | `/billing/organizations/{org_id}/subscription` | `get_org_subscription` | Get organization subscription info | Yes | `Depends(require_owner)` |
| 12 | `GET` | `/billing/organizations/{org_id}/usage` | `get_org_usage` | Get organization usage stats | Yes | `Depends(require_member)` |
| 13 | `POST` | `/billing/organizations/{org_id}/checkout` | `create_org_checkout` | Create Paystack checkout for organization | Yes | `Depends(require_owner)` |
| 14 | `POST` | `/billing/organizations/{org_id}/cancel-subscription` | `cancel_org_subscription` | Cancel organization subscription | Yes | `Depends(require_owner)` |
| 15 | `GET` | `/billing/organizations/{org_id}/history` | `get_org_billing_history` | Get organization billing history | Yes | `Depends(require_owner)` |
| 16 | `POST` | `/billing/webhook` | `paystack_webhook` | Paystack webhook handler (signature verified) | No (HMAC) | — |

**Internal webhook handlers** (called from `paystack_webhook`, not direct endpoints):
- `_handle_payment_success` — Processes successful payments; creates/renews subscriptions
- `_handle_payment_failed` — Handles failed renewal payments; cancels subscription
- `_handle_subscription_created` — Links Paystack subscription code to local subscription
- `_handle_subscription_cancelled` — Marks subscription for cancellation at period end

---

## posts.py

**Router prefix:** `/posts` &nbsp;|&nbsp; **File:** 3 285 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `POST` | `/posts/generate` | `generate_post_endpoint` | Generate a new AI post (voice, word count, quota checked) | Yes | `@limiter.limit("10/hour")` · plan gating: voice, word count quota |
| 2 | `GET` | `/posts/bulk-csv-template` | `download_bulk_csv_template` | Download CSV template for bulk generation | Yes | — |
| 3 | `GET` | `/posts/bulk-excel-template` | `download_bulk_excel_template` | Download Excel template for bulk generation | Yes | — |
| 4 | `GET` | `/posts/{post_id}` | `get_post` | Get a single post by ID | Yes | — |
| 5 | `GET` | `/posts/projects/{project_id}/posts` | `get_project_posts` | List all posts for a project (paginated) | Yes | `@limiter.limit("100/minute")` |
| 6 | `PUT` | `/posts/{post_id}` | `update_post` | Update post content (title, body, SEO) | Yes | — |
| 7 | `DELETE` | `/posts/{post_id}` | `delete_post` | Soft-delete a post | Yes | — |
| 8 | `PATCH` | `/posts/{post_id}/status` | `update_post_status` | Update post status (draft → published, etc.) | Yes | — |
| 9 | `PATCH` | `/posts/{post_id}/markers/{marker_index}/resolve` | `resolve_marker` | Resolve a NEEDS_INPUT marker in post content | Yes | — |
| 10 | `POST` | `/posts/{post_id}/regenerate` | `regenerate_post` | Regenerate an existing post | Yes | `@limiter.limit("10/hour")` · `@require_feature(POST_REGENERATION)` |
| 11 | `GET` | `/posts/{post_id}/versions` | `get_post_versions` | Get version history for a post (max 10) | Yes | — |
| 12 | `GET` | `/posts/{post_id}/export` | `export_post` | Export post as Markdown or HTML | Yes | `has_feature_access(HTML_EXPORT)` for HTML format |
| 13 | `GET` | `/posts/projects/{project_id}/export` | `export_project_posts` | Export all project posts as ZIP | Yes | `has_feature_access(HTML_EXPORT)` for HTML format |
| 14 | `GET` | `/posts/projects/{project_id}/active-bulk-job` | `get_active_bulk_job` | Check if project has an active bulk generation job | Yes | — |
| 15 | `POST` | `/posts/projects/{project_id}/generate-bulk` | `generate_bulk_posts` | Bulk generate posts from CSV file | Yes | `@limiter.limit("3/hour")` · `has_feature_access(BULK_GENERATION)` · word limit check |
| 16 | `POST` | `/posts/bulk-jobs/{bulk_job_id}/cancel` | `cancel_bulk_job` | Cancel a running bulk generation job | Yes | — |
| 17 | `POST` | `/posts/bulk-jobs/{bulk_job_id}/retry-failed` | `retry_failed_bulk_posts` | Retry failed posts in a bulk job (retriable errors only, max 3 retries) | Yes | `@limiter.limit("10/hour")` |
| 18 | `GET` | `/posts/bulk-jobs/{bulk_job_id}/progress` | `get_bulk_job_progress` | Get bulk job progress (poll-based) | Yes | — |
| 19 | `GET` | `/posts/bulk-jobs/{bulk_job_id}/progress/stream` | `stream_bulk_job_progress` | Stream bulk job progress via SSE | Yes (query token) | — |
| 20 | `GET` | `/posts/system/health` | `get_system_health` | Get system health for bulk generation capacity | Yes | — |
| 21 | `POST` | `/posts/{post_id}/analyze-seo` | `analyze_post_seo` | Run internal SEO analysis on a post | Yes | — |
| 22 | `GET` | `/posts/{post_id}/seo-analysis` | `get_post_seo_analysis` | Get stored SEO analysis results | Yes | — |
| 23 | `POST` | `/posts/{post_id}/validate-links` | `validate_post_links` | Validate all links in a post's content | Yes | `@limiter.limit("10/minute")` |
| 24 | `GET` | `/posts/{post_id}/link-health` | `get_post_link_health` | Get cached link health status for a post | Yes | — |
| 25 | `POST` | `/posts/{post_id}/edit-selection` | `edit_post_selection` | Magic Edit — stream partial regeneration of selected text via SSE | Yes | — |
| 26 | `POST` | `/posts/{post_id}/apply-edit` | `apply_magic_edit` | Apply accepted Magic Edit changes to the post | Yes | — |
| 27 | `POST` | `/posts/{post_id}/restore-version/{version_num}` | `restore_post_version` | Restore a post to a specific version snapshot | Yes | — |
| 28 | `GET` | `/posts/{post_id}/versions` | `get_post_versions` (bottom) | Get version history (duplicate route at end of file) | Yes | — |

> **Note:** `GET /posts/{post_id}/versions` appears twice in the file (lines ~1000 and ~3180). The second definition will override the first at runtime.

---

## projects.py

**Router prefix:** `/projects` &nbsp;|&nbsp; **File:** ~500 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `POST` | `/projects` | `create_project` | Create a new project | Yes | — |
| 2 | `GET` | `/projects` | `list_projects` | List user's projects | Yes | `@limiter.limit("100/minute")` |
| 3 | `GET` | `/projects/{project_id}` | `get_project` | Get a single project by ID | Yes | — |
| 4 | `PUT` | `/projects/{project_id}` | `update_project` | Update project details | Yes | — |
| 5 | `DELETE` | `/projects/{project_id}` | `delete_project` | Delete a project and its associated data | Yes | — |

---

## templates.py (api/v1)

**Router prefix:** `/templates` &nbsp;|&nbsp; **File:** ~350 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `GET` | `/templates` | `list_templates` | List templates (free=5 system only; starter+=all+custom) | Yes | Plan-based filtering |
| 2 | `GET` | `/templates/{template_id}` | `get_template` | Get a single template | Yes | — |
| 3 | `POST` | `/templates` | `create_template` | Create a custom template | Yes | `@require_feature(CUSTOM_TEMPLATES)` |
| 4 | `PUT` | `/templates/{template_id}` | `update_template` | Update a custom template | Yes | `@require_feature(CUSTOM_TEMPLATES)` |
| 5 | `DELETE` | `/templates/{template_id}` | `delete_template` | Delete a custom template (soft delete) | Yes | `@require_feature(CUSTOM_TEMPLATES)` |
| 6 | `POST` | `/templates/{template_id}/apply` | `apply_template` | Apply template with variable substitution | Yes | — |

---

## prompt_templates.py

**Router prefix:** `/prompt-templates` &nbsp;|&nbsp; **File:** ~400 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `POST` | `/prompt-templates` | `create_prompt_template` | Create a prompt template | Yes | — |
| 2 | `GET` | `/prompt-templates` | `list_prompt_templates` | List user's prompt templates | Yes | — |
| 3 | `GET` | `/prompt-templates/{template_id}` | `get_prompt_template` | Get a single prompt template | Yes | — |
| 4 | `PUT` | `/prompt-templates/{template_id}` | `update_prompt_template` | Update a prompt template | Yes | — |
| 5 | `DELETE` | `/prompt-templates/{template_id}` | `delete_prompt_template` | Delete a prompt template | Yes | — |
| 6 | `POST` | `/prompt-templates/{template_id}/render` | `render_prompt_template` | Render template with variable substitution | Yes | — |

---

## sources.py

**Router prefix:** `/sources` &nbsp;|&nbsp; **File:** 637 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `POST` | `/sources/projects/{project_id}/sources` | `upload_source` | Upload a source file (PDF, DOCX, TXT, etc.) | Yes | — |
| 2 | `GET` | `/sources/projects/{project_id}/sources` | `list_sources` | List sources for a project | Yes | `@limiter.limit("100/minute")` |
| 3 | `GET` | `/sources/{source_id}` | `get_source` | Get source details | Yes | — |
| 4 | `PUT` | `/sources/{source_id}` | `update_source` | Update source metadata | Yes | — |
| 5 | `GET` | `/sources/{source_id}/download` | `download_source` | Download source file from S3 | Yes | — |
| 6 | `DELETE` | `/sources/{source_id}` | `delete_source` | Delete a source file | Yes | — |

---

## wordpress.py

**Router prefix:** `/wordpress` &nbsp;|&nbsp; **File:** 740 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `POST` | `/wordpress/connections` | `create_connection` | Create a WordPress connection (plan limit check) | Yes | Plan limit: `wordpress_sites` |
| 2 | `GET` | `/wordpress/connections` | `list_connections` | List user's WordPress connections | Yes | — |
| 3 | `GET` | `/wordpress/connections/{connection_id}` | `get_connection` | Get a WordPress connection | Yes | — |
| 4 | `POST` | `/wordpress/connections/{connection_id}/test` | `test_connection` | Test WordPress connection | Yes | — |
| 5 | `DELETE` | `/wordpress/connections/{connection_id}` | `delete_connection` | Delete a WordPress connection | Yes | — |
| 6 | `GET` | `/wordpress/connections/{connection_id}/site-info` | `get_site_info` | Get WordPress site info (title, tagline, etc.) | Yes | — |
| 7 | `POST` | `/wordpress/posts/{post_id}/publish` | `publish_to_wordpress` | Publish a post to WordPress | Yes | — |
| 8 | `GET` | `/wordpress/posts/{post_id}/publish-records` | `get_publish_records` | Get publish history for a post | Yes | — |

---

## social.py

**Router prefix:** `/social` &nbsp;|&nbsp; **File:** 1 821 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `GET` | `/social/auth/{platform}/initiate` | `initiate_oauth` | Start OAuth flow for social platform (LinkedIn, Facebook) | Yes | Quota check |
| 2 | `GET` | `/social/auth/{platform}/callback` | `oauth_callback` | Handle OAuth callback from social platform | Yes | — |
| 3 | `POST` | `/social/choose-destination` | `choose_destination` | Save chosen OAuth destination (page/profile selection) | Yes | Quota check |
| 4 | `GET` | `/social/accounts` | `list_accounts` | List connected social accounts | Yes | — |
| 5 | `GET` | `/social/accounts/{account_id}` | `get_account` | Get social account details | Yes | — |
| 6 | `POST` | `/social/accounts/{account_id}/verify` | `verify_account` | Verify a social account connection | Yes | — |
| 7 | `DELETE` | `/social/accounts/{account_id}` | `disconnect_account` | Disconnect a social account | Yes | — |
| 8 | `GET` | `/social/quota` | `get_quota` | Get social publishing quota status | Yes | — |
| 9 | `POST` | `/social/profiles` | `create_publishing_profile` | Create a publishing profile (group of accounts) | Yes | — |
| 10 | `GET` | `/social/profiles` | `list_publishing_profiles` | List publishing profiles | Yes | — |
| 11 | `GET` | `/social/profiles/{profile_id}` | `get_publishing_profile` | Get a publishing profile | Yes | — |
| 12 | `PUT` | `/social/profiles/{profile_id}` | `update_publishing_profile` | Update a publishing profile | Yes | — |
| 13 | `DELETE` | `/social/profiles/{profile_id}` | `delete_publishing_profile` | Delete a publishing profile | Yes | — |
| 14 | `POST` | `/social/publish` | `publish_now` | Publish content immediately to social accounts | Yes | Quota check |
| 15 | `POST` | `/social/schedule` | `create_scheduled_post` | Schedule a post for future publication | Yes | Quota check |
| 16 | `GET` | `/social/schedule` | `list_scheduled_posts` | List scheduled posts (filterable by status/platform/date) | Yes | — |
| 17 | `GET` | `/social/schedule/{post_id}` | `get_scheduled_post` | Get a specific scheduled post | Yes | — |
| 18 | `PUT` | `/social/schedule/{post_id}` | `update_scheduled_post` | Update a scheduled post (reschedule/modify) | Yes | — |
| 19 | `DELETE` | `/social/schedule/{post_id}` | `cancel_scheduled_post` | Cancel a scheduled post | Yes | — |

---

## organizations.py

**Router prefix:** `/organizations` &nbsp;|&nbsp; **File:** 735 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `POST` | `/organizations` | `create_organization` | Create a new organization | Yes | — |
| 2 | `GET` | `/organizations` | `list_organizations` | List user's organizations | Yes | — |
| 3 | `GET` | `/organizations/{org_id}` | `get_organization` | Get organization details | Yes | `Depends(require_member)` |
| 4 | `PATCH` | `/organizations/{org_id}` | `update_organization` | Update organization settings | Yes | `Depends(require_owner)` |
| 5 | `DELETE` | `/organizations/{org_id}` | `delete_organization` | Delete an organization | Yes | `Depends(require_owner)` |
| 6 | `GET` | `/organizations/{org_id}/members` | `list_members` | List organization members | Yes | `Depends(require_member)` |
| 7 | `GET` | `/organizations/{org_id}/members/me` | `get_my_membership` | Get current user's membership | Yes | — |
| 8 | `GET` | `/organizations/{org_id}/members/{user_id}` | `get_member` | Get a specific member's details | Yes | `Depends(require_member)` |
| 9 | `PATCH` | `/organizations/{org_id}/members/{user_id}/role` | `update_member_role` | Change a member's role | Yes | `Depends(require_owner)` |
| 10 | `DELETE` | `/organizations/{org_id}/members/{user_id}` | `remove_member` | Remove a member from the organization | Yes | `Depends(require_owner)` |
| 11 | `POST` | `/organizations/{org_id}/members/{user_id}/projects` | `assign_projects_to_member` | Assign projects to a writer member | Yes | `Depends(require_editor)` |
| 12 | `GET` | `/organizations/{org_id}/audit-log` | `get_audit_log` | Get organization audit log (filterable) | Yes | `Depends(require_member)` |

---

## invitations.py

**Router prefix:** `/organizations` &nbsp;|&nbsp; **File:** ~300 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `POST` | `/organizations/{org_id}/invite` | `invite_member` | Send invitation to join organization | Yes | `Depends(require_owner)` · plan member limit check |
| 2 | `GET` | `/organizations/{org_id}/invitations` | `list_invitations` | List pending invitations | Yes | `Depends(require_member)` |
| 3 | `POST` | `/organizations/invitations/accept` | `accept_invitation` | Accept an invitation | Yes | — |
| 4 | `DELETE` | `/organizations/invitations/{invitation_id}` | `revoke_invitation` | Revoke a pending invitation | Yes | `Depends(require_owner)` |

---

## users.py

**Router prefix:** `/users` &nbsp;|&nbsp; **File:** 1 049 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `GET` | `/users/me` | `get_current_user_profile` | Get user profile with subscription and stats | Yes | — |
| 2 | `PUT` | `/users/me` | `update_profile` | Update user profile (name, avatar, etc.) | Yes | — |
| 3 | `POST` | `/users/me/password` | `change_password` | Change password (requires current password) | Yes | — |
| 4 | `GET` | `/users/me/activity` | `get_recent_activity` | Get recent activity feed | Yes | — |
| 5 | `GET` | `/users/me/stats` | `get_stats` | Get dashboard stats (posts timeline, totals) | Yes | — |
| 6 | `POST` | `/users/me/request-deletion` | `request_account_deletion` | Request account deletion (GDPR Art. 17); 30-day grace or immediate | Yes | — |
| 7 | `POST` | `/users/me/cancel-deletion` | `cancel_account_deletion` | Cancel pending account deletion | Yes | — |
| 8 | `GET` | `/users/me/deletion-status` | `get_deletion_status` | Get account deletion status | Yes | — |
| 9 | `GET` | `/users/me/sessions` | `list_my_sessions` | List all active sessions (devices) | Yes | — |
| 10 | `DELETE` | `/users/me/sessions/{session_id}` | `logout_session` | Logout a specific session (remote device logout) | Yes | — |
| 11 | `DELETE` | `/users/me/sessions` | `logout_all_other_sessions` | Logout all sessions except current | Yes | — |
| 12 | `GET` | `/users/me/activity` | `get_recent_activity` | (same as #4) | Yes | — |

---

## analytics.py

**Router prefix:** `/analytics` &nbsp;|&nbsp; **File:** ~300 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `GET` | `/analytics/usage` | `get_usage_analytics` | Get detailed usage analytics (posts, words, storage over time) | Yes | — |
| 2 | `GET` | `/analytics/tier-statistics` | `get_tier_statistics` | Get tier-based usage statistics | Yes | — |
| 3 | `GET` | `/analytics/usage-spike-check` | `check_usage_spikes` | Check for unusual usage spikes | Yes | — |

---

## admin_bulk.py

**Router prefix:** `/admin/bulk` &nbsp;|&nbsp; **File:** ~400 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `GET` | `/admin/bulk/health` | `get_admin_health` | System health status for bulk generation | Admin | — |
| 2 | `GET` | `/admin/bulk/metrics` | `get_admin_metrics` | Operational metrics (queue depth, throughput, etc.) | Admin | — |
| 3 | `GET` | `/admin/bulk/feature-flags` | `get_feature_flags` | Get all feature flags | Admin | — |
| 4 | `POST` | `/admin/bulk/feature-flags/{flag_name}` | `update_feature_flag` | Enable/disable a feature flag | Admin | — |
| 5 | `POST` | `/admin/bulk/emergency-disable` | `emergency_disable` | Emergency-disable bulk generation | Admin | — |
| 6 | `POST` | `/admin/bulk/emergency-enable` | `emergency_enable` | Re-enable bulk generation | Admin | — |
| 7 | `GET` | `/admin/bulk/active-jobs` | `get_active_jobs` | List active bulk jobs across all users | Admin | — |
| 8 | `POST` | `/admin/bulk/jobs/{job_id}/cancel` | `admin_cancel_job` | Admin-cancel a bulk job | Admin | — |
| 9 | `GET` | `/admin/bulk/user-stats` | `get_user_stats` | Per-user bulk generation statistics | Admin | — |

---

## advanced_rag.py

**Router prefix:** `/advanced-rag` &nbsp;|&nbsp; **File:** ~450 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `POST` | `/advanced-rag/vectorize` | `vectorize_document` | Vectorize a document into embeddings | Yes | — |
| 2 | `POST` | `/advanced-rag/search` | `hybrid_search` | Hybrid (semantic + keyword) search | Yes | — |
| 3 | `POST` | `/advanced-rag/extract-entities` | `extract_entities` | Extract named entities from text | Yes | — |
| 4 | `POST` | `/advanced-rag/knowledge-graph/query` | `query_knowledge_graph` | Query the knowledge graph | Yes | — |
| 5 | `GET` | `/advanced-rag/cache/stats` | `get_cache_stats` | Get RAG cache statistics | Yes | — |
| 6 | `GET` | `/advanced-rag/stats` | `get_rag_stats` | Get overall RAG statistics | Yes | — |

---

## citations.py

**Router prefix:** `/citations` &nbsp;|&nbsp; **File:** 304 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `POST` | `/citations/add` | `add_citations` | Add citations to content | Yes | — |
| 2 | `POST` | `/citations/validate` | `validate_citations` | Validate citation references | Yes | — |
| 3 | `GET` | `/citations/formats` | `get_citation_formats` | Get available citation formats (APA, MLA, etc.) | Yes | — |
| 4 | `POST` | `/citations/extract` | `extract_citations` | Extract citations from content (returns 501 Not Implemented) | Yes | — |

---

## events.py

**Router prefix:** `/events` &nbsp;|&nbsp; **File:** ~250 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `GET` | `/events` | `event_stream` | Server-Sent Events stream for real-time updates | Yes (query token) | — |

---

## health.py

**Router prefix:** _(none — root level)_ &nbsp;|&nbsp; **File:** 216 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `GET` | `/health` | `health_check` | Liveness probe | No | — |
| 2 | `GET` | `/ready` | `readiness_check` | Readiness probe (checks MongoDB, Redis, S3) | No | — |
| 3 | `GET` | `/version` | `get_version` | Get app version, environment, uptime | No | — |

---

## incidents.py

**Router prefix:** `/incidents` &nbsp;|&nbsp; **File:** 371 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `POST` | `/incidents/` | `create_incident` | Create a security incident record | Admin | — |
| 2 | `PATCH` | `/incidents/{incident_id}/status` | `update_incident_status` | Update incident status | Admin | — |
| 3 | `POST` | `/incidents/{incident_id}/resolve` | `resolve_incident` | Resolve an incident | Admin | — |
| 4 | `GET` | `/incidents/{incident_id}` | `get_incident` | Get a specific incident | Admin | — |
| 5 | `GET` | `/incidents/` | `list_incidents` | List all security incidents | Admin | — |
| 6 | `POST` | `/incidents/breaches` | `create_breach` | Create a data breach record | Admin | — |
| 7 | `POST` | `/incidents/breaches/{breach_id}/notify-authority` | `notify_authority` | Mark authority as notified for breach | Admin | — |
| 8 | `POST` | `/incidents/breaches/{breach_id}/notify-subjects` | `notify_subjects` | Mark data subjects as notified | Admin | — |
| 9 | `GET` | `/incidents/breaches/pending` | `get_pending_notifications` | Get breaches with pending notifications (urgent/normal) | Admin | — |
| 10 | `GET` | `/incidents/breaches/{breach_id}` | `get_breach` | Get a specific breach record | Admin | — |
| 11 | `GET` | `/incidents/breaches` | `list_breaches` | List all breach records | Admin | — |

---

## jobs.py

**Router prefix:** `/jobs` &nbsp;|&nbsp; **File:** ~250 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `GET` | `/jobs/{job_id}` | `get_job` | Get a job's status and details | Yes | — |
| 2 | `GET` | `/jobs/` | `list_jobs` | List jobs for a project | Yes | — |
| 3 | `POST` | `/jobs/{job_id}/cancel` | `cancel_job` | Cancel a running job | Yes | — |

---

## links.py

**Router prefix:** `/projects/{project_id}/links` &nbsp;|&nbsp; **File:** 838 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `POST` | `/projects/{project_id}/links` | `create_link` | Create a link opportunity | Yes | `@require_feature(INTERNAL_LINK_MANAGEMENT)` |
| 2 | `GET` | `/projects/{project_id}/links` | `list_links` | List link opportunities (paginated, filterable) | Yes | `@require_feature(INTERNAL_LINK_MANAGEMENT)` |
| 3 | `GET` | `/projects/{project_id}/links/{link_id}` | `get_link` | Get a single link opportunity | Yes | — |
| 4 | `PUT` | `/projects/{project_id}/links/{link_id}` | `update_link` | Update a link opportunity | Yes | — |
| 5 | `DELETE` | `/projects/{project_id}/links/{link_id}` | `delete_link` | Delete a link opportunity | Yes | — |
| 6 | `POST` | `/projects/{project_id}/links/import-csv` | `import_links_csv` | Import links from CSV file | Yes | `@require_feature(INTERNAL_LINK_MANAGEMENT)` |
| 7 | `POST` | `/projects/{project_id}/links/validate` | `validate_url` | Validate a URL (status, robots.txt, redirects, SSL) | Yes | `@limiter.limit("20/minute")` |

---

## status.py

**Router prefix:** `/status` &nbsp;|&nbsp; **File:** ~100 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `GET` | `/status` | `get_system_status` | Get real-time system status (OpenAI, MongoDB, Redis) | No | — |

---

## white_label.py

**Router prefix:** `/white-label` &nbsp;|&nbsp; **File:** 579 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `GET` | `/white-label/organizations/{organization_id}/branding` | `get_branding` | Get organization branding configuration | Yes (member) | — |
| 2 | `PUT` | `/white-label/organizations/{organization_id}/branding` | `update_branding` | Update branding (logo, colors, CSS) | Yes (owner) | White-label enabled (Agency tier) |
| 3 | `PUT` | `/white-label/organizations/{organization_id}/custom-domain` | `set_custom_domain` | Set custom domain for white-label | Yes (owner) | White-label enabled (Agency tier) |
| 4 | `GET` | `/white-label/organizations/{organization_id}/clients` | `list_clients` | List client sub-accounts | Yes (member) | — |
| 5 | `POST` | `/white-label/organizations/{organization_id}/clients` | `create_client` | Create client sub-account | Yes (owner/editor) | White-label enabled (Agency tier) |
| 6 | `GET` | `/white-label/organizations/{organization_id}/clients/{client_id}` | `get_client` | Get client details | Yes (member) | — |
| 7 | `PATCH` | `/white-label/organizations/{organization_id}/clients/{client_id}` | `update_client` | Update client (name, quota, archive) | Yes (owner/editor) | — |
| 8 | `DELETE` | `/white-label/organizations/{organization_id}/clients/{client_id}` | `delete_client` | Delete client sub-account | Yes (owner) | — |

> **Note:** Endpoints 2, 3, and 5 require `white_label_enabled` on the organization (Agency tier).

---

## test.py

**Router prefix:** `/test` &nbsp;|&nbsp; **File:** ~100 lines

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `POST` | `/test/seed-post` | `seed_test_post` | Seed a test post for E2E testing | Yes | Dev/test environment only |
| 2 | `DELETE` | `/test/cleanup/{post_id}` | `cleanup_test_post` | Clean up a test post after E2E testing | Yes | Dev/test environment only |

---

## routers/templates.py

**Router prefix:** `/templates` &nbsp;|&nbsp; **File:** ~290 lines

> **⚠️ Potential duplicate:** This router shares the same `/templates` prefix as `api/v1/templates.py`. If both are mounted, route conflicts may occur. This version uses `TemplateService` and has slightly different method signatures (PATCH instead of PUT for updates).

| # | Method | Path | Function | Description | Auth | Gating / Rate Limit |
|---|--------|------|----------|-------------|------|---------------------|
| 1 | `GET` | `/templates` | `list_templates` | List templates (plan-based filtering) | Yes | Plan-based filtering |
| 2 | `GET` | `/templates/{template_id}` | `get_template` | Get a single template | Yes | — |
| 3 | `POST` | `/templates` | `create_template` | Create a custom template | Yes | `@require_feature(CUSTOM_TEMPLATES)` |
| 4 | `PATCH` | `/templates/{template_id}` | `update_template` | Update a custom template (uses PATCH) | Yes | `@require_feature(CUSTOM_TEMPLATES)` |
| 5 | `DELETE` | `/templates/{template_id}` | `delete_template` | Soft-delete a custom template | Yes | `@require_feature(CUSTOM_TEMPLATES)` |

---

## Summary by Auth Type

| Auth Type | Count | Files |
|-----------|-------|-------|
| **No auth** | 18 | auth (10), billing (3), health (3), status (1), events (1 — query token) |
| **User auth (JWT)** | 102 | Most endpoint files |
| **Admin auth** | 20 | admin_bulk (9), incidents (11) |
| **RBAC (owner/editor/member)** | 17 | organizations, invitations, billing org endpoints, white_label |

## Summary by Plan Gating

| Feature Gate | Endpoints |
|-------------|-----------|
| `CUSTOM_TEMPLATES` | Create/update/delete templates (2 routers) |
| `BULK_GENERATION` | Bulk generate posts from CSV |
| `POST_REGENERATION` | Regenerate existing posts |
| `HTML_EXPORT` | Export posts as HTML |
| `INTERNAL_LINK_MANAGEMENT` | Create/list/import links |
| White-label enabled (Agency) | Branding, custom domain, client management |
| Voice plan gating | Premium voices require Starter+ |
| Word count limits | Per-plan max words per post |
| WordPress site limits | Per-plan max WordPress connections |
| Member limits | Per-plan max organization members |
