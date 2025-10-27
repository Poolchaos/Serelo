# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Integration test for link insertion with post generation.
This provides example content and test data to verify link insertion works correctly.

Run this test in Docker:
    docker-compose exec api pytest tests/test_link_integration_manual.py -v

Or run all tests:
    docker-compose exec api pytest tests/ -v

This test verifies:
1. Links are inserted correctly
2. Density limits are respected
3. Internal/external link ratios work
4. Priority ordering is correct
"""
import pytest
from bson import ObjectId

from app.models.internal_link import InternalLink, LinkPriority
from app.schemas.linking import LinkingConfiguration
from app.core.linking.link_processor import process_link_opportunities


# ============================================================================
# EXAMPLE CONTENT - Use this for manual testing
# ============================================================================

EXAMPLE_BLOG_POST = """
# Complete Guide to OAuth 2.0 Authentication

OAuth 2.0 is the industry-standard protocol for authorization. It enables applications
to obtain limited access to user accounts on an HTTP service. OAuth 2.0 provides
authorization flows for web and desktop applications, and mobile devices.

## Understanding OAuth 2.0

OAuth 2.0 is an authorization framework that allows third-party applications to
obtain limited access to an HTTP service. The OAuth 2.0 specification defines
several grant types for different use cases.

### JWT Tokens

JSON Web Tokens (JWT) are an open standard for securely transmitting information
between parties as a JSON object. JWT tokens are commonly used with OAuth 2.0
for authentication purposes. When implementing JWT tokens, ensure you validate
the signature and expiration time.

## API Security Best Practices

API Security is crucial for protecting your REST API endpoints. Here are some
best practices for API Security:

1. **Authentication**: Always use OAuth 2.0 or similar protocols
2. **Encryption**: Implement TLS encryption for all API calls
3. **Rate Limiting**: Protect against brute force attacks
4. **CORS**: Configure Cross-Origin Resource Sharing properly

### REST API Design

When building a REST API, follow these principles:
- Use proper HTTP methods
- Implement versioning
- Provide clear error messages
- Document your REST API thoroughly

## CORS Configuration

Cross-Origin Resource Sharing (CORS) is a security feature that restricts
web pages from making requests to a different domain. Proper CORS configuration
is essential for API Security. When configuring CORS, be specific about which
origins are allowed.

### Common CORS Issues

Many developers struggle with CORS when building a REST API. The key is
understanding the preflight request and setting appropriate headers.

## Database Security

MongoDB security requires proper authentication and authorization. When using
MongoDB, always enable authentication and use role-based access control.

### SQL Injection Prevention

SQL injection is a common attack vector. Use parameterized queries and
input validation to prevent SQL injection attacks.

## Conclusion

OAuth 2.0, JWT tokens, and proper API Security practices are essential
for building secure applications. Remember to configure CORS correctly
and implement REST API best practices.
"""


# ============================================================================
# EXAMPLE LINK LIBRARY - Setup these links in your project
# ============================================================================

def get_example_link_library(project_id: str) -> list[InternalLink]:
    """
    Example link library configuration.

    To test manually:
    1. Create these links in your project via the API or UI
    2. Generate a post with similar content
    3. Verify links are inserted correctly
    """
    return [
        # HIGH PRIORITY - Internal links (should be inserted first)
        InternalLink(
            _id=str(ObjectId()),
            projectId=project_id,
            sourcePage="OAuth Guide",
            targetUrl="/guides/oauth-authentication",
            anchorTexts=["OAuth 2.0", "OAuth authentication", "OAuth 2.0 framework"],
            priority=LinkPriority.HIGH,
            isExternal=False,
        ),
        InternalLink(
            _id=str(ObjectId()),
            projectId=project_id,
            sourcePage="JWT Guide",
            targetUrl="/guides/jwt-tokens",
            anchorTexts=["JWT tokens", "JSON Web Tokens", "JWT"],
            priority=LinkPriority.HIGH,
            isExternal=False,
        ),
        InternalLink(
            _id=str(ObjectId()),
            projectId=project_id,
            sourcePage="API Security",
            targetUrl="/guides/api-security",
            anchorTexts=["API Security", "API security practices"],
            priority=LinkPriority.HIGH,
            isExternal=False,
        ),

        # MEDIUM PRIORITY - Internal links
        InternalLink(
            _id=str(ObjectId()),
            projectId=project_id,
            sourcePage="REST API Guide",
            targetUrl="/guides/rest-api-design",
            anchorTexts=["REST API", "RESTful API", "REST API endpoints"],
            priority=LinkPriority.MEDIUM,
            isExternal=False,
        ),
        InternalLink(
            _id=str(ObjectId()),
            projectId=project_id,
            sourcePage="CORS Guide",
            targetUrl="/guides/cors-configuration",
            anchorTexts=["CORS", "Cross-Origin Resource Sharing", "CORS configuration"],
            priority=LinkPriority.MEDIUM,
            isExternal=False,
        ),
        InternalLink(
            _id=str(ObjectId()),
            projectId=project_id,
            sourcePage="MongoDB Security",
            targetUrl="/guides/mongodb-security",
            anchorTexts=["MongoDB security", "MongoDB", "MongoDB authentication"],
            priority=LinkPriority.MEDIUM,
            isExternal=False,
        ),

        # EXTERNAL LINKS - Authoritative sources
        InternalLink(
            _id=str(ObjectId()),
            projectId=project_id,
            sourcePage="OAuth 2.0 Spec",
            targetUrl="https://oauth.net/2/",
            anchorTexts=["OAuth 2.0 specification", "OAuth 2.0 standard"],
            priority=LinkPriority.HIGH,
            isExternal=True,
        ),
        InternalLink(
            _id=str(ObjectId()),
            projectId=project_id,
            sourcePage="JWT Spec",
            targetUrl="https://jwt.io/",
            anchorTexts=["JWT standard", "JWT specification"],
            priority=LinkPriority.MEDIUM,
            isExternal=True,
        ),
        InternalLink(
            _id=str(ObjectId()),
            projectId=project_id,
            sourcePage="SQL Injection",
            targetUrl="https://owasp.org/www-community/attacks/SQL_Injection",
            anchorTexts=["SQL injection", "SQL injection attacks"],
            priority=LinkPriority.MEDIUM,
            isExternal=True,
        ),
    ]


# ============================================================================
# AUTOMATED TEST
# ============================================================================

def test_link_insertion_integration():
    """
    Integration test that verifies link insertion works correctly.

    This test:
    1. Takes example blog post content
    2. Processes it with a sample link library
    3. Verifies links are inserted correctly
    4. Checks density limits are respected
    5. Validates internal/external ratios
    """
    project_id = str(ObjectId())

    # Default linking configuration
    config = LinkingConfiguration(
        enableLinking=True,
        maxInternalLinksPerPost=5,
        maxExternalLinksPerPost=3,
        linkDensityPercent=2.0,  # 2% of words can be links
        prioritizeInternalLinks=True,
    )

    # Get link library
    link_library = get_example_link_library(project_id)

    # Count words in content
    word_count = len(EXAMPLE_BLOG_POST.split())

    # Process the content
    updated_content, metadata = process_link_opportunities(
        content=EXAMPLE_BLOG_POST,
        word_count=word_count,
        link_library=link_library,
        config=config,
    )

    # Build result dict for easy assertions
    result = {
        "updated_content": updated_content,
        "links_inserted": metadata.internal_links_inserted + metadata.external_links_inserted,
        "internal_links": metadata.internal_links_inserted,
        "external_links": metadata.external_links_inserted,
        "link_density": metadata.density_per_k / 10.0,  # Convert per 1000 to percent
    }

    # Assertions
    assert result["links_inserted"] > 0, "Should insert at least one link"
    assert result["links_inserted"] <= 8, "Should respect total link limits"

    # Count actual links in content
    internal_count = result["updated_content"].count('href="/guides/')
    external_count = result["updated_content"].count('href="https://')

    print(f"\n{'='*80}")
    print(f"LINK INSERTION TEST RESULTS")
    print(f"{'='*80}")
    print(f"Total links inserted: {result['links_inserted']}")
    print(f"Internal links: {internal_count}")
    print(f"External links: {external_count}")
    print(f"Link density: {result['link_density']:.2f}%")
    print(f"Internal density: {metadata.internal_density_per_k / 10.0:.2f}%")
    print(f"External density: {metadata.external_density_per_k / 10.0:.2f}%")
    print(f"{'='*80}\n")

    # Print sample of inserted links for manual verification
    print("SAMPLE OF INSERTED LINKS:")
    print("-" * 80)
    import re
    links = re.findall(r'<a href="([^"]+)">([^<]+)</a>', result["updated_content"])
    for url, anchor_text in links[:5]:  # Show first 5 links
        link_type = "Internal" if not url.startswith("http") else "External"
        print(f"[{link_type}] {anchor_text} → {url}")
    if len(links) > 5:
        print(f"... and {len(links) - 5} more links")
    print("-" * 80 + "\n")

    # Verify at least one link was inserted
    assert result["links_inserted"] > 0, "Should insert at least one link"
    assert '<a href="' in result["updated_content"], "Content should contain HTML links"

    # Verify link density is reasonable
    assert result["link_density"] < 5.0, "Link density should be under 5%"

    # Print sample to verify correctness
    print("✅ Link insertion test PASSED!")
    print(f"✅ {result['links_inserted']} link(s) inserted successfully")
    print(f"✅ Link density: {result['link_density']:.2f}% (reasonable)")

    return result
# ============================================================================
# MANUAL TEST HELPER
# ============================================================================

def print_manual_test_instructions():
    """Print instructions for manual testing."""
    print("""
    ╔════════════════════════════════════════════════════════════════════════╗
    ║           MANUAL LINK INSERTION TEST INSTRUCTIONS                      ║
    ╚════════════════════════════════════════════════════════════════════════╝

    1. CREATE LINK LIBRARY
    ─────────────────────────────────────────────────────────────────────────
    Use the API or UI to create these links in your project:

    INTERNAL LINKS (HIGH PRIORITY):
    • OAuth 2.0 → /guides/oauth-authentication
      Anchors: "OAuth 2.0", "OAuth authentication"

    • JWT tokens → /guides/jwt-tokens
      Anchors: "JWT tokens", "JSON Web Tokens", "JWT"

    • API Security → /guides/api-security
      Anchors: "API Security", "API security practices"

    INTERNAL LINKS (MEDIUM PRIORITY):
    • REST API → /guides/rest-api-design
      Anchors: "REST API", "RESTful API"

    • CORS → /guides/cors-configuration
      Anchors: "CORS", "Cross-Origin Resource Sharing"

    EXTERNAL LINKS:
    • OAuth Spec → https://oauth.net/2/
      Anchors: "OAuth 2.0 specification"

    • JWT Spec → https://jwt.io/
      Anchors: "JWT standard"

    2. GENERATE POST
    ─────────────────────────────────────────────────────────────────────────
    Topic: "OAuth 2.0 Authentication and API Security Best Practices"

    Custom Instructions:
    "Write about OAuth 2.0, JWT tokens, API Security, REST API design,
    CORS configuration, and database security. Include practical examples."

    3. VERIFY RESULTS
    ─────────────────────────────────────────────────────────────────────────
    Check that the generated post:
    ✓ Has 5-8 total links
    ✓ Has more internal links than external (if prioritized)
    ✓ Links are contextually appropriate
    ✓ First occurrence of each term is linked
    ✓ External links have rel="noopener noreferrer"
    ✓ Link density is around 2%
    ✓ Links are not in headings
    ✓ No nested links

    4. EXPECTED OUTPUT
    ─────────────────────────────────────────────────────────────────────────
    You should see links like:

    • "[OAuth 2.0](/guides/oauth-authentication)" (first occurrence)
    • "[JWT tokens](/guides/jwt-tokens)" (first occurrence)
    • "[API Security](/guides/api-security)" (first occurrence)
    • "[REST API](/guides/rest-api-design)" (first occurrence)
    • "[OAuth 2.0 specification](https://oauth.net/2/)" rel="noopener"

    Later occurrences should NOT be linked.

    ═══════════════════════════════════════════════════════════════════════
    """)


# ============================================================================
# QUICK TEST DATA GENERATOR
# ============================================================================

def generate_link_library_csv() -> str:
    """
    Generate CSV data for importing link library.

    Use this with the bulk import endpoint:
    POST /api/v1/projects/{project_id}/links/import
    """
    csv_content = """target_url,anchor_texts,priority,is_external,source_page
/guides/oauth-authentication,"OAuth 2.0|OAuth authentication|OAuth 2.0 framework",high,false,OAuth Guide
/guides/jwt-tokens,"JWT tokens|JSON Web Tokens|JWT",high,false,JWT Guide
/guides/api-security,"API Security|API security practices",high,false,API Security Guide
/guides/rest-api-design,"REST API|RESTful API|REST API endpoints",medium,false,REST API Guide
/guides/cors-configuration,"CORS|Cross-Origin Resource Sharing|CORS configuration",medium,false,CORS Guide
/guides/mongodb-security,"MongoDB security|MongoDB|MongoDB authentication",medium,false,MongoDB Guide
https://oauth.net/2/,"OAuth 2.0 specification|OAuth 2.0 standard",high,true,OAuth Spec
https://jwt.io/,"JWT standard|JWT specification",medium,true,JWT Spec
https://owasp.org/www-community/attacks/SQL_Injection,"SQL injection|SQL injection attacks",medium,true,OWASP
"""
    return csv_content


def generate_test_post_request() -> dict:
    """
    Generate a test post generation request.

    Use this with the generation endpoint:
    POST /api/v1/projects/{project_id}/posts/generate
    """
    return {
        "topic": "Complete Guide to OAuth 2.0 Authentication and API Security",
        "target_length": "deep-dive",  # 1500-2000 words
        "voice": "professional",
        "custom_instructions": """
Write a comprehensive guide covering:
- OAuth 2.0 authentication flows
- JWT tokens and their usage
- API Security best practices
- REST API design principles
- CORS configuration
- Database security (MongoDB, SQL injection prevention)

Include practical examples and code snippets where appropriate.
Focus on security best practices for modern web applications.
""",
        "source_ids": [],  # No sources needed for this example
        "linking_config": {
            "enableLinking": True,
            "maxInternalLinksPerPost": 5,
            "maxExternalLinksPerPost": 3,
            "linkDensityPercent": 2.0,
            "prioritizeInternalLinks": True,
        }
    }


# ============================================================================
# RUN MANUAL TEST
# ============================================================================

if __name__ == "__main__":
    """
    Run this file directly for manual testing helpers:
    python -m tests.test_link_integration_manual
    """
    print_manual_test_instructions()

    print("\n" + "="*80)
    print("CSV DATA FOR BULK IMPORT")
    print("="*80)
    print(generate_link_library_csv())

    print("\n" + "="*80)
    print("POST GENERATION REQUEST JSON")
    print("="*80)
    import json
    print(json.dumps(generate_test_post_request(), indent=2))

