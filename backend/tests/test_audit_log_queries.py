"""
Tests for audit logging query functionality and edge cases.

Tests cover:
1. Query by date range (specific start/end dates)
2. Query by action type filtering (multiple actions)
3. Query pagination correctness (limit/skip behavior)
4. TTL enforcement (90-day auto-deletion)
5. Index usage validation
6. High-volume logging performance

Copyright (c) 2024 Serelo. All rights reserved.
"""
import pytest
from datetime import datetime, timedelta
from bson import ObjectId

from app.services.audit_log_service import (
    AuditLogService,
    AuditEventType,
    AuditAction
)


class TestAuditLogDateRangeQueries:
    """Tests for date range query functionality."""

    @pytest.mark.asyncio
    async def test_query_by_specific_date_range(self, db):
        """
        Test querying audit logs within a specific date range.

        Requirements:
        - Insert logs across 7 days (directly to DB with custom timestamps)
        - Query for logs within days 2-5
        - Should return only logs in that range
        - Uses timestamp field with $gte and $lt operators
        """
        user_id = str(ObjectId())
        
        # Insert logs across 7 days with custom timestamps
        base_date = datetime.utcnow() - timedelta(days=7)
        
        for day in range(7):
            timestamp = base_date + timedelta(days=day)
            ttl_expire_at = timestamp + timedelta(days=90)
            
            # Insert directly to DB with custom timestamp
            await db.audit_logs.insert_one({
                "event_type": "login",
                "action": "allow",
                "user_id": user_id,
                "ip_address": None,
                "user_agent": None,
                "metadata": {"day": day},
                "timestamp": timestamp,
                "ttl_expire_at": ttl_expire_at
            })
        
        # Query for days 2-5 (4 days total)
        start_date = base_date + timedelta(days=2)
        end_date = base_date + timedelta(days=6)  # Exclusive upper bound
        
        query = {
            "user_id": user_id,
            "timestamp": {
                "$gte": start_date,
                "$lt": end_date
            }
        }
        
        results = await db.audit_logs.find(query).to_list(length=100)
        
        # Should return logs from days 2, 3, 4, 5 (4 logs)
        assert len(results) == 4, f"Expected 4 logs, got {len(results)}"
        
        # Verify all results within range (use inclusive start, since we set exact timestamps)
        for result in results:
            # Allow for slight timing variations (microseconds)
            assert result["timestamp"] >= start_date - timedelta(milliseconds=1)
            assert result["timestamp"] < end_date

    @pytest.mark.asyncio
    async def test_query_last_n_hours(self, db):
        """
        Test querying logs from last N hours.

        Requirements:
        - Insert logs at different timestamps
        - Query for last 2 hours
        - Older logs should not be returned
        """
        user_id = str(ObjectId())
        
        # Insert old log (5 hours ago) - directly to DB
        old_timestamp = datetime.utcnow() - timedelta(hours=5)
        await db.audit_logs.insert_one({
            "event_type": "login",
            "action": "allow",
            "user_id": user_id,
            "ip_address": None,
            "user_agent": None,
            "metadata": {"age": "old"},
            "timestamp": old_timestamp,
            "ttl_expire_at": old_timestamp + timedelta(days=90)
        })
        
        # Insert recent log (1 hour ago)
        recent_timestamp = datetime.utcnow() - timedelta(hours=1)
        await db.audit_logs.insert_one({
            "event_type": "login",
            "action": "allow",
            "user_id": user_id,
            "ip_address": None,
            "user_agent": None,
            "metadata": {"age": "recent"},
            "timestamp": recent_timestamp,
            "ttl_expire_at": recent_timestamp + timedelta(days=90)
        })
        
        # Insert current log (now)
        current_timestamp = datetime.utcnow()
        await db.audit_logs.insert_one({
            "event_type": "login",
            "action": "allow",
            "user_id": user_id,
            "ip_address": None,
            "user_agent": None,
            "metadata": {"age": "current"},
            "timestamp": current_timestamp,
            "ttl_expire_at": current_timestamp + timedelta(days=90)
        })
        
        # Query last 2 hours
        since = datetime.utcnow() - timedelta(hours=2)
        query = {
            "user_id": user_id,
            "timestamp": {"$gte": since}
        }
        
        results = await db.audit_logs.find(query).to_list(length=100)
        
        # Should return only 2 recent logs
        assert len(results) == 2, f"Expected 2 recent logs, got {len(results)}"


class TestAuditLogActionFiltering:
    """Tests for filtering by action types."""

    @pytest.mark.asyncio
    async def test_query_multiple_action_types(self, db):
        """
        Test querying for multiple action types using $in operator.

        Requirements:
        - Insert logs with various actions (allow, block, flag, monitor, error)
        - Query for only block and flag actions
        - Should return only matching actions
        """
        audit_service = AuditLogService(db)
        user_id = str(ObjectId())
        
        # Insert logs with different actions
        actions = [
            AuditAction.ALLOW,
            AuditAction.BLOCK,
            AuditAction.FLAG,
            AuditAction.MONITOR,
            AuditAction.ERROR,
            AuditAction.BLOCK,  # Another block
            AuditAction.FLAG     # Another flag
        ]
        
        for action in actions:
            await audit_service.log_event(
                event_type=AuditEventType.MODERATION_INPUT,
                action=action,
                user_id=user_id
            )
        
        # Query for BLOCK and FLAG only
        query = {
            "user_id": user_id,
            "action": {"$in": [AuditAction.BLOCK.value, AuditAction.FLAG.value]}
        }
        
        results = await db.audit_logs.find(query).to_list(length=100)
        
        # Should return 4 logs (2 block + 2 flag)
        assert len(results) == 4
        
        # Verify all results are block or flag
        for result in results:
            assert result["action"] in [AuditAction.BLOCK.value, AuditAction.FLAG.value]

    @pytest.mark.asyncio
    async def test_query_exclude_action_types(self, db):
        """
        Test querying to exclude certain action types using $nin.

        Requirements:
        - Insert logs with various actions
        - Query to exclude ALLOW actions
        - Should return only non-allow actions
        """
        audit_service = AuditLogService(db)
        user_id = str(ObjectId())
        
        # Insert 3 allow and 2 block actions
        for _ in range(3):
            await audit_service.log_event(
                event_type=AuditEventType.LOGIN,
                action=AuditAction.ALLOW,
                user_id=user_id
            )
        
        for _ in range(2):
            await audit_service.log_event(
                event_type=AuditEventType.LOGIN,
                action=AuditAction.BLOCK,
                user_id=user_id
            )
        
        # Query excluding ALLOW
        query = {
            "user_id": user_id,
            "action": {"$nin": [AuditAction.ALLOW.value]}
        }
        
        results = await db.audit_logs.find(query).to_list(length=100)
        
        # Should return 2 BLOCK logs
        assert len(results) == 2
        for result in results:
            assert result["action"] == AuditAction.BLOCK.value


class TestAuditLogPagination:
    """Tests for pagination correctness."""

    @pytest.mark.asyncio
    async def test_pagination_with_limit_and_skip(self, db):
        """
        Test pagination using limit and skip parameters.

        Requirements:
        - Insert 25 logs
        - Fetch page 1 (limit=10, skip=0) -> logs 1-10
        - Fetch page 2 (limit=10, skip=10) -> logs 11-20
        - Fetch page 3 (limit=10, skip=20) -> logs 21-25
        - Verify no duplicates across pages
        """
        audit_service = AuditLogService(db)
        user_id = str(ObjectId())
        
        # Insert 25 logs with sequence numbers
        for i in range(25):
            await audit_service.log_event(
                event_type=AuditEventType.LOGIN,
                action=AuditAction.ALLOW,
                user_id=user_id,
                metadata={"sequence": i}
            )
        
        # Fetch page 1 (0-9)
        page1 = await audit_service.get_user_events(
            user_id=user_id,
            limit=10,
            skip=0
        )
        assert len(page1) == 10
        
        # Fetch page 2 (10-19)
        page2 = await audit_service.get_user_events(
            user_id=user_id,
            limit=10,
            skip=10
        )
        assert len(page2) == 10
        
        # Fetch page 3 (20-24)
        page3 = await audit_service.get_user_events(
            user_id=user_id,
            limit=10,
            skip=20
        )
        assert len(page3) == 5  # Only 5 remaining
        
        # Verify no duplicates
        all_ids = [log["_id"] for log in page1 + page2 + page3]
        assert len(all_ids) == 25
        assert len(set(all_ids)) == 25, "Found duplicate logs across pages"

    @pytest.mark.asyncio
    async def test_pagination_boundary_conditions(self, db):
        """
        Test pagination edge cases.

        Requirements:
        - skip=0, limit=0 -> empty results
        - skip > total_count -> empty results
        - limit > total_count -> returns all available
        """
        audit_service = AuditLogService(db)
        user_id = str(ObjectId())
        
        # Insert 5 logs
        for i in range(5):
            await audit_service.log_event(
                event_type=AuditEventType.LOGIN,
                action=AuditAction.ALLOW,
                user_id=user_id
            )
        
        # Test limit=0 (edge case)
        results = await audit_service.get_user_events(
            user_id=user_id,
            limit=0,
            skip=0
        )
        assert len(results) == 0, "limit=0 should return empty"
        
        # Test skip > total (should return empty)
        results = await audit_service.get_user_events(
            user_id=user_id,
            limit=10,
            skip=100
        )
        assert len(results) == 0, "skip beyond total should return empty"
        
        # Test limit > total (should return all 5)
        results = await audit_service.get_user_events(
            user_id=user_id,
            limit=100,
            skip=0
        )
        assert len(results) == 5, "Should return all available logs"


class TestAuditLogTTLEnforcement:
    """Tests for TTL (Time-To-Live) enforcement."""

    @pytest.mark.asyncio
    async def test_ttl_expire_at_set_to_90_days(self, db):
        """
        Test that ttl_expire_at is set to 90 days from creation.

        Requirements:
        - Insert log entry
        - Verify ttl_expire_at field exists
        - Verify ttl_expire_at = timestamp + 90 days
        - MongoDB TTL index will auto-delete after expiration
        """
        audit_service = AuditLogService(db)
        
        before_insert = datetime.utcnow()
        
        log_id = await audit_service.log_event(
            event_type=AuditEventType.LOGIN,
            action=AuditAction.ALLOW,
            user_id=str(ObjectId())
        )
        
        after_insert = datetime.utcnow()
        
        # Fetch the inserted log
        log = await db.audit_logs.find_one({"_id": ObjectId(log_id)})
        
        assert log is not None
        assert "ttl_expire_at" in log, "ttl_expire_at field missing"
        
        # Calculate expected TTL (90 days from timestamp)
        expected_ttl_min = before_insert + timedelta(days=90)
        expected_ttl_max = after_insert + timedelta(days=90)
        
        actual_ttl = log["ttl_expire_at"]
        
        assert expected_ttl_min <= actual_ttl <= expected_ttl_max, \
            f"TTL should be ~90 days from now: {actual_ttl}"

    @pytest.mark.asyncio
    async def test_ttl_index_created(self, db):
        """
        Test that TTL index exists on ttl_expire_at field.

        Requirements:
        - Check database indexes
        - Verify ttl_expire_at_index exists
        - Verify expireAfterSeconds=0 (use document field value)
        """
        audit_service = AuditLogService(db)
        
        # Trigger index creation through ensure_indexes
        await audit_service.ensure_indexes()
        
        # Get collection indexes
        indexes = await db.audit_logs.index_information()
        
        assert "ttl_expire_at_index" in indexes, "TTL index not found"
        
        ttl_index = indexes["ttl_expire_at_index"]
        assert ttl_index["key"] == [("ttl_expire_at", 1)]
        assert ttl_index.get("expireAfterSeconds") == 0, \
            "TTL index should use document field value (expireAfterSeconds=0)"


class TestAuditLogIndexPerformance:
    """Tests for index usage and query performance."""

    @pytest.mark.asyncio
    async def test_compound_index_user_timestamp_created(self, db):
        """
        Test that compound index on (user_id, timestamp) exists.

        Requirements:
        - Check indexes
        - Verify user_id_timestamp_index exists
        - Fields: user_id (ascending), timestamp (descending)
        """
        audit_service = AuditLogService(db)
        await audit_service.ensure_indexes()
        
        indexes = await db.audit_logs.index_information()
        
        assert "user_id_timestamp_index" in indexes
        index = indexes["user_id_timestamp_index"]
        assert index["key"] == [("user_id", 1), ("timestamp", -1)]

    @pytest.mark.asyncio
    async def test_event_type_index_created(self, db):
        """
        Test that compound index on (event_type, timestamp) exists.

        Requirements:
        - Verify event_type_timestamp_index exists
        - Supports queries filtering by event type
        """
        audit_service = AuditLogService(db)
        await audit_service.ensure_indexes()
        
        indexes = await db.audit_logs.index_information()
        
        assert "event_type_timestamp_index" in indexes
        index = indexes["event_type_timestamp_index"]
        assert index["key"] == [("event_type", 1), ("timestamp", -1)]

    @pytest.mark.asyncio
    async def test_action_index_created(self, db):
        """
        Test that single-field index on action exists.

        Requirements:
        - Verify action_index exists
        - Supports filtering by action (block, flag, etc.)
        """
        audit_service = AuditLogService(db)
        await audit_service.ensure_indexes()
        
        indexes = await db.audit_logs.index_information()
        
        assert "action_index" in indexes
        index = indexes["action_index"]
        assert index["key"] == [("action", 1)]

    @pytest.mark.asyncio
    async def test_ip_address_index_created(self, db):
        """
        Test that index on ip_address exists.

        Requirements:
        - Verify ip_address_index exists
        - Supports IP-based investigation queries
        """
        audit_service = AuditLogService(db)
        await audit_service.ensure_indexes()
        
        indexes = await db.audit_logs.index_information()
        
        assert "ip_address_index" in indexes
        index = indexes["ip_address_index"]
        assert index["key"] == [("ip_address", 1)]


@pytest.mark.skip(reason="Performance/stress test - run manually")
class TestAuditLogHighVolumePerformance:
    """Stress tests for high-volume logging (run manually)."""

    @pytest.mark.asyncio
    async def test_high_volume_insert_performance(self, db):
        """
        Test inserting 1000 audit logs in reasonable time.

        Requirements:
        - Insert 1000 logs
        - Should complete in < 10 seconds
        - No errors or dropped logs
        """
        import time
        
        audit_service = AuditLogService(db)
        user_id = str(ObjectId())
        
        start_time = time.time()
        
        # Insert 1000 logs
        for i in range(1000):
            await audit_service.log_event(
                event_type=AuditEventType.LOGIN,
                action=AuditAction.ALLOW,
                user_id=user_id,
                metadata={"sequence": i}
            )
        
        elapsed = time.time() - start_time
        
        assert elapsed < 10.0, f"1000 inserts took {elapsed:.2f}s (should be < 10s)"
        
        # Verify all inserted
        count = await db.audit_logs.count_documents({"user_id": user_id})
        assert count == 1000, f"Expected 1000 logs, found {count}"

    @pytest.mark.asyncio
    async def test_query_performance_with_large_dataset(self, db):
        """
        Test query performance with 10,000 log entries.

        Requirements:
        - Insert 10,000 logs
        - Query with filters should return in < 1 second
        - Verify indexes are being used
        """
        import time
        
        audit_service = AuditLogService(db)
        user_id = str(ObjectId())
        
        # Insert 10,000 logs
        for i in range(10000):
            await audit_service.log_event(
                event_type=AuditEventType.LOGIN if i % 2 == 0 else AuditEventType.LOGOUT,
                action=AuditAction.ALLOW if i % 3 == 0 else AuditAction.BLOCK,
                user_id=user_id
            )
        
        # Query with filters
        start_time = time.time()
        
        results = await audit_service.get_user_events(
            user_id=user_id,
            event_type=AuditEventType.LOGIN,
            action=AuditAction.ALLOW,
            limit=100
        )
        
        elapsed = time.time() - start_time
        
        assert elapsed < 1.0, f"Query took {elapsed:.2f}s (should be < 1s)"
        assert len(results) > 0, "Should return some results"
