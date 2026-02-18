# Serelo Backend Audit — Models, Schemas, Core, Tasks, Middleware, Security

> Auto-generated audit. Every file in each directory listed below.

---

## 1. Models (`backend/app/models/`)

### 1.1 `user.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `UserStatus` | Enum | Account lifecycle status | `ACTIVE`, `PENDING_DELETION`, `DELETED`, `SUSPENDED` |
| `UserRole` | Enum | RBAC role | `USER`, `MODERATOR`, `ADMIN` |
| `PyObjectId` | Helper | Pydantic v2-compatible ObjectId wrapper | — |
| `SocialConnection` | Embedded model | Linked OAuth provider info | `provider`, `provider_id`, `email`, `username`, `connected_at` |
| `User` | **Document** | Core user account | `id`, `email`, `hashed_password`, `first_name`, `last_name`, `plan`, `role`, `is_verified`, `social_connections`, `verification_token`, `password_reset_token`, `status`, `deletion_requested_at`, `deletion_scheduled_at`, `last_login_at`, `tos_accepted_at`, `created_at`, `updated_at` |
| `UserInDB` | Document | DB variant of User (includes hashed_password) | Inherits all from `User` |
| `UserResponse` | Response | Safe API response (no secrets) | `id`, `email`, `first_name`, `last_name`, `plan`, `role`, `is_verified`, `created_at` |

---

### 1.2 `post.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `PostStatus` | Enum | Post lifecycle | `DRAFT`, `GENERATING`, `RETRYING`, `GENERATED`, `REVIEW`, `SCHEDULED`, `PUBLISHED`, `FAILED` |
| `LinkType` | Enum | Link classification | `INTERNAL`, `EXTERNAL` |
| `Link` | Embedded | Link in a post | `target_url`, `link_type`, `anchor_text`, `status_code` |
| `SEOData` | Embedded | OG / Twitter / Schema.org metadata | `meta_description`, `og_json`, `twitter_json`, `schema_json` |
| `NeedsInputMarker` | Embedded | Marks sections needing user input due to insufficient source data | `section`, `reason`, `location`, `marker_text`, `resolved` |
| `PostVersion` | Embedded | Version snapshot for edit tracking | `version_num`, `title`, `body_md`, `seo_metadata`, `changed_fields`, `created_at`, `created_by` |
| `ContentBlock` | Embedded | Individual section within a post | `heading`, `level`, `content`, `word_count` |
| `AIProviderDetails` | Embedded | AI usage telemetry | `provider`, `model`, `prompt_version`, `total_tokens`, `prompt_tokens`, `completion_tokens`, `generation_time_seconds`, `estimated_cost_usd` |
| `GenerationConfig` | Embedded | Config used to generate a post | `topic`, `source_ids`, `voice`, `target_length`, `core_angle`, `custom_instructions`, `target_word_count`, `channel`, `include_image_placeholder`, `link_attachment`, `linking_config` |
| `SEOMetadata` | Embedded | Stage 3 SEO output | `seo_title`, `meta_description`, `url_slug`, `focus_keyword` |
| `KPIMetric` | Embedded | KPI for technical use-case posts | `metric`, `direction`, `target` |
| `TechnicalMetadata` | Embedded | Technical details for use-case posts | `data_inputs`, `integrations`, `kpis` |
| `GuardrailsMetadata` | Embedded | Compliance/safety considerations | `data_privacy_notes`, `compliance_requirements`, `human_review_required`, `audit_trail_notes` |
| `SectionBudget` | Embedded | Word budget allocation per section | `section_index`, `heading`, `min_words`, `max_words`, `actual_words` |
| `ContentQualityScore` | Embedded | Post-generation quality metrics | `overall_score`, `length_compliance`, `redundancy_score`, `completeness_score`, `focus_score`, `actionability_score`, `issues` |
| `InternalSEOAnalysis` | Embedded | Internal SEO analysis (Phase 1 - Starter) | `overall_score`, `readability_score`, `keyword_score`, `structure_score`, `flesch_reading_ease`, `keyword_density`, `recommendations`, `warnings` |
| `PremiumSEOAudit` | Embedded | Premium SEO audit (Phase 3 - Pro) | `overall_score`, `serp_competitor_data`, `content_gap_analysis`, `top_recommendations`, `api_provider` |
| `Post` | **Document** | Main post document with embedded SEO, links, versions | `id`, `project_id`, `user_id`, `status`, `title`, `slug`, `body_md`, `word_count`, `generation_config`, `ai_provider_details`, `content_blocks`, `seo_metadata`, `link_metadata`, `technical_metadata`, `guardrails_metadata`, `section_budgets`, `quality_score`, `internal_seo_analysis`, `premium_seo_audit`, `needs_input`, `source_tokens_used`, `source_grounded`, `seo`, `links`, `versions`, `created_at`, `updated_at`, `deleted_at` |

---

### 1.3 `job.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `JobStatus` | Enum | Async job lifecycle | `PENDING`, `RUNNING`, `RETRYING`, `COMPLETED`, `FAILED`, `CANCELLED`, `QUEUED_FOR_PROCESSING` |
| `JobType` | Enum | Job categories | `DOCUMENT_PARSING`, `POST_GENERATION`, `SINGLE_POST`, `BULK_GENERATION`, `URL_VALIDATION` |
| `Job` | **Document** | Tracks Celery task execution | `id`, `user_id`, `project_id`, `job_type`, `status`, `celery_task_id`, `progress`, `total_items`, `completed_items`, `result`, `result_post_ids`, `error_message`, `logs`, `created_at`, `updated_at`, `completed_at` |

---

### 1.4 `billing.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `Subscription` | **Document** | User/org subscription record | `id`, `user_id`, `organization_id`, `plan_type`, `status`, `posts_generated`, `posts_limit`, `words_used` (deprecated), `words_limit` (deprecated), `billing_cycle_start/end`, `paystack_customer_code`, `paystack_subscription_code`, `paystack_plan_code`, `amount`, `currency`, `next_billing_date`, `cancel_at_period_end`, `downgrade_to` |
| `PaymentTransaction` | **Document** | Individual payment record | `id`, `user_id`, `organization_id`, `subscription_id`, `reference`, `amount`, `currency`, `status`, `plan_type`, `paystack_reference`, `paystack_transaction_id`, `payment_method`, `gateway_response`, `paid_at`, `webhook_data` |
| `UsageRecord` | **Document** | Per-action usage tracking | `id`, `user_id`, `organization_id`, `subscription_id`, `action`, `resource_type`, `resource_id`, `word_count`, `billing_cycle_start/end` |
| `PLAN_DEFINITIONS` | Dict constant | Pricing tiers (Free → Enterprise) with word limits, features, Paystack codes | Keys: `FREE`, `STARTER`, `PRO`, `BUSINESS`, `AGENCY`, `ENTERPRISE` |
| `PLAN_HIERARCHY` | Dict constant | Numeric ordering for upgrade/downgrade | Free=0 → Enterprise=4 |
| `get_max_words_for_plan()` | Function | Max words per post for a plan | — |
| `get_word_limit_for_plan()` | Function | Monthly word quota for a plan | — |
| `get_post_limit_for_plan()` | Function | Estimated monthly post limit | — |
| `get_max_wordpress_sites_for_plan()` | Function | Max WP sites per plan | — |
| `get_max_users_for_plan()` | Function | Max team members per plan | — |

---

### 1.5 `organization.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `OrganizationMemberRole` | Enum | Org permission levels | `OWNER`, `EDITOR`, `WRITER` |
| `InvitationStatus` | Enum | Invitation lifecycle | `PENDING`, `ACCEPTED`, `EXPIRED`, `REVOKED` |
| `AuditAction` | Enum | Auditable actions (~20 values) | Org, member, project, post, billing events |
| `OrganizationBranding` | Embedded | White-label branding config | `logo_url`, `primary_color`, `secondary_color`, `custom_css`, `favicon_url` |
| `Client` | **Document** | Agency client sub-account | `id`, `organization_id`, `name`, `slug`, `isolated_workspace`, `posts_quota`, `posts_used`, `wordpress_sites`, `created_by`, `archived` |
| `Organization` | **Document** | Team/org entity | `id`, `name`, `slug`, `plan`, `stripe_customer_id`, `branding`, `custom_domain`, `white_label_enabled`, `default_role`, `created_by` |
| `OrganizationMember` | **Document** | User↔Org membership link | `id`, `organization_id`, `user_id`, `role`, `assigned_project_ids`, `invited_by`, `joined_at` |
| `OrganizationInvitation` | **Document** | Pending invite with token | `id`, `organization_id`, `email`, `role`, `token`, `status`, `invited_by`, `expires_at` |
| `AuditLog` | **Document** | Org activity audit trail | `id`, `organization_id`, `user_id`, `user_email`, `action`, `resource_type`, `resource_id`, `resource_name`, `metadata`, `ip_address`, `user_agent` |
| `OrganizationResponse` | Response | Safe org API response | `id`, `name`, `slug`, `plan`, `default_role`, `member_count` |
| `OrganizationMemberResponse` | Response | Member API response | `id`, `organization_id`, `user_id`, `user_email`, `user_name`, `role`, `assigned_project_ids` |
| `OrganizationInvitationResponse` | Response | Invitation API response | `id`, `organization_id`, `organization_name`, `email`, `role`, `status`, `invited_by_email`, `expires_at` |
| `AuditLogResponse` | Response | Audit log API response | `id`, `user_email`, `action`, `resource_type`, `metadata` |

---

### 1.6 `project.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `Project` | **Document** | Content project container | `id`, `user_id`, `organization_id`, `name`, `description`, `created_at`, `updated_at` |
| `ProjectResponse` | Response | Safe project API response | `id`, `user_id`, `organization_id`, `name`, `description`, `created_at`, `updated_at` |

---

### 1.7 `source.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `SourceStatus` | Enum | File parse lifecycle | `UPLOADED`, `PARSING`, `PARSED`, `FAILED` |
| `SourceType` | Enum | Supported file types | `DOCX`, `PDF`, `MARKDOWN`, `CSV` |
| `Source` | **Document** | Uploaded source file in a project | `id`, `project_id`, `user_id`, `filename`, `file_type`, `file_size`, `s3_key`, `status`, `parsed_text`, `word_count`, `error_message`, `created_at` |

---

### 1.8 `template.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `TemplateCategory` | Enum | Template types | `BLOG`, `SOCIAL`, `EMAIL`, `LANDING_PAGE`, `AD_COPY` |
| `VariableType` | Enum | Variable input types | `TEXT`, `NUMBER`, `SELECT` |
| `TemplateVariable` | Embedded | Variable definition within a template | `name`, `label`, `type`, `required`, `default_value`, `options`, `placeholder` |
| `Template` | **Document** | Content template (system or user) | `id`, `user_id`, `name`, `description`, `prompt`, `variables`, `category`, `is_system`, `is_active`, `usage_count` |

---

### 1.9 `prompt_template.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `PromptTemplateScope` | Enum | Access scope | `SYSTEM`, `ORGANIZATION`, `USER` |
| `PromptVariableType` | Enum | Variable input types | `TEXT`, `TEXTAREA`, `NUMBER`, `SELECT` |
| `LLMProvider` | Enum | Supported LLM backends | `OPENAI`, `ANTHROPIC`, `GOOGLE` |
| `PromptVariable` | Embedded | Variable definition with validation | `name`, `label`, `type`, `required`, `default_value`, `placeholder`, `options`, `min_value`, `max_value` |
| `PromptTemplate` | **Document** | Multi-LLM prompt template (Release 3.0) | `id`, `name`, `description`, `template_text`, `variables`, `user_id`, `organization_id`, `scope`, `llm_provider`, `temperature`, `max_tokens`, `is_active`, `usage_count`, `tags` |

---

### 1.10 `wordpress.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `WordPressConnectionStatus` | Enum | Connection state | `CONNECTED`, `DISCONNECTED`, `ERROR`, `TESTING` |
| `WordPressConnection` | **Document** | WP site credentials & metadata | `id`, `user_id`, `organization_id`, `site_url`, `site_name`, `username`, `application_password` (encrypted), `status`, `wp_version`, `wp_user_id`, `wp_user_roles`, `seo_plugin` |
| `WordPressPublishStatus` | Enum | Publish state | `DRAFT`, `PUBLISH`, `PENDING`, `PRIVATE` |
| `WordPressPublishRecord` | **Document** | Serelo↔WP post mapping | `id`, `post_id`, `user_id`, `organization_id`, `connection_id`, `wp_post_id`, `wp_post_url`, `wp_status`, `published_at`, `categories`, `tags`, `featured_image_id`, `error_message` |

---

### 1.11 `scheduled_post.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `PublishStatus` | Enum | Scheduled post status | `SCHEDULED`, `PUBLISHING`, `PUBLISHED`, `PARTIAL`, `FAILED`, `CANCELLED`, `CANCELLED_BY_DOWNGRADE` |
| `ScheduledPost` | **Document** | Post scheduled for social media publication | `id`, `user_id`, `post_id`, `content`, `profile_id`, `account_ids`, `scheduled_for`, `status`, `publish_results`, `published_at`, `cancelled_at`, `error_message` |
| `ScheduledPostCreate` | Request | Create a scheduled post | `content`, `post_id`, `profile_id`, `account_ids`, `scheduled_for` |
| `ScheduledPostUpdate` | Request | Update a scheduled post | `content`, `account_ids`, `scheduled_for` |
| `ScheduledPostResponse` | Response | Scheduled post API response | All fields + `accounts` details |

---

### 1.12 `publishing_profile.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `PublishingProfile` | **Document** | Group of social accounts for batch publishing | `id`, `user_id`, `name`, `description`, `account_ids`, `is_default` |
| `PublishingProfileCreate` | Request | Create profile | `name`, `description`, `account_ids`, `is_default` |
| `PublishingProfileUpdate` | Request | Update profile | `name`, `description`, `account_ids`, `is_default` |
| `PublishingProfileResponse` | Response | Profile with account details | `id`, `name`, `description`, `account_ids`, `accounts`, `is_default` |

---

### 1.13 `social_media.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `SocialPlatform` | Enum | Supported platforms | `FACEBOOK`, `LINKEDIN`, `TWITTER`, `INSTAGRAM` |
| `AccountType` | Enum | Platform account type | `PAGE`, `PROFILE`, `GROUP` |
| `AccountStatus` | Enum | Account health | `ACTIVE`, `EXPIRED`, `REVOKED`, `ERROR` |
| `ConnectedAccount` | **Document** | Authenticated social media account (tokens encrypted at rest) | `id`, `user_id`, `org_id`, `platform`, `account_type`, `account_name`, `account_id`, `encrypted_access_token`, `refresh_token`, `token_expires_at`, `scopes`, `status`, `posts_published` |
| `PublishingProfile` | Embedded | User-defined account group (duplicate of `publishing_profile.py` model) | `id`, `user_id`, `profile_name`, `description`, `color`, `connected_account_ids`, `default_publish_times` |
| `ContentSnapshot` | Embedded | Snapshot of content at scheduling time | `title`, `body`, `hashtags`, `link_url`, `link_preview` |
| `PostImage` | Embedded | Image attached to a post | `url`, `alt_text`, `generated_by_ai`, `generation_prompt` |
| `PostEngagement` | Embedded | Platform engagement metrics | `likes`, `comments`, `shares`, `impressions`, `last_synced_at` |
| `ScheduledPost` (v2) | **Document** | Detailed scheduled post with engagement tracking | `id`, `user_id`, `post_content_id`, `content_snapshot`, `images`, `target_account_id`, `scheduled_for`, `timezone`, `status`, `published_post_url`, `platform_post_id`, `engagement` |
| `SocialMediaQuota` | **Document** | Plan-based usage limits for social features | `user_id`, `connected_accounts_count`, `posts_scheduled_this_month`, `max_connected_accounts`, `max_posts_per_month`, `max_ai_images_per_month`, `quota_period_start/end` |
| `PLAN_QUOTAS` | Dict constant | Per-plan social quota definitions | free, starter, pro, enterprise |

---

### 1.14 `content_brief.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `HeadingStructure` | Embedded | Suggested heading for content | `level`, `text` |
| `ContentBrief` | **Document** | SEO-driven content brief | `id`, `project_id`, `target_keyword`, `word_count_range`, `heading_structure`, `required_topics`, `nlp_keywords`, `serp_analysis` |
| `ContentBriefCreate` | Request | Create content brief | `project_id`, `target_keyword`, `word_count_range`, `heading_structure`, `required_topics`, `nlp_keywords` |
| `ContentBriefOut` | Response | Content brief API response | All fields |

---

### 1.15 `internal_link.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `LinkPriority` | Enum | Link priority level | `LOW`, `MEDIUM`, `HIGH` |
| `InternalLink` | **Document** | Page that can be linked to with anchor text variants | `id`, `project_id`, `source_page`, `target_url`, `anchor_texts`, `priority` |
| `InternalLinkCreate` | Request | Create internal link | `project_id`, `source_page`, `target_url`, `anchor_texts`, `priority` |
| `InternalLinkOut` | Response | Internal link API response | All fields |

---

### 1.16 `link_check.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `LinkCheck` | **Document** | Cached URL validation result | `id`, `url`, `status_code`, `effective_url`, `canonical_url`, `is_robots_allowed`, `error_message`, `last_checked` |

---

### 1.17 `link_rule.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `AnchorRuleType` | Enum | Anchor text linking rules | `LINK_NONE`, `LINK_ALL`, `LINK_FIRST_N`, `LINK_RANGE` |
| `LinkRule` | **Document** | Per-project link rule configuration | `id`, `project_id`, `rule_name`, `rule_type`, `rule_config`, `internal_links_per_k`, `external_links_per_k`, `enable_internal_linking`, `enable_external_linking`, `allowed_external_domains` |

---

### 1.18 `security_incident.py`

| Class | Type | Description | Key Fields |
|---|---|---|---|
| `IncidentSeverity` | Enum | Incident severity (P0–P3) | `P0_CRITICAL`, `P1_HIGH`, `P2_MEDIUM`, `P3_LOW` |
| `IncidentStatus` | Enum | Incident lifecycle | `DETECTED` → `CLOSED` (7 stages) |
| `BreachType` | Enum | GDPR breach categories | `CONFIDENTIALITY`, `INTEGRITY`, `AVAILABILITY` |
| `NotificationStatus` | Enum | Breach notification state | `NOT_REQUIRED`, `PENDING`, `NOTIFIED`, `FAILED` |
| `IncidentTimelineEntry` | Embedded | Timeline entry for an incident | `timestamp`, `status`, `action`, `actor`, `notes` |
| `SecurityIncident` | **Document** | Security incident record | `incident_id`, `detected_at`, `detected_by`, `severity`, `status`, `title`, `description`, `affected_systems`, `personal_data_involved`, `affected_user_count`, `timeline`, `root_cause`, `actions_taken` |
| `BreachRecord` | **Document** | GDPR/POPIA breach register entry | `breach_id`, `incident_id`, `breach_type`, `data_categories`, `affected_user_count`, `risk_level`, `authority_notification_required/status`, `subject_notification_required/status`, `notification_deadline`, `deadline_met`, `preventive_measures` |
| `IncidentResponse` | Response | Incident API response | `incident_id`, `severity`, `status`, `title`, `personal_data_involved` |
| `BreachResponse` | Response | Breach register API response | `breach_id`, `breach_type`, `risk_level`, `affected_user_count`, `notification_deadline` |

---

## 2. Schemas (`backend/app/schemas/`)

### 2.1 `auth.py`

| Class | Purpose | Key Fields |
|---|---|---|
| `RegisterRequest` | Request: user registration | `email`, `password`, `first_name`, `last_name`, `captcha_token`, `accepted_terms` |
| `RegisterResponse` | Response: registration result | `message`, `user` (UserResponse) |
| `LoginRequest` | Request: email/password login | `email`, `password`, `captcha_token` |
| `TokenResponse` | Response: JWT token pair | `access_token`, `token_type`, `expires_in`, `user` |
| `ErrorResponse` | Response: standard error | `detail` (dict with `code` + `message`) |
| `VerifyEmailRequest` | Request: email verification | `token` |
| `VerifyEmailResponse` | Response: verification result | `message` |
| `ResendVerificationRequest` | Request: resend verification | `email` |
| `ResendVerificationResponse` | Response: resend result | `message` |
| `PasswordResetRequest` | Request: request password reset | `email` |
| `PasswordResetResponse` | Response: password reset request | `message` |
| `PasswordResetConfirmRequest` | Request: confirm password reset | `token`, `new_password` |
| `PasswordResetConfirmResponse` | Response: password reset confirmed | `message` |
| `PasswordStrengthRequest` | Request: check password strength | `password`, `email` |
| `PasswordStrengthResponse` | Response: strength analysis | `strength`, `score`, `feedback`, `is_valid`, `validation_issues` |

---

### 2.2 `billing.py`

| Class | Purpose | Key Fields |
|---|---|---|
| `PlanType` | Enum: subscription plans | `FREE`, `STARTER`, `PRO`, `BUSINESS`, `AGENCY`, `ENTERPRISE` |
| `PaymentStatus` | Enum: payment states | `PENDING`, `SUCCESS`, `FAILED`, `CANCELLED` |
| `SubscriptionStatus` | Enum: subscription states | `ACTIVE`, `CANCELLED`, `EXPIRED`, `PENDING` |
| `PlanDetails` | Response: plan information | `plan_type`, `name`, `price`, `currency`, `post_limit`, `max_users`, `features`, `is_popular`, `contact_sales` |
| `CreateCheckoutRequest` | Request: create Paystack checkout | `plan_type`, `callback_url` |
| `CreateCheckoutResponse` | Response: checkout or downgrade info | `checkout_url`, `reference`, `amount`, `currency`, `downgrade_scheduled`, `effective_date` |
| `PaymentWebhookData` | Webhook: Paystack event data | `event`, `data` |
| `SubscriptionInfo` | Response: user subscription info | `plan_type`, `status`, `posts_generated`, `posts_limit`, `words_used`, `words_limit`, `billing_cycle_start/end`, `paystack_*`, `amount`, `currency`, `cancel_at_period_end`, `downgrade_to` |
| `UsageInfo` | Response: current usage | `posts_generated`, `posts_limit`, `posts_remaining`, `words_used`, `usage_percentage` |
| `BillingHistoryItem` | Response: billing record | `id`, `date`, `amount`, `status`, `plan_type`, `reference`, `description` |
| `UpdateSubscriptionRequest` | Request: update subscription | `plan_type` |
| `CancelSubscriptionRequest` | Request: cancel subscription | `reason` |
| `CustomerPortalResponse` | Response: Paystack portal link | `portal_url`, `expires_at` |

---

### 2.3 `job.py`

| Class | Purpose | Key Fields |
|---|---|---|
| `JobResponse` | Response: job status & results | `id`, `user_id`, `project_id`, `job_type`, `status`, `celery_task_id`, `progress`, `total_items`, `completed_items`, `result`, `result_post_ids`, `error_message`, `logs`, `created_at`, `completed_at` |

---

### 2.4 `linking.py`

| Class | Purpose | Key Fields |
|---|---|---|
| `AnchorRuleType` | Enum: anchor linking rules | `LINK_NONE`, `LINK_ALL`, `LINK_FIRST_N`, `LINK_RANGE` |
| `LinkingConfiguration` | Request/config: linking behavior for post generation | `enable_internal_linking`, `enable_external_linking`, `anchor_text_rule`, `internal_links_per_k`, `external_links_per_k`, `allowed_external_domains` |
| `LinkOpportunity` | Embedded: potential link location in content | `topic`, `context`, `position`, `link_type` |
| `InsertedLink` | Embedded: link actually inserted | `anchor_text`, `target_url`, `link_type`, `position`, `priority` |
| `LinkMetadata` | Response: link insertion analytics | `internal_links_inserted`, `external_links_inserted`, `density_per_k`, `opportunities_found`, `opportunities_matched`, `inserted_links`, `warnings` |
| `SEOConfiguration` | Request: SEO config for generation | `primary_keyword`, `meta_description`, `url_slug` |

---

### 2.5 `oauth.py`

| Class | Purpose | Key Fields |
|---|---|---|
| `OAuthProvider` | Enum: supported OAuth providers | `GOOGLE`, `GITHUB`, `MICROSOFT` |
| `OAuthState` | Internal: OAuth flow state | `state_token`, `code_verifier` (PKCE), `provider`, `redirect_after`, `linking_mode`, `user_id` |
| `OAuthCallbackResponse` | Response: OAuth callback result | `success`, `message`, `access_token`, `refresh_token`, `user`, `action_required` |
| `LinkAccountRequest` | Request: link social account | `provider` |
| `UnlinkAccountRequest` | Request: unlink social account | `provider` |
| `SetPasswordRequest` | Request: set password for OAuth-only user | `password`, `confirm_password` |
| `AccountConnectionResponse` | Response: connection operation result | `success`, `message`, `provider`, `connection` |
| `SocialConnectionInfo` | Embedded: linked social account info | `provider`, `email`, `username`, `connected_at` |
| `AccountConnectionsResponse` | Response: all connected accounts | `has_password`, `connections` |

---

### 2.6 `post.py`

| Class | Purpose | Key Fields |
|---|---|---|
| `PostGenerateRequest` | Request: generate a post | `project_id`, `topic`, `source_ids`, `voice`, `custom_instructions`, `target_length`, `target_word_count`, `linking_config`, `channel`, `include_image_placeholder`, `link_attachment` |
| `PostUpdateRequest` | Request: update post content | `title`, `body_md`, `seo_metadata` |
| `PostStatusUpdateRequest` | Request: change post status | `status` |
| `MagicEditRequest` | Request: inline AI selection editing | `selection_text`, `start_offset`, `end_offset`, `action`, `custom_instruction`, `tone` |
| `PostRegenerateRequest` | Request: regenerate a post | Same as generate but all optional (uses originals as defaults) |
| `ContentBlockResponse` | Response: content section | `heading`, `level`, `content`, `word_count` |
| `AIProviderDetailsResponse` | Response: AI usage details | `provider`, `model`, `prompt_version`, `total_tokens`, `estimated_cost_usd` |
| `GenerationConfigResponse` | Response: generation config | `topic`, `source_ids`, `voice`, `custom_instructions` |
| `SEOMetadataResponse` | Response: SEO metadata | `seo_title`, `meta_description`, `url_slug`, `focus_keyword`, `canonical_url`, `og_json`, `twitter_json`, `schema_json` |
| `PostResponse` | Response: full post | `id`, `project_id`, `user_id`, `status`, `title`, `slug`, `body_md`, `word_count`, `generation_config`, `ai_provider_details`, `content_blocks`, `seo_metadata` |
| `PostGenerateResponse` | Response: post generation initiated | `message`, `job_id`, `post_id` |
| `PostVersionResponse` | Response: version history entry | `version_num`, `title`, `body_md`, `seo_metadata`, `changed_fields` |
| `PostListResponse` | Response: paginated post list | `posts`, `total`, `page`, `page_size` |
| `BulkPostItem` | Embedded: single CSV row for bulk gen | `topic`, `voice`, `custom_instructions`, `source_filenames` |
| `BulkGenerationRequest` | Request: bulk post generation | `project_id`, `posts`, `default_voice`, `default_target_length` |
| `BulkPostStatus` | Response: individual bulk post status | `row_index`, `topic`, `status`, `post_id`, `job_id`, `error_message`, `error_type`, `retry_count` |
| `BulkJobResponse` | Response: bulk job creation result | `bulk_job_id`, `total_posts`, `individual_jobs`, `posts_status` |
| `BulkJobProgressResponse` | Response: bulk job progress | `bulk_job_id`, `total_posts`, `completed_posts`, `failed_posts`, `running_posts`, `pending_posts`, `posts_status`, `overall_status` |

---

### 2.7 `project.py`

| Class | Purpose | Key Fields |
|---|---|---|
| `ProjectCreateRequest` | Request: create project | `name`, `description`, `organization_id` |
| `ProjectUpdateRequest` | Request: update project | `name`, `description` |
| `ProjectResponse` | Response: project with counts | `id`, `user_id`, `organization_id`, `name`, `description`, `sources_count`, `posts_count`, `published_count` |
| `ProjectListResponse` | Response: paginated project list | `projects`, `total` |
| `DeleteResponse` | Response: deletion result | `message`, `deleted_id` |

---

### 2.8 `prompt_template.py`

| Class | Purpose | Key Fields |
|---|---|---|
| `PromptVariableSchema` | Embedded: variable definition | `name`, `label`, `type`, `required`, `default_value`, `placeholder`, `options`, `min_value`, `max_value` |
| `PromptTemplateCreate` | Request: create prompt template | `name`, `description`, `template_text`, `variables`, `scope`, `organization_id`, `llm_provider`, `temperature`, `max_tokens`, `tags` |
| `PromptTemplateUpdate` | Request: update prompt template | All create fields optional + `is_active` |
| `PromptTemplateResponse` | Response: prompt template | `id`, `name`, `description`, `template_text`, `variables`, `scope`, `user_id`, `organization_id`, `llm_provider`, `temperature`, `max_tokens`, `is_active`, `usage_count`, `tags` |
| `PromptTemplateListResponse` | Response: paginated template list | `templates`, `total`, `skip`, `limit` |
| `RenderTemplateRequest` | Request: render template with values | `variable_values` |
| `RenderTemplateResponse` | Response: rendered template | `rendered_text`, `template_id` |

---

### 2.9 `template.py`

| Class | Purpose | Key Fields |
|---|---|---|
| `TemplateVariable` | Embedded: variable in a template | `name`, `label`, `type`, `required`, `placeholder`, `defaultValue`, `options` |
| `TemplateStructure` | Embedded: template content structure | `promptTemplate`, `variables`, `tone`, `wordCount` |
| `TemplateCreate` | Request: create content template | `name`, `description`, `category`, `tags`, `structure` |
| `TemplateUpdate` | Request: update content template | All fields optional |
| `TemplateResponse` | Response: template data | `id`, `name`, `description`, `category`, `tags`, `type` (system/personal), `structure`, `userId`, `version`, `usageCount` |
| `TemplateListResponse` | Response: paginated template list | `items`, `total`, `page`, `pageSize`, `hasMore`, `personal_template_count`, `template_limit` |
| `ApplyTemplateRequest` | Request: apply template with variables | `templateId`, `variables`, `tone`, `wordCount`, `additionalInstructions` |
| `TemplateVariableValuesRequest` | Request: validate variable values | `values` |

---

### 2.10 `social.py`

| Class | Purpose | Key Fields |
|---|---|---|
| `PublishNowRequest` | Request: publish immediately | `account_ids`, `content`, `link_url`, `link_title`, `link_description`, `image_url` |
| `PublishResult` | Response: per-account publish result | `account_id`, `platform`, `account_name`, `success`, `platform_post_id`, `post_url`, `error_message` |
| `PublishNowResponse` | Response: publish results | `results`, `success_count`, `failure_count` |
| `AvailableDestination` | Response: connectable destination | `destination_id`, `destination_name`, `destination_type`, `profile_image_url`, `author_urn`, `scopes` |
| `AvailableDestinationsResponse` | Response: available destinations after OAuth | `platform`, `destinations`, `oauth_data` |
| `ChooseDestinationRequest` | Request: save a chosen destination | `platform`, `destination_id`, `oauth_data` |
| `ConnectedAccountResponse` | Response: connected account | `id`, `platform`, `account_name`, `account_id`, `account_type`, `profile_image_url`, `connected_at` |

---

### 2.11 `source.py`

| Class | Purpose | Key Fields |
|---|---|---|
| `SourceUploadResponse` | Response: after upload | `id`, `project_id`, `filename`, `file_type`, `file_size`, `s3_key`, `status` |
| `SourceResponse` | Response: source with parsed text | All upload fields + `parsed_text`, `word_count`, `error_message` |
| `SourceListResponse` | Response: paginated source list | `sources`, `total`, `page`, `page_size` |
| `SourceDeleteResponse` | Response: deletion result | `message`, `deleted_id` |
| `SourceFilterParams` | Query params: filter sources | `status`, `file_type` |
| `SourceUpdateRequest` | Request: update source filename | `filename` (validated against path traversal) |

---

### 2.12 `wordpress.py`

| Class | Purpose | Key Fields |
|---|---|---|
| `WordPressConnectionCreate` | Request: create WP connection | `site_url`, `site_name`, `username`, `application_password`, `organization_id` |
| `WordPressConnectionResponse` | Response: WP connection details | `id`, `user_id`, `organization_id`, `site_url`, `username`, `status`, `wp_version`, `wp_user_roles`, `seo_plugin` |
| `WordPressConnectionTestResponse` | Response: connection test result | `status`, `message`, `wp_version`, `wp_user_id`, `wp_user_roles`, `seo_plugin` |
| `WordPressCategoryTag` | Response: WP category/tag | `id`, `name`, `slug`, `count` |
| `WordPressPublishRequest` | Request: publish post to WP | `connection_id`, `status`, `categories`, `tags`, `featured_image_id`, `update_existing` |
| `WordPressPublishResponse` | Response: publish result | `success`, `message`, `wp_post_id`, `wp_post_url`, `wp_status`, `published_at`, `record_id` |
| `WordPressPublishRecordResponse` | Response: publish record details | `id`, `post_id`, `connection_id`, `wp_post_id`, `wp_post_url`, `wp_status`, `published_at` |
| `WordPressSiteInfo` | Response: WP site categories & tags | `categories`, `tags` |

---

### 2.13 `user.py`

| Class | Purpose | Key Fields |
|---|---|---|
| `UserProfileResponse` | Response: extended user profile | `id`, `email`, `plan`, `is_verified`, `total_projects`, `total_sources`, `total_posts`, `storage_used_mb`, `status`, `deletion_requested_at`, `subscription_tier`, `posts_used`, `posts_limit` |
| `UserProfileUpdateRequest` | Request: update profile | `email` |
| `PasswordChangeRequest` | Request: change password | `current_password`, `new_password` |
| `PasswordChangeResponse` | Response: password changed | `message` |

---

## 3. Core Modules (`backend/app/core/`)

### 3.1 Top-Level Modules

| File | Key Exports | Description |
|---|---|---|
| `config.py` | `Settings`, `get_settings()` | App settings via pydantic `BaseSettings` (env vars, secrets) |
| `celery_app.py` | Celery app instance | Celery application configuration for async workers |
| `concurrency.py` | `ConcurrencyManager`, `get_concurrency_manager()`, `release_job_slot_sync()`, `force_release_user_jobs_sync()` | Redis-based per-user concurrent job slot management |
| `csrf.py` | `CsrfSettings` | CSRF protection configuration model |
| `csrf_dependency.py` | `validate_csrf()` | FastAPI dependency for CSRF token validation on state-changing endpoints |
| `csv_parser.py` | `CSVValidationError`, `parse_bulk_csv()`, `generate_csv_template()`, `generate_excel_template()`, `validate_source_filenames()` | Parses and validates bulk generation CSV/Excel files |
| `defaults.py` | `CHANNEL_DEFAULTS`, `LENGTH_PRESET_DEFAULTS`, `get_default_word_count()`, `get_word_count_range()` | Channel-specific word count defaults (blog, linkedin, etc.) |
| `dependencies.py` | `get_current_user()`, `require_role()`, `require_admin()`, `require_moderator()` | FastAPI auth dependencies for JWT extraction and RBAC |
| `encryption.py` | `EncryptionService`, `get_encryption_service()` | AES-based Fernet encryption for secrets (WP passwords, tokens) |
| `error_categorization.py` | `categorize_error()` | Categorizes errors as retriable vs permanent for bulk generation |
| `error_helpers.py` | `ErrorCategory`, `ErrorSeverity`, `CSVErrorHelper` | User-friendly error messages and suggestions for CSV validation |
| `feature_flags.py` | `FeatureFlag` (enum), `FeatureFlagManager`, `RolloutManager`, `check_bulk_generation_access()`, `feature_flag_middleware()`, `gradual_rollout_check()`, `emergency_disable()` | Feature flag system with env-based overrides, beta users, gradual rollout |
| `feature_utils.py` | `get_user_plan()`, `get_user_plan_sync()`, `has_white_label_access()` | Resolves user's effective plan (personal or org subscription) |
| `input_sanitization.py` | `sanitize_html()`, `sanitize_text()`, `strip_html()`, `sanitize_mongodb_query()`, `validate_object_id()`, `sanitize_url()`, `sanitize_filename()`, `sanitize_user_input()` | XSS/NoSQL injection prevention; HTML allowlisting |
| `pii_redaction.py` | `redact_email()`, `redact_token()`, `redact_user_id()`, `redact_ip_address()`, `redact_phone_number()`, `redact_dict()`, `sanitize_for_logging()` | PII redaction utilities for logging and Sentry |
| `plan_gating.py` | `Feature` (enum), `has_feature_access()`, `get_bulk_generation_limit()`, `get_rate_limit()`, `get_template_limit()`, `require_feature()`, `check_bulk_generation_limit()` | Plan-based feature gating (maps features → plan tiers) |
| `quality.py` | `score_post_quality()`, `passes_quality_gate()`, `SectionContext`, `calculate_focus_score()`, `calculate_redundancy_score()`, `calculate_section_budgets()`, `calculate_length_compliance_score()`, `calculate_completeness_score()` | Post-generation quality scoring using sentence-transformers |
| `rate_limit.py` | `get_identifier_for_rate_limit()`, `get_rate_limit()` | Rate limit identifier extraction (user ID or IP) and tier-based limits |
| `redis_events.py` | `RedisEventBus`, `publish_job_event()` | Redis pub/sub for real-time job progress events (SSE) |
| `s3.py` | `S3Client` | MinIO/S3 client for file upload, download, delete, presigned URLs |
| `safeguards.py` | `SystemSafeguards`, `get_system_safeguards()` | System-level safety checks: pending job limits, stale job cleanup, system health |
| `security.py` | `hash_password()`, `verify_password()`, `create_access_token()`, `create_refresh_token()`, `decode_token()` | Password hashing (bcrypt) and JWT token creation/verification |
| `sentry.py` | `init_sentry()`, `filter_sensitive_data()`, `set_user_context()`, `clear_user_context()`, `capture_message()`, `capture_exception()` | Sentry SDK initialization with PII filtering |
| `seo_analysis.py` | `SEOAnalysisResult`, `SEOAnalyzer`, `get_seo_analyzer()`, `extract_keywords_from_title()` | Internal SEO scoring: readability, keyword density, structure analysis |
| `social_metadata.py` | `generate_open_graph()`, `generate_twitter_card()`, `generate_schema_article()`, `generate_social_metadata()` | Generates Open Graph, Twitter Card, and Schema.org JSON-LD metadata |
| `strings.py` | `AUTH_STRINGS` (dict) | Centralized string resources for i18n (auth error messages) |
| `validators.py` | `sanitize_string_field()` | Pydantic field validator factory for HTML/XSS sanitization |
| `voices.py` | `VoicePreset` (enum), `VOICE_METADATA`, `get_all_voices()`, `get_free_voices()`, `get_starter_voices()`, `get_available_voices()`, `is_valid_voice()`, `requires_upgrade()`, `get_voice_metadata()` | 11 voice presets (4 free + 7 starter+) with plan-based access |

### 3.2 `core/export/`

| File | Key Exports | Description |
|---|---|---|
| `formatters.py` | `format_post_as_markdown()`, `format_post_as_html()`, `sanitize_filename()` | Post export formatting (Markdown, HTML with templates) |
| `templates.py` | `get_html_template()` | HTML export template string |

### 3.3 `core/linking/`

| File | Key Exports | Description |
|---|---|---|
| `link_extractor.py` | `ExtractedLink`, `extract_links_from_markdown()`, `extract_urls_only()`, `count_links()` | Extract and analyze links from Markdown content |
| `link_processor.py` | `extract_link_opportunities()`, `match_link_library()`, `enforce_density_limits()`, `insert_links_into_content()`, `process_link_opportunities()` | Full linking pipeline: extract opportunities → match library → enforce density → insert |

### 3.4 `core/llm/`

| File | Key Exports | Description |
|---|---|---|
| `base.py` | `LLMMessage`, `LLMResponse`, `BaseLLMProvider` (ABC) | Abstract base for all LLM providers with message/response dataclasses |
| `openai_provider.py` | `OpenAIProvider` | OpenAI GPT-4o implementation of `BaseLLMProvider` |
| `anthropic_provider.py` | `AnthropicProvider` | Anthropic Claude implementation of `BaseLLMProvider` |
| `google_provider.py` | `GoogleProvider` | Google Gemini implementation of `BaseLLMProvider` |
| `config.py` | `LLMProviderConfig`, `parse_fallback_chain()`, `get_llm_config()` | Multi-provider configuration: model selection, cost estimation, fallback chains |
| `factory.py` | `get_llm_provider()`, `get_llm_with_fallback()` | Factory for instantiating LLM providers with automatic fallback |
| `strategy.py` | `ProviderRecommendation`, `ProviderSelector` | Provider selection strategy: cost vs quality optimization, monthly cost estimation |
| `exceptions.py` | `LLMError`, `LLMProviderError`, `LLMRateLimitError`, `LLMInsufficientDataError`, `LLMValidationError` | LLM-specific exception hierarchy |

---

## 4. Celery Tasks (`backend/app/tasks/`)

| File | Key Functions / Classes | Description |
|---|---|---|
| `generation.py` | `generate_post()` (Celery task), `recover_queued_jobs()` (Celery task), `_generate_outline()`, `_generate_sections()`, `_generate_metadata()`, `_format_for_social_media()`, `_get_source_content()`, `validate_total_constraints()` | **Main content generation pipeline**: outline → section-by-section generation → metadata → quality scoring → linking. Also handles social media formatting, rate-limit retries, and bulk job coordination. |
| `parsing.py` | `parse_document()` (Celery task), `_parse_docx()`, `_parse_pdf()`, `_parse_markdown()`, `_parse_csv()`, `CallbackTask` | Document parsing pipeline: downloads from S3, extracts text from DOCX/PDF/MD/CSV, updates source and job status |
| `background.py` | `BackgroundTaskManager`, `start_background_tasks()`, `stop_background_tasks()` | FastAPI lifespan background task manager for periodic cleanup |
| `cleanup.py` | `cleanup_stale_jobs()`, `cleanup_stale_generating_posts()`, `cleanup_old_jobs()`, `check_job_health()` | Periodic cleanup: stale jobs (stuck >1hr), generating posts, old completed jobs (>90 days), health monitoring |
| `account_deletion.py` | `process_scheduled_deletions()` | GDPR-compliant account deletion: processes users with `deletion_scheduled_at` in the past |
| `concurrency_cleanup.py` | `cleanup_concurrency_locks()` | Cleans up orphaned Redis concurrency locks for user job slots |
| `fair_use_monitoring.py` | `FairUseMonitoringTask` | Monitors fair-use quota violations for unlimited plans; sends notifications |
| `inactive_accounts.py` | `cleanup_inactive_accounts()` | Identifies and processes accounts with no login activity (GDPR inactivity cleanup) |
| `linking_processor.py` | `LinkToInsert`, `apply_anchor_rule()`, `parse_anchor_rule_string()`, `find_exclusion_zones()`, `find_anchor_occurrences()`, `select_occurrences_by_rule()`, `insert_links()` | Post-processing link insertion: finds anchor matches, applies rules, inserts into Markdown |
| `link_validation_tasks.py` | `revalidate_expired_links()`, `validate_project_links()` | Periodic re-validation of cached link check results; validates all links in a project |
| `openai_health_checker.py` | `check_openai_health()`, `run_health_check()`, `openai_health_check_task()` | Monitors OpenAI API availability; triggers job recovery when service restores |
| `social_publisher.py` | `publish_to_account()`, `process_scheduled_post()`, `publish_scheduled_posts_async()`, `publish_scheduled_posts()` (Celery task) | Processes scheduled social media posts: publishes to each connected account at scheduled time |
| `subscription_tasks.py` | `process_subscription_downgrades()`, `cleanup_expired_data()` | Processes scheduled plan downgrades at period end; cleans up data exceeding new plan limits |

---

## 5. Middleware (`backend/app/middleware/`)

| File | Class / Function | Description |
|---|---|---|
| `fallback_rate_limit.py` | `InMemoryRateLimiter`, `get_fallback_limiter()`, `parse_rate_limit()` | In-memory sliding window rate limiter (fallback when Redis is unavailable) |
| `nosql_protection.py` | `NoSQLInjectionMiddleware` | Scans request bodies for NoSQL injection patterns (`$gt`, `$where`, etc.) and blocks malicious queries |
| `paystack_security.py` | `PaystackWebhookMiddleware`, `PaystackWebhookValidator` | HMAC-SHA512 webhook signature verification for Paystack payment callbacks |
| `rate_limiting.py` | `GlobalRateLimitMiddleware`, `should_apply_rate_limit()` | Redis-backed global rate limiting via `slowapi`; skips health/docs endpoints |
| `request_size.py` | `RequestSizeLimitMiddleware` | Enforces maximum request body size (prevents oversized JSON payloads) |
| `security.py` | `SecurityHeadersMiddleware` | Adds security headers to responses (CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, etc.) |
| `sentry_context.py` | `SentryContextMiddleware` | Attaches authenticated user context to Sentry scope on each request |
| `session_activity.py` | `SessionActivityMiddleware` | Updates `last_login_at` on authenticated requests for inactivity tracking |

---

## 6. Security (`backend/app/security/`)

| File | Class / Function | Description |
|---|---|---|
| `oauth_redirect.py` | `OAuthRedirectValidator`, `get_redirect_validator()` | Validates OAuth redirect URIs against a whitelist to prevent open redirect attacks; supports `validate_redirect_uri()`, `get_default_redirect_uri()`, `add_to_whitelist()` |
| `prompt_injection.py` | `detect_prompt_injection()`, `sanitize_prompt_input()`, `validate_llm_output()`, `create_safe_prompt_template()`, `PromptInjectionFilter` | Multi-layered prompt injection defense: regex-based detection, input sanitization, output validation, safe prompt templating, and a stateful filter with stats tracking |
