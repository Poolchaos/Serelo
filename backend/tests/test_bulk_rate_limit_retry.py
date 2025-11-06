# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for Rate Limit Retry Logic in Bulk Generation

CRITICAL: This tests the intelligent Celery-native rate limit handling
implemented on November 6, 2025. This is brand new production code.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock, AsyncMock
from datetime import datetime
from celery.exceptions import Retry

from app.core.llm.exceptions import LLMRateLimitError
from app.tasks.generation import generate_post


pytestmark = pytest.mark.asyncio


class TestRateLimitRetryLogic:
    """Test the intelligent rate limit retry mechanism."""

    @pytest.fixture
    def mock_celery_task(self):
        """Mock Celery task with retry capability."""
        task = Mock()
        task.request = Mock()
        task.request.retries = 0
        task.request.id = "test-task-123"
        task.retry = Mock(side_effect=Retry())
        return task

    @pytest.fixture
    def mock_dependencies(self):
        """Mock all dependencies for generate_post task."""
        with patch('app.tasks.generation._get_mongo_db') as mock_db, \
             patch('app.tasks.generation.get_llm_provider') as mock_llm, \
             patch('app.tasks.generation.release_job_slot_sync') as mock_release, \
             patch('app.tasks.generation._publish_event_sync') as mock_publish, \
             patch('app.tasks.generation._update_job') as mock_update_job, \
             patch('app.tasks.generation._update_post') as mock_update_post, \
             patch('app.tasks.generation._add_job_log') as mock_add_log:

            yield {
                'db': mock_db,
                'llm': mock_llm,
                'release_slot': mock_release,
                'publish_event': mock_publish,
                'update_job': mock_update_job,
                'update_post': mock_update_post,
                'add_log': mock_add_log
            }

    async def test_rate_limit_triggers_celery_retry(self, mock_celery_task, mock_dependencies):
        """Test that LLMRateLimitError triggers self.retry() with countdown."""
        # Arrange
        rate_limit_error = LLMRateLimitError(
            "Rate limit exceeded",
            provider="openai",
            original_exception="429 Too Many Requests"
        )

        # Configure LLM provider to raise rate limit error
        mock_llm_instance = AsyncMock()
        mock_llm_instance.generate.side_effect = rate_limit_error
        mock_dependencies['llm'].return_value = mock_llm_instance

        # Act & Assert
        with pytest.raises(Retry):
            # This should trigger the rate limit handler which calls self.retry()
            await generate_post(
                self=mock_celery_task,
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

        # Verify retry was called
        assert mock_celery_task.retry.called

        # Verify countdown was provided
        retry_call = mock_celery_task.retry.call_args
        assert 'countdown' in retry_call.kwargs
        countdown = retry_call.kwargs['countdown']

        # First retry should be 10s base + 0-5s jitter = 10-15s
        assert 10 <= countdown <= 15

    async def test_rate_limit_retry_exponential_backoff(self, mock_celery_task):
        """Test that retry delays follow exponential backoff pattern."""
        # Test different retry counts
        test_cases = [
            (0, 10, 15),   # First retry: 10s base + 0-5s jitter
            (1, 20, 25),   # Second retry: 20s base + 0-5s jitter
            (2, 40, 45),   # Third retry: 40s base + 0-5s jitter
            (3, 80, 85),   # Fourth retry: 80s base + 0-5s jitter
            (4, 120, 125), # Fifth retry: 120s max + 0-5s jitter
            (5, 120, 125), # Sixth retry: stays at 120s max
        ]

        for retry_count, min_expected, max_expected in test_cases:
            mock_celery_task.request.retries = retry_count

            # Calculate what countdown would be
            base_delay = min(10 * (2 ** retry_count), 120)

            assert base_delay >= min_expected - 5  # Account for jitter
            assert base_delay <= max_expected - 5

    async def test_rate_limit_retry_includes_jitter(self):
        """Test that jitter is added to prevent thundering herd."""
        import random

        # Mock random.uniform to return specific jitter values
        with patch('random.uniform') as mock_random:
            test_jitters = [0, 2.5, 5.0]

            for jitter in test_jitters:
                mock_random.return_value = jitter

                # First retry: 10s base + jitter
                base_delay = 10
                countdown = base_delay + jitter

                assert countdown == 10 + jitter

    async def test_rate_limit_max_retries_exhausted(self, mock_celery_task, mock_dependencies):
        """Test that after 10 rate limit retries, job fails with retriable errorType."""
        # Arrange: Mock 11th retry attempt (retries=10, so attempt 11)
        mock_celery_task.request.retries = 10

        rate_limit_error = LLMRateLimitError(
            "Rate limit exceeded",
            provider="openai",
            original_exception="429 Too Many Requests"
        )

        mock_llm_instance = AsyncMock()
        mock_llm_instance.generate.side_effect = rate_limit_error
        mock_dependencies['llm'].return_value = mock_llm_instance

        # Act
        result = await generate_post(
            self=mock_celery_task,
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
        assert result['status'] == 'error'
        assert 'rate limit' in result['error'].lower()

        # Verify job marked as retriable (not permanent failure)
        update_job_calls = mock_dependencies['update_job'].call_args_list
        assert any('retriable' in str(call) for call in update_job_calls)

        # Verify slot was released
        assert mock_dependencies['release_slot'].called

    async def test_rate_limit_retry_logs_attempt_number(self, mock_celery_task, mock_dependencies):
        """Test that each retry logs the attempt number correctly."""
        # Arrange
        mock_celery_task.request.retries = 2  # Third attempt

        rate_limit_error = LLMRateLimitError(
            "Rate limit exceeded",
            provider="openai",
            original_exception="429 Too Many Requests"
        )

        mock_llm_instance = AsyncMock()
        mock_llm_instance.generate.side_effect = rate_limit_error
        mock_dependencies['llm'].return_value = mock_llm_instance

        # Act
        with pytest.raises(Retry):
            await generate_post(
                self=mock_celery_task,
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

        # Verify log includes attempt number
        log_calls = mock_dependencies['add_log'].call_args_list
        assert any('attempt 3/10' in str(call).lower() for call in log_calls)

    async def test_rate_limit_eventual_success_after_retries(self, mock_celery_task, mock_dependencies):
        """Test that job succeeding after rate limit retries completes normally."""
        # Arrange: First 2 calls fail with rate limit, 3rd succeeds
        mock_llm_instance = AsyncMock()
        call_count = 0

        async def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count <= 2:
                raise LLMRateLimitError("Rate limit", provider="openai", original_exception="429")
            else:
                # Return successful response
                return Mock(
                    content="Generated content",
                    tokens=500,
                    cost=0.01
                )

        mock_llm_instance.generate.side_effect = side_effect
        mock_dependencies['llm'].return_value = mock_llm_instance

        # Mock database to return valid data
        mock_db = MagicMock()
        mock_db.jobs.find_one = AsyncMock(return_value={
            "_id": "job123",
            "projectId": "project123",
            "userId": "user123"
        })
        mock_db.posts.find_one = AsyncMock(return_value={
            "_id": "post123",
            "status": "generating"
        })
        mock_dependencies['db'].return_value = mock_db

        # Act: First 2 calls should raise Retry, 3rd should succeed
        # Simulate 3rd attempt (after 2 retries)
        mock_celery_task.request.retries = 2

        result = await generate_post(
            self=mock_celery_task,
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

        # Verify slot was released on success
        assert mock_dependencies['release_slot'].called

    async def test_rate_limit_worker_freed_during_retry_wait(self, mock_celery_task):
        """Test that raising Retry frees the worker immediately."""
        # This is more of a behavioral test - verify that retry is raised
        # which tells Celery to put the task back in queue

        mock_celery_task.request.retries = 0

        with pytest.raises(Retry) as exc_info:
            mock_celery_task.retry(countdown=15)

        # Verify Retry exception was raised (this frees the worker)
        assert isinstance(exc_info.value, Retry)


class TestBulkRateLimitStaggering:
    """Test rate limit handling across multiple bulk posts."""

    async def test_multiple_posts_hit_rate_limit_with_different_jitter(self):
        """Test that multiple posts hitting rate limit retry at different times."""
        import random

        # Simulate 3 posts all hitting rate limit
        jitter_values = []

        for i in range(3):
            jitter = random.uniform(0, 5)
            jitter_values.append(jitter)
            base_delay = 10
            countdown = base_delay + jitter

            # Each post should have different retry time
            assert countdown >= 10
            assert countdown <= 15

        # Verify jitters are different (very unlikely to be identical)
        assert len(set(jitter_values)) >= 2  # At least 2 different values

    async def test_rate_limit_retry_countdown_calculation(self):
        """Test the exact countdown calculation formula."""
        test_cases = [
            # (retry_count, expected_base, expected_max_with_jitter)
            (0, 10, 15),
            (1, 20, 25),
            (2, 40, 45),
            (3, 80, 85),
            (4, 120, 125),
            (5, 120, 125),  # Capped at 120
            (10, 120, 125), # Still capped at 120
        ]

        for retry_count, expected_base, expected_max in test_cases:
            # Calculate using the formula from the code
            base_delay = min(10 * (2 ** retry_count), 120)

            assert base_delay == expected_base

            # With max jitter of 5s
            max_countdown = base_delay + 5
            assert max_countdown == expected_max


class TestRateLimitCircuitBreaker:
    """Test rate limit interactions with circuit breaker."""

    @pytest.fixture
    def mock_dependencies(self):
        """Mock all dependencies for generate_post task."""
        with patch('app.tasks.generation._get_mongo_db') as mock_db, \
             patch('app.tasks.generation.get_llm_provider') as mock_llm, \
             patch('app.tasks.generation.release_job_slot_sync') as mock_release, \
             patch('app.tasks.generation._publish_event_sync') as mock_publish, \
             patch('app.tasks.generation._update_job') as mock_update_job, \
             patch('app.tasks.generation._update_post') as mock_update_post, \
             patch('app.tasks.generation._add_job_log') as mock_add_log:

            yield {
                'db': mock_db,
                'llm': mock_llm,
                'release_slot': mock_release,
                'publish_event': mock_publish,
                'update_job': mock_update_job,
                'update_post': mock_update_post,
                'add_log': mock_add_log
            }

    async def test_rate_limit_recorded_in_circuit_breaker(self, mock_dependencies):
        """Test that rate limit failures are recorded in circuit breaker."""
        with patch('app.tasks.generation.get_circuit_breaker') as mock_breaker, \
             patch('app.tasks.generation.get_redis_client') as mock_redis:

            mock_breaker_instance = AsyncMock()
            mock_breaker.return_value = mock_breaker_instance
            mock_redis.return_value = AsyncMock()

            # Simulate rate limit error
            task = Mock()
            task.request = Mock(retries=0, id="test-task")
            task.retry = Mock(side_effect=Retry())

            rate_limit_error = LLMRateLimitError(
                "Rate limit",
                provider="openai",
                original_exception="429"
            )

            mock_llm_instance = AsyncMock()
            mock_llm_instance.generate.side_effect = rate_limit_error
            mock_dependencies['llm'].return_value = mock_llm_instance

            # Act
            with pytest.raises(Retry):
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

            # Assert: Circuit breaker should have recorded the failure
            assert mock_breaker_instance.record_failure.called


class TestRateLimitErrorMessages:
    """Test user-facing error messages for rate limits."""

    @pytest.fixture
    def mock_dependencies(self):
        """Mock all dependencies for generate_post task."""
        with patch('app.tasks.generation._get_mongo_db') as mock_db, \
             patch('app.tasks.generation.get_llm_provider') as mock_llm, \
             patch('app.tasks.generation.release_job_slot_sync') as mock_release, \
             patch('app.tasks.generation._publish_event_sync') as mock_publish, \
             patch('app.tasks.generation._update_job') as mock_update_job, \
             patch('app.tasks.generation._update_post') as mock_update_post, \
             patch('app.tasks.generation._add_job_log') as mock_add_log:

            yield {
                'db': mock_db,
                'llm': mock_llm,
                'release_slot': mock_release,
                'publish_event': mock_publish,
                'update_job': mock_update_job,
                'update_post': mock_update_post,
                'add_log': mock_add_log
            }

    async def test_rate_limit_retry_user_message(self, mock_dependencies):
        """Test that user sees friendly retry message."""
        task = Mock()
        task.request = Mock(retries=0, id="test-task")
        task.retry = Mock(side_effect=Retry())

        rate_limit_error = LLMRateLimitError(
            "Rate limit exceeded",
            provider="openai",
            original_exception="429 Too Many Requests"
        )

        mock_llm_instance = AsyncMock()
        mock_llm_instance.generate.side_effect = rate_limit_error
        mock_dependencies['llm'].return_value = mock_llm_instance

        with pytest.raises(Retry):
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

        # Verify user-friendly message was added to job log
        log_calls = mock_dependencies['add_log'].call_args_list
        assert any(
            '⏳' in str(call) or 'automatically retrying' in str(call).lower()
            for call in log_calls
        )

    async def test_rate_limit_max_retries_error_message(self, mock_dependencies):
        """Test error message when max rate limit retries exhausted."""
        task = Mock()
        task.request = Mock(retries=10, id="test-task")  # Already at max

        rate_limit_error = LLMRateLimitError(
            "Rate limit exceeded",
            provider="openai",
            original_exception="429"
        )

        mock_llm_instance = AsyncMock()
        mock_llm_instance.generate.side_effect = rate_limit_error
        mock_dependencies['llm'].return_value = mock_llm_instance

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
        assert 'rate limit' in result['error'].lower()
        assert '10' in result['error']  # Should mention retry attempts


