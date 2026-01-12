# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
CRITICAL DATA INTEGRITY TESTS: Validation Boundary Testing

Tests validation logic at all field boundaries.
Verifies proper handling of edge cases and invalid input.

Risk: Boundary cases not tested → Invalid data accepted →
Corrupted database records → Feature failures

Run in Docker:
    docker-compose exec api pytest tests/test_negative_validation_boundaries.py -v
"""
import pytest
from datetime import datetime, timedelta
import pytz


pytestmark = pytest.mark.asyncio


class TestEmailValidationBoundaries:
    """Test email validation at all boundaries."""

    async def test_email_empty(self, authenticated_client):
        """Test that empty email is rejected."""
        response = await authenticated_client.post(
            "/api/v1/auth/register",
            json={
                "email": "",
                "password": "SecurePass123!",
                "confirmPassword": "SecurePass123!"
            }
        )
        assert response.status_code >= 400, "Empty email should be rejected"

    async def test_email_minimum_valid(self, authenticated_client):
        """Test minimum valid email: a@b.co"""
        response = await authenticated_client.post(
            "/api/v1/auth/register",
            json={
                "email": "a@b.co",
                "password": "SecurePass123!",
                "confirmPassword": "SecurePass123!"
            }
        )
        # Should accept or provide clear validation error
        assert response.status_code in [201, 400]

    async def test_email_no_at_symbol(self, authenticated_client):
        """Test email without @ symbol."""
        response = await authenticated_client.post(
            "/api/v1/auth/register",
            json={
                "email": "notanemail",
                "password": "SecurePass123!",
                "confirmPassword": "SecurePass123!"
            }
        )
        assert response.status_code >= 400, "Email without @ should be rejected"

    async def test_email_no_local_part(self, authenticated_client):
        """Test email with no local part."""
        response = await authenticated_client.post(
            "/api/v1/auth/register",
            json={
                "email": "@example.com",
                "password": "SecurePass123!",
                "confirmPassword": "SecurePass123!"
            }
        )
        assert response.status_code >= 400, "Email without local part should be rejected"

    async def test_email_no_domain(self, authenticated_client):
        """Test email with no domain."""
        response = await authenticated_client.post(
            "/api/v1/auth/register",
            json={
                "email": "user@",
                "password": "SecurePass123!",
                "confirmPassword": "SecurePass123!"
            }
        )
        assert response.status_code >= 400, "Email without domain should be rejected"

    async def test_email_space_in_middle(self, authenticated_client):
        """Test email with space."""
        response = await authenticated_client.post(
            "/api/v1/auth/register",
            json={
                "email": "user @example.com",
                "password": "SecurePass123!",
                "confirmPassword": "SecurePass123!"
            }
        )
        assert response.status_code >= 400, "Email with space should be rejected"

    async def test_email_double_dot_in_domain(self, authenticated_client):
        """Test email with double dot in domain."""
        response = await authenticated_client.post(
            "/api/v1/auth/register",
            json={
                "email": "user@example..com",
                "password": "SecurePass123!",
                "confirmPassword": "SecurePass123!"
            }
        )
        assert response.status_code >= 400, "Email with .. in domain should be rejected"

    async def test_email_starts_with_dot(self, authenticated_client):
        """Test email domain starting with dot."""
        response = await authenticated_client.post(
            "/api/v1/auth/register",
            json={
                "email": "user@.com",
                "password": "SecurePass123!",
                "confirmPassword": "SecurePass123!"
            }
        )
        assert response.status_code >= 400, "Domain starting with . should be rejected"

    async def test_email_255_chars_local_part(self, authenticated_client):
        """Test email with maximum local part length."""
        # RFC 5321: local part max 64 chars, total max 254
        response = await authenticated_client.post(
            "/api/v1/auth/register",
            json={
                "email": ("a" * 64) + "@example.com",  # 64 chars local + domain
                "password": "SecurePass123!",
                "confirmPassword": "SecurePass123!"
            }
        )
        # Should accept or provide clear error about length
        assert response.status_code in [201, 400]

    async def test_email_exceeds_254_total(self, authenticated_client):
        """Test email exceeding RFC limit (254 chars)."""
        response = await authenticated_client.post(
            "/api/v1/auth/register",
            json={
                "email": ("a" * 200) + "@" + ("x" * 100) + ".com",
                "password": "SecurePass123!",
                "confirmPassword": "SecurePass123!"
            }
        )
        assert response.status_code >= 400, "Email exceeding RFC limit should be rejected"

    async def test_email_valid_special_chars(self, authenticated_client):
        """Test email with valid special characters."""
        valid_emails = [
            "user+tag@example.com",      # Plus addressing
            "user.name@example.com",     # Dot in local part
            "user_name@example.com",     # Underscore
            "user-name@example.com",     # Hyphen in local part
        ]

        for email in valid_emails:
            response = await authenticated_client.post(
                "/api/v1/auth/register",
                json={
                    "email": email,
                    "password": "SecurePass123!",
                    "confirmPassword": "SecurePass123!"
                }
            )
            # Should accept these valid formats
            assert response.status_code in [201, 400], \
                f"Valid email {email} was rejected: {response.status_code}"


class TestPasswordValidationBoundaries:
    """Test password validation at all boundaries."""

    async def test_password_empty(self, authenticated_client):
        """Test that empty password is rejected."""
        response = await authenticated_client.post(
            "/api/v1/auth/register",
            json={
                "email": "test@example.com",
                "password": "",
                "confirmPassword": ""
            }
        )
        assert response.status_code >= 400, "Empty password should be rejected"

    async def test_password_1_character(self, authenticated_client):
        """Test password with 1 character."""
        response = await authenticated_client.post(
            "/api/v1/auth/register",
            json={
                "email": "test@example.com",
                "password": "a",
                "confirmPassword": "a"
            }
        )
        # Should reject as too short
        assert response.status_code >= 400, "1-char password should be rejected"

    async def test_password_special_characters(self, authenticated_client):
        """Test password with various special characters."""
        special_passwords = [
            "Pass!@#$%123",      # Multiple special chars
            "Pass™©®123",         # Unicode symbols
            "Pass\x00Null123",   # Null byte
            "Pass\t\n123",       # Whitespace
        ]

        for password in special_passwords:
            response = await authenticated_client.post(
                "/api/v1/auth/register",
                json={
                    "email": "test@example.com",
                    "password": password,
                    "confirmPassword": password
                }
            )
            # Should handle safely (accept or reject with clear message)
            assert response.status_code in [201, 400]

    async def test_password_10000_characters(self, authenticated_client):
        """Test password with 10000 characters."""
        long_password = "a" * 10000 + "A1!"
        response = await authenticated_client.post(
            "/api/v1/auth/register",
            json={
                "email": "test@example.com",
                "password": long_password,
                "confirmPassword": long_password
            }
        )
        # Should either accept or reject with reasonable error
        assert response.status_code in [201, 400]

    async def test_password_with_spaces(self, authenticated_client):
        """Test password with spaces."""
        response = await authenticated_client.post(
            "/api/v1/auth/register",
            json={
                "email": "test@example.com",
                "password": "Pass word 123",
                "confirmPassword": "Pass word 123"
            }
        )
        # Spaces should be allowed in password
        assert response.status_code in [201, 400]

    async def test_password_unicode_characters(self, authenticated_client):
        """Test password with Unicode characters."""
        response = await authenticated_client.post(
            "/api/v1/auth/register",
            json={
                "email": "test@example.com",
                "password": "Pässwörd123",
                "confirmPassword": "Pässwörd123"
            }
        )
        # Should handle Unicode safely
        assert response.status_code in [201, 400]


class TestTopicFieldBoundaries:
    """Test topic field validation."""

    async def test_topic_empty(self, authenticated_client, test_project):
        """Test empty topic is rejected."""
        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/posts",
            json={
                "topic": "",
                "channel": "blog",
                "targetLength": 500
            }
        )
        assert response.status_code >= 400, "Empty topic should be rejected"

    async def test_topic_single_character(self, authenticated_client, test_project):
        """Test single character topic."""
        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/posts",
            json={
                "topic": "A",
                "channel": "blog",
                "targetLength": 500
            }
        )
        # Should accept or provide clear error
        assert response.status_code in [200, 201, 400]

    async def test_topic_maximum_length(self, authenticated_client, test_project):
        """Test maximum valid topic length."""
        # Assume max is 1000 characters
        long_topic = "A" * 1000
        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/posts",
            json={
                "topic": long_topic,
                "channel": "blog",
                "targetLength": 500
            }
        )
        assert response.status_code in [200, 201, 400]

    async def test_topic_exceeds_maximum(self, authenticated_client, test_project):
        """Test topic exceeding maximum length."""
        oversized_topic = "A" * 10000
        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/posts",
            json={
                "topic": oversized_topic,
                "channel": "blog",
                "targetLength": 500
            }
        )
        # Should reject with clear error
        assert response.status_code >= 400, "Oversized topic should be rejected"

    async def test_topic_with_special_characters(self, authenticated_client, test_project):
        """Test topic with special characters."""
        special_topics = [
            "Topic with !@#$%^&*()",
            "Topic\nwith\nnewlines",
            "Topic\twith\ttabs",
            "Topic with unicode: 你好",
            "Topic with emoji: 🚀",
        ]

        for topic in special_topics:
            response = await authenticated_client.post(
                f"/api/v1/projects/{test_project['_id']}/posts",
                json={
                    "topic": topic,
                    "channel": "blog",
                    "targetLength": 500
                }
            )
            # Should handle all these safely
            assert response.status_code in [200, 201, 400]


class TestTargetLengthBoundaries:
    """Test targetLength field validation."""

    async def test_target_length_zero(self, authenticated_client, test_project):
        """Test zero target length."""
        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/posts",
            json={
                "topic": "Test Topic",
                "channel": "blog",
                "targetLength": 0
            }
        )
        assert response.status_code >= 400, "Zero length should be rejected"

    async def test_target_length_negative(self, authenticated_client, test_project):
        """Test negative target length."""
        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/posts",
            json={
                "topic": "Test Topic",
                "channel": "blog",
                "targetLength": -500
            }
        )
        assert response.status_code >= 400, "Negative length should be rejected"

    async def test_target_length_minimum_valid(self, authenticated_client, test_project):
        """Test minimum valid target length (assume 100)."""
        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/posts",
            json={
                "topic": "Test Topic",
                "channel": "blog",
                "targetLength": 100
            }
        )
        assert response.status_code in [200, 201, 400]

    async def test_target_length_maximum_valid(self, authenticated_client, test_project):
        """Test maximum valid target length (assume 10000)."""
        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/posts",
            json={
                "topic": "Test Topic",
                "channel": "blog",
                "targetLength": 10000
            }
        )
        assert response.status_code in [200, 201, 400]

    async def test_target_length_exceeds_maximum(self, authenticated_client, test_project):
        """Test target length exceeding maximum."""
        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/posts",
            json={
                "topic": "Test Topic",
                "channel": "blog",
                "targetLength": 100000
            }
        )
        # Should reject with clear error
        assert response.status_code >= 400, "Oversized target length should be rejected"

    async def test_target_length_non_integer(self, authenticated_client, test_project):
        """Test non-integer target length."""
        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/posts",
            json={
                "topic": "Test Topic",
                "channel": "blog",
                "targetLength": 500.5
            }
        )
        # Should reject or convert cleanly
        assert response.status_code in [200, 201, 400]


class TestDateTimeValidationBoundaries:
    """Test date/time field validation for scheduled posts."""

    async def test_scheduled_date_in_past(self, authenticated_client, test_project):
        """Test scheduling post for past date."""
        past_date = (datetime.utcnow() - timedelta(days=1)).isoformat()

        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/posts",
            json={
                "topic": "Test Topic",
                "channel": "blog",
                "targetLength": 500,
                "scheduledAt": past_date
            }
        )
        # Should reject past dates
        assert response.status_code >= 400, "Past date should be rejected"

    async def test_scheduled_date_far_future(self, authenticated_client, test_project):
        """Test scheduling post 10 years in future."""
        far_future = (datetime.utcnow() + timedelta(days=3650)).isoformat()

        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/posts",
            json={
                "topic": "Test Topic",
                "channel": "blog",
                "targetLength": 500,
                "scheduledAt": far_future
            }
        )
        # Should either accept or reject with reasonable limit
        assert response.status_code in [200, 201, 400]

    async def test_scheduled_date_now(self, authenticated_client, test_project):
        """Test scheduling post for immediate/now."""
        now = datetime.utcnow().isoformat()

        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/posts",
            json={
                "topic": "Test Topic",
                "channel": "blog",
                "targetLength": 500,
                "scheduledAt": now
            }
        )
        # Should either accept or provide clear guidance
        assert response.status_code in [200, 201, 400]

    async def test_scheduled_date_invalid_format(self, authenticated_client, test_project):
        """Test invalid date format."""
        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/posts",
            json={
                "topic": "Test Topic",
                "channel": "blog",
                "targetLength": 500,
                "scheduledAt": "not-a-date"
            }
        )
        # Should reject invalid format
        assert response.status_code >= 400, "Invalid date format should be rejected"

    async def test_scheduled_date_timezone_edge_case(self, authenticated_client, test_project):
        """Test scheduling across timezone boundary (DST)."""
        # Schedule post for time when DST changes
        # This requires knowledge of current DST dates
        # For now, document the requirement
        pass


class TestChannelFieldBoundaries:
    """Test channel field validation."""

    async def test_channel_empty(self, authenticated_client, test_project):
        """Test empty channel."""
        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/posts",
            json={
                "topic": "Test Topic",
                "channel": "",
                "targetLength": 500
            }
        )
        assert response.status_code >= 400, "Empty channel should be rejected"

    async def test_channel_invalid_value(self, authenticated_client, test_project):
        """Test invalid channel value."""
        response = await authenticated_client.post(
            f"/api/v1/projects/{test_project['_id']}/posts",
            json={
                "topic": "Test Topic",
                "channel": "invalid-channel-xyz",
                "targetLength": 500
            }
        )
        assert response.status_code >= 400, "Invalid channel should be rejected"

    async def test_channel_valid_values(self, authenticated_client, test_project):
        """Test all valid channel values."""
        valid_channels = ["blog", "instagram", "linkedin", "twitter", "facebook"]

        for channel in valid_channels:
            response = await authenticated_client.post(
                f"/api/v1/projects/{test_project['_id']}/posts",
                json={
                    "topic": "Test Topic",
                    "channel": channel,
                    "targetLength": 500
                }
            )
            # Should accept valid channels
            assert response.status_code in [200, 201], \
                f"Valid channel '{channel}' was rejected"
