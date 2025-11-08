"""
Quick script to test CSV batch files with enhanced error reporting
Run from backend directory: python ../test_data/test_csv_files.py
"""

import sys
sys.path.insert(0, '/app')

from app.core.csv_parser import parse_bulk_csv
from app.core.error_helpers import CSVErrorHelper, ErrorCategory
import os

def test_csv_file(filename):
    """Test a CSV file and print results"""
    filepath = os.path.join('/workspace/test_data', filename)

    print(f"\n{'='*80}")
    print(f"Testing: {filename}")
    print('='*80)

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            csv_content = f.read()

        allowed_voices = ['Professional', 'Casual', 'Witty', 'Technical']
        posts, errors = parse_bulk_csv(csv_content, allowed_voices)

        print(f"\n✅ Parsed {len(posts)} valid posts")

        if errors:
            print(f"⚠️  Found {len(errors)} errors:\n")

            # Create error summary
            summary = CSVErrorHelper.create_error_summary(errors)

            print(f"Summary:")
            print(f"  - Total errors: {summary['total']}")
            print(f"  - Error severity: {summary['errors']}")
            print(f"  - Warning severity: {summary['warnings']}")
            print(f"  - Affected rows: {summary['affected_rows']}")

            print(f"\nBy Category:")
            for category, count in summary['by_category'].items():
                print(f"  - {category}: {count}")

            print(f"\nDetailed Errors:")
            for i, error in enumerate(errors[:5], 1):  # Show first 5
                print(f"\n  {i}. Row {error['row']}, Column: {error['column']}")
                print(f"     Message: {error['message']}")
                print(f"     Category: {error['category']}")
                print(f"     Severity: {error['severity']}")
                print(f"     Suggestion: {error['suggestion'][:100]}...")
                print(f"     Docs: {error['docsUrl']}")

            if len(errors) > 5:
                print(f"\n  ... and {len(errors) - 5} more errors")
        else:
            print("✨ No errors found - all rows are valid!")

    except Exception as e:
        print(f"❌ Error processing file: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    print("\n" + "="*80)
    print("CSV Enhanced Error System - Batch File Testing")
    print("="*80)

    test_files = [
        'batch1_valid.csv',
        'batch2_with_errors.csv',
        'batch3_edge_cases.csv'
    ]

    for filename in test_files:
        test_csv_file(filename)

    print("\n" + "="*80)
    print("Testing Complete!")
    print("="*80 + "\n")
