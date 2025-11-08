"""
Quick script to test CSV batch files with enhanced error reporting
"""

from app.core.csv_parser import parse_bulk_csv
from app.core.error_helpers import CSVErrorHelper
import os

# Test CSV content directly
test_files = {
    'batch1_valid.csv': """topic,voice,custom_instructions
Best practices for API security,Professional,Focus on authentication and authorization
Getting started with React hooks,Casual,Include code examples
Understanding microservices architecture,Technical,Cover service discovery and load balancing
Top 10 productivity tips for developers,Witty,Make it fun and engaging
Introduction to machine learning concepts,Professional,Keep it beginner-friendly""",
    
    'batch2_with_errors.csv': """topic,voice,custom_instructions
,Professional,This row is missing a topic - should show error
Valid topic here,InvalidVoiceOption,This has an invalid voice - should show warning
Another valid topic,Casual,This should work fine
,Witty,Another missing topic - should show error
SQL injection prevention,Technical,Valid row with technical voice
,,Both topic and voice missing - should show error
Performance optimization tips,,Valid topic without voice - should work (uses default)
Docker best practices,Professional,Another valid row
Kubernetes deployment strategies,WrongVoice,Invalid voice again - should show warning
Cloud architecture patterns,Technical,Final valid row""",
    
    'batch3_edge_cases.csv': """topic,voice,custom_instructions
Test with extra spaces   ,  Professional  ,  Instructions with spaces  
Topic with "quotes" and special chars!@#,Casual,Test special characters
Very long topic name,Witty,Testing length limits
,,,All fields empty - should error
Test XSS,Professional,Testing special chars
Test SQL,Technical,Testing injection
Test paths,Casual,Testing traversal
Normal topic after tests,Professional,Should work normally
Topic_with_underscores,Witty,Testing various characters
TOPIC IN ALL CAPS,Professional,Testing case sensitivity"""
}

def test_csv_content(filename, csv_content):
    """Test CSV content and print results"""
    print(f"\n{'='*80}")
    print(f"Testing: {filename}")
    print('='*80)
    
    try:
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
                print(f"     Suggestion: {error['suggestion'][:80]}...")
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
    
    for filename, csv_content in test_files.items():
        test_csv_content(filename, csv_content)
    
    print("\n" + "="*80)
    print("✨ Testing Complete!")
    print("="*80 + "\n")
