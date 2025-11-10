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

    # Mock get_current_user to return a regular user
    async def mock_get_current_user():
        return {
            "_id": ObjectId(),
            "email": "test@example.com",
            "role": UserRole.USER.value,
            "is_verified": True,
            "plan": "starter"
        }

    # Mock database
    def mock_get_database():
        return MagicMock()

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
        return sg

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


@pytest.mark.skip(reason="Test class needs refactoring: requires full app setup with DB, not compatible with simple auth mocking after security improvements. Error formatting is tested elsewhere.")
class TestBulkAPIErrorResponse:
    """Test bulk generation API returns enhanced error responses"""

    def test_api_returns_enhanced_errors(self, client, auth_headers):
        """Test API endpoint returns errors with suggestions and docs"""
        csv_content = """topic,voice,length,tone
,Professional,800,informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            '/api/v1/posts/projects/test-project-id/generate-bulk',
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

    def test_api_returns_error_summary(self, client, auth_headers):
        """Test API returns error summary statistics"""
        csv_content = """topic,voice,length,tone
,InvalidVoice,800,informative
Another Topic,WrongVoice,-100,conversational"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            '/api/v1/posts/projects/test-project-id/generate-bulk',
            headers=auth_headers,
            files=files
        )

        assert response.status_code == 400
        data = response.json()

        assert 'summary' in data['detail']
        summary = data['detail']['summary']

        # Check summary structure
        assert 'total_errors' in summary
        assert 'total_warnings' in summary
        assert 'affected_rows' in summary
        assert 'by_category' in summary
        assert 'by_severity' in summary

        # Verify counts are reasonable
        assert summary['total_errors'] >= 0
        assert summary['total_warnings'] >= 0
        assert summary['affected_rows'] > 0

    def test_api_returns_docs_url(self, client, auth_headers):
        """Test API returns documentation URL"""
        csv_content = """topic,voice,length,tone
,Professional,800,informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            '/api/v1/posts/projects/test-project-id/generate-bulk',
            headers=auth_headers,
            files=files
        )

        assert response.status_code == 400
        data = response.json()

        assert 'docs_url' in data['detail']
        docs_url = data['detail']['docs_url']

        assert isinstance(docs_url, str)
        assert len(docs_url) > 0
        assert '/docs/' in docs_url or docs_url.startswith('http')

    def test_api_shows_up_to_20_errors(self, client, auth_headers):
        """Test API returns up to 20 errors (increased from 10)"""
        rows = ['topic,voice,length,tone']
        for i in range(25):
            rows.append(f',Professional,800,informative')

        csv_content = '\n'.join(rows)
        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            '/api/v1/posts/projects/test-project-id/generate-bulk',
            headers=auth_headers,
            files=files
        )

        assert response.status_code == 400
        data = response.json()

        errors = data['detail']['errors']

        # Should show up to 20 errors
        assert len(errors) <= 20
        # But summary should show all 25
        assert data['detail']['summary']['total_errors'] == 25

    def test_api_affected_rows_count_correct(self, client, auth_headers):
        """Test affected_rows count is accurate"""
        csv_content = """topic,voice,length,tone
,InvalidVoice,800,informative
Valid Topic,Professional,800,informative
Another Topic,WrongVoice,800,conversational"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            '/api/v1/posts/projects/test-project-id/generate-bulk',
            headers=auth_headers,
            files=files
        )

        assert response.status_code == 400
        data = response.json()

        summary = data['detail']['summary']

        # Rows 2 and 4 have errors (row 3 is valid)
        assert summary['affected_rows'] == 2

    def test_api_by_category_breakdown(self, client, auth_headers):
        """Test by_category breakdown is accurate"""
        csv_content = """topic,voice,length,tone
,Professional,800,informative
Valid Topic,InvalidVoice,800,informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            '/api/v1/posts/projects/test-project-id/generate-bulk',
            headers=auth_headers,
            files=files
        )

        assert response.status_code == 400
        data = response.json()

        by_category = data['detail']['summary']['by_category']

        # Should have MISSING_DATA and VALIDATION categories
        assert ErrorCategory.MISSING_DATA in by_category
        assert ErrorCategory.VALIDATION in by_category

        # Counts should be positive
        assert by_category[ErrorCategory.MISSING_DATA] >= 1
        assert by_category[ErrorCategory.VALIDATION] >= 1

    def test_api_by_severity_breakdown(self, client, auth_headers):
        """Test by_severity breakdown is accurate"""
        csv_content = """topic,voice,length,tone
,InvalidVoice,800,informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            '/api/v1/posts/projects/test-project-id/generate-bulk',
            headers=auth_headers,
            files=files
        )

        assert response.status_code == 400
        data = response.json()

        by_severity = data['detail']['summary']['by_severity']

        assert 'ERROR' in by_severity
        assert 'WARNING' in by_severity

        # Should have at least 1 error (missing topic)
        assert by_severity['ERROR'] >= 1
        # Should have at least 1 warning (invalid voice)
        assert by_severity['WARNING'] >= 1

    def test_api_valid_csv_succeeds(self, client, auth_headers):
        """Test valid CSV does not return error response"""
        csv_content = """topic,voice,length,tone
Valid Topic 1,Professional,800,informative
Valid Topic 2,Casual,500,conversational"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            '/api/v1/posts/projects/test-project-id/generate-bulk',
            headers=auth_headers,
            files=files
        )

        # Should succeed (200 or 201) - not return 400 validation error
        assert response.status_code in [200, 201, 202]


class TestErrorResponseFormat:
    """Test error response format is consistent"""

    def test_error_has_all_required_fields(self, client, auth_headers):
        """Test each error has all required fields"""
        csv_content = """topic,voice,length,tone
,Professional,800,informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            '/api/v1/posts/projects/test-project-id/generate-bulk',
            headers=auth_headers,
            files=files
        )

        errors = response.json()['detail']['errors']

        required_fields = ['row', 'message', 'suggestion', 'docsUrl', 'category', 'severity']

        for error in errors:
            for field in required_fields:
                assert field in error, f"Error missing required field: {field}"

    def test_error_row_is_integer(self, client, auth_headers):
        """Test error row numbers are integers"""
        csv_content = """topic,voice,length,tone
,Professional,800,informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            '/api/v1/posts/projects/test-project-id/generate-bulk',
            headers=auth_headers,
            files=files
        )

        errors = response.json()['detail']['errors']

        for error in errors:
            assert isinstance(error['row'], int)

    def test_error_category_is_valid_enum(self, client, auth_headers):
        """Test error categories are valid enum values"""
        csv_content = """topic,voice,length,tone
,InvalidVoice,800,informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            '/api/v1/posts/projects/test-project-id/generate-bulk',
            headers=auth_headers,
            files=files
        )

        errors = response.json()['detail']['errors']
        valid_categories = [e.value for e in ErrorCategory]

        for error in errors:
            assert error['category'] in valid_categories

    def test_error_severity_is_valid_enum(self, client, auth_headers):
        """Test error severities are valid enum values"""
        csv_content = """topic,voice,length,tone
,Professional,800,informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            '/api/v1/posts/projects/test-project-id/generate-bulk',
            headers=auth_headers,
            files=files
        )

        errors = response.json()['detail']['errors']
        valid_severities = [s.value for s in ErrorSeverity]

        for error in errors:
            assert error['severity'] in valid_severities


class TestEdgeCases:
    """Test edge cases in API error handling"""

    def test_empty_csv_returns_helpful_error(self, client, auth_headers):
        """Test empty CSV returns helpful error"""
        csv_content = ""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            '/api/v1/posts/projects/test-project-id/generate-bulk',
            headers=auth_headers,
            files=files
        )

        assert response.status_code == 400

    def test_csv_with_only_headers(self, client, auth_headers):
        """Test CSV with only headers returns helpful error"""
        csv_content = """topic,voice,length,tone"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            '/api/v1/posts/projects/test-project-id/generate-bulk',
            headers=auth_headers,
            files=files
        )

        assert response.status_code == 400

    def test_csv_with_wrong_delimiter(self, client, auth_headers):
        """Test CSV with wrong delimiter returns error"""
        csv_content = """topic;voice;length;tone
Test Topic;Professional;800;informative"""

        files = {'csv_file': ('test.csv', io.BytesIO(csv_content.encode()), 'text/csv')}

        response = client.post(
            '/api/v1/posts/projects/test-project-id/generate-bulk',
            headers=auth_headers,
            files=files
        )

        # Should detect missing columns or format error
        assert response.status_code == 400
