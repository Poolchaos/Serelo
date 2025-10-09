"""
Celery application configuration for async task processing.

This module sets up the Celery app for document parsing and post generation
background tasks using Redis as the message broker.
"""
from celery import Celery
from app.core.config import settings

# Initialize Celery app
celery_app = Celery(
    "artemis",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.tasks.parsing",
        "app.tasks.generation",  # Release 0.5: AI post generation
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
)

# Task routing (for future scaling)
celery_app.conf.task_routes = {
    "app.tasks.parsing.*": {"queue": "parsing"},
    "app.tasks.generation.*": {"queue": "generation"},  # Release 0.5: Dedicated generation queue
}
