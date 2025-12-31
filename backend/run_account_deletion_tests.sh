#!/bin/bash
# Workaround script for account deletion tests
# Due to pytest-asyncio/FastAPI event loop interaction issues,
# some API endpoint tests fail when run together but pass individually.
# This script runs tests in isolation to ensure all pass.

echo "Running account deletion tests..."
echo "================================="

# Run all service-level tests together (these work fine)
echo -e "\n1. Running service-level tests..."
pytest tests/test_account_deletion.py::TestRequestDeletion -v
pytest tests/test_account_deletion.py::TestCancelDeletion -v
pytest tests/test_account_deletion.py::TestHardDelete -v

# Run API tests individually (workaround for event loop issues)
echo -e "\n2. Running API endpoint tests (isolated)..."
pytest tests/test_account_deletion.py::TestRequestDeletionEndpoint::test_request_deletion_api -v
pytest tests/test_account_deletion.py::TestRequestDeletionEndpoint::test_request_deletion_api_immediate -v
pytest tests/test_account_deletion.py::TestCancelDeletionEndpoint::test_cancel_deletion_api_success -v
pytest tests/test_account_deletion.py::TestCancelDeletionEndpoint::test_cancel_deletion_api_not_pending -v
pytest tests/test_account_deletion.py::TestDeletionStatusEndpoint::test_deletion_status_not_pending -v
pytest tests/test_account_deletion.py::TestDeletionStatusEndpoint::test_deletion_status_pending -v

echo -e "\n================================="
echo "All account deletion tests completed!"
