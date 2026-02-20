# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Celery application configuration for async task processing.

This module sets up the Celery app for document parsing and post generation
background tasks using Redis as the message broker.
"""
from celery import Celery
from app.core.config import settings

# Initialize Celery app
celery_app = Celery(
    "serelo",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.tasks.parsing",
        "app.tasks.generation",  # Release 0.5: AI post generation
        "app.tasks.cleanup",     # Background cleanup and monitoring
        "app.tasks.social_publisher",  # Social media publishing worker
        "app.tasks.account_deletion",  # GDPR account deletion
        "app.tasks.inactive_accounts",  # Inactive account cleanup
        "app.tasks.concurrency_cleanup",  # Concurrency lock cleanup (CRITICAL)
        "app.tasks.link_validation_tasks",  # Link validation periodic tasks
        "app.tasks.subscription_tasks",     # Subscription downgrade enforcement
    ]
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes max per task
    task_soft_time_limit=240,  # Soft limit before hard kill
    worker_prefetch_multiplier=1,  # Prevent worker from grabbing too many tasks
    worker_max_tasks_per_child=100,  # Restart worker after 100 tasks (memory management)
    task_acks_late=True,  # Acknowledge tasks AFTER execution (prevents lost tasks on crash)
    task_reject_on_worker_lost=True,  # Re-queue tasks if worker dies unexpectedly
)

# Task routing (for future scaling)
celery_app.conf.task_routes = {
    "app.tasks.parsing.*": {"queue": "parsing"},
    "app.tasks.generation.*": {"queue": "generation"},  # Release 0.5: Dedicated generation queue
    "app.tasks.cleanup.*": {"queue": "maintenance"},    # Maintenance tasks
    "app.tasks.social_publisher.*": {"queue": "publishing"},  # Social media publishing
    "app.tasks.link_validation_tasks.*": {"queue": "maintenance"},  # Link validation
}

# Celery Beat schedule for periodic tasks
celery_app.conf.beat_schedule = {
    # Clean up stale jobs every 5 minutes
    'cleanup-stale-jobs': {
        'task': 'cleanup_stale_jobs',
        'schedule': 300.0,  # Every 5 minutes (300 seconds)
    },
    # Clean up stale generating posts every 5 minutes
    'cleanup-stale-generating-posts': {
        'task': 'cleanup_stale_generating_posts',
        'schedule': 300.0,  # Every 5 minutes (300 seconds)
    },
    # Check job health every 10 minutes
    'check-job-health': {
        'task': 'check_job_health',
        'schedule': 600.0,  # Every 10 minutes (600 seconds)
    },
    # Clean up old jobs once per day (at midnight UTC)
    'cleanup-old-jobs': {
        'task': 'cleanup_old_jobs',
        'schedule': 86400.0,  # Once per day (24 hours)
        'kwargs': {'days_to_keep': 90}  # Keep jobs for 90 days
    },
    # Publish scheduled social media posts every minute
    'publish-scheduled-posts': {
        'task': 'publish_scheduled_posts',
        'schedule': 60.0,  # Every minute (60 seconds)
    },
    # Process scheduled account deletions daily at 3 AM UTC
    'process-scheduled-deletions': {
        'task': 'process_scheduled_deletions',
        'schedule': 86400.0,  # Once per day
        'kwargs': {},
    },
    # Clean up inactive accounts monthly on the 1st at 4 AM UTC
    'cleanup-inactive-accounts': {
        'task': 'cleanup_inactive_accounts',
        'schedule': 2592000.0,  # 30 days (approximate monthly)
        'kwargs': {},
    },
    # OpenAI health check every 1 minute
    'openai-health-check': {
        'task': 'openai_health_check',
        'schedule': 60.0,  # Every 1 minute
    },
    # Recover queued jobs every 5 minutes
    'recover-queued-jobs': {
        'task': 'recover_queued_jobs',
        'schedule': 300.0,  # Every 5 minutes
    },
    # **CRITICAL** Cleanup stuck concurrency locks every 5 minutes
    # This is a SAFETY NET that catches locks not properly released due to:
    # - Worker crashes, Task exceptions, Container restarts, Network failures
    'cleanup-concurrency-locks': {
        'task': 'cleanup_concurrency_locks',
        'schedule': 300.0,  # Every 5 minutes (CRITICAL)
    },
    # Revalidate expired link checks once per day at 2 AM UTC
    'revalidate-expired-links': {
        'task': 'revalidate_expired_links',
        'schedule': 86400.0,  # Once per day (24 hours)
        'kwargs': {'batch_size': 100},  # Validate up to 100 links per run
    },
    # EPSILON-02: Process subscription downgrades every hour
    'process-subscription-downgrades': {
        'task': 'process_subscription_downgrades_task',
        'schedule': 3600.0,  # Every hour (3600 seconds)
    },
    # Cleanup expired subscription data daily at 5 AM UTC
    'cleanup-expired-subscription-data': {
        'task': 'cleanup_expired_subscription_data',
        'schedule': 86400.0,  # Once per day
    },
}
