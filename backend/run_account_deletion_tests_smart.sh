#!/bin/bash
# Comprehensive test runner for account deletion tests
# Handles both normal tests and isolated tests (marked with @pytest.mark.isolated)

set -e  # Exit on error

echo "======================================"
echo "Account Deletion Test Suite"
echo "======================================"

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Track results
PASSED=0
FAILED=0

# Function to run a test and track results
run_test() {
    local test_path=$1
    local test_name=$(echo $test_path | sed 's/.*:://')

    echo -e "\n${YELLOW}Running: ${test_name}${NC}"

    if pytest "$test_path" -v --tb=short -q 2>&1 | tee /tmp/test_output.txt | grep -q "PASSED"; then
        echo -e "${GREEN}✓ ${test_name} PASSED${NC}"
        ((PASSED++))
    else
        echo -e "${RED}✗ ${test_name} FAILED${NC}"
        ((FAILED++))
        # Show failure details
        tail -20 /tmp/test_output.txt
    fi
}

echo -e "\n${YELLOW}Phase 1: Running non-isolated tests together${NC}"
echo "--------------------------------------"
pytest tests/test_account_deletion.py -m "not isolated" -v --tb=short

# Count phase 1 results
PHASE1_PASSED=$(pytest tests/test_account_deletion.py -m "not isolated" -v --tb=no 2>&1 | grep -oP '\d+(?= passed)' || echo "0")
PHASE1_FAILED=$(pytest tests/test_account_deletion.py -m "not isolated" -v --tb=no 2>&1 | grep -oP '\d+(?= failed)' || echo "0")

echo -e "\n${YELLOW}Phase 2: Running isolated tests individually${NC}"
echo "--------------------------------------"

# Run each isolated test separately
run_test "tests/test_account_deletion.py::TestRequestDeletionEndpoint::test_request_deletion_api_immediate"
run_test "tests/test_account_deletion.py::TestCancelDeletionEndpoint::test_cancel_deletion_api_success"
run_test "tests/test_account_deletion.py::TestCancelDeletionEndpoint::test_cancel_deletion_api_not_pending"
run_test "tests/test_account_deletion.py::TestDeletionStatusEndpoint::test_deletion_status_pending"

# Calculate totals
TOTAL_PASSED=$((PHASE1_PASSED + PASSED))
TOTAL_FAILED=$((PHASE1_FAILED + FAILED))
TOTAL_TESTS=$((TOTAL_PASSED + TOTAL_FAILED))

# Summary
echo -e "\n======================================"
echo "Test Suite Summary"
echo "======================================"
echo -e "Total Tests: ${TOTAL_TESTS}"
echo -e "${GREEN}Passed: ${TOTAL_PASSED}${NC}"
if [ $TOTAL_FAILED -gt 0 ]; then
    echo -e "${RED}Failed: ${TOTAL_FAILED}${NC}"
else
    echo -e "${GREEN}Failed: ${TOTAL_FAILED}${NC}"
fi
echo "======================================"

# Exit with appropriate code
if [ $TOTAL_FAILED -gt 0 ]; then
    exit 1
else
    echo -e "\n${GREEN}All tests passed! ✓${NC}\n"
    exit 0
fi
