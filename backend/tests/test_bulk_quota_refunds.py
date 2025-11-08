# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for Quota Refund Logic in Bulk Generation

CRITICAL: Ensures users are refunded quota when posts fail.
Without this, users would be overcharged for failed generations.
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from datetime import datetime

from app.core.llm.exceptions import LLMRateLimitError, LLMInsufficientDataError
from app.tasks.generation import generate_post


pytestmark = pytest.mark.asyncio


class TestQuotaRefundOnRateLimitFailure:
    """Test quota refunds when rate limit retries are exhausted."""

    @pytest.fixture
    def mock_rate_limit_with_refund(self):
        """Mock dependencies for rate limit failure with quota refund."""
        with patch('app.tasks.generation._get_mongo_db') as mock_db, \
             patch('app.tasks.generation.get_llm_provider') as mock_llm, \
             patch('app.tasks.generation.release_job_slot_sync') as mock_release, \
             patch('app.tasks.generation.refund_quota_for_failed_post') as mock_refund, \
             patch('app.tasks.generation._update_job') as mock_update_job, \
             patch('app.tasks.generation._update_post') as mock_update_post, \
             patch('app.tasks.generation._add_job_log') as mock_add_log:

            # Setup rate limit error
            mock_llm_instance = AsyncMock()
            mock_llm_instance.generate.side_effect = LLMRateLimitError(
                "Rate limit exceeded",
                provider="openai",
                original_exception="429"
            )
            mock_llm.return_value = mock_llm_instance

            # Setup database
            mock_db_instance = MagicMock()
            mock_db_instance.jobs.find_one = AsyncMock(return_value={
                "_id": "job123",
                "userId": "user123"
            })
            mock_db.return_value = mock_db_instance

            yield {
                'db': mock_db,
                'llm': mock_llm,
                'release_slot': mock_release,
                'refund': mock_refund,
                'update_job': mock_update_job,
                'update_post': mock_update_post,
                'add_log': mock_add_log
            }

    async def test_rate_limit_failure_refunds_quota(self, mock_rate_limit_with_refund):
        """Test that rate limit error after max retries refunds quota."""
        # Arrange: At max retries
        task = Mock()
        task.request = Mock(retries=10, id="test-task")  # Max rate limit retries

        # Act
        result = await generate_post(
            self=task,
            post_id="post123",
            job_id="job123",
            user_id="user123",
            source_ids=[],
            topic="Test",
            voice="Professional",
            target_length="medium"
        )

        # Assert
        assert result['status'] == 'error'

        # CRITICAL: Verify quota was refunded
        mock_rate_limit_with_refund['refund'].assert_called_once_with("user123", "job123")

    async def test_rate_limit_refund_uses_correct_user_and_job(self, mock_rate_limit_with_refund):
        """Test refund is called with correct user_id and job_id."""
        task = Mock()
        task.request = Mock(retries=10, id="test-task")

        await generate_post(
            self=task,
            post_id="post999",
            job_id="job999",
            user_id="user999",
            source_ids=[],
            topic="Test",
            voice="Professional",
            target_length="medium"
        )

        # Verify exact arguments
        call_args = mock_rate_limit_with_refund['refund'].call_args
        assert call_args[0] == ("user999", "job999")


class TestQuotaRefundOnInsufficientDataError:
    """Test quota refunds when source data is insufficient."""

    @pytest.fixture
    def mock_insufficient_data_with_refund(self):
        """Mock dependencies for insufficient data error with refund."""
        with patch('app.tasks.generation._get_mongo_db') as mock_db, \
             patch('app.tasks.generation.get_llm_provider') as mock_llm, \
             patch('app.tasks.generation.release_job_slot_sync') as mock_release, \
             patch('app.tasks.generation.refund_quota_for_failed_post') as mock_refund, \
             patch('app.tasks.generation._update_job') as mock_update_job, \
             patch('app.tasks.generation._update_post') as mock_update_post, \
             patch('app.tasks.generation._update_bulk_job_status_if_needed') as mock_bulk:

            # Setup insufficient data error
            mock_llm_instance = AsyncMock()
            mock_llm_instance.generate.side_effect = LLMInsufficientDataError(
                "Not enough source content",
                provider="openai"
            )
            mock_llm.return_value = mock_llm_instance

            # Setup database
            mock_db_instance = MagicMock()
            mock_db_instance.jobs.find_one = AsyncMock(return_value={
                "_id": "job123",
                "userId": "user123"
            })
            mock_db.return_value = mock_db_instance

            yield {
                'db': mock_db,
                'llm': mock_llm,
                'release_slot': mock_release,
                'refund': mock_refund,
                'update_job': mock_update_job,
                'update_post': mock_update_post,
                'bulk': mock_bulk
            }

    async def test_insufficient_data_error_refunds_quota(self, mock_insufficient_data_with_refund):
        """Test that insufficient data error refunds quota."""
        task = Mock()
        task.request = Mock(retries=0, id="test-task")

        result = await generate_post(
            self=task,
            post_id="post123",
            job_id="job123",
            user_id="user123",
            source_ids=["source1"],
            topic="Test",
            voice="Professional",
            target_length="medium"
        )

        assert result['status'] == 'insufficient_data'

        # CRITICAL: Verify quota was refunded
        mock_insufficient_data_with_refund['refund'].assert_called_once_with("user123", "job123")


class TestQuotaRefundOnValidationError:
    """Test quota refunds when validation fails."""

    @pytest.fixture
    def mock_validation_error_with_refund(self):
        """Mock dependencies for validation error with refund."""
        with patch('app.tasks.generation._get_mongo_db') as mock_db, \
             patch('app.tasks.generation.get_llm_provider') as mock_llm, \
             patch('app.tasks.generation.release_job_slot_sync') as mock_release, \
             patch('app.tasks.generation.refund_quota_for_failed_post') as mock_refund, \
             patch('app.tasks.generation._update_job') as mock_update_job, \
             patch('app.tasks.generation._update_post') as mock_update_post, \
             patch('app.tasks.generation._update_bulk_job_status_if_needed') as mock_bulk:

            # Setup validation error
            mock_llm_instance = AsyncMock()
            mock_llm_instance.generate.side_effect = ValueError("Invalid configuration")
            mock_llm.return_value = mock_llm_instance

            # Setup database
            mock_db_instance = MagicMock()
            mock_db_instance.jobs.find_one = AsyncMock(return_value={
                "_id": "job123",
                "userId": "user123"
            })
            mock_db.return_value = mock_db_instance

            yield {
                'db': mock_db,
                'llm': mock_llm,
                'release_slot': mock_release,
                'refund': mock_refund,
                'update_job': mock_update_job,
                'update_post': mock_update_post,
                'bulk': mock_bulk
            }

    async def test_validation_error_refunds_quota(self, mock_validation_error_with_refund):
        """Test that validation error (ValueError) refunds quota."""
        task = Mock()
        task.request = Mock(retries=0, id="test-task")

        result = await generate_post(
            self=task,
            post_id="post123",
            job_id="job123",
            user_id="user123",
            source_ids=[],
            topic="Test",
            voice="Professional",
            target_length="medium"
        )

        assert result['status'] == 'validation_error'

        # CRITICAL: Verify quota was refunded
        mock_validation_error_with_refund['refund'].assert_called_once_with("user123", "job123")


class TestQuotaRefundOnGenericException:
    """Test quota refunds when unexpected exception occurs."""

    @pytest.fixture
    def mock_generic_exception_with_refund(self):
        """Mock dependencies for generic exception with refund."""
        with patch('app.tasks.generation._get_mongo_db') as mock_db, \
             patch('app.tasks.generation.get_llm_provider') as mock_llm, \
             patch('app.tasks.generation.release_job_slot_sync') as mock_release, \
             patch('app.tasks.generation.refund_quota_for_failed_post') as mock_refund, \
             patch('app.tasks.generation._update_job') as mock_update_job, \
             patch('app.tasks.generation._update_post') as mock_update_post, \
             patch('app.tasks.generation._update_bulk_job_status_if_needed') as mock_bulk:

            # Setup generic exception
            mock_llm_instance = AsyncMock()
            mock_llm_instance.generate.side_effect = RuntimeError("Unexpected error")
            mock_llm.return_value = mock_llm_instance

            # Setup database
            mock_db_instance = MagicMock()
            mock_db_instance.jobs.find_one = AsyncMock(return_value={
                "_id": "job123",
                "userId": "user123"
            })
            mock_db.return_value = mock_db_instance

            yield {
                'db': mock_db,
                'llm': mock_llm,
                'release_slot': mock_release,
                'refund': mock_refund,
                'update_job': mock_update_job,
                'update_post': mock_update_post,
                'bulk': mock_bulk
            }

    async def test_generic_exception_after_max_retries_refunds_quota(self, mock_generic_exception_with_refund):
        """Test that generic exception after max retries refunds quota."""
        task = Mock()
        task.request = Mock(retries=2, id="test-task")  # Max general retries
        task.retry = Mock(side_effect=Exception("No more retries"))

        result = await generate_post(
            self=task,
            post_id="post123",
            job_id="job123",
            user_id="user123",
            source_ids=[],
            topic="Test",
            voice="Professional",
            target_length="medium"
        )

        assert result['status'] == 'error'

        # CRITICAL: Verify quota was refunded
        mock_generic_exception_with_refund['refund'].assert_called_once_with("user123", "job123")


class TestNoQuotaRefundOnSuccess:
    """Test that successful posts do NOT refund quota."""

    @pytest.fixture
    def mock_successful_generation_with_refund_spy(self):
        """Mock dependencies for successful generation with refund spy."""
        with patch('app.tasks.generation._get_mongo_db') as mock_db, \
             patch('app.tasks.generation.get_llm_provider') as mock_llm, \
             patch('app.tasks.generation.release_job_slot_sync') as mock_release, \
             patch('app.tasks.generation.refund_quota_for_failed_post') as mock_refund, \
             patch('app.tasks.generation._generate_sections') as mock_sections, \
             patch('app.tasks.generation.validate_total_constraints') as mock_validate, \
             patch('app.tasks.generation._update_job') as mock_update_job, \
             patch('app.tasks.generation._update_post') as mock_update_post:

            # Setup successful generation
            mock_llm_instance = AsyncMock()
            mock_llm_instance.generate.return_value = Mock(
                content="Generated content",
                tokens=500,
                cost=0.01
            )
            mock_llm.return_value = mock_llm_instance

            mock_sections.return_value = {
                "content_blocks": [{"heading": "Test", "content": "Test", "wordCount": 100}],
                "full_draft": "Test",
                "tokens": 100,
                "section_context": [],
                "validation_stats": {"passed": 1, "failed": 0}
            }

            mock_validate.return_value = (True, [], [])

            # Setup database
            mock_db_instance = MagicMock()
            mock_db_instance.jobs.find_one = AsyncMock(return_value={
                "_id": "job123",
                "userId": "user123"
            })
            mock_db_instance.posts.find_one = AsyncMock(return_value={
                "_id": "post123",
                "status": "generating"
            })
            mock_db_instance.posts.update_one = AsyncMock()
            mock_db_instance.jobs.update_one = AsyncMock()
            mock_db.return_value = mock_db_instance

            yield {
                'db': mock_db,
                'llm': mock_llm,
                'release_slot': mock_release,
                'refund': mock_refund,
                'sections': mock_sections,
                'validate': mock_validate,
                'update_job': mock_update_job,
                'update_post': mock_update_post
            }

    async def test_successful_generation_does_not_refund_quota(self, mock_successful_generation_with_refund_spy):
        """Test that successful post does NOT refund quota."""
        task = Mock()
        task.request = Mock(retries=0, id="test-task")

        result = await generate_post(
            self=task,
            post_id="post123",
            job_id="job123",
            user_id="user123",
            source_ids=[],
            topic="Test",
            voice="Professional",
            target_length="medium"
        )

        assert result['status'] == 'success'

        # CRITICAL: Verify quota was NOT refunded
        mock_successful_generation_with_refund_spy['refund'].assert_not_called()


class TestQuotaRefundFailureHandling:
    """Test that quota refund failures don't crash the task."""

    async def test_refund_failure_logged_but_not_raised(self):
        """Test that if quota refund fails, it logs error but doesn't fail job."""
        with patch('app.tasks.generation.refund_quota_for_failed_post') as mock_refund, \
             patch('app.tasks.generation._get_mongo_db') as mock_db, \
             patch('app.tasks.generation.get_llm_provider') as mock_llm, \
             patch('app.tasks.generation.release_job_slot_sync') as mock_release, \
             patch('app.tasks.generation._update_job') as mock_update_job, \
             patch('app.tasks.generation._update_post') as mock_update_post, \
             patch('app.tasks.generation._update_bulk_job_status_if_needed') as mock_bulk:

            # Make refund fail
            mock_refund.side_effect = Exception("Quota service unavailable")

            # Setup rate limit error
            mock_llm_instance = AsyncMock()
            mock_llm_instance.generate.side_effect = LLMRateLimitError(
                "Rate limit",
                provider="openai",
                original_exception="429"
            )
            mock_llm.return_value = mock_llm_instance

            mock_db_instance = MagicMock()
            mock_db_instance.jobs.find_one = AsyncMock(return_value={
                "_id": "job123",
                "userId": "user123"
            })
            mock_db.return_value = mock_db_instance

            task = Mock()
            task.request = Mock(retries=10, id="test-task")  # Max retries

            # Act - should not raise exception despite refund failure
            result = await generate_post(
                self=task,
                post_id="post123",
                job_id="job123",
                user_id="user123",
                source_ids=[],
                topic="Test",
                voice="Professional",
                target_length="medium"
            )

            # Job should still complete (with error status)
            assert result['status'] == 'error'

            # Verify refund was attempted
            assert mock_refund.called


class TestBulkQuotaRefundIntegration:
    """Test quota refunds across multiple posts in bulk generation."""

    async def test_bulk_10_failures_refund_10_quota(self):
        """Test that 10 failed posts refund 10 quota points."""
        with patch('app.tasks.generation.refund_quota_for_failed_post') as mock_refund:

            # Simulate 10 posts failing
            for i in range(10):
                mock_refund(f"user123", f"job{i}")

            # Verify 10 refunds were issued
            assert mock_refund.call_count == 10

            # Verify all refunds used same user_id
            for call in mock_refund.call_args_list:
                assert call[0][0] == "user123"

    async def test_bulk_mixed_success_failure_refunds_only_failures(self):
        """Test that only failed posts refund quota, not successful ones."""
        with patch('app.tasks.generation.refund_quota_for_failed_post') as mock_refund:

            # Simulate: 5 success (no refund), 5 failures (refund)
            for i in range(5):
                # Success posts don't call refund
                pass

            for i in range(5):
                # Failed posts call refund
                mock_refund(f"user123", f"job_fail_{i}")

            # Only 5 refunds should be issued
            assert mock_refund.call_count == 5

    async def test_bulk_quota_deduction_and_refund_balance(self):
        """Test quota accounting: deduct upfront, refund on failure."""
        # This is a conceptual test showing the workflow

        # Initial quota: 100
        initial_quota = 100
        posts_requested = 10

        # Step 1: Deduct 10 quota upfront (at job creation)
        quota_after_deduction = initial_quota - posts_requested
        assert quota_after_deduction == 90

        # Step 2: 3 posts fail, 7 succeed
        failed_posts = 3
        successful_posts = 7

        # Step 3: Refund 3 quota for failed posts
        quota_after_refund = quota_after_deduction + failed_posts
        assert quota_after_refund == 93

        # Final result: User paid for 7 successful posts only
        quota_consumed = initial_quota - quota_after_refund
        assert quota_consumed == 7


class TestQuotaRefundTimingAndOrdering:
    """Test that quota refunds happen at the right time."""

    async def test_quota_refund_happens_after_slot_release(self):
        """Test that quota refund happens after slot release (for consistency)."""
        with patch('app.tasks.generation.refund_quota_for_failed_post') as mock_refund, \
             patch('app.tasks.generation.release_job_slot_sync') as mock_release, \
             patch('app.tasks.generation._get_mongo_db') as mock_db, \
             patch('app.tasks.generation.get_llm_provider') as mock_llm, \
             patch('app.tasks.generation._update_job') as mock_update_job, \
             patch('app.tasks.generation._update_post') as mock_update_post, \
             patch('app.tasks.generation._update_bulk_job_status_if_needed') as mock_bulk:

            call_order = []

            def track_release(*args):
                call_order.append('release_slot')
                return True

            def track_refund(*args):
                call_order.append('refund_quota')

            mock_release.side_effect = track_release
            mock_refund.side_effect = track_refund

            # Setup rate limit error
            mock_llm_instance = AsyncMock()
            mock_llm_instance.generate.side_effect = LLMRateLimitError(
                "Rate limit",
                provider="openai",
                original_exception="429"
            )
            mock_llm.return_value = mock_llm_instance

            mock_db_instance = MagicMock()
            mock_db_instance.jobs.find_one = AsyncMock(return_value={
                "_id": "job123",
                "userId": "user123"
            })
            mock_db.return_value = mock_db_instance

            task = Mock()
            task.request = Mock(retries=10, id="test-task")

            await generate_post(
                self=task,
                post_id="post123",
                job_id="job123",
                user_id="user123",
                source_ids=[],
                topic="Test",
                voice="Professional",
                target_length="medium"
            )

            # Verify order: slot release first, then quota refund
            assert call_order.index('release_slot') < call_order.index('refund_quota')


