# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Link validation Celery tasks for periodic URL health checks."""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any

from celery import shared_task

from app.db.mongodb import get_database
from app.services.link_validation_service import LinkValidationService

logger = logging.getLogger(__name__)


@shared_task(
    name="revalidate_expired_links",
    bind=True,
    max_retries=3,
    default_retry_delay=300,  # 5 minutes
)
def revalidate_expired_links(self, batch_size: int = 100) -> Dict[str, Any]:
    """
    Revalidate URLs with expired cache entries.
    
    This task runs periodically to check links that haven't been validated
    in the last 7 days. It helps maintain fresh link health data and catch
    broken links proactively.
    
    Args:
        batch_size: Maximum number of links to validate per run (default: 100)
        
    Returns:
        Dict with task execution statistics
    """
    logger.info(f"Starting link revalidation task (batch_size={batch_size})")
    
    try:
        # Get database connection
        db = get_database()
        
        # Calculate cutoff date (7 days ago)
        cutoff_date = datetime.utcnow() - timedelta(days=7)
        
        # Find expired link checks
        expired_checks = list(
            db.link_checks.find(
                {"lastChecked": {"$lt": cutoff_date}},
                limit=batch_size
            ).sort("lastChecked", 1)  # Oldest first
        )
        
        if not expired_checks:
            logger.info("No expired link checks found")
            return {
                "status": "success",
                "checked": 0,
                "revalidated": 0,
                "failed": 0,
                "batch_size": batch_size,
            }
        
        logger.info(f"Found {len(expired_checks)} expired links to revalidate")
        
        # Create validation service
        validation_service = LinkValidationService(db)
        
        # Revalidate each URL
        stats = {
            "checked": len(expired_checks),
            "revalidated": 0,
            "failed": 0,
            "errors": [],
        }
        
        for check in expired_checks:
            url = check["url"]
            
            try:
                # Force recheck to bypass cache
                result = asyncio.run(
                    validation_service.validate_url(url, force_recheck=True)
                )
                
                if result["valid"]:
                    stats["revalidated"] += 1
                    logger.debug(f"✅ Revalidated: {url}")
                else:
                    stats["failed"] += 1
                    logger.warning(
                        f"❌ Link validation failed: {url} - {result.get('error_message', 'Unknown error')}"
                    )
                    
            except Exception as e:
                stats["failed"] += 1
                error_msg = f"Error revalidating {url}: {str(e)}"
                stats["errors"].append(error_msg)
                logger.error(error_msg, exc_info=True)
        
        logger.info(
            f"Link revalidation completed: {stats['revalidated']} successful, "
            f"{stats['failed']} failed out of {stats['checked']} checked"
        )
        
        return {
            "status": "success",
            "batch_size": batch_size,
            **stats,
        }
        
    except Exception as e:
        logger.error(f"Link revalidation task failed: {str(e)}", exc_info=True)
        
        # Retry on failure
        raise self.retry(exc=e)


@shared_task(
    name="validate_project_links",
    bind=True,
    max_retries=2,
    default_retry_delay=60,
)
def validate_project_links(self, project_id: str) -> Dict[str, Any]:
    """
    Validate all links in a specific project.
    
    This task can be triggered manually or by project events (e.g., on project
    creation, on demand from UI).
    
    Args:
        project_id: The ID of the project to validate links for
        
    Returns:
        Dict with validation statistics
    """
    logger.info(f"Validating all links in project {project_id}")
    
    try:
        from bson import ObjectId
        
        # Get database connection
        db = get_database()
        
        # Get all internal links for this project
        links = list(
            db.internal_links.find(
                {"projectId": ObjectId(project_id)},
                {"targetUrl": 1}
            )
        )
        
        if not links:
            logger.info(f"No links found in project {project_id}")
            return {
                "status": "success",
                "project_id": project_id,
                "total": 0,
                "validated": 0,
                "failed": 0,
            }
        
        logger.info(f"Found {len(links)} links to validate in project {project_id}")
        
        # Create validation service
        validation_service = LinkValidationService(db)
        
        # Extract unique URLs (some may be external)
        urls = []
        for link in links:
            target_url = link.get("targetUrl", "")
            # Only validate absolute URLs (http/https)
            if target_url.startswith("http://") or target_url.startswith("https://"):
                urls.append(target_url)
        
        if not urls:
            logger.info(f"No external URLs to validate in project {project_id}")
            return {
                "status": "success",
                "project_id": project_id,
                "total": len(links),
                "validated": 0,
                "failed": 0,
            }
        
        # Remove duplicates
        unique_urls = list(set(urls))
        logger.info(f"Validating {len(unique_urls)} unique URLs")
        
        # Validate all URLs concurrently
        results = asyncio.run(
            validation_service.validate_multiple_urls(unique_urls)
        )
        
        # Count successes and failures
        stats = {
            "total": len(links),
            "validated": sum(1 for r in results.values() if r["valid"]),
            "failed": sum(1 for r in results.values() if not r["valid"]),
        }
        
        logger.info(
            f"Project {project_id} validation completed: {stats['validated']} valid, "
            f"{stats['failed']} failed out of {len(unique_urls)} URLs"
        )
        
        return {
            "status": "success",
            "project_id": project_id,
            **stats,
        }
        
    except Exception as e:
        logger.error(
            f"Project {project_id} link validation failed: {str(e)}",
            exc_info=True
        )
        
        # Retry on failure
        raise self.retry(exc=e)
