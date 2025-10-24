# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Prometheus metrics for monitoring application health and performance."""
from prometheus_client import Counter, Histogram, Gauge, Info
from functools import wraps
import time
import logging

logger = logging.getLogger(__name__)

# ============================================================================
# HTTP Metrics (automatically collected by instrumentator)
# ============================================================================
# These are handled by prometheus-fastapi-instrumentator:
# - http_requests_total
# - http_request_duration_seconds
# - http_requests_in_progress

# ============================================================================
# Business Metrics
# ============================================================================

# User registrations
user_registrations_total = Counter(
    'serelo_user_registrations_total',
    'Total number of user registrations',
    ['method']  # email, google, github, microsoft
)

# User logins
user_logins_total = Counter(
    'serelo_user_logins_total',
    'Total number of successful user logins',
    ['method']  # email, google, github, microsoft
)

# Content generation
posts_generated_total = Counter(
    'serelo_posts_generated_total',
    'Total number of posts generated',
    ['project_type', 'status']  # status: success, failed
)

posts_generation_duration = Histogram(
    'serelo_posts_generation_duration_seconds',
    'Time taken to generate a post',
    ['project_type'],
    buckets=[1, 5, 10, 20, 30, 60, 120, 300]  # seconds
)

# Active generation jobs
active_generation_jobs = Gauge(
    'serelo_active_generation_jobs',
    'Number of currently active content generation jobs'
)

# Social media publishing
posts_published_total = Counter(
    'serelo_posts_published_total',
    'Total number of posts published to social media',
    ['platform', 'status']  # platform: facebook, twitter, etc.
)

# ============================================================================
# Database Metrics
# ============================================================================

database_operations_total = Counter(
    'serelo_database_operations_total',
    'Total number of database operations',
    ['operation', 'collection', 'status']  # operation: insert, update, delete, find
)

database_operation_duration = Histogram(
    'serelo_database_operation_duration_seconds',
    'Time taken for database operations',
    ['operation', 'collection'],
    buckets=[0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1, 5]
)

database_connection_pool = Gauge(
    'serelo_database_connection_pool_size',
    'Current database connection pool size'
)

# ============================================================================
# External Service Metrics
# ============================================================================

# OpenAI API calls
openai_api_calls_total = Counter(
    'serelo_openai_api_calls_total',
    'Total number of OpenAI API calls',
    ['model', 'status']  # status: success, error, rate_limited
)

openai_api_duration = Histogram(
    'serelo_openai_api_duration_seconds',
    'Time taken for OpenAI API calls',
    ['model'],
    buckets=[0.5, 1, 2, 5, 10, 20, 30, 60]
)

openai_tokens_used = Counter(
    'serelo_openai_tokens_used_total',
    'Total number of OpenAI tokens consumed',
    ['model', 'type']  # type: prompt, completion
)

# S3/MinIO operations
s3_operations_total = Counter(
    'serelo_s3_operations_total',
    'Total number of S3/MinIO operations',
    ['operation', 'status']  # operation: upload, download, delete
)

# ============================================================================
# Security & Compliance Metrics
# ============================================================================

# Authentication failures
auth_failures_total = Counter(
    'serelo_auth_failures_total',
    'Total number of authentication failures',
    ['reason']  # invalid_credentials, token_expired, etc.
)

# Security incidents
security_incidents_total = Counter(
    'serelo_security_incidents_total',
    'Total number of security incidents',
    ['severity', 'type']  # severity: p0, p1, p2, p3
)

active_security_incidents = Gauge(
    'serelo_active_security_incidents',
    'Number of unresolved security incidents',
    ['severity']
)

# Data breaches
data_breaches_total = Counter(
    'serelo_data_breaches_total',
    'Total number of data breaches recorded',
    ['breach_type', 'risk_level']
)

breach_notification_deadline_violations = Counter(
    'serelo_breach_notification_deadline_violations_total',
    'Number of times 72-hour notification deadline was missed'
)

# Rate limiting
rate_limit_exceeded_total = Counter(
    'serelo_rate_limit_exceeded_total',
    'Total number of rate limit violations',
    ['endpoint', 'user_type']  # user_type: authenticated, anonymous
)

# ============================================================================
# Subscription & Billing Metrics
# ============================================================================

active_subscriptions = Gauge(
    'serelo_active_subscriptions',
    'Number of active subscriptions',
    ['plan']  # free, starter, pro, enterprise
)

subscription_changes_total = Counter(
    'serelo_subscription_changes_total',
    'Total number of subscription changes',
    ['from_plan', 'to_plan', 'type']  # type: upgrade, downgrade, cancel
)

revenue_total = Counter(
    'serelo_revenue_total_cents',
    'Total revenue in cents',
    ['plan', 'currency']
)

quota_usage = Gauge(
    'serelo_quota_usage',
    'Current quota usage',
    ['user_id', 'quota_type']  # quota_type: posts, storage, etc.
)

quota_exceeded_total = Counter(
    'serelo_quota_exceeded_total',
    'Total number of quota limit violations',
    ['quota_type']
)

# ============================================================================
# System Health Metrics
# ============================================================================

celery_tasks_total = Counter(
    'serelo_celery_tasks_total',
    'Total number of Celery tasks executed',
    ['task_name', 'status']  # status: success, failure, retry
)

celery_task_duration = Histogram(
    'serelo_celery_task_duration_seconds',
    'Time taken for Celery tasks',
    ['task_name'],
    buckets=[1, 5, 10, 30, 60, 300, 600, 1800]
)

celery_queue_length = Gauge(
    'serelo_celery_queue_length',
    'Number of tasks in Celery queue',
    ['queue_name']
)

background_task_errors_total = Counter(
    'serelo_background_task_errors_total',
    'Total number of background task errors',
    ['task_name', 'error_type']
)

# ============================================================================
# Application Info
# ============================================================================

app_info = Info(
    'serelo_app',
    'Serelo application information'
)

# Set application info
app_info.info({
    'version': '0.8.0',
    'environment': 'production',  # Will be set from env var
    'python_version': '3.11'
})

# ============================================================================
# Helper Functions
# ============================================================================

def track_generation_job(project_type: str):
    """Context manager to track content generation job metrics."""
    class GenerationTracker:
        def __enter__(self):
            active_generation_jobs.inc()
            self.start_time = time.time()
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            active_generation_jobs.dec()
            duration = time.time() - self.start_time
            posts_generation_duration.labels(project_type=project_type).observe(duration)

            if exc_type is None:
                posts_generated_total.labels(
                    project_type=project_type,
                    status='success'
                ).inc()
            else:
                posts_generated_total.labels(
                    project_type=project_type,
                    status='failed'
                ).inc()

            return False  # Don't suppress exceptions

    return GenerationTracker()


def track_openai_call(model: str):
    """Decorator to track OpenAI API call metrics."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time

                openai_api_calls_total.labels(model=model, status='success').inc()
                openai_api_duration.labels(model=model).observe(duration)

                # Track token usage if available
                if hasattr(result, 'usage'):
                    openai_tokens_used.labels(
                        model=model,
                        type='prompt'
                    ).inc(result.usage.prompt_tokens)
                    openai_tokens_used.labels(
                        model=model,
                        type='completion'
                    ).inc(result.usage.completion_tokens)

                return result
            except Exception as e:
                duration = time.time() - start_time

                # Determine error type
                error_status = 'error'
                if 'rate_limit' in str(e).lower():
                    error_status = 'rate_limited'

                openai_api_calls_total.labels(model=model, status=error_status).inc()
                openai_api_duration.labels(model=model).observe(duration)

                raise

        return wrapper
    return decorator


def track_db_operation(operation: str, collection: str):
    """Decorator to track database operation metrics."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time

                database_operations_total.labels(
                    operation=operation,
                    collection=collection,
                    status='success'
                ).inc()
                database_operation_duration.labels(
                    operation=operation,
                    collection=collection
                ).observe(duration)

                return result
            except Exception as e:
                duration = time.time() - start_time

                database_operations_total.labels(
                    operation=operation,
                    collection=collection,
                    status='error'
                ).inc()
                database_operation_duration.labels(
                    operation=operation,
                    collection=collection
                ).observe(duration)

                raise

        return wrapper
    return decorator


# ============================================================================
# Metrics Export
# ============================================================================

__all__ = [
    # User metrics
    'user_registrations_total',
    'user_logins_total',

    # Content metrics
    'posts_generated_total',
    'posts_generation_duration',
    'active_generation_jobs',
    'posts_published_total',

    # Database metrics
    'database_operations_total',
    'database_operation_duration',
    'database_connection_pool',

    # External services
    'openai_api_calls_total',
    'openai_api_duration',
    'openai_tokens_used',
    's3_operations_total',

    # Security
    'auth_failures_total',
    'security_incidents_total',
    'active_security_incidents',
    'data_breaches_total',
    'breach_notification_deadline_violations',
    'rate_limit_exceeded_total',

    # Billing
    'active_subscriptions',
    'subscription_changes_total',
    'revenue_total',
    'quota_usage',
    'quota_exceeded_total',

    # System health
    'celery_tasks_total',
    'celery_task_duration',
    'celery_queue_length',
    'background_task_errors_total',

    # Helpers
    'track_generation_job',
    'track_openai_call',
    'track_db_operation',
]
