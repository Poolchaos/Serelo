# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Password Validation Service

Enforces strong password policy according to NIST 800-63B guidelines with additional
security requirements for production readiness.

Security Requirements:
- Minimum 12 characters (NIST recommends 8, we use 12 for higher security)
- Must contain: uppercase, lowercase, digit, special character
- Block common passwords (top 10,000)
- Block sequential characters (e.g., "1234", "abcd")
- Block repeated characters (e.g., "aaaa")
- Block passwords containing email address parts
- Real-time strength calculation

References:
- NIST SP 800-63B: Digital Identity Guidelines
- OWASP Authentication Cheat Sheet
"""
import re
import hashlib
import logging
from typing import Tuple, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class PasswordStrength:
    """Password strength levels for UI feedback."""
    WEAK = "weak"
    FAIR = "fair"
    GOOD = "good"
    STRONG = "strong"


class PasswordValidationError(Exception):
    """Raised when password fails validation."""

    def __init__(self, message: str, issues: List[str]):
        """Initialize with validation issues.

        Args:
            message: Summary error message
            issues: List of specific validation failures
        """
        self.message = message
        self.issues = issues
        super().__init__(message)


class PasswordValidationService:
    """Validate passwords against security policy."""

    # Password policy constants (NIST 800-63B + enhancements)
    MIN_LENGTH = 12  # NIST recommends 8, we use 12 for higher security
    MAX_LENGTH = 128  # Generous upper bound

    # Complexity requirements (industry standard)
    REQUIRE_UPPERCASE = True
    REQUIRE_LOWERCASE = True
    REQUIRE_DIGIT = True
    REQUIRE_SPECIAL = True

    # Special characters allowed
    SPECIAL_CHARS = r"!@#$%^&*()_+-=[]{}|;:',.<>?/~`\""

    def __init__(self):
        """Initialize password validation service."""
        self.common_passwords = self._load_common_passwords()
        logger.info(f"Loaded {len(self.common_passwords)} common passwords for blocklist")

    def _load_common_passwords(self) -> set:
        """Load list of common passwords to block.

        Sources:
        - Top 10,000 most common passwords from SecLists
        - Dictionary words
        - Sequential patterns

        Returns:
            Set of lowercase common passwords
        """
        # Try to load from file
        data_dir = Path(__file__).parent.parent / "data"
        common_passwords_file = data_dir / "common_passwords.txt"

        if common_passwords_file.exists():
            try:
                with open(common_passwords_file, "r", encoding="utf-8") as f:
                    passwords = {line.strip().lower() for line in f if line.strip()}
                logger.info(f"Loaded common passwords from {common_passwords_file}")
                return passwords
            except Exception as e:
                logger.warning(f"Failed to load common passwords file: {e}")

        # Fallback to hardcoded list if file missing
        logger.warning("Common passwords file not found, using minimal fallback list")
        return {
            # Top 100 most common passwords
            "password", "123456", "123456789", "12345678", "12345", "1234567",
            "password123", "123123", "qwerty", "abc123", "password1", "111111",
            "iloveyou", "admin", "welcome", "monkey", "login", "starwars",
            "dragon", "master", "hello", "freedom", "whatever", "letmein",
            "trustno1", "654321", "jordan23", "sunshine", "ashley", "baseball",
            "football", "princess", "1234567890", "unknown", "shadow", "michael",
            "jennifer", "superman", "passw0rd", "qwertyuiop", "pussy", "computer",
            "maverick", "mustang", "batman", "thomas", "123qwe", "zxcvbnm",
            "121212", "bailey", "1q2w3e4r", "soccer", "charlie", "aa123456",
            "superman", "696969", "hottie", "harley", "ranger", "donald",
            "killer", "ginger", "summer", "buster", "tigger", "robert",
            "soccer", "fuck", "daniel", "compaq", "test", "banana",
            "jessica", "amanda", "asdfgh", "nicole", "hannah", "666666",
            "samsung", "123321", "andrew", "matrix", "maggie", "pepper",
            "master", "jordan", "hunter", "william", "michelle", "joshua",
            "cheese", "coffee", "chicken", "access", "secret", "passw0rd",
            "qwerty123", "admin123", "letmein123", "welcome123"
        }

    def validate_password(
        self,
        password: str,
        user_email: Optional[str] = None
    ) -> Tuple[bool, List[str]]:
        """Validate password against security policy.

        Args:
            password: Password to validate
            user_email: User's email (to check for email in password)

        Returns:
            Tuple of (is_valid, list_of_issues)

        Raises:
            PasswordValidationError: If password fails validation
        """
        issues = []

        # Check length requirements
        if len(password) < self.MIN_LENGTH:
            issues.append(
                f"Password must be at least {self.MIN_LENGTH} characters long"
            )

        if len(password) > self.MAX_LENGTH:
            issues.append(
                f"Password must not exceed {self.MAX_LENGTH} characters"
            )

        # Check complexity requirements
        if self.REQUIRE_UPPERCASE and not re.search(r"[A-Z]", password):
            issues.append("Password must contain at least one uppercase letter (A-Z)")

        if self.REQUIRE_LOWERCASE and not re.search(r"[a-z]", password):
            issues.append("Password must contain at least one lowercase letter (a-z)")

        if self.REQUIRE_DIGIT and not re.search(r"\d", password):
            issues.append("Password must contain at least one digit (0-9)")

        if self.REQUIRE_SPECIAL:
            if not re.search(rf"[{re.escape(self.SPECIAL_CHARS)}]", password):
                issues.append(
                    f"Password must contain at least one special character "
                    f"({self.SPECIAL_CHARS[:20]}...)"
                )

        # Check against common passwords
        if password.lower() in self.common_passwords:
            issues.append("This password is too common and easily guessed")

        # Check for sequential characters (e.g., "123456", "abcdef")
        if self._has_sequential_chars(password):
            issues.append(
                "Password contains sequential characters (e.g., '123', 'abc')"
            )

        # Check for repeated characters (e.g., "aaaaaa", "111111")
        if self._has_repeated_chars(password):
            issues.append("Password contains too many repeated characters")

        # Check if password contains email address parts
        if user_email:
            email_parts = user_email.lower().split("@")[0].split(".")
            for part in email_parts:
                if len(part) >= 4 and part in password.lower():
                    issues.append(
                        "Password should not contain parts of your email address"
                    )
                    break

        # If validation failed, raise error with all issues
        if issues:
            raise PasswordValidationError(
                message=f"Password does not meet security requirements",
                issues=issues
            )

        return True, []

    def _has_sequential_chars(
        self,
        password: str,
        min_sequence: int = 4
    ) -> bool:
        """Check if password contains sequential characters.

        Args:
            password: Password to check
            min_sequence: Minimum length of sequence to flag (default 4)

        Returns:
            True if sequential characters found

        Examples:
            >>> _has_sequential_chars("pass1234word")  # True (1234)
            >>> _has_sequential_chars("passabcdword")  # True (abcd)
            >>> _has_sequential_chars("pa12ss34word")  # False (not consecutive)
        """
        # Check numeric sequences (e.g., "1234", "5678")
        for i in range(len(password) - min_sequence + 1):
            substr = password[i:i+min_sequence]
            if substr.isdigit():
                # Check if all digits are sequential
                is_sequential = all(
                    ord(substr[j+1]) - ord(substr[j]) == 1
                    for j in range(len(substr) - 1)
                )
                if is_sequential:
                    return True

        # Check alphabetic sequences (e.g., "abcd", "wxyz")
        lower_pass = password.lower()
        for i in range(len(lower_pass) - min_sequence + 1):
            substr = lower_pass[i:i+min_sequence]
            if substr.isalpha():
                # Check if all letters are sequential
                is_sequential = all(
                    ord(substr[j+1]) - ord(substr[j]) == 1
                    for j in range(len(substr) - 1)
                )
                if is_sequential:
                    return True

        return False

    def _has_repeated_chars(
        self,
        password: str,
        max_repetition: int = 3
    ) -> bool:
        """Check if password has too many repeated characters.

        Args:
            password: Password to check
            max_repetition: Maximum allowed repetitions (default 3)

        Returns:
            True if excessive repetition found

        Examples:
            >>> _has_repeated_chars("pass1111word")  # True (1111)
            >>> _has_repeated_chars("passaaaaaword")  # True (aaaaa)
            >>> _has_repeated_chars("pass11word")  # False (only 2 repetitions)
        """
        # Check for 4 or more repeated characters
        for i in range(len(password) - max_repetition):
            if all(password[i] == password[i+j] for j in range(1, max_repetition + 1)):
                return True
        return False

    def calculate_strength(self, password: str) -> dict:
        """Calculate password strength score and provide feedback.

        Uses entropy-based calculation with adjustments for:
        - Character set diversity (lowercase, uppercase, digits, special)
        - Length
        - Patterns (sequential, repeated)
        - Common passwords

        Args:
            password: Password to analyze

        Returns:
            Dictionary with:
            - strength: "weak", "fair", "good", or "strong"
            - score: 0-100
            - feedback: List of improvement suggestions
        """
        score = 0
        feedback = []

        # Base score from length (40 points max)
        length = len(password)
        if length >= 20:
            score += 40
        elif length >= 16:
            score += 35
        elif length >= 12:
            score += 25
        elif length >= 8:
            score += 15
        else:
            score += 5
            feedback.append(f"Increase length to at least {self.MIN_LENGTH} characters")

        # Character diversity (40 points max)
        has_lower = bool(re.search(r"[a-z]", password))
        has_upper = bool(re.search(r"[A-Z]", password))
        has_digit = bool(re.search(r"\d", password))
        has_special = bool(re.search(rf"[{re.escape(self.SPECIAL_CHARS)}]", password))

        diversity_score = sum([has_lower, has_upper, has_digit, has_special]) * 10
        score += diversity_score

        if not has_upper:
            feedback.append("Add uppercase letters (A-Z)")
        if not has_lower:
            feedback.append("Add lowercase letters (a-z)")
        if not has_digit:
            feedback.append("Add numbers (0-9)")
        if not has_special:
            feedback.append(f"Add special characters ({self.SPECIAL_CHARS[:10]}...)")

        # Penalty for patterns (up to -30 points)
        if self._has_sequential_chars(password):
            score -= 15
            feedback.append("Avoid sequential characters (e.g., '123', 'abc')")

        if self._has_repeated_chars(password):
            score -= 15
            feedback.append("Avoid repeated characters (e.g., 'aaa', '111')")

        # Penalty for common passwords (-40 points)
        if password.lower() in self.common_passwords:
            score -= 40
            feedback.append("This password is too common - choose a unique one")

        # Ensure score is in valid range
        score = max(0, min(100, score))

        # Determine strength level
        if score >= 80:
            strength = PasswordStrength.STRONG
        elif score >= 60:
            strength = PasswordStrength.GOOD
        elif score >= 40:
            strength = PasswordStrength.FAIR
        else:
            strength = PasswordStrength.WEAK

        return {
            "strength": strength,
            "score": score,
            "feedback": feedback
        }


# Singleton instance
_password_service_instance: Optional[PasswordValidationService] = None


def get_password_service() -> PasswordValidationService:
    """Get singleton instance of PasswordValidationService.

    Returns:
        PasswordValidationService instance
    """
    global _password_service_instance

    if _password_service_instance is None:
        _password_service_instance = PasswordValidationService()

    return _password_service_instance
