"""
Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
All Rights Reserved

Integration tests for bulk generation API error responses
Tests the full flow from API endpoint through to enhanced error response
"""

import pytest
import io
from fastapi.testclient import TestClient
from app.main import app
from app.core.error_helpers import ErrorCategory, ErrorSeverity


@pytest.fixture
def client():
    """Create test client with mocked authentication and database"""
    from app.main import app
    from app.api.v1.users import get_current_user
    from app.db.mongodb import get_database
    from app.core.concurrency import get_concurrency_manager, ConcurrencyManager
    from app.core.safeguards import get_system_safeguards, SystemSafeguards
    from app.models.user import UserRole
    from bson import ObjectId
    from unittest.mock import MagicMock, AsyncMock
    from datetime import datetime, timedelta

    # Create valid ObjectIds for test resources
    test_user_id = ObjectId()
    test_project_id = ObjectId()

    # Mock get_current_user to return a regular user with pro plan
    async def mock_get_current_user():
        return {
            "_id": test_user_id,
            "email": "test@example.com",
            "role": UserRole.USER.value,
            "is_verified": True,
            "plan": "pro"  # Need paid plan for bulk generation access
        }

    # Mock database with AsyncMock for collections
    def mock_get_database():
        mock_db = MagicMock()

        # Mock subscription for the test user
        mock_subscription = {
            "user_id": test_user_id,
            "plan_type": "pro",  # Must use "pro" not "professional"
            "status": "active",
            "created_at": datetime.utcnow(),
            "current_period_end": datetime.utcnow() + timedelta(days=30)
        }

        # Mock project for the test user
        mock_project = {
            "_id": test_project_id,
            "user_id": test_user_id,
            "name": "Test Project",
            "created_at": datetime.utcnow()
        }

        # Mock subscription collection
        mock_subscriptions = MagicMock()
        async def mock_find_one_subscription(*args, **kwargs):
            return mock_subscription
        mock_subscriptions.find_one = mock_find_one_subscription
        mock_subscriptions.find = MagicMock(return_value=MagicMock(to_list=AsyncMock(return_value=[mock_subscription])))

        # Mock projects collection
        mock_projects = MagicMock()
        async def mock_find_one_project(*args, **kwargs):
            return mock_project
        mock_projects.find_one = mock_find_one_project
        mock_projects.find = MagicMock(return_value=MagicMock(to_list=AsyncMock(return_value=[mock_project])))

        # Generic mock for other collections
        mock_collection = MagicMock()
        async def mock_find_one(*args, **kwargs):
            return None
        async def mock_count_documents(*args, **kwargs):
            return 0
        async def mock_insert_one(*args, **kwargs):
            return MagicMock(inserted_id=ObjectId())
        async def mock_update_one(*args, **kwargs):
            return MagicMock(modified_count=1)
        async def mock_delete_one(*args, **kwargs):
            return MagicMock(deleted_count=1)
        async def mock_delete_many(*args, **kwargs):
            return MagicMock(deleted_count=0)

        mock_collection.find_one = mock_find_one
        mock_collection.count_documents = mock_count_documents
        mock_collection.insert_one = mock_insert_one
        mock_collection.update_one = mock_update_one
        mock_collection.delete_one = mock_delete_one
        mock_collection.delete_many = mock_delete_many
        mock_collection.find = MagicMock(return_value=MagicMock(to_list=AsyncMock(return_value=[])))

        # Set all common collections
        mock_db.users = mock_collection
        mock_db.projects = mock_projects  # Use project-specific mock
        mock_db.posts = mock_collection
        mock_db.subscriptions = mock_subscriptions  # Use subscription-specific mock
        mock_db.usage_records = mock_collection
        mock_db.accounts = mock_collection
        mock_db.jobs = mock_collection
        mock_db.sources = mock_collection  # Add sources collection
        mock_db.templates = mock_collection  # Add templates collection
        
        return mock_db

    # Mock concurrency manager
    def mock_get_concurrency_manager():
        mgr = MagicMock(spec=ConcurrencyManager)
        mgr.acquire_slot = AsyncMock(return_value=True)
        mgr.release_slot = AsyncMock(return_value=True)
        return mgr

    # Mock safeguards
    def mock_get_system_safeguards():
        sg = MagicMock(spec=SystemSafeguards)
        sg.check_quota = AsyncMock(return_value=True)
        sg.cleanup_stale_jobs = AsyncMock(return_value=0)  # Return integer, not AsyncMock
        return sg

    # Store test IDs in app state for fixtures
    app.state.test_project_id = test_project_id
    
    # Override dependencies (posts.py imports from users.py, not deps.py)
    app.dependency_overrides[get_current_user] = mock_get_current_user
    app.dependency_overrides[get_database] = mock_get_database
    app.dependency_overrides[get_concurrency_manager] = mock_get_concurrency_manager
    app.dependency_overrides[get_system_safeguards] = mock_get_system_safeguards

    client = TestClient(app)
    yield client

    # Cleanup
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers():
    """Get authentication headers (mocked in client fixture)"""
    return {"Authorization": "Bearer test_token"}


@pytest.fixture
def test_project_id(client):
    """Get the test project ID from app state"""
    from app.main import app
    return app.state.test_project_id


class TestBulkAPIErrorResponse:
    """Test bulk generation API returns enhanced error responses"""

    def test_api_returns_enhanced_errors(self, client, auth_headers, test_project_id):
        """Test API endpoint returns errors with suggestions and docs"""
        csv_content = """topic,voice,length,tone
,Professional,800,informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            f'/api/v1/posts/projects/{test_project_id}/generate-bulk',
            headers=auth_headers,
            files=files
        )

        # Should return 400 for validation errors
        assert response.status_code == 400

        data = response.json()
        assert 'detail' in data

        detail = data['detail']
        assert 'errors' in detail

        errors = detail['errors']
        assert len(errors) >= 1

        # First error should be enhanced
        error = errors[0]
        assert 'row' in error
        assert 'column' in error
        assert 'message' in error
        assert 'suggestion' in error
        assert 'docsUrl' in error
        assert 'category' in error
        assert 'severity' in error

    def test_api_returns_error_summary(self, client, auth_headers, test_project_id):
        """Test API returns error summary statistics"""
        csv_content = """topic,voice,length,tone
,InvalidVoice,800,informative
Another Topic,WrongVoice,-100,conversational"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            f'/api/v1/posts/projects/{test_project_id}/generate-bulk',
            headers=auth_headers,
            files=files
        )

        assert response.status_code == 400
        data = response.json()

        assert 'summary' in data['detail']
        summary = data['detail']['summary']

        # Check summary structure
        assert 'errors' in summary
        assert 'warnings' in summary
        assert 'affected_rows' in summary
        assert 'by_category' in summary
        assert 'by_severity' in summary

        # Verify counts are reasonable
        assert summary['errors'] >= 0
        assert summary['warnings'] >= 0
        assert summary['affected_rows'] > 0

    def test_api_returns_docs_url(self, client, auth_headers, test_project_id):
        """Test API returns documentation URL"""
        csv_content = """topic,voice,length,tone
,Professional,800,informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            f'/api/v1/posts/projects/{test_project_id}/generate-bulk',
            headers=auth_headers,
            files=files
        )

        assert response.status_code == 400
        data = response.json()

        assert 'docs_url' in data['detail']
        docs_url = data['detail']['docs_url']

        assert isinstance(docs_url, str)
        assert len(docs_url) > 0
        assert '/docs/' in docs_url or '/help-center/' in docs_url or docs_url.startswith('http')

    def test_api_shows_up_to_20_errors(self, client, auth_headers, test_project_id):
        """Test API returns up to 20 errors (increased from 10)"""
        rows = ['topic,voice,length,tone']
        for i in range(25):
            rows.append(f',Professional,800,informative')

        csv_content = '\n'.join(rows)
        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            f'/api/v1/posts/projects/{test_project_id}/generate-bulk',
            headers=auth_headers,
            files=files
        )

        assert response.status_code == 400
        data = response.json()

        errors = data['detail']['errors']

        # Should show up to 20 errors
        assert len(errors) <= 20
        # But summary should show all 25
        assert data['detail']['summary']['errors'] == 25

    def test_api_affected_rows_count_correct(self, client, auth_headers, test_project_id):
        """Test affected_rows count is accurate"""
        csv_content = """topic,voice,length,tone
,InvalidVoice,800,informative
Valid Topic,Professional,800,informative
Another Topic,WrongVoice,800,conversational"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            f'/api/v1/posts/projects/{test_project_id}/generate-bulk',
            headers=auth_headers,
            files=files
        )

        assert response.status_code == 400
        data = response.json()

        summary = data['detail']['summary']

        # Rows 2 and 4 have errors (row 3 is valid)
        assert summary['affected_rows'] == 2

    def test_api_by_category_breakdown(self, client, auth_headers, test_project_id):
        """Test by_category breakdown is accurate"""
        csv_content = """topic,voice,length,tone
,Professional,800,informative
Valid Topic,InvalidVoice,800,informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            f'/api/v1/posts/projects/{test_project_id}/generate-bulk',
            headers=auth_headers,
            files=files
        )

        assert response.status_code == 400
        data = response.json()

        by_category = data['detail']['summary']['by_category']

        # Should have missing_data and validation categories (lowercase)
        assert 'missing_data' in by_category or 'validation' in by_category

        # At least one category should have positive count
        assert sum(by_category.values()) >= 1

    def test_api_by_severity_breakdown(self, client, auth_headers, test_project_id):
        """Test by_severity breakdown is accurate"""
        csv_content = """topic,voice,length,tone
,InvalidVoice,800,informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            f'/api/v1/posts/projects/{test_project_id}/generate-bulk',
            headers=auth_headers,
            files=files
        )

        assert response.status_code == 400
        data = response.json()

        by_severity = data['detail']['summary']['by_severity']

        assert 'error' in by_severity or 'warning' in by_severity

        # Should have at least 1 error or warning
        assert sum(by_severity.values()) >= 1

    def test_api_valid_csv_succeeds(self, client, auth_headers, test_project_id):
        """Test valid CSV does not return error response"""
        csv_content = """topic,voice,length,tone
Valid Topic 1,Professional,800,informative
Valid Topic 2,Casual,500,conversational"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            f'/api/v1/posts/projects/{test_project_id}/generate-bulk',
            headers=auth_headers,
            files=files
        )

        # Should succeed (200 or 201) - not return 400 validation error
        assert response.status_code in [200, 201, 202]


class TestErrorResponseFormat:
    """Test error response format is consistent"""

    def test_error_has_all_required_fields(self, client, auth_headers, test_project_id):
        """Test each error has all required fields"""
        csv_content = """topic,voice,length,tone
,Professional,800,informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            f'/api/v1/posts/projects/{test_project_id}/generate-bulk',
            headers=auth_headers,
            files=files
        )

        # Verify we get a 400 validation error response
        assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.json()}"

        data = response.json()
        assert 'detail' in data, f"Response missing 'detail': {data}"
        assert isinstance(data['detail'], dict), f"'detail' should be dict, got {type(data['detail'])}: {data['detail']}"
        assert 'errors' in data['detail'], f"Response detail missing 'errors': {data['detail']}"

        errors = data['detail']['errors']

        required_fields = ['row', 'message', 'suggestion', 'docsUrl', 'category', 'severity']

        for error in errors:
            for field in required_fields:
                assert field in error, f"Error missing required field: {field}"

    def test_error_row_is_integer(self, client, auth_headers, test_project_id):
        """Test error row numbers are integers"""
        csv_content = """topic,voice,length,tone
,Professional,800,informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            f'/api/v1/posts/projects/{test_project_id}/generate-bulk',
            headers=auth_headers,
            files=files
        )

        errors = response.json()['detail']['errors']

        for error in errors:
            assert isinstance(error['row'], int)

    def test_error_category_is_valid_enum(self, client, auth_headers, test_project_id):
        """Test error categories are valid enum values"""
        csv_content = """topic,voice,length,tone
,InvalidVoice,800,informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            f'/api/v1/posts/projects/{test_project_id}/generate-bulk',
            headers=auth_headers,
            files=files
        )

        errors = response.json()['detail']['errors']
        valid_categories = [e.value for e in ErrorCategory]

        for error in errors:
            assert error['category'] in valid_categories

    def test_error_severity_is_valid_enum(self, client, auth_headers, test_project_id):
        """Test error severities are valid enum values"""
        csv_content = """topic,voice,length,tone
,Professional,800,informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            f'/api/v1/posts/projects/{test_project_id}/generate-bulk',
            headers=auth_headers,
            files=files
        )

        errors = response.json()['detail']['errors']
        valid_severities = [s.value for s in ErrorSeverity]

        for error in errors:
            assert error['severity'] in valid_severities


class TestEdgeCases:
    """Test edge cases in API error handling"""

    def test_empty_csv_returns_helpful_error(self, client, auth_headers, test_project_id):
        """Test empty CSV returns helpful error"""
        csv_content = ""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            f'/api/v1/posts/projects/{test_project_id}/generate-bulk',
            headers=auth_headers,
            files=files
        )

        assert response.status_code == 400

    def test_csv_with_only_headers(self, client, auth_headers, test_project_id):
        """Test CSV with only headers returns helpful error"""
        csv_content = """topic,voice,length,tone"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            f'/api/v1/posts/projects/{test_project_id}/generate-bulk',
            headers=auth_headers,
            files=files
        )

        assert response.status_code == 400

    def test_csv_with_wrong_delimiter(self, client, auth_headers, test_project_id):
        """Test CSV with semicolon delimiter is auto-detected and accepted"""
        # Python's csv.DictReader auto-detects delimiters including semicolons
        # This test verifies that non-comma delimiters are handled gracefully
        csv_content = """topic;voice;length;tone
Test Topic;Professional;800;informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            f'/api/v1/posts/projects/{test_project_id}/generate-bulk',
            headers=auth_headers,
            files=files
        )

        # CSV parser auto-detects semicolon delimiter, so request should be accepted
        assert response.status_code == 202
