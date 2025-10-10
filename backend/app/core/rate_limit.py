"""Rate limiting configuration for the API."""
import os
from slowapi import Limiter
from slowapi.util import get_remote_address


# Initialize rate limiter (disabled in test mode)
# Check for TESTING env var - if "1", disable rate limiting (enabled=False)
_is_testing = os.getenv("TESTING", "0") == "1"
limiter = Limiter(
    key_func=get_remote_address,
    enabled=not _is_testing  # Disable rate limiting when TESTING=1
)
