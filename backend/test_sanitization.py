# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Test script for input sanitization.

Tests HTML sanitization, XSS protection, and NoSQL injection prevention.
"""
import sys
sys.path.insert(0, '/app')

from app.core.input_sanitization import (
    sanitize_html,
    sanitize_text,
    sanitize_mongodb_query,
    sanitize_user_input,
    validate_object_id
)

print("=" * 70)
print("INPUT SANITIZATION TESTS")
print("=" * 70)

# Test 1: XSS Protection
print("\n[TEST 1] XSS Protection")
xss_inputs = [
    '<script>alert("XSS")</script>',
    '<img src=x onerror="alert(\'XSS\')">',
    '<a href="javascript:alert()">Click me</a>',
    '<iframe src="evil.com"></iframe>',
]

for inp in xss_inputs:
    result = sanitize_html(inp)
    print(f"  Input:  {inp[:50]}")
    print(f"  Output: {result[:50] if result else '(removed)'}")
    print()

# Test 2: Safe HTML Preservation
print("\n[TEST 2] Safe HTML Preservation")
safe_html = '<p>Hello <strong>world</strong></p><a href="https://example.com">Link</a>'
result = sanitize_html(safe_html)
print(f"  Input:  {safe_html}")
print(f"  Output: {result}")
print()

# Test 3: Text Sanitization
print("\n[TEST 3] Plain Text Sanitization")
text_with_html = '<script>alert("XSS")</script>Hello World'
result = sanitize_text(text_with_html)
print(f"  Input:  {text_with_html}")
print(f"  Output: {result}")
print()

# Test 4: NoSQL Injection Protection
print("\n[TEST 4] NoSQL Injection Protection")
nosql_queries = [
    {"username": {"$ne": None}},
    {"email": {"$gt": ""}},
    {"password": {"$regex": ".*"}},
    {"username": "safe@example.com"},  # Safe query
]

for query in nosql_queries:
    result = sanitize_mongodb_query(query)
    print(f"  Input:  {query}")
    print(f"  Output: {result}")
    print()

# Test 5: ObjectId Validation
print("\n[TEST 5] ObjectId Validation")
object_ids = [
    ("507f1f77bcf86cd799439011", True),
    ("invalid", False),
    ("507f1f77bcf86cd79943901", False),  # Too short
    ("507f1f77bcf86cd799439011x", False),  # Invalid char
]

for oid, expected in object_ids:
    result = validate_object_id(oid)
    status = "✅" if result == expected else "❌"
    print(f"  {status} {oid}: {result}")

# Test 6: Combined User Input
print("\n[TEST 6] Combined User Input Sanitization")
user_inputs = [
    ("Plain text", False),
    ("<p>Rich text</p>", True),
    ("<script>alert()</script>Plain", False),
    ("<script>alert()</script><p>Rich</p>", True),
]

for inp, allow_html in user_inputs:
    result = sanitize_user_input(inp, allow_html=allow_html)
    print(f"  Input (allow_html={allow_html}): {inp[:40]}")
    print(f"  Output: {result[:40] if result else '(removed)'}")
    print()

print("=" * 70)
print("ALL TESTS COMPLETE")
print("=" * 70)
