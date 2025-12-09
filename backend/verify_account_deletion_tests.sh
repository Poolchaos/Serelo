#!/bin/bash
# Quick verification script for account deletion tests
# Runs all 13 tests with proper isolation and provides clear summary

set -e

GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}  Account Deletion Test Suite - Full Verification${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

echo "Phase 1: Non-isolated tests (9 tests run together)"
echo "───────────────────────────────────────────────────"
pytest tests/test_account_deletion.py -m "not isolated" --tb=no -q
PHASE1=$?

echo ""
echo "Phase 2: Isolated tests (4 tests run individually)"
echo "───────────────────────────────────────────────────"

echo "  [1/4] test_request_deletion_api_immediate"
pytest tests/test_account_deletion.py::TestRequestDeletionEndpoint::test_request_deletion_api_immediate --tb=no -q
TEST1=$?

echo "  [2/4] test_cancel_deletion_api_success"
pytest tests/test_account_deletion.py::TestCancelDeletionEndpoint::test_cancel_deletion_api_success --tb=no -q
TEST2=$?

echo "  [3/4] test_cancel_deletion_api_not_pending"
pytest tests/test_account_deletion.py::TestCancelDeletionEndpoint::test_cancel_deletion_api_not_pending --tb=no -q
TEST3=$?

echo "  [4/4] test_deletion_status_pending"
pytest tests/test_account_deletion.py::TestDeletionStatusEndpoint::test_deletion_status_pending --tb=no -q
TEST4=$?

echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

if [ $PHASE1 -eq 0 ] && [ $TEST1 -eq 0 ] && [ $TEST2 -eq 0 ] && [ $TEST3 -eq 0 ] && [ $TEST4 -eq 0 ]; then
    echo -e "${GREEN}✅ SUCCESS: All 13 tests PASSED!${NC}"
    echo -e "${GREEN}✅ Account deletion functionality fully verified${NC}"
    echo -e "${GREEN}✅ GDPR compliance tests complete${NC}"
    echo ""
    exit 0
else
    echo -e "❌ FAILURE: Some tests failed"
    echo ""
    echo "Debug steps:"
    echo "1. Check docker-compose logs: docker-compose logs api"
    echo "2. Run individual failing test with -v flag"
    echo "3. Review TEST_KNOWN_ISSUES.md for common problems"
    echo ""
    exit 1
fi
