# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for SEO Analysis functionality.

Tests the internal SEO analysis engine including:
- Readability scoring (Flesch Reading Ease)
- Keyword density and placement
- Content structure analysis
- Length optimization
- Re-scoring after content changes
"""
import pytest
import pytest_asyncio
from bson import ObjectId
from datetime import datetime


# ============================================================================
# FIXTURES
# ============================================================================

@pytest_asyncio.fixture
async def test_post_for_seo(authenticated_client, test_project, test_db):
    """Create a test post with content for SEO analysis."""
    users = await test_db.users.find().to_list(length=1)
    user_id = users[0]["_id"]

    post_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": user_id,
        "status": "draft",
        "title": "Complete Guide to Python Testing",
        "bodyMd": """# Introduction to Python Testing

Python testing is essential for maintaining code quality. This comprehensive guide covers everything you need to know about testing in Python.

## Why Testing Matters

Testing helps catch bugs early and ensures your code works as expected. Good testing practices improve code reliability and maintainability.

## Types of Tests

There are several types of tests you should know:

### Unit Tests

Unit tests verify individual functions work correctly. They are fast and easy to write.

### Integration Tests

Integration tests check that different parts of your system work together properly.

### End-to-End Tests

E2E tests validate the entire application flow from start to finish.

## Testing Frameworks

Python has excellent testing frameworks. The most popular are pytest and unittest.

### pytest

pytest is the modern choice for Python testing. It has a simple syntax and powerful features.

### unittest

unittest is Python's built-in testing framework. It's based on JUnit patterns.

## Best Practices

Follow these best practices for effective testing:

1. Write tests before fixing bugs
2. Keep tests simple and focused
3. Use descriptive test names
4. Mock external dependencies
5. Run tests frequently

## Conclusion

Testing is crucial for Python development. Start testing today to improve your code quality.""",
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "deletedAt": None,
    }

    result = await test_db.posts.insert_one(post_doc)
    post_doc["_id"] = result.inserted_id
    post_doc["id"] = str(result.inserted_id)

    return post_doc


@pytest_asyncio.fixture
async def short_post_for_seo(authenticated_client, test_project, test_db):
    """Create a short post for testing length scoring."""
    users = await test_db.users.find().to_list(length=1)
    user_id = users[0]["_id"]

    post_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": user_id,
        "status": "draft",
        "title": "Quick Python Tip",
        "bodyMd": "# Quick Tip\n\nUse list comprehensions for cleaner code.",
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "deletedAt": None,
    }

    result = await test_db.posts.insert_one(post_doc)
    post_doc["_id"] = result.inserted_id
    post_doc["id"] = str(result.inserted_id)

    return post_doc


# ============================================================================
# SEO ANALYSIS TESTS
# ============================================================================

@pytest.mark.asyncio
async def test_analyze_seo_basic(authenticated_client, test_post_for_seo):
    """Test basic SEO analysis without target keyword."""
    response = await authenticated_client.post(
        f"/api/v1/posts/{test_post_for_seo['id']}/analyze-seo"
    )

    assert response.status_code == 200
    data = response.json()

    # Verify response structure
    assert data["success"] is True
    assert data["postId"] == test_post_for_seo["id"]
    assert "analysis" in data

    analysis = data["analysis"]

    # Verify all score fields present
    assert "overallScore" in analysis
    assert "readabilityScore" in analysis
    assert "keywordScore" in analysis
    assert "structureScore" in analysis
    assert "lengthScore" in analysis

    # Scores should be 0-100
    assert 0 <= analysis["overallScore"] <= 100
    assert 0 <= analysis["readabilityScore"] <= 100
    assert 0 <= analysis["keywordScore"] <= 100
    assert 0 <= analysis["structureScore"] <= 100
    assert 0 <= analysis["lengthScore"] <= 100

    # Verify readability metrics
    assert "fleschReadingEase" in analysis
    assert "readingLevel" in analysis
    assert analysis["readingLevel"] in [
        "Very Easy", "Easy", "Standard", "Difficult", "Very Difficult"
    ]

    # Verify structure metrics
    assert "headingCount" in analysis
    assert "paragraphCount" in analysis
    assert "sentenceCount" in analysis
    assert "wordCount" in analysis

    # Verify content has reasonable metrics
    assert analysis["wordCount"] > 100  # Good length post
    assert analysis["headingCount"]["h1"] >= 1  # Has title
    assert analysis["headingCount"]["h2"] >= 1  # Has sections

    # Verify recommendations exist
    assert "recommendations" in analysis
    assert "warnings" in analysis
    assert isinstance(analysis["recommendations"], list)
    assert isinstance(analysis["warnings"], list)


@pytest.mark.asyncio
async def test_analyze_seo_with_keyword(authenticated_client, test_post_for_seo):
    """Test SEO analysis with target keyword."""
    response = await authenticated_client.post(
        f"/api/v1/posts/{test_post_for_seo['id']}/analyze-seo?target_keyword=python testing"
    )

    assert response.status_code == 200
    data = response.json()
    analysis = data["analysis"]

    # Verify keyword analysis fields
    assert analysis["targetKeyword"] == "python testing"
    assert "keywordDensity" in analysis
    assert "keywordCount" in analysis
    assert "keywordInTitle" in analysis
    assert "keywordInFirstParagraph" in analysis
    assert "keywordInHeadings" in analysis

    # Keyword should appear in content
    assert analysis["keywordCount"] > 0
    assert analysis["keywordDensity"] > 0

    # Keyword appears in title
    assert analysis["keywordInTitle"] is True

    # Keyword should affect overall score
    assert analysis["keywordScore"] > 0


@pytest.mark.asyncio
async def test_analyze_seo_saves_to_post(authenticated_client, test_post_for_seo, test_db):
    """Test that SEO analysis is saved to the post document."""
    # Run analysis
    response = await authenticated_client.post(
        f"/api/v1/posts/{test_post_for_seo['id']}/analyze-seo?target_keyword=python"
    )

    assert response.status_code == 200

    # Verify analysis was saved to database
    post = await test_db.posts.find_one({"_id": test_post_for_seo["_id"]})
    assert "internalSeoAnalysis" in post
    assert post["internalSeoAnalysis"]["targetKeyword"] == "python"
    assert "analyzedAt" in post["internalSeoAnalysis"]
    assert post["internalSeoAnalysis"]["overallScore"] > 0


@pytest.mark.asyncio
async def test_get_seo_analysis(authenticated_client, test_post_for_seo, test_db):
    """Test retrieving stored SEO analysis."""
    # First, analyze the post
    await authenticated_client.post(
        f"/api/v1/posts/{test_post_for_seo['id']}/analyze-seo?target_keyword=testing"
    )

    # Now retrieve the analysis
    response = await authenticated_client.get(
        f"/api/v1/posts/{test_post_for_seo['id']}/seo-analysis"
    )

    assert response.status_code == 200
    data = response.json()

    assert data["postId"] == test_post_for_seo["id"]
    assert "internalAnalysis" in data
    assert data["internalAnalysis"] is not None
    assert data["internalAnalysis"]["targetKeyword"] == "testing"
    assert data["internalAnalysis"]["overallScore"] > 0


@pytest.mark.asyncio
async def test_get_seo_analysis_not_yet_analyzed(authenticated_client, test_post_for_seo):
    """Test retrieving SEO analysis for post that hasn't been analyzed."""
    response = await authenticated_client.get(
        f"/api/v1/posts/{test_post_for_seo['id']}/seo-analysis"
    )

    assert response.status_code == 200
    data = response.json()

    assert data["postId"] == test_post_for_seo["id"]
    assert "internalAnalysis" in data
    assert data["internalAnalysis"] is None


@pytest.mark.asyncio
async def test_rescore_seo_after_content_change(authenticated_client, test_post_for_seo, test_db):
    """Test that re-analyzing after content change gives different scores."""
    # Initial analysis
    response1 = await authenticated_client.post(
        f"/api/v1/posts/{test_post_for_seo['id']}/analyze-seo?target_keyword=python"
    )
    initial_score = response1.json()["analysis"]["overallScore"]
    initial_keyword_count = response1.json()["analysis"]["keywordCount"]

    # Update post to add more keyword occurrences
    await test_db.posts.update_one(
        {"_id": test_post_for_seo["_id"]},
        {
            "$set": {
                "bodyMd": test_post_for_seo["bodyMd"] + "\n\n## More About Python\n\nPython is great. Python is powerful. Python is versatile.",
                "updatedAt": datetime.utcnow()
            }
        }
    )

    # Re-analyze
    response2 = await authenticated_client.post(
        f"/api/v1/posts/{test_post_for_seo['id']}/analyze-seo?target_keyword=python"
    )
    new_score = response2.json()["analysis"]["overallScore"]
    new_keyword_count = response2.json()["analysis"]["keywordCount"]

    # Keyword count should increase
    assert new_keyword_count > initial_keyword_count

    # Score may change (could increase or decrease depending on other factors)
    # Just verify we got a new analysis
    assert response2.json()["analysis"]["analyzedAt"] != response1.json()["analysis"]["analyzedAt"]


@pytest.mark.asyncio
async def test_seo_analysis_short_content(authenticated_client, short_post_for_seo):
    """Test SEO analysis on short content."""
    response = await authenticated_client.post(
        f"/api/v1/posts/{short_post_for_seo['id']}/analyze-seo"
    )

    assert response.status_code == 200
    analysis = response.json()["analysis"]

    # Short content should have lower length score
    assert analysis["wordCount"] < 50
    assert analysis["lengthScore"] < 80  # Penalized for being too short

    # Should have warnings about length
    warnings = [w.lower() for w in analysis["warnings"]]
    assert any("short" in w or "length" in w for w in warnings)


@pytest.mark.asyncio
async def test_seo_analysis_empty_content(authenticated_client, test_project, test_db):
    """Test SEO analysis fails on empty content."""
    users = await test_db.users.find().to_list(length=1)
    user_id = users[0]["_id"]

    # Create post with no content
    post_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": user_id,
        "status": "draft",
        "title": "Empty Post",
        "bodyMd": "",
        "createdAt": datetime.utcnow(),
    }
    result = await test_db.posts.insert_one(post_doc)
    post_id = str(result.inserted_id)

    response = await authenticated_client.post(
        f"/api/v1/posts/{post_id}/analyze-seo"
    )

    assert response.status_code == 400
    assert "no content" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_seo_analysis_ownership_validation(authenticated_client, test_project, test_db):
    """Test cannot analyze another user's post."""
    # Create post owned by different user
    other_user_id = ObjectId()
    post_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": other_user_id,
        "status": "draft",
        "title": "Other User Post",
        "bodyMd": "Content here",
        "createdAt": datetime.utcnow(),
    }
    result = await test_db.posts.insert_one(post_doc)
    other_post_id = str(result.inserted_id)

    response = await authenticated_client.post(
        f"/api/v1/posts/{other_post_id}/analyze-seo"
    )

    assert response.status_code == 404  # Post not found (ownership check)


@pytest.mark.asyncio
async def test_seo_analysis_keyword_placement_scoring(authenticated_client, test_post_for_seo):
    """Test keyword placement affects scoring."""
    # Analyze with keyword that appears in title
    response1 = await authenticated_client.post(
        f"/api/v1/posts/{test_post_for_seo['id']}/analyze-seo?target_keyword=python"
    )
    analysis1 = response1.json()["analysis"]

    # Analyze with keyword that doesn't appear in title
    response2 = await authenticated_client.post(
        f"/api/v1/posts/{test_post_for_seo['id']}/analyze-seo?target_keyword=javascript"
    )
    analysis2 = response2.json()["analysis"]

    # Keyword in title should score higher
    assert analysis1["keywordInTitle"] is True
    assert analysis2["keywordInTitle"] is False

    # "python" should have better keyword score (appears in title + content)
    assert analysis1["keywordScore"] > analysis2["keywordScore"]


@pytest.mark.asyncio
async def test_seo_analysis_structure_scoring(authenticated_client, test_post_for_seo):
    """Test content structure affects scoring."""
    response = await authenticated_client.post(
        f"/api/v1/posts/{test_post_for_seo['id']}/analyze-seo"
    )

    analysis = response.json()["analysis"]

    # Well-structured content should have good structure score
    assert analysis["structureScore"] > 60  # Has H1, H2, H3 headings

    # Verify heading breakdown
    assert analysis["headingCount"]["h1"] > 0
    assert analysis["headingCount"]["h2"] > 0
    assert analysis["headingCount"]["h3"] > 0


@pytest.mark.asyncio
async def test_seo_analysis_readability_metrics(authenticated_client, test_post_for_seo):
    """Test readability metrics are calculated."""
    response = await authenticated_client.post(
        f"/api/v1/posts/{test_post_for_seo['id']}/analyze-seo"
    )

    analysis = response.json()["analysis"]

    # Verify readability metrics
    assert "fleschReadingEase" in analysis
    assert 0 <= analysis["fleschReadingEase"] <= 100

    # Verify reading level is assigned
    assert analysis["readingLevel"] in [
        "Very Easy", "Easy", "Standard", "Difficult", "Very Difficult"
    ]

    # Verify sentence/paragraph averages
    assert analysis["avgSentenceLength"] > 0
    assert analysis["avgParagraphLength"] > 0


@pytest.mark.asyncio
async def test_seo_analysis_invalid_post_id(authenticated_client):
    """Test SEO analysis with invalid post ID format."""
    response = await authenticated_client.post(
        "/api/v1/posts/invalid-id/analyze-seo"
    )

    assert response.status_code == 400
    assert "invalid" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_seo_analysis_nonexistent_post(authenticated_client):
    """Test SEO analysis with nonexistent post ID."""
    fake_id = str(ObjectId())

    response = await authenticated_client.post(
        f"/api/v1/posts/{fake_id}/analyze-seo"
    )

    assert response.status_code == 404


