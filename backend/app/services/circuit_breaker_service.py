"""
Circuit breaker for OpenAI API resilience.

Prevents cascading failures by tracking OpenAI health and "tripping"
when sustained failures are detected. All generation tasks check breaker
status before making API calls.
"""
import logging
from datetime import datetime
from typing import Optional, Literal

import redis.asyncio as redis

from app.services.email_service import email_service

logger = logging.getLogger(__name__)

CircuitStatus = Literal["OPEN", "TRIPPED"]


class CircuitBreakerService:
    """
    Circuit breaker implementation using Redis for distributed state.

    State machine:
    - OPEN: Normal operation, API calls allowed
    - TRIPPED: Failures detected, fail fast without API calls

    Auto-recovery:
    - After breaker trips, external health checker resets to OPEN
      when OpenAI is confirmed healthy
    """

    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.provider = "openai"

        # Redis keys
        self.status_key = f"circuit_breaker:{self.provider}:status"
        self.failure_count_key = f"circuit_breaker:{self.provider}:failure_count"
        self.last_check_key = f"circuit_breaker:{self.provider}:last_check"
        self.last_success_key = f"circuit_breaker:{self.provider}:last_success"
        self.tripped_at_key = f"circuit_breaker:{self.provider}:tripped_at"

        # Configuration
        self.failure_threshold = 3  # Trip after 3 consecutive failures
        self.check_interval = 60  # Seconds between health checks

    async def get_status(self) -> CircuitStatus:
        """
        Get current circuit breaker status.

        Returns:
            "OPEN" (healthy) or "TRIPPED" (degraded)
        """
        try:
            status = await self.redis.get(self.status_key)
            return status or "OPEN"  # Default to OPEN if not set
        except Exception as e:
            logger.error(f"Failed to get circuit breaker status: {e}")
            # Fail open - don't block requests if Redis is down
            return "OPEN"

    async def is_tripped(self) -> bool:
        """Check if circuit breaker is currently tripped."""
        status = await self.get_status()
        return status == "TRIPPED"

    async def trip(self, reason: str = "Sustained API failures") -> None:
        """
        Trip the circuit breaker (enter degraded mode).

        Args:
            reason: Human-readable reason for tripping
        """
        try:
            await self.redis.set(self.status_key, "TRIPPED")
            await self.redis.set(self.tripped_at_key, datetime.utcnow().isoformat())
            logger.warning(
                f"🔴 Circuit breaker TRIPPED for {self.provider}: {reason}"
            )

            # Send email notification to infrastructure team
            await self._send_trip_notification(reason)
        except Exception as e:
            logger.error(f"Failed to trip circuit breaker: {e}")

    async def _send_trip_notification(self, reason: str) -> None:
        """
        Send email notification to infrastructure team when circuit breaker trips.

        Args:
            reason: Human-readable reason for tripping
        """
        try:
            subject = f"🔴 ALERT: {self.provider.upper()} Circuit Breaker Tripped"

            html_content = f"""
            <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <div style="background-color: #dc2626; color: white; padding: 15px; border-radius: 5px 5px 0 0;">
                        <h2 style="margin: 0;">🔴 Circuit Breaker Alert</h2>
                    </div>

                    <div style="background-color: #f9fafb; padding: 20px; border: 1px solid #e5e7eb; border-top: none; border-radius: 0 0 5px 5px;">
                        <p><strong>Service:</strong> {self.provider.upper()}</p>
                        <p><strong>Status:</strong> TRIPPED</p>
                        <p><strong>Reason:</strong> {reason}</p>
                        <p><strong>Time:</strong> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC</p>

                        <div style="background-color: #fef3c7; border-left: 4px solid #f59e0b; padding: 12px; margin: 20px 0;">
                            <p style="margin: 0;"><strong>Impact:</strong></p>
                            <p style="margin: 5px 0 0 0;">New content generation requests are being queued. They will automatically process when the service recovers.</p>
                        </div>

                        <div style="margin-top: 20px;">
                            <p><strong>Next Steps:</strong></p>
                            <ol style="margin: 10px 0; padding-left: 20px;">
                                <li>Check OpenAI API status: <a href="https://status.openai.com">https://status.openai.com</a></li>
                                <li>Review application logs for errors</li>
                                <li>Verify API key and rate limits</li>
                                <li>Monitor system recovery (automatic health checks running every 60s)</li>
                            </ol>
                        </div>

                        <p style="margin-top: 20px; font-size: 12px; color: #6b7280;">
                            This is an automated alert from the Serelo resilience system. The circuit breaker will automatically reset when the service is healthy.
                        </p>
                    </div>
                </div>
            </body>
            </html>
            """

            text_content = f"""
CIRCUIT BREAKER ALERT

Service: {self.provider.upper()}
Status: TRIPPED
Reason: {reason}
Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC

Impact:
New content generation requests are being queued. They will automatically process when the service recovers.

Next Steps:
1. Check OpenAI API status: https://status.openai.com
2. Review application logs for errors
3. Verify API key and rate limits
4. Monitor system recovery (automatic health checks running every 60s)

This is an automated alert from the Serelo resilience system.
            """

            await email_service._send_email(
                to_email="infra@artemisinnovations.co.za",
                subject=subject,
                text_body=text_content,
                html_body=html_content
            )

            logger.info("Circuit breaker trip notification sent to infrastructure team")
        except Exception as e:
            # Don't fail the trip operation if email fails
            logger.error(f"Failed to send circuit breaker notification email: {e}")

    async def reset(self) -> None:
        """
        Reset circuit breaker to OPEN (healthy) state.

        Called by health checker when OpenAI is confirmed operational.
        """
        try:
            # Check if it was previously tripped before resetting
            was_tripped = await self.is_tripped()

            await self.redis.set(self.status_key, "OPEN")
            await self.redis.set(self.failure_count_key, 0)
            await self.redis.set(self.last_success_key, datetime.utcnow().isoformat())
            await self.redis.delete(self.tripped_at_key)
            logger.info(f"✅ Circuit breaker RESET for {self.provider}")

            # Send recovery notification if it was previously tripped
            if was_tripped:
                await self._send_recovery_notification()
        except Exception as e:
            logger.error(f"Failed to reset circuit breaker: {e}")

    async def _send_recovery_notification(self) -> None:
        """
        Send email notification to infrastructure team when circuit breaker recovers.
        """
        try:
            subject = f"✅ RESOLVED: {self.provider.upper()} Circuit Breaker Recovered"

            html_content = f"""
            <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <div style="background-color: #16a34a; color: white; padding: 15px; border-radius: 5px 5px 0 0;">
                        <h2 style="margin: 0;">✅ Service Recovered</h2>
                    </div>

                    <div style="background-color: #f9fafb; padding: 20px; border: 1px solid #e5e7eb; border-top: none; border-radius: 0 0 5px 5px;">
                        <p><strong>Service:</strong> {self.provider.upper()}</p>
                        <p><strong>Status:</strong> OPERATIONAL</p>
                        <p><strong>Time:</strong> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC</p>

                        <div style="background-color: #d1fae5; border-left: 4px solid #16a34a; padding: 12px; margin: 20px 0;">
                            <p style="margin: 0;"><strong>Resolution:</strong></p>
                            <p style="margin: 5px 0 0 0;">The circuit breaker has been reset. All queued generation requests are now being processed automatically.</p>
                        </div>

                        <p style="margin-top: 20px; font-size: 12px; color: #6b7280;">
                            This is an automated notification from the Serelo resilience system.
                        </p>
                    </div>
                </div>
            </body>
            </html>
            """

            text_content = f"""
SERVICE RECOVERED

Service: {self.provider.upper()}
Status: OPERATIONAL
Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC

Resolution:
The circuit breaker has been reset. All queued generation requests are now being processed automatically.

This is an automated notification from the Serelo resilience system.
            """

            await email_service._send_email(
                to_email="infra@artemisinnovations.co.za",
                subject=subject,
                text_body=text_content,
                html_body=html_content
            )

            logger.info("Circuit breaker recovery notification sent to infrastructure team")
        except Exception as e:
            # Don't fail the reset operation if email fails
            logger.error(f"Failed to send circuit breaker recovery notification email: {e}")

    async def record_success(self) -> None:
        """Record a successful API call."""
        try:
            await self.redis.set(self.last_success_key, datetime.utcnow().isoformat())
            await self.redis.set(self.failure_count_key, 0)
        except Exception as e:
            logger.error(f"Failed to record success: {e}")

    async def record_failure(self) -> None:
        """
        Record an API failure.

        Automatically trips breaker if failure threshold is exceeded.
        """
        try:
            count = await self.redis.incr(self.failure_count_key)

            if count == 1:
                # Set expiry on first failure (24 hour sliding window)
                await self.redis.expire(self.failure_count_key, 86400)

            logger.warning(
                f"⚠️ OpenAI API failure recorded ({count}/{self.failure_threshold})"
            )

            if count >= self.failure_threshold:
                await self.trip(
                    f"{count} consecutive failures detected"
                )
        except Exception as e:
            logger.error(f"Failed to record failure: {e}")

    async def get_metrics(self) -> dict:
        """
        Get current circuit breaker metrics for monitoring.

        Returns:
            Dict with status, failure count, timestamps
        """
        try:
            status = await self.get_status()
            failure_count = await self.redis.get(self.failure_count_key) or 0
            last_check = await self.redis.get(self.last_check_key)
            last_success = await self.redis.get(self.last_success_key)
            tripped_at = await self.redis.get(self.tripped_at_key)

            return {
                "status": status,
                "failure_count": int(failure_count),
                "last_check": last_check,
                "last_success": last_success,
                "tripped_at": tripped_at,
            }
        except Exception as e:
            logger.error(f"Failed to get circuit breaker metrics: {e}")
            return {"status": "OPEN", "error": str(e)}


# Global service instance
_circuit_breaker: Optional[CircuitBreakerService] = None


async def get_circuit_breaker(redis_client: redis.Redis) -> CircuitBreakerService:
    """Get or create circuit breaker service instance."""
    global _circuit_breaker
    if _circuit_breaker is None:
        _circuit_breaker = CircuitBreakerService(redis_client)
    return _circuit_breaker
