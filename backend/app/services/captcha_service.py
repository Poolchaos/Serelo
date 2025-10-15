"""
Trust & Safety: CAPTCHA Verification Service

This service prevents bot abuse by verifying hCaptcha tokens during user
registration and login. CAPTCHA is essential for:
- Preventing automated bot signups
- Reducing credential stuffing attacks
- Mitigating brute force login attempts
- Blocking scraping and data harvesting

Feature flags:
- TANDS_CAPTCHA_ENABLED: Enable/disable CAPTCHA verification (default: false)
- TANDS_CAPTCHA_MONITOR_ONLY: Log but don't block (default: true)
- HCAPTCHA_SECRET_KEY: Secret key from hCaptcha dashboard (required)

Usage:
    from app.services.captcha_service import get_captcha_service

    captcha_service = get_captcha_service()
    result = await captcha_service.verify_captcha(token, user_ip)

    if not result.success:
        raise ValueError("CAPTCHA verification failed")
"""
import logging
import os
from typing import Optional
from dataclasses import dataclass
import httpx

logger = logging.getLogger(__name__)

# Singleton instance
_captcha_service: Optional['CaptchaService'] = None

# hCaptcha API endpoint
HCAPTCHA_VERIFY_URL = "https://hcaptcha.com/siteverify"


# Import audit logging (deferred to avoid circular imports)
def get_audit_service():
    """Lazy import of audit service to avoid circular dependency"""
    from app.services.audit_log_service import get_audit_log_service, AuditEventType, AuditAction
    return get_audit_log_service(), AuditEventType, AuditAction


@dataclass
class CaptchaVerificationResult:
    """Result of CAPTCHA verification"""
    success: bool
    challenge_ts: Optional[str] = None  # Timestamp of challenge
    hostname: Optional[str] = None       # Hostname where challenge was solved
    error_codes: Optional[list] = None   # Error codes if verification failed
    score: Optional[float] = None        # Risk score (0.0-1.0, lower = more human-like)
    score_reason: Optional[list] = None  # Reasons for score

    def __repr__(self):
        if self.success:
            return f"<CaptchaVerification success=True score={self.score}>"
        return f"<CaptchaVerification success=False errors={self.error_codes}>"

    def is_bot_likely(self) -> bool:
        """
        Check if the user is likely a bot based on score.

        Returns:
            bool: True if score indicates bot behavior
        """
        if self.score is None:
            return False
        # Score < 0.5 indicates bot-like behavior
        return self.score < 0.5


class CaptchaService:
    """
    Service for verifying CAPTCHA challenges.

    Currently supports hCaptcha, but designed to support multiple providers.
    """

    def __init__(self):
        """Initialize the CAPTCHA service"""
        self.enabled = os.getenv("TANDS_CAPTCHA_ENABLED", "false").lower() == "true"
        self.monitor_only = os.getenv("TANDS_CAPTCHA_MONITOR_ONLY", "true").lower() == "true"
        self.secret_key = os.getenv("HCAPTCHA_SECRET_KEY", "")

        if self.enabled and not self.secret_key:
            logger.error(
                "CAPTCHA service enabled but HCAPTCHA_SECRET_KEY not set. "
                "CAPTCHA verification will fail."
            )

        logger.info(
            f"CaptchaService initialized: enabled={self.enabled}, "
            f"monitor_only={self.monitor_only}, "
            f"has_secret_key={bool(self.secret_key)}"
        )

    async def verify_captcha(
        self,
        token: str,
        user_ip: Optional[str] = None,
        expected_hostname: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> CaptchaVerificationResult:
        """
        Verify a CAPTCHA token with hCaptcha API.

        Args:
            token: The CAPTCHA response token from the client
            user_ip: User's IP address (optional, recommended for security)
            expected_hostname: Expected hostname (optional, for additional validation)
            user_id: User ID for audit logging (optional)

        Returns:
            CaptchaVerificationResult with verification details
        """
        # Service disabled - allow all
        if not self.enabled:
            logger.debug("CAPTCHA service disabled, allowing request")
            return CaptchaVerificationResult(success=True)

        # No token provided
        if not token:
            logger.warning("CAPTCHA verification failed: No token provided")
            result = CaptchaVerificationResult(
                success=False,
                error_codes=["missing-input-response"]
            )
            await self._log_audit(result, user_ip, user_id)
            return result

        # No secret key configured
        if not self.secret_key:
            logger.error("CAPTCHA verification failed: No secret key configured")
            # Fail open in production to avoid blocking legitimate users
            if self.monitor_only:
                logger.warning("[MONITOR-ONLY] CAPTCHA check skipped due to missing secret key")
                result = CaptchaVerificationResult(success=True)
                await self._log_audit(result, user_ip, user_id)
                return result
            result = CaptchaVerificationResult(
                success=False,
                error_codes=["invalid-secret-key"]
            )
            await self._log_audit(result, user_ip, user_id)
            return result

        # Prepare verification request
        payload = {
            "secret": self.secret_key,
            "response": token,
        }

        if user_ip:
            payload["remoteip"] = user_ip

        try:
            # Make API request to hCaptcha
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    HCAPTCHA_VERIFY_URL,
                    data=payload,
                    timeout=10.0  # 10 second timeout
                )
                response.raise_for_status()
                result_data = response.json()

            success = result_data.get("success", False)
            error_codes = result_data.get("error-codes", [])
            challenge_ts = result_data.get("challenge_ts")
            hostname = result_data.get("hostname")
            score = result_data.get("score")
            score_reason = result_data.get("score_reason", [])

            # Validate hostname if expected
            if expected_hostname and hostname and hostname != expected_hostname:
                logger.warning(
                    f"CAPTCHA hostname mismatch: expected={expected_hostname}, got={hostname}"
                )
                if not self.monitor_only:
                    success = False
                    error_codes.append("hostname-mismatch")

            result = CaptchaVerificationResult(
                success=success,
                challenge_ts=challenge_ts,
                hostname=hostname,
                error_codes=error_codes if error_codes else None,
                score=score,
                score_reason=score_reason if score_reason else None
            )

            # Log result
            if success:
                logger.info(
                    f"CAPTCHA verification PASSED: token={token[:16]}..., "
                    f"hostname={hostname}, score={score}"
                )
            else:
                if self.monitor_only:
                    logger.warning(
                        f"[MONITOR-ONLY] CAPTCHA verification FAILED: "
                        f"errors={error_codes}, score={score}. Would block."
                    )
                    # Override to allow in monitor mode
                    result.success = True
                else:
                    logger.warning(
                        f"CAPTCHA verification BLOCKED: errors={error_codes}, score={score}"
                    )

            # Audit log the result
            await self._log_audit(result, user_ip, user_id)

            return result

        except httpx.TimeoutException:
            logger.error(f"CAPTCHA verification timeout for token {token[:16]}...")
            # Fail open on timeout to avoid blocking legitimate users
            if self.monitor_only:
                logger.warning("[MONITOR-ONLY] CAPTCHA check skipped due to timeout")
                result = CaptchaVerificationResult(success=True)
            else:
                result = CaptchaVerificationResult(
                    success=False,
                    error_codes=["timeout-or-duplicate"]
                )
            await self._log_audit(result, user_ip, user_id)
            return result

        except httpx.HTTPStatusError as e:
            logger.error(f"CAPTCHA API error: {e.response.status_code} - {e.response.text}")
            # Fail open on API error
            if self.monitor_only:
                logger.warning("[MONITOR-ONLY] CAPTCHA check skipped due to API error")
                result = CaptchaVerificationResult(success=True)
            else:
                result = CaptchaVerificationResult(
                    success=False,
                    error_codes=["api-error"]
                )
            await self._log_audit(result, user_ip, user_id)
            return result

        except Exception as e:
            logger.error(f"CAPTCHA verification exception: {str(e)}")
            # Fail open on unexpected errors
            if self.monitor_only:
                logger.warning("[MONITOR-ONLY] CAPTCHA check skipped due to exception")
                result = CaptchaVerificationResult(success=True)
            else:
                result = CaptchaVerificationResult(
                    success=False,
                    error_codes=["unknown-error"]
                )
            await self._log_audit(result, user_ip, user_id)
            return result

    async def _log_audit(
        self,
        result: CaptchaVerificationResult,
        ip_address: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> None:
        """
        Log CAPTCHA verification result to audit log.

        Args:
            result: Verification result
            ip_address: IP address of the request
            user_id: User ID if authenticated
        """
        try:
            audit_service, AuditEventType, AuditAction = get_audit_service()

            # Determine action
            if result.success:
                action = AuditAction.ALLOW
            else:
                action = AuditAction.MONITOR if self.monitor_only else AuditAction.BLOCK

            await audit_service.log_event(
                event_type=AuditEventType.CAPTCHA_VERIFY,
                action=action,
                user_id=user_id,
                ip_address=ip_address,
                metadata={
                    "success": result.success,
                    "hostname": result.hostname,
                    "score": result.score,
                    "score_reason": result.score_reason,
                    "error_codes": result.error_codes,
                    "monitor_only": self.monitor_only,
                    "is_bot_likely": result.is_bot_likely() if result.score is not None else None
                }
            )
        except Exception as e:
            logger.error(f"Failed to log CAPTCHA verification audit event: {e}")
            # Don't fail verification due to audit logging failure

    def get_user_friendly_error_message(self, result: CaptchaVerificationResult) -> str:
        """
        Get a user-friendly error message for CAPTCHA failure.

        Args:
            result: The verification result

        Returns:
            str: Privacy-safe error message
        """
        if result.error_codes and "missing-input-response" in result.error_codes:
            return "Please complete the CAPTCHA verification."

        if result.error_codes and "timeout-or-duplicate" in result.error_codes:
            return "CAPTCHA verification timed out. Please try again."

        if result.is_bot_likely():
            return "Verification failed. If you're a real person, please try again."

        return "CAPTCHA verification failed. Please refresh the page and try again."


def get_captcha_service() -> CaptchaService:
    """
    Get the singleton instance of CaptchaService.

    Returns:
        CaptchaService instance
    """
    global _captcha_service
    if _captcha_service is None:
        _captcha_service = CaptchaService()
    return _captcha_service
