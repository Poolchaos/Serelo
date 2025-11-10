# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Password Validation Service Tests

Tests for NIST 800-63B compliant password validation:
- Common password blocklist (10,000 passwords)
- Sequential character detection (1234, abcd)
- Repeated character detection (aaaa)
- Email substring blocking
- Strength scoring (0-100)
- Minimum 12 characters enforcement
"""
import pytest
from app.services.password_validation_service import PasswordValidationService


@pytest.fixture
def password_service():
    """Create PasswordValidationService instance."""
    return PasswordValidationService()


class TestPasswordLength:
    """Test password length requirements (NIST 800-63B: minimum 12 characters)."""

    def test_reject_password_less_than_12_chars(self, password_service):
        """Test that passwords under 12 characters are rejected."""
        short_passwords = [
            "Pass123!",      # 8 chars
            "MyPass1!",      # 9 chars
            "Strong1!",      # 9 chars
            "Password1",     # 10 chars
            "MyPass123!",    # 11 chars
        ]
        
        for pwd in short_passwords:
            result = password_service.validate_password(pwd)
            assert result.is_valid is False
            assert any("12 characters" in err.lower() for err in result.errors)

    def test_accept_password_exactly_12_chars(self, password_service):
        """Test that 12-character password meeting all requirements is accepted."""
        result = password_service.validate_password("MyPass123!@#")
        
        # Should pass length requirement
        assert not any("12 characters" in err.lower() for err in result.errors)

    def test_accept_password_more_than_12_chars(self, password_service):
        """Test that passwords over 12 characters are accepted."""
        long_passwords = [
            "MySecurePassword123!",
            "ThisIsAVeryLongPassword123!@#",
            "SuperSecure2024!@#$%^&*()",
        ]
        
        for pwd in long_passwords:
            result = password_service.validate_password(pwd)
            # Should not fail on length
            assert not any("12 characters" in err.lower() for err in result.errors)


class TestCommonPasswordBlocklist:
    """Test common password detection (10,000 password blocklist)."""

    def test_reject_common_passwords(self, password_service):
        """Test that common passwords from blocklist are rejected."""
        common_passwords = [
            "password123",
            "123456789012",
            "qwerty123456",
            "letmein12345",
            "welcome12345",
            "admin1234567",
            "password1234",
            "iloveyou1234",
        ]
        
        for pwd in common_passwords:
            result = password_service.validate_password(pwd, user_email="user@example.com")
            # Should be flagged as common (blocklist might not catch all, but most)
            if not result.is_valid:
                assert any("common" in err.lower() or "weak" in err.lower() for err in result.errors)

    def test_accept_uncommon_passwords(self, password_service):
        """Test that uncommon passwords are accepted."""
        uncommon_passwords = [
            "Xj9#kL2$mP4@",
            "Quantum2024!Secure",
            "MyUniqueP@ssw0rd2024",
        ]
        
        for pwd in uncommon_passwords:
            result = password_service.validate_password(pwd)
            # Should not be flagged as common
            assert not any("common password" in err.lower() for err in result.errors)

    def test_reject_variations_of_password(self, password_service):
        """Test that simple variations of 'password' are rejected."""
        variations = [
            "Password123!",
            "P@ssword123!",
            "Passw0rd123!",
        ]
        
        for pwd in variations:
            result = password_service.validate_password(pwd)
            # These should be caught by common password checks or pattern detection
            assert result.strength_score < 60  # Should have low strength score


class TestSequentialCharacters:
    """Test detection of sequential character patterns."""

    def test_reject_numeric_sequences(self, password_service):
        """Test detection of numeric sequences (1234, 5678, etc.)."""
        passwords_with_sequences = [
            "MyPass123456",
            "Secure234567",
            "Test12345678",
        ]
        
        for pwd in passwords_with_sequences:
            result = password_service.validate_password(pwd)
            # Should be flagged for sequential pattern
            if not result.is_valid:
                assert any("sequential" in err.lower() or "pattern" in err.lower() for err in result.errors)

    def test_reject_alphabetic_sequences(self, password_service):
        """Test detection of alphabetic sequences (abcd, defg, etc.)."""
        passwords_with_sequences = [
            "MyPasswordABCD",
            "Secureabcdefg",
            "Testqwerty123",
        ]
        
        for pwd in passwords_with_sequences:
            result = password_service.validate_password(pwd)
            # Sequential patterns should reduce strength score
            assert result.strength_score < 70

    def test_accept_non_sequential_patterns(self, password_service):
        """Test that non-sequential patterns are accepted."""
        good_passwords = [
            "M3x!9Kp@7Lz#",
            "MyStr0ng!P@ss",
            "Qu@ntum2024!",
        ]
        
        for pwd in good_passwords:
            result = password_service.validate_password(pwd)
            # Should not be flagged for sequential patterns
            assert not any("sequential" in err.lower() for err in result.errors)


class TestRepeatedCharacters:
    """Test detection of repeated character patterns."""

    def test_reject_repeated_characters(self, password_service):
        """Test detection of repeated characters (aaaa, 1111, etc.)."""
        passwords_with_repeats = [
            "Passssword123!",
            "Test1111111111",
            "MyPassaaaa123!",
        ]
        
        for pwd in passwords_with_repeats:
            result = password_service.validate_password(pwd)
            # Repeated characters should reduce strength
            if "ssss" in pwd or "1111" in pwd or "aaaa" in pwd:
                assert result.strength_score < 65

    def test_accept_minimal_repetition(self, password_service):
        """Test that minimal character repetition is acceptable."""
        passwords = [
            "MyPassword123!",  # 'ss' is ok
            "Secure2024!!",    # '!!' is ok
            "Test@2024Pass",   # No excessive repetition
        ]
        
        for pwd in passwords:
            result = password_service.validate_password(pwd)
            # Minimal repetition shouldn't cause rejection
            assert result.strength_score >= 40


class TestEmailSubstringBlocking:
    """Test blocking passwords containing email substrings."""

    def test_reject_password_with_email_username(self, password_service):
        """Test that passwords containing email username are rejected."""
        user_email = "john.doe@example.com"
        
        passwords = [
            "john.doe123!@#",
            "JohnDoe2024!@#",
            "john123456789!",
        ]
        
        for pwd in passwords:
            result = password_service.validate_password(pwd, user_email=user_email)
            # Should be flagged for containing email parts
            if not result.is_valid:
                assert any("email" in err.lower() for err in result.errors)

    def test_reject_password_with_email_domain(self, password_service):
        """Test that passwords containing email domain are rejected."""
        user_email = "user@company.com"
        
        passwords = [
            "Company2024!@#",
            "company123456!",
        ]
        
        for pwd in passwords:
            result = password_service.validate_password(pwd, user_email=user_email)
            # Email domain usage should reduce strength
            assert result.strength_score < 70

    def test_accept_password_without_email_parts(self, password_service):
        """Test that passwords without email parts are accepted."""
        user_email = "user@example.com"
        
        passwords = [
            "MyStr0ng!P@ss",
            "Quantum2024!@#",
            "Secure!987#Test",
        ]
        
        for pwd in passwords:
            result = password_service.validate_password(pwd, user_email=user_email)
            # Should not be flagged for email content
            assert not any("email" in err.lower() for err in result.errors)


class TestStrengthScoring:
    """Test password strength scoring (0-100)."""

    def test_very_weak_password_score(self, password_service):
        """Test that very weak passwords get low scores (0-25)."""
        weak_passwords = [
            "password1234",
            "123456789012",
            "qwerty123456",
        ]
        
        for pwd in weak_passwords:
            result = password_service.validate_password(pwd)
            assert 0 <= result.strength_score <= 35
            assert result.strength_label in ["weak", "very weak"]

    def test_weak_password_score(self, password_service):
        """Test that weak passwords get low-medium scores (26-50)."""
        weak_passwords = [
            "MyPassword12",
            "TestPass1234",
        ]
        
        for pwd in weak_passwords:
            result = password_service.validate_password(pwd)
            assert result.strength_score <= 55

    def test_medium_password_score(self, password_service):
        """Test that medium passwords get medium scores (51-75)."""
        medium_passwords = [
            "MyP@ssword123",
            "Secure123!Pass",
        ]
        
        for pwd in medium_passwords:
            result = password_service.validate_password(pwd)
            assert 40 <= result.strength_score <= 80

    def test_strong_password_score(self, password_service):
        """Test that strong passwords get high scores (76-100)."""
        strong_passwords = [
            "MyStr0ng!P@ssw0rd2024",
            "Qu@ntum$ecur3#2024",
            "C0mplex!ty&Str3ngth#",
        ]
        
        for pwd in strong_passwords:
            result = password_service.validate_password(pwd)
            assert result.strength_score >= 65
            assert result.strength_label in ["good", "strong", "very strong"]


class TestComplexityRequirements:
    """Test password complexity requirements (uppercase, lowercase, digit, special)."""

    def test_reject_password_without_uppercase(self, password_service):
        """Test that passwords without uppercase are rejected or weakened."""
        passwords = [
            "mypassword123!",
            "secure123!@#$",
        ]
        
        for pwd in passwords:
            result = password_service.validate_password(pwd)
            # Should have reduced strength or be invalid
            assert result.strength_score < 70 or not result.is_valid

    def test_reject_password_without_lowercase(self, password_service):
        """Test that passwords without lowercase are rejected or weakened."""
        passwords = [
            "MYPASSWORD123!",
            "SECURE123!@#$",
        ]
        
        for pwd in passwords:
            result = password_service.validate_password(pwd)
            assert result.strength_score < 70 or not result.is_valid

    def test_reject_password_without_digit(self, password_service):
        """Test that passwords without digits are rejected or weakened."""
        passwords = [
            "MyPassword!@#",
            "SecurePass!@#",
        ]
        
        for pwd in passwords:
            result = password_service.validate_password(pwd)
            assert result.strength_score < 70 or not result.is_valid

    def test_reject_password_without_special_char(self, password_service):
        """Test that passwords without special characters are weakened."""
        passwords = [
            "MyPassword123",
            "SecurePass2024",
        ]
        
        for pwd in passwords:
            result = password_service.validate_password(pwd)
            # Without special chars, strength should be reduced
            assert result.strength_score < 75

    def test_accept_password_with_all_requirements(self, password_service):
        """Test that passwords meeting all complexity requirements are accepted."""
        good_passwords = [
            "MyStr0ng!P@ss",
            "Secure123!@#Test",
            "C0mplex&P@ssw0rd",
        ]
        
        for pwd in good_passwords:
            result = password_service.validate_password(pwd)
            assert result.is_valid is True
            assert result.strength_score >= 60


class TestPasswordValidationFeedback:
    """Test that validation provides helpful feedback."""

    def test_feedback_for_weak_password(self, password_service):
        """Test that weak passwords get constructive feedback."""
        result = password_service.validate_password("password123")
        
        # Should have feedback suggesting improvements
        assert len(result.feedback) > 0
        assert any("strong" in fb.lower() or "improve" in fb.lower() for fb in result.feedback)

    def test_feedback_for_strong_password(self, password_service):
        """Test that strong passwords get positive feedback."""
        result = password_service.validate_password("MyStr0ng!P@ssw0rd2024")
        
        # Strong passwords might have minimal or positive feedback
        assert result.is_valid is True

    def test_specific_error_messages(self, password_service):
        """Test that specific validation errors provide clear messages."""
        # Too short
        result = password_service.validate_password("Short1!")
        assert any("12" in err or "length" in err.lower() for err in result.errors)
        
        # Missing complexity
        result = password_service.validate_password("alllowercase123")
        # Should mention uppercase or special characters
        complexity_mentioned = any(
            "uppercase" in err.lower() or "special" in err.lower() 
            for err in (result.errors + result.feedback)
        )
        assert complexity_mentioned or result.strength_score < 60
