# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Fair use monitoring background task."""
import logging
import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Any

from app.services.fair_use_service import fair_use_service, FairUseStatus, FairUseThresholds
from app.services.email_service import email_service
from app.services.audit_log_service import get_audit_log_service, AuditEventType
from app.schemas.billing import PlanType
from app.db.mongodb import get_database

logger = logging.getLogger(__name__)


class FairUseMonitoringTask:
    """Background task to monitor fair use and send warnings."""
    
    def __init__(self):
        """Initialize the fair use monitoring task."""
        self.db = get_database()
        self.audit_service = get_audit_log_service()
        self.running = False
        self._task = None
    
    async def check_and_notify_users(self) -> Dict[str, int]:
        """
        Check all unlimited plan users and send warnings if needed.
        
        Returns:
            Dict with counts of warnings sent by type
        """
        warnings_sent = 0
        throttles_applied = 0
        errors = 0
        
        # Check each unlimited plan tier
        for plan_type in [PlanType.BUSINESS, PlanType.AGENCY]:
            try:
                # Get users exceeding warning threshold (2x median)
                users = await fair_use_service.get_users_exceeding_threshold(
                    plan_type=plan_type,
                    threshold_multiplier=FairUseThresholds.WARNING_MULTIPLIER
                )
                
                logger.info(f"Found {len(users)} users exceeding threshold for {plan_type}")
                
                for user_data in users:
                    try:
                        user_id = str(user_data["user_id"])
                        organization_id = str(user_data.get("organization_id")) if user_data.get("organization_id") else None
                        posts_generated = user_data["posts_generated"]
                        multiplier = user_data["multiplier"]
                        
                        # Get user email
                        user_doc = await self.db.users.find_one({"_id": user_data["user_id"]})
                        if not user_doc:
                            logger.warning(f"User {user_id} not found, skipping")
                            continue
                        
                        user_email = user_doc.get("email")
                        user_name = user_doc.get("name", "")
                        
                        if not user_email:
                            logger.warning(f"User {user_id} has no email, skipping")
                            continue
                        
                        # Check if already notified recently (don't spam)
                        recent_notification = await self.audit_service.collection.find_one({
                            "user_id": user_id,
                            "event_type": {"$in": [
                                AuditEventType.FAIR_USE_WARNING_SENT.value,
                                AuditEventType.FAIR_USE_THROTTLED.value
                            ]},
                            "timestamp": {"$gte": datetime.utcnow() - timedelta(hours=24)}
                        })
                        
                        if recent_notification:
                            logger.debug(f"User {user_id} already notified in last 24h, skipping")
                            continue
                        
                        # Get detailed status
                        status, details = await fair_use_service.check_fair_use_status(
                            user_id,
                            organization_id
                        )
                        
                        median = details.get("median_for_tier", 0)
                        percentile = details.get("percentile", 0)
                        
                        # Apply throttle if needed (>3x median)
                        if multiplier >= FairUseThresholds.RESTRICTION_MULTIPLIER:
                            # Send throttle notification
                            email_sent = await email_service.send_fair_use_throttle_email(
                                to_email=user_email,
                                user_name=user_name,
                                posts_generated=posts_generated,
                                median_for_tier=median,
                                multiplier=multiplier,
                                plan_type=plan_type
                            )
                            
                            if email_sent:
                                # Log the event
                                await self.audit_service.log_fair_use_event(
                                    user_id=user_id,
                                    organization_id=organization_id,
                                    event_type=AuditEventType.FAIR_USE_THROTTLED,
                                    posts_generated=posts_generated,
                                    median_for_tier=median,
                                    multiplier=multiplier,
                                    metadata={
                                        "plan_type": plan_type,
                                        "percentile": percentile,
                                        "email_sent": True
                                    }
                                )
                                
                                throttles_applied += 1
                                logger.warning(
                                    f"Throttle applied and notified: user={user_id}, "
                                    f"multiplier={multiplier:.1f}x"
                                )
                            else:
                                errors += 1
                                logger.error(f"Failed to send throttle email to {user_email}")
                        
                        # Send warning if between 2x-3x median
                        elif multiplier >= FairUseThresholds.WARNING_MULTIPLIER:
                            email_sent = await email_service.send_fair_use_warning_email(
                                to_email=user_email,
                                user_name=user_name,
                                posts_generated=posts_generated,
                                median_for_tier=median,
                                multiplier=multiplier,
                                plan_type=plan_type,
                                percentile=percentile
                            )
                            
                            if email_sent:
                                # Log the event
                                await self.audit_service.log_fair_use_event(
                                    user_id=user_id,
                                    organization_id=organization_id,
                                    event_type=AuditEventType.FAIR_USE_WARNING_SENT,
                                    posts_generated=posts_generated,
                                    median_for_tier=median,
                                    multiplier=multiplier,
                                    metadata={
                                        "plan_type": plan_type,
                                        "percentile": percentile,
                                        "email_sent": True
                                    }
                                )
                                
                                warnings_sent += 1
                                logger.info(
                                    f"Warning sent: user={user_id}, "
                                    f"multiplier={multiplier:.1f}x"
                                )
                            else:
                                errors += 1
                                logger.error(f"Failed to send warning email to {user_email}")
                    
                    except Exception as e:
                        errors += 1
                        logger.error(f"Error processing user {user_data.get('user_id')}: {e}", exc_info=True)
                        continue
            
            except Exception as e:
                logger.error(f"Error checking {plan_type} tier: {e}", exc_info=True)
                continue
        
        results = {
            "warnings_sent": warnings_sent,
            "throttles_applied": throttles_applied,
            "errors": errors,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        logger.info(f"Fair use monitoring completed: {results}")
        return results
    
    async def run_periodic(self, interval_hours: int = 6):
        """
        Run fair use monitoring periodically.
        
        Args:
            interval_hours: Hours between checks (default: 6)
        """
        self.running = True
        
        logger.info(f"Starting fair use monitoring task (interval: {interval_hours}h)")
        
        while self.running:
            try:
                # Run the check
                results = await self.check_and_notify_users()
                
                # Log results
                if results["warnings_sent"] > 0 or results["throttles_applied"] > 0:
                    logger.warning(
                        f"Fair use actions taken: {results['warnings_sent']} warnings, "
                        f"{results['throttles_applied']} throttles, {results['errors']} errors"
                    )
                
                # Wait for next interval
                await asyncio.sleep(interval_hours * 3600)
                
            except asyncio.CancelledError:
                logger.info("Fair use monitoring task cancelled")
                break
            except Exception as e:
                logger.error(f"Error in fair use monitoring loop: {e}", exc_info=True)
                # Wait before retrying
                await asyncio.sleep(300)  # 5 minutes
    
    def start(self, interval_hours: int = 6):
        """
        Start the background task.
        
        Args:
            interval_hours: Hours between checks (default: 6)
        """
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self.run_periodic(interval_hours))
            logger.info("Fair use monitoring task started")
    
    async def stop(self):
        """Stop the background task."""
        self.running = False
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Fair use monitoring task stopped")


# Singleton instance
fair_use_monitoring_task = FairUseMonitoringTask()
