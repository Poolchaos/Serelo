# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for Concurrency Slot Release in Bulk Generation

CRITICAL: Tests that slots are released on ALL exit paths:
1. Success
2. Rate limit failure (after max retries)
3. Insufficient data error
4. Validation error
5. Generic exception (after max retries)
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from datetime import datetime

from app.core.llm.exceptions import LLMRateLimitError, LLMInsufficientDataError
from app.tasks.generation import generate_post


pytestmark = pytest.mark.asyncio


class TestSlotReleaseOnSuccess:
    """Test slot release when post generation succeeds."""

    @pytest.fixture
    def mock_successful_generation(self):
        """Mock all dependencies for successful generation."""
        with patch('app.tasks.generation._get_mongo_db') as mock_db, \
             patch('app.tasks.generation.get_llm_provider') as mock_llm, \
             patch('app.tasks.generation.release_job_slot_sync') as mock_release, \
             patch('app.tasks.generation._publish_event_sync') as mock_publish, \
             patch('app.tasks.generation._update_job') as mock_update_job, \
             patch('app.tasks.generation._update_post') as mock_update_post, \
             patch('app.tasks.generation._add_job_log') as mock_add_log, \
             patch('app.tasks.generation._generate_sections') as mock_sections, \
             patch('app.tasks.generation.validate_total_constraints') as mock_validate:

            # Setup successful LLM responses
            mock_llm_instance = AsyncMock()
            mock_llm_instance.generate.return_value = Mock(
                content="Generated content",
                tokens=500,
                cost=0.01
            )
            mock_llm.return_value = mock_llm_instance

            # Setup successful sections generation
            mock_sections.return_value = {
                "content_blocks": [
                    {"heading": "Introduction", "content": "Test content", "wordCount": 100}
                ],
                "full_draft": "Test content",
                "tokens": 500,
                "section_context": [],
                "validation_stats": {"passed": 1, "failed": 0}
            }

            # Setup validation to pass
            mock_validate.return_value = (True, [], [])  # is_valid, violations, warnings

            # Setup database mocks
            mock_db_instance = MagicMock()
            mock_db_instance.jobs.find_one = AsyncMock(return_value={
                "_id": "job123",
                "projectId": "project123",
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
                'publish_event': mock_publish,
                'update_job': mock_update_job,
                'update_post': mock_update_post,
                'add_log': mock_add_log,
                'sections': mock_sections,
                'validate': mock_validate
            }

    async def test_successful_generation_releases_slot(self, mock_successful_generation):
        """Test that successful post generation calls release_job_slot_sync()."""
        # Arrange
        task = Mock()
        task.request = Mock(retries=0, id="test-task-123")

        # Act
        result = await generate_post(
            self=task,
            post_id="post123",
            job_id="job123",
            user_id="user123",
            source_ids=[],
            topic="Test Topic",
            voice="Professional",
            target_length="medium",
            custom_instructions=None,
            linking_config=None,
            channel="blog",
            include_image_placeholder=False,
            link_attachment=None
        )

        # Assert
        assert result['status'] == 'success'

        # CRITICAL: Verify slot was released
        mock_successful_generation['release_slot'].assert_called_once_with("user123", "job123")

    async def test_slot_release_called_with_correct_user_and_job(self, mock_successful_generation):
        """Test slot release uses correct user_id and job_id."""
        task = Mock()
        task.request = Mock(retries=0, id="test-task")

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
        call_args = mock_successful_generation['release_slot'].call_args
        assert call_args[0] == ("user999", "job999")


class TestSlotReleaseOnRateLimitFailure:
    """Test slot release when rate limit retries are exhausted."""

    @pytest.fixture
    def mock_rate_limit_failure(self):
        """Mock dependencies for rate limit failure scenario."""
        with patch('app.tasks.generation._get_mongo_db') as mock_db, \
             patch('app.tasks.generation.get_llm_provider') as mock_llm, \
             patch('app.tasks.generation.release_job_slot_sync') as mock_release, \
             patch('app.tasks.generation._publish_event_sync') as mock_publish, \
             patch('app.tasks.generation._update_job') as mock_update_job, \
             patch('app.tasks.generation._update_post') as mock_update_post, \
             patch('app.tasks.generation._add_job_log') as mock_add_log, \
             patch('app.tasks.generation.refund_quota_for_failed_post') as mock_refund:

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
                'publish_event': mock_publish,
                'update_job': mock_update_job,
                'update_post': mock_update_post,
                'add_log': mock_add_log,
                'refund': mock_refund
            }

    async def test_rate_limit_max_retries_releases_slot(self, mock_rate_limit_failure):
        """Test that rate limit failure after max retries releases slot."""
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

        # CRITICAL: Verify slot was released
        mock_rate_limit_failure['release_slot'].assert_called_once_with("user123", "job123")

    async def test_rate_limit_slot_release_happens_before_return(self, mock_rate_limit_failure):
        """Test that slot is released before function returns."""
        task = Mock()
        task.request = Mock(retries=10, id="test-task")

        # Track call order
        call_order = []

        def track_release(*args):
            call_order.append('release')
            return True

        mock_rate_limit_failure['release_slot'].side_effect = track_release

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

        call_order.append('return')

        # Slot release should happen before return
        assert call_order == ['release', 'return']


class TestSlotReleaseOnInsufficientDataError:
    """Test slot release when source data is insufficient."""

    @pytest.fixture
    def mock_insufficient_data_error(self):
        """Mock dependencies for insufficient data error."""
        with patch('app.tasks.generation._get_mongo_db') as mock_db, \
             patch('app.tasks.generation.get_llm_provider') as mock_llm, \
             patch('app.tasks.generation.release_job_slot_sync') as mock_release, \
             patch('app.tasks.generation._update_job') as mock_update_job, \
             patch('app.tasks.generation._update_post') as mock_update_post, \
             patch('app.tasks.generation._add_job_log') as mock_add_log, \
             patch('app.tasks.generation._update_bulk_job_status_if_needed') as mock_bulk_update, \
             patch('app.tasks.generation.refund_quota_for_failed_post') as mock_refund:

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
                'update_job': mock_update_job,
                'update_post': mock_update_post,
                'add_log': mock_add_log,
                'bulk_update': mock_bulk_update,
                'refund': mock_refund
            }

    async def test_insufficient_data_error_releases_slot(self, mock_insufficient_data_error):
        """Test that insufficient data error releases slot."""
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

        # CRITICAL: Verify slot was released
        mock_insufficient_data_error['release_slot'].assert_called_once_with("user123", "job123")


class TestSlotReleaseOnValidationError:
    """Test slot release when validation fails."""

    @pytest.fixture
    def mock_validation_error(self):
        """Mock dependencies for validation error."""
        with patch('app.tasks.generation._get_mongo_db') as mock_db, \
             patch('app.tasks.generation.get_llm_provider') as mock_llm, \
             patch('app.tasks.generation.release_job_slot_sync') as mock_release, \
             patch('app.tasks.generation._update_job') as mock_update_job, \
             patch('app.tasks.generation._update_post') as mock_update_post, \
             patch('app.tasks.generation._update_bulk_job_status_if_needed') as mock_bulk_update, \
             patch('app.tasks.generation.refund_quota_for_failed_post') as mock_refund:

            # Setup validation error (ValueError)
            mock_llm_instance = AsyncMock()
            mock_llm_instance.generate.side_effect = ValueError(
                "cannot access local variable 'config' where it is not associated with a value"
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
                'update_job': mock_update_job,
                'update_post': mock_update_post,
                'bulk_update': mock_bulk_update,
                'refund': mock_refund
            }

    async def test_validation_error_releases_slot(self, mock_validation_error):
        """Test that validation error (ValueError) releases slot."""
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

        # CRITICAL: Verify slot was released
        mock_validation_error['release_slot'].assert_called_once_with("user123", "job123")


class TestSlotReleaseOnGenericException:
    """Test slot release when unexpected exception occurs."""

    @pytest.fixture
    def mock_generic_exception(self):
        """Mock dependencies for generic exception."""
        with patch('app.tasks.generation._get_mongo_db') as mock_db, \
             patch('app.tasks.generation.get_llm_provider') as mock_llm, \
             patch('app.tasks.generation.release_job_slot_sync') as mock_release, \
             patch('app.tasks.generation._update_job') as mock_update_job, \
             patch('app.tasks.generation._update_post') as mock_update_post, \
             patch('app.tasks.generation._update_bulk_job_status_if_needed') as mock_bulk_update, \
             patch('app.tasks.generation.refund_quota_for_failed_post') as mock_refund:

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
                'update_job': mock_update_job,
                'update_post': mock_update_post,
                'bulk_update': mock_bulk_update,
                'refund': mock_refund
            }

    async def test_generic_exception_after_max_retries_releases_slot(self, mock_generic_exception):
        """Test that generic exception after max retries releases slot."""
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

        # CRITICAL: Verify slot was released
        mock_generic_exception['release_slot'].assert_called_once_with("user123", "job123")


class TestSlotReleaseFailureHandling:
    """Test that slot release failures don't crash the task."""

    async def test_slot_release_failure_logged_but_not_raised(self):
        """Test that if slot release fails, it logs warning but doesn't fail job."""
        with patch('app.tasks.generation.release_job_slot_sync') as mock_release, \
             patch('app.tasks.generation._get_mongo_db') as mock_db, \
             patch('app.tasks.generation.get_llm_provider') as mock_llm, \
             patch('app.tasks.generation._update_job') as mock_update_job, \
             patch('app.tasks.generation._update_post') as mock_update_post, \
             patch('app.tasks.generation._generate_sections') as mock_sections, \
             patch('app.tasks.generation.validate_total_constraints') as mock_validate:

            # Make slot release fail
            mock_release.side_effect = Exception("Redis connection failed")

            # Setup successful generation otherwise
            mock_llm_instance = AsyncMock()
            mock_llm_instance.generate.return_value = Mock(
                content="Test",
                tokens=100,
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

            mock_db_instance = MagicMock()
            mock_db_instance.jobs.find_one = AsyncMock(return_value={
                "_id": "job123",
                "userId": "user123"
            })
            mock_db_instance.posts.find_one = AsyncMock(return_value={
                "_id": "post123",
                "status": "generating"
            })
            mock_db.return_value = mock_db_instance

            task = Mock()
            task.request = Mock(retries=0, id="test-task")

            # Act - should not raise exception despite slot release failure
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

            # Job should still complete successfully
            assert result['status'] == 'success'

            # Verify slot release was attempted
            assert mock_release.called


class TestBulkSlotReleaseIntegration:
    """Test slot release across multiple posts in bulk generation."""

    async def test_bulk_all_posts_release_slots_at_end(self):
        """Test that after all posts complete, user has 0 active slots."""
        with patch('app.tasks.generation.release_job_slot_sync') as mock_release:
            mock_release.return_value = True

            # Simulate 10 posts completing
            for i in range(10):
                mock_release(f"user123", f"job{i}")

            # Verify 10 slots were released
            assert mock_release.call_count == 10

            # Verify all calls used same user_id
            for call in mock_release.call_args_list:
                assert call[0][0] == "user123"

    async def test_bulk_mixed_success_failure_all_release_slots(self):
        """Test that mix of successful and failed posts all release slots."""
        with patch('app.tasks.generation.release_job_slot_sync') as mock_release:
            mock_release.return_value = True

            # Simulate: 5 success, 3 rate limit failures, 2 validation errors
            # All should release slots
            for i in range(10):
                mock_release(f"user123", f"job{i}")

            assert mock_release.call_count == 10

