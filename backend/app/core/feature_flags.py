# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Feature flags for bulk generation rollout and control."""
from typing import Dict, Any, Optional
from enum import Enum
import os
import json
from datetime import datetime


class FeatureFlag(Enum):
    """Feature flags for bulk generation."""
    BULK_GENERATION_ENABLED = "bulk_generation_enabled"
    BULK_GENERATION_SSE = "bulk_generation_sse_enabled"
    BULK_GENERATION_CONCURRENCY = "bulk_generation_concurrency_enabled"
    BULK_GENERATION_MONITORING = "bulk_generation_monitoring_enabled"
    BULK_GENERATION_BETA = "bulk_generation_beta_users"
    BULK_GENERATION_MAX_SIZE = "bulk_generation_max_size"
    BULK_GENERATION_RATE_LIMIT = "bulk_generation_rate_limit"


class FeatureFlagManager:
    """Manage feature flags for bulk generation."""

    def __init__(self):
        self.flags = self._load_default_flags()
        self._load_environment_overrides()

    def _load_default_flags(self) -> Dict[str, Any]:
        """Load default feature flag configuration."""
        return {
            # Core feature flags
            FeatureFlag.BULK_GENERATION_ENABLED.value: True,
            FeatureFlag.BULK_GENERATION_SSE.value: True,
            FeatureFlag.BULK_GENERATION_CONCURRENCY.value: True,
            FeatureFlag.BULK_GENERATION_MONITORING.value: True,

            # Rollout controls
            FeatureFlag.BULK_GENERATION_BETA.value: [],  # List of user IDs

            # Configuration overrides
            FeatureFlag.BULK_GENERATION_MAX_SIZE.value: 500,  # Max posts per request
            FeatureFlag.BULK_GENERATION_RATE_LIMIT.value: "3/hour",  # Rate limit
        }

    def _load_environment_overrides(self):
        """Load feature flag overrides from environment variables."""
        # Check for environment variable overrides
        env_flags = os.getenv('BULK_GENERATION_FLAGS')
        if env_flags:
            try:
                overrides = json.loads(env_flags)
                self.flags.update(overrides)
            except json.JSONDecodeError:
                # Log error but don't fail startup
                pass

        # Individual environment variable overrides
        for flag in FeatureFlag:
            env_key = f"BULK_GENERATION_{flag.value.upper()}"
            env_value = os.getenv(env_key)
            if env_value is not None:
                # Parse boolean flags
                if env_value.lower() in ('true', 'false'):
                    self.flags[flag.value] = env_value.lower() == 'true'
                # Parse numeric flags
                elif env_value.isdigit():
                    self.flags[flag.value] = int(env_value)
                # Parse JSON arrays/objects
                elif env_value.startswith('[') or env_value.startswith('{'):
                    try:
                        self.flags[flag.value] = json.loads(env_value)
                    except json.JSONDecodeError:
                        pass
                # String values
                else:
                    self.flags[flag.value] = env_value

    def is_enabled(self, flag: FeatureFlag, user_id: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool:
        """Check if a feature flag is enabled."""
        flag_value = self.flags.get(flag.value, False)

        # Simple boolean flags
        if isinstance(flag_value, bool):
            return flag_value

        # Beta user lists
        if flag == FeatureFlag.BULK_GENERATION_BETA and user_id:
            beta_users = self.flags.get(flag.value, [])
            return user_id in beta_users

        # Default to disabled for complex flags without proper context
        return False

    def get_value(self, flag: FeatureFlag, default: Any = None) -> Any:
        """Get the value of a feature flag."""
        return self.flags.get(flag.value, default)

    def set_flag(self, flag: FeatureFlag, value: Any, persist: bool = False):
        """Set a feature flag value (runtime only unless persist=True)."""
        self.flags[flag.value] = value

        if persist:
            # In production, this would persist to a database or config service
            # For now, just update environment (won't persist across restarts)
            os.environ[f"BULK_GENERATION_{flag.value.upper()}"] = str(value)

    def get_all_flags(self) -> Dict[str, Any]:
        """Get all feature flags and their current values."""
        return {
            **self.flags,
            "last_updated": datetime.utcnow().isoformat(),
            "source": "feature_flag_manager"
        }

    def enable_beta_user(self, user_id: str):
        """Add a user to the beta user list."""
        beta_users = self.flags.get(FeatureFlag.BULK_GENERATION_BETA.value, [])
        if user_id not in beta_users:
            beta_users.append(user_id)
            self.flags[FeatureFlag.BULK_GENERATION_BETA.value] = beta_users

    def disable_beta_user(self, user_id: str):
        """Remove a user from the beta user list."""
        beta_users = self.flags.get(FeatureFlag.BULK_GENERATION_BETA.value, [])
        if user_id in beta_users:
            beta_users.remove(user_id)
            self.flags[FeatureFlag.BULK_GENERATION_BETA.value] = beta_users


# Global feature flag manager
feature_flags = FeatureFlagManager()


def check_bulk_generation_access(user_id: str, user_plan: str = None) -> Dict[str, Any]:
    """Check if user has access to bulk generation features."""
    # Check if bulk generation is globally enabled
    if not feature_flags.is_enabled(FeatureFlag.BULK_GENERATION_ENABLED):
        return {
            "enabled": False,
            "reason": "feature_disabled",
            "message": "Bulk generation is currently disabled"
        }

    # Check if user is in beta list (if beta mode is active)
    beta_users = feature_flags.get_value(FeatureFlag.BULK_GENERATION_BETA, [])
    if beta_users and user_id not in beta_users:
        return {
            "enabled": False,
            "reason": "beta_access_required",
            "message": "Bulk generation is currently in beta testing"
        }

    # Plan-based access control (future enhancement)
    # if user_plan == "free" and not feature_flags.is_enabled(FeatureFlag.BULK_GENERATION_FREE_TIER):
    #     return {
    #         "enabled": False,
    #         "reason": "plan_upgrade_required",
    #         "message": "Bulk generation requires a paid plan"
    #     }

    return {
        "enabled": True,
        "features": {
            "sse_enabled": feature_flags.is_enabled(FeatureFlag.BULK_GENERATION_SSE),
            "concurrency_enabled": feature_flags.is_enabled(FeatureFlag.BULK_GENERATION_CONCURRENCY),
            "monitoring_enabled": feature_flags.is_enabled(FeatureFlag.BULK_GENERATION_MONITORING),
        },
        "limits": {
            "max_posts_per_request": feature_flags.get_value(FeatureFlag.BULK_GENERATION_MAX_SIZE, 500),
            "rate_limit": feature_flags.get_value(FeatureFlag.BULK_GENERATION_RATE_LIMIT, "3/hour"),
        }
    }


def feature_flag_middleware(flag: FeatureFlag, error_message: str = None):
    """Decorator to protect endpoints with feature flags."""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            if not feature_flags.is_enabled(flag):
                from fastapi import HTTPException, status

                message = error_message or f"Feature {flag.value} is currently disabled"
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail=message
                )

            return await func(*args, **kwargs)
        return wrapper
    return decorator


def gradual_rollout_check(user_id: str, rollout_percentage: int = 100) -> bool:
    """Check if user should receive feature based on gradual rollout."""
    # Simple hash-based rollout
    import hashlib

    user_hash = int(hashlib.md5(user_id.encode()).hexdigest(), 16)
    user_bucket = user_hash % 100

    return user_bucket < rollout_percentage


class RolloutManager:
    """Manage gradual rollout of bulk generation features."""

    def __init__(self):
        self.rollout_config = {
            "bulk_generation": {
                "enabled": True,
                "percentage": 100,  # 100% rollout
                "user_whitelist": [],
                "user_blacklist": []
            }
        }

    def should_enable_for_user(self, feature: str, user_id: str) -> bool:
        """Determine if feature should be enabled for specific user."""
        config = self.rollout_config.get(feature, {})

        # Check if feature is globally disabled
        if not config.get("enabled", True):
            return False

        # Check blacklist
        if user_id in config.get("user_blacklist", []):
            return False

        # Check whitelist (overrides percentage)
        if user_id in config.get("user_whitelist", []):
            return True

        # Check rollout percentage
        percentage = config.get("percentage", 0)
        return gradual_rollout_check(user_id, percentage)

    def update_rollout(self, feature: str, percentage: int, whitelist: list = None, blacklist: list = None):
        """Update rollout configuration for a feature."""
        if feature not in self.rollout_config:
            self.rollout_config[feature] = {}

        self.rollout_config[feature].update({
            "percentage": percentage,
            "user_whitelist": whitelist or [],
            "user_blacklist": blacklist or []
        })


# Global rollout manager
rollout_manager = RolloutManager()


def emergency_disable():
    """Emergency disable all bulk generation features."""
    feature_flags.set_flag(FeatureFlag.BULK_GENERATION_ENABLED, False)
    feature_flags.set_flag(FeatureFlag.BULK_GENERATION_SSE, False)
    feature_flags.set_flag(FeatureFlag.BULK_GENERATION_CONCURRENCY, False)

    # Log emergency disable
    import logging
    logger = logging.getLogger(__name__)
    logger.critical(
        "EMERGENCY: Bulk generation features disabled",
        extra={
            "event": "emergency_disable",
            "timestamp": datetime.utcnow().isoformat(),
            "reason": "manual_emergency_disable"
        }
    )


def emergency_enable():
    """Re-enable bulk generation features after emergency disable."""
    feature_flags.set_flag(FeatureFlag.BULK_GENERATION_ENABLED, True)
    feature_flags.set_flag(FeatureFlag.BULK_GENERATION_SSE, True)
    feature_flags.set_flag(FeatureFlag.BULK_GENERATION_CONCURRENCY, True)

    # Log emergency enable
    import logging
    logger = logging.getLogger(__name__)
    logger.warning(
        "Bulk generation features re-enabled",
        extra={
            "event": "emergency_enable",
            "timestamp": datetime.utcnow().isoformat(),
            "reason": "manual_emergency_enable"
        }
    )