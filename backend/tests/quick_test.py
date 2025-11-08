#!/usr/bin/env python3
"""Quick test of CSV error enhancement system"""

from app.core.csv_parser import parse_bulk_csv
from app.core.error_helpers import CSVErrorHelper

# Test CSV with errors
csv_content = """topic,voice,custom_instructions
,Professional,Missing topic - should show error
Valid topic,InvalidVoice,Invalid voice - should show warning
Another valid topic,Casual,This should work
SQL injection,Technical,Valid row"""

print("Testing CSV Error Enhancement System")
print("=" * 60)

allowed_voices = ['Professional', 'Casual', 'Witty', 'Technical']
posts, errors = parse_bulk_csv(csv_content, allowed_voices)

print(f"\n✅ Parsed {len(posts)} valid posts")
print(f"⚠️  Found {len(errors)} errors\n")

if errors:
    summary = CSVErrorHelper.create_error_summary(errors)
    
    print("Summary:")
    print(f"  Total: {summary['total']}")
    print(f"  Errors: {summary['errors']}")
    print(f"  Warnings: {summary['warnings']}")
    print(f"  Affected rows: {summary['affected_rows']}")
    
    print("\nBy Category:")
    for cat, count in summary['by_category'].items():
        print(f"  {cat}: {count}")
    
    print("\nDetailed Errors:")
    for err in errors:
        print(f"\n  Row {err['row']} - {err['column']}")
        print(f"    Message: {err['message']}")
        print(f"    Category: {err['category']}")
        print(f"    Severity: {err['severity']}")
        print(f"    Suggestion: {err['suggestion'][:60]}...")
        print(f"    Docs: {err['docsUrl']}")

print("\n" + "=" * 60)
print("✨ Test complete!")
