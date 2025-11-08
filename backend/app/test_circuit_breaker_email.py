"""
Quick test script to verify circuit breaker email notifications.
This simulates the circuit breaker tripping to test email delivery.
"""
import asyncio
import sys
import os

# Add parent directory to path so we can import app modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import redis.asyncio as redis
from services.circuit_breaker_service import CircuitBreakerService
from core.config import get_settings


async def test_email_notification():
    """Test circuit breaker email notification."""
    print("🧪 Testing circuit breaker email notification...")

    # Connect to Redis using environment configuration
    settings = get_settings()
    redis_client = redis.Redis.from_url(
        settings.REDIS_URL,
        decode_responses=True
    )

    try:
        # Create circuit breaker instance
        breaker = CircuitBreakerService(redis_client)

        # Get current status
        current_status = await breaker.get_status()
        print(f"📊 Current status: {current_status}")

        # Trip the breaker (this should send an email)
        print("\n🔴 Tripping circuit breaker (email should be sent to infra@artemisinnovations.co.za)...")
        await breaker.trip(reason="Test failure - verifying email notifications")

        print("✅ Circuit breaker tripped successfully!")
        print("📧 Check infra@artemisinnovations.co.za for the alert email")

        # Wait a moment
        await asyncio.sleep(2)

        # Reset the breaker (this should send a recovery email)
        print("\n✅ Resetting circuit breaker (recovery email should be sent)...")
        await breaker.reset()

        print("✅ Circuit breaker reset successfully!")
        print("📧 Check infra@artemisinnovations.co.za for the recovery email")

    finally:
        await redis_client.close()
        print("\n✨ Test complete!")


if __name__ == "__main__":
    asyncio.run(test_email_notification())
