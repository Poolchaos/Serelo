# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Enhanced logging and monitoring for bulk generation feature."""
import logging
import time
import json
from typing import Dict, Any, Optional
from functools import wraps
from datetime import datetime

# Configure structured logging
class BulkGenerationLogger:
    """Structured logger for bulk generation operations."""

    def __init__(self, name: str = "bulk_generation"):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)

        # Ensure handler is not duplicated
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def log_bulk_request(self, user_id: str, project_id: str, post_count: int, file_size: int):
        """Log bulk generation request initiation."""
        self.logger.info(
            "Bulk generation request initiated",
            extra={
                "event": "bulk_request_started",
                "user_id": user_id,
                "project_id": project_id,
                "post_count": post_count,
                "file_size_bytes": file_size,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

    def log_job_creation(self, bulk_job_id: str, individual_job_count: int, processing_time: float):
        """Log successful job creation."""
        self.logger.info(
            "Bulk job created successfully",
            extra={
                "event": "bulk_job_created",
                "bulk_job_id": bulk_job_id,
                "individual_jobs": individual_job_count,
                "processing_time_seconds": processing_time,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

    def log_concurrency_limit(self, user_id: str, current_jobs: int, limit: int):
        """Log concurrency limit reached."""
        self.logger.warning(
            "User concurrency limit reached",
            extra={
                "event": "concurrency_limit_reached",
                "user_id": user_id,
                "current_jobs": current_jobs,
                "limit": limit,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

    def log_system_capacity(self, pending_jobs: int, limit: int, rejection: bool = False):
        """Log system capacity status."""
        level = logging.WARNING if rejection else logging.INFO
        self.logger.log(
            level,
            "System capacity status",
            extra={
                "event": "system_capacity_check",
                "pending_jobs": pending_jobs,
                "limit": limit,
                "capacity_percent": round((pending_jobs / limit) * 100, 2),
                "rejected": rejection,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

    def log_job_completion(self, bulk_job_id: str, completed: int, failed: int, total_time: float):
        """Log bulk job completion."""
        self.logger.info(
            "Bulk job completed",
            extra={
                "event": "bulk_job_completed",
                "bulk_job_id": bulk_job_id,
                "completed_posts": completed,
                "failed_posts": failed,
                "success_rate": round((completed / (completed + failed)) * 100, 2) if (completed + failed) > 0 else 0,
                "total_time_seconds": total_time,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

    def log_error(self, error_type: str, message: str, context: Dict[str, Any] = None):
        """Log errors with context."""
        self.logger.error(
            f"Bulk generation error: {message}",
            extra={
                "event": "bulk_generation_error",
                "error_type": error_type,
                "error_message": message,
                "context": context or {},
                "timestamp": datetime.utcnow().isoformat()
            }
        )


# Global logger instance
bulk_logger = BulkGenerationLogger()


def monitor_performance(operation_name: str):
    """Decorator to monitor operation performance."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            operation_id = f"{operation_name}_{int(start_time)}"

            try:
                bulk_logger.logger.info(
                    f"Starting {operation_name}",
                    extra={
                        "event": "operation_started",
                        "operation": operation_name,
                        "operation_id": operation_id
                    }
                )

                result = await func(*args, **kwargs)

                duration = time.time() - start_time
                bulk_logger.logger.info(
                    f"Completed {operation_name}",
                    extra={
                        "event": "operation_completed",
                        "operation": operation_name,
                        "operation_id": operation_id,
                        "duration_seconds": round(duration, 3),
                        "success": True
                    }
                )

                return result

            except Exception as e:
                duration = time.time() - start_time
                bulk_logger.logger.error(
                    f"Failed {operation_name}",
                    extra={
                        "event": "operation_failed",
                        "operation": operation_name,
                        "operation_id": operation_id,
                        "duration_seconds": round(duration, 3),
                        "error": str(e),
                        "success": False
                    }
                )
                raise

        return wrapper
    return decorator


class MetricsCollector:
    """Collect and aggregate metrics for monitoring."""

    def __init__(self):
        self.metrics = {
            "bulk_requests_total": 0,
            "bulk_requests_success": 0,
            "bulk_requests_failed": 0,
            "posts_generated_total": 0,
            "average_processing_time": 0.0,
            "concurrency_limits_hit": 0,
            "capacity_rejections": 0,
            "active_bulk_jobs": 0
        }
        self.processing_times = []

    def record_bulk_request(self, success: bool, post_count: int = 0, processing_time: float = 0.0):
        """Record a bulk generation request."""
        self.metrics["bulk_requests_total"] += 1

        if success:
            self.metrics["bulk_requests_success"] += 1
            self.metrics["posts_generated_total"] += post_count

            if processing_time > 0:
                self.processing_times.append(processing_time)
                self.metrics["average_processing_time"] = sum(self.processing_times) / len(self.processing_times)
        else:
            self.metrics["bulk_requests_failed"] += 1

    def record_concurrency_limit(self):
        """Record a concurrency limit being hit."""
        self.metrics["concurrency_limits_hit"] += 1

    def record_capacity_rejection(self):
        """Record a capacity-based rejection."""
        self.metrics["capacity_rejections"] += 1

    def update_active_jobs(self, count: int):
        """Update active bulk job count."""
        self.metrics["active_bulk_jobs"] = count

    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics."""
        return {
            **self.metrics,
            "success_rate": round(
                (self.metrics["bulk_requests_success"] / max(1, self.metrics["bulk_requests_total"])) * 100,
                2
            ),
            "timestamp": datetime.utcnow().isoformat()
        }

    def reset_metrics(self):
        """Reset all metrics (for testing or periodic resets)."""
        self.metrics = {
            "bulk_requests_total": 0,
            "bulk_requests_success": 0,
            "bulk_requests_failed": 0,
            "posts_generated_total": 0,
            "average_processing_time": 0.0,
            "concurrency_limits_hit": 0,
            "capacity_rejections": 0,
            "active_bulk_jobs": 0
        }
        self.processing_times = []


# Global metrics collector
metrics_collector = MetricsCollector()


class HealthChecker:
    """Health check utilities for bulk generation system."""

    @staticmethod
    async def check_redis_health(redis_client) -> Dict[str, Any]:
        """Check Redis connectivity and performance."""
        try:
            start_time = time.time()
            await redis_client.ping()
            response_time = time.time() - start_time

            return {
                "status": "healthy",
                "response_time_ms": round(response_time * 1000, 2),
                "timestamp": datetime.utcnow().isoformat()
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }

    @staticmethod
    async def check_database_health(db) -> Dict[str, Any]:
        """Check database connectivity and performance."""
        try:
            start_time = time.time()
            # Simple ping operation
            await db.admin.command('ping')
            response_time = time.time() - start_time

            # Check job collection accessibility
            job_count = await db.jobs.count_documents({})

            return {
                "status": "healthy",
                "response_time_ms": round(response_time * 1000, 2),
                "job_count": job_count,
                "timestamp": datetime.utcnow().isoformat()
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }

    @staticmethod
    def check_system_resources() -> Dict[str, Any]:
        """Check system resource utilization."""
        import psutil

        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')

            return {
                "status": "healthy" if cpu_percent < 80 and memory.percent < 80 else "degraded",
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "disk_percent": disk.percent,
                "available_memory_gb": round(memory.available / (1024**3), 2),
                "available_disk_gb": round(disk.free / (1024**3), 2),
                "timestamp": datetime.utcnow().isoformat()
            }
        except Exception as e:
            return {
                "status": "unknown",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }


def setup_monitoring():
    """Initialize monitoring and logging configuration."""
    # Configure root logger
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            # In production, add file handler or external log aggregation
        ]
    )

    # Log system startup
    bulk_logger.logger.info(
        "Bulk generation monitoring initialized",
        extra={
            "event": "monitoring_initialized",
            "timestamp": datetime.utcnow().isoformat()
        }
    )

    return bulk_logger, metrics_collector