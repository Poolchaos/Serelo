# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Account Deletion Service

Implements GDPR Article 17 (Right to Erasure) and POPIA Section 24.
Handles complete cascade deletion of user data across all collections.

Deletion Strategy:
1. Soft Delete (30-day cooling period) - User can cancel
2. Hard Delete (Permanent) - All data deleted/pseudonymized

Legal Compliance:
- Billing records: Pseudonymized, retained 7 years (ZA tax law)
- Audit logs: Pseudonymized, retained 90 days (compliance)
- OAuth tokens: Revoked immediately
- All other data: Permanently deleted
"""

import logging
from datetime import datetime, timedelta
from typing import Optional
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.user import UserStatus
from app.core.pii_redaction import redact_user_id, redact_email
from app.services.email_service import email_service
from app.services.paystack_service import paystack_service

logger = logging.getLogger(__name__)


class AccountDeletionService:
    """Service for handling user account deletion."""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.SOFT_DELETE_DAYS = 30  # Grace period before permanent deletion

    async def request_deletion(
        self,
        user_id: str,
        reason: Optional[str] = None,
        immediate: bool = False
    ) -> dict:
        """
        Request account deletion (soft delete with grace period).

        Args:
            user_id: User ID to delete
            reason: Optional user-provided reason
            immediate: If True, skip grace period (user confirmed)

        Returns:
            Dict with status and scheduled deletion date
        """
        user_oid = ObjectId(user_id)

        # Verify user exists
        user = await self.db.users.find_one({"_id": user_oid})
        if not user:
            raise ValueError(f"User not found: {redact_user_id(user_id)}")

        # Check if already pending deletion
        if user.get("status") == UserStatus.PENDING_DELETION:
            return {
                "status": "already_pending",
                "scheduled_at": user.get("deletion_scheduled_at"),
                "message": "Account deletion already requested"
            }

        # EPSILON-10: Block deletion while content generation is in progress
        active_jobs = await self.db.jobs.count_documents({
            "userId": user_oid,
            "status": {"$in": ["pending", "processing", "in_progress"]}
        })
        if active_jobs > 0:
            raise ValueError(
                f"Cannot delete account while {active_jobs} generation job(s) are in progress. "
                "Please wait for all jobs to complete before requesting deletion."
            )

        # CRITICAL: Check for active or cancelled subscriptions with remaining paid time
        now = datetime.utcnow()
        subscription = await self.db.subscriptions.find_one({
            "userId": user_oid,
            "status": {"$in": ["active", "cancelled"]},
            "$or": [
                # Active subscription
                {"status": "active"},
                # Cancelled subscription with future billing_cycle_end (user still has paid access)
                {
                    "status": "cancelled",
                    "billing_cycle_end": {"$gt": now}
                }
            ]
        })

        if subscription:
            # User has remaining paid time - cannot delete yet
            billing_cycle_end = subscription.get("billing_cycle_end")
            status_msg = "active" if subscription.get("status") == "active" else "cancelled with remaining access"

            logger.warning(
                f"Cannot delete account {redact_user_id(user_id)} - has {status_msg} subscription "
                f"until {billing_cycle_end}"
            )

            raise ValueError(
                f"Cannot delete account while subscription is {status_msg}. "
                f"Access remains until {billing_cycle_end.strftime('%Y-%m-%d') if billing_cycle_end else 'N/A'}. "
                "Please wait until your billing cycle ends or contact support."
            )

        scheduled_at = now if immediate else now + timedelta(days=self.SOFT_DELETE_DAYS)

        # For immediate deletion, execute the hard delete right away (skip pending status)
        if immediate:
            logger.info(f"Immediate deletion requested for user: {redact_user_id(user_id)}")
            deletion_result = await self.execute_hard_delete(user_id)
            logger.info(f"Immediate deletion completed for user: {redact_user_id(user_id)}")
            return deletion_result

        # For scheduled deletion, mark account for deletion
        await self.db.users.update_one(
            {"_id": user_oid},
            {
                "$set": {
                    "status": UserStatus.PENDING_DELETION,
                    "deletion_requested_at": now,
                    "deletion_scheduled_at": scheduled_at,
                    "deletion_reason": reason,
                    "updated_at": now
                }
            }
        )

        logger.info(
            f"Account deletion requested for user: {redact_user_id(user_id)}, "
            f"scheduled for: {scheduled_at}"
        )

        # Send deletion scheduled email
        user_email = user.get("email")
        user_name = user.get("name", "User")
        if user_email:
            try:
                await email_service.send_account_deletion_scheduled_email(
                    to_email=user_email,
                    user_name=user_name,
                    deletion_date=scheduled_at.strftime("%B %d, %Y"),
                    grace_period_days=self.SOFT_DELETE_DAYS
                )
                logger.info(f"Sent deletion scheduled email to {redact_email(user_email)}")
            except Exception as e:
                logger.error(f"Failed to send deletion scheduled email: {e}")

        return {
            "status": "pending",
            "scheduled_at": scheduled_at,
            "grace_period_days": self.SOFT_DELETE_DAYS,
            "message": f"Account deletion scheduled for {scheduled_at.strftime('%Y-%m-%d')}"
        }

    async def cancel_deletion(self, user_id: str) -> dict:
        """
        Cancel pending account deletion (restore to active status).

        Args:
            user_id: User ID

        Returns:
            Dict with cancellation status
        """
        user_oid = ObjectId(user_id)

        user = await self.db.users.find_one({"_id": user_oid})
        if not user:
            raise ValueError(f"User not found: {redact_user_id(user_id)}")

        if user.get("status") != UserStatus.PENDING_DELETION:
            return {
                "status": "not_pending",
                "message": "Account is not pending deletion"
            }

        # Restore to active status
        await self.db.users.update_one(
            {"_id": user_oid},
            {
                "$set": {
                    "status": UserStatus.ACTIVE,
                    "updated_at": datetime.utcnow()
                },
                "$unset": {
                    "deletion_requested_at": "",
                    "deletion_scheduled_at": "",
                    "deletion_reason": ""
                }
            }
        )

        logger.info(f"Account deletion cancelled for user: {redact_user_id(user_id)}")

        return {
            "status": "cancelled",
            "message": "Account deletion cancelled successfully"
        }

    async def execute_hard_delete(self, user_id: str) -> dict:
        """
        Execute permanent account deletion (GDPR Right to Erasure).

        Deletes/pseudonymizes all user data across collections:
        - Posts: Delete all generated posts (cascaded from projects)
        - Sources: Delete files from S3/MinIO + MongoDB records (cascaded from projects)
        - Projects: Delete all projects
        - Usage Records: Delete quota data
        - Connected Accounts: Revoke OAuth tokens, delete records
        - Scheduled Posts: Cancel scheduled content
        - Jobs: Delete generation history
        - Subscriptions: Cancel (7-year retention for ZA tax law)
        - Payment Transactions: Pseudonymize (7-year retention)
        - Audit Logs: Pseudonymize (90-day retention)
        - Users: Delete user record

        Args:
            user_id: User ID to permanently delete

        Returns:
            Dict with deletion summary
        """
        user_oid = ObjectId(user_id)

        logger.info(f"Starting hard delete for user: {redact_user_id(user_id)}")

        # Get user data before deletion (needed for email)
        user = await self.db.users.find_one({"_id": user_oid})
        if not user:
            raise ValueError(f"User not found: {redact_user_id(user_id)}")

        deletion_summary = {
            "user_id": user_id,
            "deleted_at": datetime.utcnow(),
            "collections_affected": {}
        }

        try:
            # 1. Get all user's projects for cascade deletion
            projects = await self.db.projects.find({"userId": user_oid}).to_list(None)
            project_ids = [p["_id"] for p in projects]
            logger.info(f"Found {len(project_ids)} projects for user {redact_user_id(user_id)}")

            # 2. Delete posts (belong to projects)
            if project_ids:
                posts_result = await self.db.posts.delete_many({"projectId": {"$in": project_ids}})
                deletion_summary["collections_affected"]["posts"] = posts_result.deleted_count
                logger.info(f"Deleted {posts_result.deleted_count} posts")

            # 3. Delete sources from S3/MinIO and MongoDB
            if project_ids:
                sources = await self.db.sources.find({"projectId": {"$in": project_ids}}).to_list(None)
                logger.info(f"Found {len(sources)} sources to delete")

                # Delete source files from S3/MinIO
                for source in sources:
                    s3_key = source.get("s3Key")
                    if s3_key:
                        try:
                            from app.services.minio_service import minio_service
                            await minio_service.delete_file(s3_key)
                            logger.debug(f"Deleted S3 file: {s3_key}")
                        except Exception as e:
                            logger.warning(f"Failed to delete S3 file {s3_key}: {e}")

                # Delete source records from MongoDB
                sources_result = await self.db.sources.delete_many({"projectId": {"$in": project_ids}})
                deletion_summary["collections_affected"]["sources"] = sources_result.deleted_count
                logger.info(f"Deleted {sources_result.deleted_count} source records")

            # 4. Delete projects
            projects_result = await self.db.projects.delete_many({"userId": user_oid})
            deletion_summary["collections_affected"]["projects"] = projects_result.deleted_count
            logger.info(f"Deleted {projects_result.deleted_count} projects")

            # 5. Delete usage records
            usage_result = await self.db.usage_records.delete_many({"userId": user_oid})
            deletion_summary["collections_affected"]["usage_records"] = usage_result.deleted_count

            # 6. Revoke OAuth tokens and delete connected accounts
            connected_accounts = await self.db.connected_accounts.find({"userId": user_oid}).to_list(None)
            await self._revoke_social_tokens(connected_accounts)
            accounts_result = await self.db.connected_accounts.delete_many({"userId": user_oid})
            deletion_summary["collections_affected"]["connected_accounts"] = accounts_result.deleted_count

            # 7. Cancel scheduled posts
            scheduled_result = await self.db.scheduled_posts.delete_many({"userId": user_oid})
            deletion_summary["collections_affected"]["scheduled_posts"] = scheduled_result.deleted_count

            # 8. Delete generation jobs
            jobs_result = await self.db.jobs.delete_many({"userId": user_oid})
            deletion_summary["collections_affected"]["jobs"] = jobs_result.deleted_count

            # 8b. Delete WordPress connections (encrypted credentials)
            wp_result = await self.db.wordpress_connections.delete_many({"user_id": user_oid})
            deletion_summary["collections_affected"]["wordpress_connections"] = wp_result.deleted_count
            if wp_result.deleted_count:
                logger.info(f"Deleted {wp_result.deleted_count} WordPress connections")

            # ── RT-09 FIX: Delete collections previously missed ──

            # 8c. Delete user templates and prompt templates
            templates_result = await self.db.templates.delete_many({"userId": user_oid})
            deletion_summary["collections_affected"]["templates"] = templates_result.deleted_count

            prompt_tpl_result = await self.db.prompt_templates.delete_many({"userId": user_oid})
            deletion_summary["collections_affected"]["prompt_templates"] = prompt_tpl_result.deleted_count

            # 8d. Delete knowledge graph data (user-scoped after RT-07)
            kg_entities_result = await self.db.knowledge_graph_entities.delete_many({"user_id": user_id})
            deletion_summary["collections_affected"]["knowledge_graph_entities"] = kg_entities_result.deleted_count

            kg_rels_result = await self.db.knowledge_graph_relationships.delete_many({"user_id": user_id})
            deletion_summary["collections_affected"]["knowledge_graph_relationships"] = kg_rels_result.deleted_count

            # 8e. Delete internal links (scoped by project)
            if project_ids:
                links_result = await self.db.internal_links.delete_many({"projectId": {"$in": project_ids}})
                deletion_summary["collections_affected"]["internal_links"] = links_result.deleted_count

            # 8f. Delete publishing profiles and social accounts
            pub_result = await self.db.publishing_profiles.delete_many({"user_id": user_oid})
            deletion_summary["collections_affected"]["publishing_profiles"] = pub_result.deleted_count

            social_acct_result = await self.db.social_accounts.delete_many({"userId": user_oid})
            deletion_summary["collections_affected"]["social_accounts"] = social_acct_result.deleted_count

            social_quota_result = await self.db.social_media_quotas.delete_many({"userId": user_oid})
            deletion_summary["collections_affected"]["social_media_quotas"] = social_quota_result.deleted_count

            # 8g. Delete quota records
            quota_result = await self.db.quota.delete_many({"userId": user_oid})
            deletion_summary["collections_affected"]["quota"] = quota_result.deleted_count

            # 8h. Handle organizations: remove memberships, invitations, and
            #     delete orgs where the user is the sole owner
            await self.db.organization_members.delete_many({"userId": user_oid})
            deletion_summary["collections_affected"]["organization_members"] = "cleaned"

            user_email = user.get("email", "")
            await self.db.organization_invitations.delete_many({
                "$or": [
                    {"email": user_email},
                    {"invitedBy": user_oid},
                ]
            })
            deletion_summary["collections_affected"]["organization_invitations"] = "cleaned"

            # 8i. Delete white-label clients for user's owned organizations
            owned_orgs = await self.db.organizations.find({"createdBy": user_oid}).to_list(None)
            owned_org_ids = [o["_id"] for o in owned_orgs]
            if owned_org_ids:
                clients_result = await self.db.clients.delete_many({"organization_id": {"$in": owned_org_ids}})
                deletion_summary["collections_affected"]["clients"] = clients_result.deleted_count
            else:
                deletion_summary["collections_affected"]["clients"] = 0

            # Now delete the organizations themselves
            orgs_result = await self.db.organizations.delete_many({"createdBy": user_oid})
            deletion_summary["collections_affected"]["organizations"] = orgs_result.deleted_count

            # ── End RT-09 additions ──

            # 9. Cancel subscriptions via Paystack API, then mark in DB (7-year retention for ZA law)
            active_subs = await self.db.subscriptions.find({
                "userId": user_oid,
                "status": {"$in": ["active", "cancelled"]}
            }).to_list(None)

            for sub in active_subs:
                sub_code = sub.get("paystack_subscription_code")
                email_token = sub.get("paystack_email_token") or sub.get("email_token")
                if sub_code and email_token:
                    try:
                        await paystack_service.cancel_subscription(sub_code, email_token)
                        logger.info(f"Cancelled Paystack subscription: {sub_code}")
                    except Exception as e:
                        logger.warning(f"Failed to cancel Paystack subscription {sub_code}: {e}")
                        # Continue deletion even if Paystack call fails

            subscriptions_result = await self.db.subscriptions.update_many(
                {"userId": user_oid},
                {
                    "$set": {
                        "status": "cancelled",
                        "cancelled_at": datetime.utcnow(),
                        "cancellation_reason": "account_deletion"
                    }
                }
            )
            deletion_summary["collections_affected"]["subscriptions_cancelled"] = subscriptions_result.modified_count

            # 10. Pseudonymize payment transactions (7-year retention for tax compliance)
            deleted_user_id = f"DELETED_{user_id}"
            payment_result = await self.db.payment_transactions.update_many(
                {"userId": user_oid},
                {
                    "$set": {
                        "userId": deleted_user_id,
                        "anonymized": True,
                        "anonymized_at": datetime.utcnow()
                    },
                    "$unset": {
                        "email": "",
                        "user_email": ""
                    }
                }
            )
            deletion_summary["collections_affected"]["payments_pseudonymized"] = payment_result.modified_count

            # 11. Pseudonymize audit logs (90-day retention for compliance)
            audit_result = await self.db.audit_logs.update_many(
                {"userId": user_id},  # Audit logs store userId as string
                {
                    "$set": {
                        "userId": deleted_user_id,
                        "anonymized": True,
                        "anonymized_at": datetime.utcnow()
                    },
                    "$unset": {
                        "email": "",
                        "user_email": ""
                    }
                }
            )
            deletion_summary["collections_affected"]["audit_logs_pseudonymized"] = audit_result.modified_count

            # 12. Send final deletion confirmation email BEFORE deleting user
            user_email = user.get("email")
            user_name = user.get("name", "User")
            if user_email:
                try:
                    await email_service.send_account_deletion_confirmed_email(
                        to_email=user_email,
                        user_name=user_name
                    )
                    logger.info(f"Sent deletion confirmation email to {redact_email(user_email)}")
                except Exception as e:
                    logger.error(f"Failed to send deletion confirmation email: {e}")

            # 13. Delete user record (FINAL STEP)
            user_result = await self.db.users.delete_one({"_id": user_oid})
            deletion_summary["collections_affected"]["users"] = user_result.deleted_count

            logger.info(
                f"Hard delete completed for user {redact_user_id(user_id)}: "
                f"{deletion_summary['collections_affected']}"
            )

            deletion_summary["status"] = "completed"
            deletion_summary["message"] = "Account and all associated data permanently deleted"

            return deletion_summary

        except Exception as e:
            logger.error(f"Hard delete failed for user {redact_user_id(user_id)}: {e}")
            deletion_summary["status"] = "failed"
            deletion_summary["error"] = str(e)
            raise

    async def _revoke_social_tokens(self, connected_accounts: list) -> None:
        """
        Revoke OAuth tokens with social media platforms.

        Makes best-effort API calls to revoke tokens. Failures are logged
        but do not block account deletion.

        Args:
            connected_accounts: List of connected account documents
        """
        import httpx
        from app.core.encryption import get_encryption_service

        encryption = get_encryption_service()

        for account in connected_accounts:
            platform = account.get("platform")
            account_id = str(account.get("_id"))

            try:
                encrypted_token = account.get("accessToken")
                if not encrypted_token:
                    logger.info(f"No token found for {platform} account {redact_user_id(account_id)}")
                    continue

                try:
                    access_token = encryption.decrypt(encrypted_token)
                except Exception:
                    logger.warning(f"Cannot decrypt {platform} token for {redact_user_id(account_id)} — skipping revocation")
                    continue

                if platform == "facebook":
                    # Facebook Graph API token revocation
                    async with httpx.AsyncClient(timeout=10.0) as client:
                        resp = await client.delete(
                            f"https://graph.facebook.com/v18.0/me/permissions",
                            params={"access_token": access_token}
                        )
                        if resp.status_code == 200:
                            logger.info(f"Revoked Facebook token for {redact_user_id(account_id)}")
                        else:
                            logger.warning(f"Facebook token revocation returned {resp.status_code} for {redact_user_id(account_id)}")

                elif platform == "linkedin":
                    # LinkedIn OAuth2 token revocation
                    async with httpx.AsyncClient(timeout=10.0) as client:
                        resp = await client.post(
                            "https://www.linkedin.com/oauth/v2/revoke",
                            data={"token": access_token},
                            headers={"Content-Type": "application/x-www-form-urlencoded"}
                        )
                        if resp.status_code == 200:
                            logger.info(f"Revoked LinkedIn token for {redact_user_id(account_id)}")
                        else:
                            logger.warning(f"LinkedIn token revocation returned {resp.status_code} for {redact_user_id(account_id)}")
                else:
                    logger.info(f"No revocation endpoint for {platform} — token will expire naturally")

            except Exception as e:
                logger.error(f"Failed to revoke {platform} token for account {redact_user_id(account_id)}: {e}")
                # Don't fail the entire deletion if token revocation fails
                continue

    async def process_scheduled_deletions(self) -> dict:
        """
        Process all accounts scheduled for deletion (cron job).
        Called by Celery Beat task daily.

        Returns:
            Dict with processing summary
        """
        now = datetime.utcnow()

        # Find users scheduled for deletion
        users_to_delete = await self.db.users.find({
            "status": UserStatus.PENDING_DELETION,
            "deletion_scheduled_at": {"$lte": now}
        }).to_list(None)

        logger.info(f"Processing {len(users_to_delete)} scheduled deletions")

        results = {
            "processed_at": now,
            "total": len(users_to_delete),
            "succeeded": 0,
            "failed": 0,
            "errors": []
        }

        for user in users_to_delete:
            user_id = str(user["_id"])
            try:
                await self.execute_hard_delete(user_id)
                results["succeeded"] += 1
            except Exception as e:
                results["failed"] += 1
                results["errors"].append({
                    "user_id": redact_user_id(user_id),
                    "error": str(e)
                })
                logger.error(f"Scheduled deletion failed for user {redact_user_id(user_id)}: {e}")

        logger.info(
            f"Scheduled deletion processing complete: "
            f"{results['succeeded']} succeeded, {results['failed']} failed"
        )

        return results


# Singleton instance
_deletion_service: Optional[AccountDeletionService] = None


# EPSILON-19: Fixed — always use provided db reference (avoids stale singleton)
def get_deletion_service(db: AsyncIOMotorDatabase) -> AccountDeletionService:
    """Get or create deletion service instance."""
    global _deletion_service
    if _deletion_service is None:
        _deletion_service = AccountDeletionService(db)
    else:
        _deletion_service.db = db  # Update DB reference to avoid stale connection
    return _deletion_service
