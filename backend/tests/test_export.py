# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Tests for post export functionality (Release 0.7)."""
import pytest
import pytest_asyncio
from bson import ObjectId
from datetime import datetime


# ============================================================================
# FIXTURES
# ============================================================================

@pytest_asyncio.fixture
async def test_post(authenticated_client, test_project, test_db):
    """Create a test post with full content for export testing."""
    # Get user_id
    users = await test_db.users.find().to_list(length=1)
    user_id = users[0]["_id"]

    # Create active subscription for Pro plan (required for HTML export tests)
    await test_db.subscriptions.insert_one({
        "user_id": user_id,
        "plan_type": "pro",
        "status": "active",
        "createdAt": datetime.utcnow()
    })

    # Create post with comprehensive content
    post_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": user_id,
        "status": "published",
        "title": "Test Export Post",
        "bodyMd": "# Introduction\n\nThis is a test post for export.\n\n## Features\n\n- Feature 1\n- Feature 2\n\n```python\nprint('hello world')\n```",
        "seoMetadata": {
            "metaTitle": "Test SEO Title",
            "metaDescription": "This is a test description for SEO",
            "slug": "test-export-post",
            "keywords": ["test", "export", "markdown"]
        },
        "wordCount": 50,
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "deletedAt": None,
        "generationConfig": {
            "topic": "Test Topic",
            "sourceIds": ["source123"],
            "voice": "Professional"
        }
    }

    result = await test_db.posts.insert_one(post_doc)
    post_doc["_id"] = result.inserted_id
    post_doc["id"] = str(result.inserted_id)

    return post_doc


# ============================================================================
# MARKDOWN EXPORT TESTS
# ============================================================================

@pytest.mark.asyncio
async def test_export_post_markdown_success(authenticated_client, test_post):
    """Test successful Markdown export."""
    response = await authenticated_client.get(
        f"/api/v1/posts/{test_post['id']}/export?format=markdown"
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/markdown; charset=utf-8"
    assert "attachment" in response.headers["content-disposition"]
    assert ".md" in response.headers["content-disposition"]

    # Verify content structure
    content = response.text
    assert "---" in content  # YAML frontmatter delimiters
    assert "title:" in content
    assert "Test Export Post" in content
    assert "# Introduction" in content
    assert "Feature 1" in content


@pytest.mark.asyncio
async def test_export_post_markdown_includes_frontmatter(authenticated_client, test_post):
    """Test Markdown export includes comprehensive YAML frontmatter."""
    response = await authenticated_client.get(
        f"/api/v1/posts/{test_post['id']}/export?format=markdown"
    )

    content = response.text

    # Verify frontmatter fields
    assert "title: Test Export Post" in content or "title: 'Test Export Post'" in content
    assert "status: published" in content
    assert "wordCount: 50" in content
    assert "slug: test-export-post" in content
    assert "metaTitle:" in content
    assert "metaDescription:" in content
    assert "keywords:" in content
    assert "- test" in content
    assert "- export" in content


@pytest.mark.asyncio
async def test_export_post_markdown_filename(authenticated_client, test_post):
    """Test Markdown export uses sanitized post title as filename."""
    response = await authenticated_client.get(
        f"/api/v1/posts/{test_post['id']}/export?format=markdown"
    )

    disposition = response.headers["content-disposition"]
    assert "test-export-post.md" in disposition.lower()


# ============================================================================
# HTML EXPORT TESTS
# ============================================================================

@pytest.mark.asyncio
async def test_export_post_html_success(authenticated_client, test_post):
    """Test successful HTML export."""
    response = await authenticated_client.get(
        f"/api/v1/posts/{test_post['id']}/export?format=html"
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/html; charset=utf-8"
    assert "attachment" in response.headers["content-disposition"]
    assert ".html" in response.headers["content-disposition"]

    # Verify HTML structure
    content = response.text
    assert "<!DOCTYPE html>" in content
    assert "<html" in content
    assert "<head>" in content
    assert "<body>" in content
    assert "Test Export Post" in content


@pytest.mark.asyncio
async def test_export_post_html_includes_seo_meta(authenticated_client, test_post):
    """Test HTML export includes SEO meta tags."""
    response = await authenticated_client.get(
        f"/api/v1/posts/{test_post['id']}/export?format=html"
    )

    content = response.text

    # Verify SEO meta tags
    assert '<meta name="description"' in content
    assert "Test SEO Title" in content
    assert "This is a test description for SEO" in content
    assert '<meta name="keywords"' in content
    assert "test, export, markdown" in content

    # Verify Open Graph tags
    assert '<meta property="og:' in content
    assert '<meta name="twitter:' in content


@pytest.mark.asyncio
async def test_export_post_html_markdown_converted(authenticated_client, test_post):
    """Test HTML export converts Markdown to HTML."""
    response = await authenticated_client.get(
        f"/api/v1/posts/{test_post['id']}/export?format=html"
    )

    content = response.text

    # Verify Markdown converted to HTML
    assert "<h" in content  # Headers converted
    assert "<li>" in content  # List items converted
    assert "codehilite" in content or "<code>" in content  # Code blocks converted with syntax highlighting


# ============================================================================
# FORMAT VALIDATION TESTS
# ============================================================================

@pytest.mark.asyncio
async def test_export_post_invalid_format(authenticated_client, test_post):
    """Test export with invalid format returns 400."""
    response = await authenticated_client.get(
        f"/api/v1/posts/{test_post['id']}/export?format=pdf"
    )

    assert response.status_code == 400
    assert "invalid format" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_export_post_missing_format(authenticated_client, test_post):
    """Test export without format parameter returns 422."""
    response = await authenticated_client.get(
        f"/api/v1/posts/{test_post['id']}/export"
    )

    assert response.status_code == 422  # Validation error


# ============================================================================
# OWNERSHIP AND ACCESS CONTROL TESTS
# ============================================================================

@pytest.mark.asyncio
async def test_export_post_ownership_validation(authenticated_client, test_project, test_db):
    """Test cannot export another user's post."""
    # Create post owned by different user
    other_user_id = ObjectId()
    post_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": other_user_id,
        "status": "published",
        "title": "Other User's Post",
        "bodyMd": "Content",
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "deletedAt": None,
    }

    result = await test_db.posts.insert_one(post_doc)
    other_post_id = str(result.inserted_id)

    response = await authenticated_client.get(
        f"/api/v1/posts/{other_post_id}/export?format=markdown"
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_export_deleted_post(authenticated_client, test_post, test_db):
    """Test cannot export soft-deleted post."""
    # Soft delete the post
    await test_db.posts.update_one(
        {"_id": ObjectId(test_post["id"])},
        {"$set": {"deletedAt": datetime.utcnow()}}
    )

    response = await authenticated_client.get(
        f"/api/v1/posts/{test_post['id']}/export?format=markdown"
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_export_nonexistent_post(authenticated_client):
    """Test exporting non-existent post returns 404."""
    fake_id = str(ObjectId())
    response = await authenticated_client.get(
        f"/api/v1/posts/{fake_id}/export?format=markdown"
    )

    assert response.status_code == 404


# ============================================================================
# PROJECT EXPORT (ZIP) TESTS
# ============================================================================

@pytest.mark.asyncio
async def test_export_project_posts_success(authenticated_client, test_project, test_db):
    """Test successful project export as ZIP."""
    # Get user_id
    users = await test_db.users.find().to_list(length=1)
    user_id = users[0]["_id"]

    # Create multiple posts
    for i in range(3):
        post_doc = {
            "projectId": ObjectId(test_project["id"]),
            "userId": user_id,
            "status": "published",
            "title": f"Post {i+1}",
            "bodyMd": f"Content for post {i+1}",
            "seoMetadata": {"slug": f"post-{i+1}"},
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow(),
            "deletedAt": None,
        }
        await test_db.posts.insert_one(post_doc)

    response = await authenticated_client.get(
        f"/api/v1/posts/projects/{test_project['id']}/export?format=markdown"
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"
    assert ".zip" in response.headers["content-disposition"]

    # Verify it's a valid ZIP file
    import zipfile
    from io import BytesIO

    zip_content = BytesIO(response.content)
    with zipfile.ZipFile(zip_content, 'r') as zip_file:
        file_list = zip_file.namelist()
        assert len(file_list) == 3
        assert "post-1.md" in file_list
        assert "post-2.md" in file_list
        assert "post-3.md" in file_list


@pytest.mark.asyncio
async def test_export_project_posts_html_format(authenticated_client, test_project, test_db):
    """Test project export with HTML format."""
    # Get user_id
    users = await test_db.users.find().to_list(length=1)
    user_id = users[0]["_id"]

    # Create active subscription for Pro plan (required for HTML export)
    await test_db.subscriptions.insert_one({
        "user_id": user_id,
        "plan_type": "pro",
        "status": "active",
        "createdAt": datetime.utcnow()
    })

    # Create post
    post_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": user_id,
        "status": "published",
        "title": "HTML Post",
        "bodyMd": "# Content",
        "seoMetadata": {"slug": "html-post"},
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "deletedAt": None,
    }
    await test_db.posts.insert_one(post_doc)

    response = await authenticated_client.get(
        f"/api/v1/posts/projects/{test_project['id']}/export?format=html"
    )

    assert response.status_code == 200

    # Verify ZIP contains HTML files
    import zipfile
    from io import BytesIO

    zip_content = BytesIO(response.content)
    with zipfile.ZipFile(zip_content, 'r') as zip_file:
        file_list = zip_file.namelist()
        assert any(f.endswith(".html") for f in file_list)


@pytest.mark.asyncio
async def test_export_project_no_posts(authenticated_client, test_project):
    """Test exporting project with no posts returns 404."""
    response = await authenticated_client.get(
        f"/api/v1/posts/projects/{test_project['id']}/export?format=markdown"
    )

    assert response.status_code == 404
    assert "no posts found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_export_project_ownership_validation(authenticated_client, test_db):
    """Test cannot export another user's project."""
    # Create project owned by different user
    other_user_id = ObjectId()
    project_doc = {
        "userId": other_user_id,
        "name": "Other User's Project",
        "createdAt": datetime.utcnow(),
    }

    result = await test_db.projects.insert_one(project_doc)
    other_project_id = str(result.inserted_id)

    response = await authenticated_client.get(
        f"/api/v1/posts/projects/{other_project_id}/export?format=markdown"
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_export_project_excludes_deleted_posts(authenticated_client, test_project, test_db):
    """Test project export excludes soft-deleted posts."""
    # Get user_id
    users = await test_db.users.find().to_list(length=1)
    user_id = users[0]["_id"]

    # Create active post
    active_post = {
        "projectId": ObjectId(test_project["id"]),
        "userId": user_id,
        "status": "published",
        "title": "Active Post",
        "bodyMd": "Active content",
        "seoMetadata": {"slug": "active-post"},
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "deletedAt": None,
    }
    await test_db.posts.insert_one(active_post)

    # Create deleted post
    deleted_post = {
        "projectId": ObjectId(test_project["id"]),
        "userId": user_id,
        "status": "published",
        "title": "Deleted Post",
        "bodyMd": "Deleted content",
        "seoMetadata": {"slug": "deleted-post"},
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "deletedAt": datetime.utcnow(),
    }
    await test_db.posts.insert_one(deleted_post)

    response = await authenticated_client.get(
        f"/api/v1/posts/projects/{test_project['id']}/export?format=markdown"
    )

    assert response.status_code == 200

    # Verify only active post in ZIP
    import zipfile
    from io import BytesIO

    zip_content = BytesIO(response.content)
    with zipfile.ZipFile(zip_content, 'r') as zip_file:
        file_list = zip_file.namelist()
        assert len(file_list) == 1
        assert "active-post.md" in file_list
        assert "deleted-post.md" not in file_list

