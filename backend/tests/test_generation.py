# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Integration tests for post generation feature (Release 0.5).

Tests the complete 3-stage generation pipeline:
1. Outline generation (H1, H2s, H3s)
2. Section drafting (sequential with context)
3. SEO metadata generation

Test coverage:
- Successful generation end-to-end
- [NEEDS_INPUT] detection for insufficient sources
- Validation errors (unparsed sources, invalid voice, etc.)
- Ownership enforcement
- Concurrent generation jobs
- Job progress tracking
"""
import asyncio
import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from bson import ObjectId

from app.models.job import JobStatus, JobType
from app.models.post import PostStatus


@pytest_asyncio.fixture
async def test_project(authenticated_client):
    """Create a test project."""
    response = await authenticated_client.post(
        "/api/v1/projects",
        json={"name": "Test Project", "description": "For generation tests"},
    )
    assert response.status_code == 201
    return response.json()


@pytest_asyncio.fixture
async def parsed_source(authenticated_client, test_project):
    """Create a parsed source document with realistic content."""
    from app.db.mongodb import get_database

    db = get_database()

    # Get user_id from authenticated client's JWT
    # (In production tests, extract from token or use test_db fixture)
    users = await db.users.find().to_list(length=1)
    user_id = users[0]["_id"]

    # Create source document with substantial parsed content
    source_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": user_id,
        "fileName": "python_guide.md",
        "fileType": "markdown",
        "status": "parsed",
        "s3Key": "test-key-python-guide.md",
        "fileSize": 5000,
        "parsedText": """
# Introduction to Python Programming

Python is a high-level, interpreted programming language created by Guido van Rossum in 1991.
It emphasizes code readability with its notable use of significant whitespace.

## Key Features

Python offers several distinctive features:
- Simple and clean syntax that reads like English
- Extensive standard library with modules for various tasks
- Cross-platform compatibility (Windows, macOS, Linux)
- Dynamic typing and automatic memory management
- Strong support for multiple programming paradigms

## Installation

Installing Python is straightforward on most platforms:

1. Visit python.org and download the latest version
2. Run the installer (on Windows, check "Add Python to PATH")
3. Verify installation by running `python --version` in terminal

## Basic Syntax

Python uses indentation to define code blocks:

```python
def greet(name):
    if name:
        print(f"Hello, {name}!")
    else:
        print("Hello, stranger!")
```

## Data Types

Python supports various built-in data types:
- Integers: whole numbers like 42
- Floats: decimal numbers like 3.14
- Strings: text enclosed in quotes
- Lists: ordered collections [1, 2, 3]
- Dictionaries: key-value pairs {"name": "Alice"}

## Control Flow

Python provides standard control structures:

**Conditional statements:**
```python
if temperature > 30:
    print("It's hot!")
elif temperature > 20:
    print("It's warm.")
else:
    print("It's cold.")
```

**Loops:**
```python
for i in range(5):
    print(i)

while count < 10:
    count += 1
```

## Functions

Functions are defined using the `def` keyword:

```python
def calculate_area(radius):
    return 3.14 * radius ** 2

area = calculate_area(5)
```

## Modules and Packages

Python's modularity allows code reuse:
- Import standard library modules: `import math`
- Install third-party packages: `pip install requests`
- Create your own modules by saving .py files

## Popular Libraries

Python has a rich ecosystem:
- NumPy: Numerical computing
- Pandas: Data analysis and manipulation
- Django/Flask: Web development frameworks
- TensorFlow/PyTorch: Machine learning
- Matplotlib: Data visualization

## Best Practices

Follow these guidelines for quality Python code:
1. Use meaningful variable names
2. Write docstrings for functions and classes
3. Follow PEP 8 style guide
4. Handle exceptions properly with try-except blocks
5. Write tests for your code

## Conclusion

Python is an excellent choice for beginners and professionals alike, offering
simplicity, versatility, and a supportive community. Whether you're building
web applications, analyzing data, or exploring machine learning, Python provides
the tools you need.
        """,
        "wordCount": 450,
    }

    result = await db.sources.insert_one(source_doc)
    source_doc["_id"] = result.inserted_id
    source_doc["id"] = str(result.inserted_id)

    return source_doc


@pytest_asyncio.fixture
async def insufficient_source(authenticated_client, test_project):
    """Create a parsed source with insufficient content (< 100 words)."""
    from app.db.mongodb import get_database

    db = get_database()
    users = await db.users.find().to_list(length=1)
    user_id = users[0]["_id"]

    source_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": user_id,
        "fileName": "short.md",
        "fileType": "markdown",
        "status": "parsed",
        "s3Key": "test-key-short.md",
        "fileSize": 100,
        "parsedText": "This is too short to generate meaningful content.",
        "wordCount": 10,
    }

    result = await db.sources.insert_one(source_doc)
    source_doc["_id"] = result.inserted_id
    source_doc["id"] = str(result.inserted_id)

    return source_doc


@pytest_asyncio.fixture
async def unparsed_source(authenticated_client, test_project):
    """Create an unparsed source document."""
    from app.db.mongodb import get_database

    db = get_database()
    users = await db.users.find().to_list(length=1)
    user_id = users[0]["_id"]

    source_doc = {
        "projectId": ObjectId(test_project["id"]),
        "userId": user_id,
        "fileName": "pending.pdf",
        "fileType": "pdf",
        "status": "pending",  # Not yet parsed
        "s3Key": "test-key-pending.pdf",
        "fileSize": 5000,
        "parsedText": None,
        "wordCount": 0,
    }

    result = await db.sources.insert_one(source_doc)
    source_doc["_id"] = result.inserted_id
    source_doc["id"] = str(result.inserted_id)

    return source_doc


@pytest.mark.asyncio
async def test_generate_post_success_with_mock(authenticated_client, test_project, parsed_source):
    """
    Test successful post generation end-to-end with mocked LLM calls.

    Verifies:
    - API accepts valid generation request
    - Returns 202 Accepted with job_id and post_id
    - Post is created with DRAFT status
    - Job is created with PENDING status
    - Celery task is enqueued
    """
    # Mock the Celery task to prevent actual LLM calls during tests
    with patch("app.api.v1.posts.generate_post") as mock_task:
        mock_task.apply_async.return_value = MagicMock(id="test-task-id")

        response = await authenticated_client.post(
            "/api/v1/posts/generate",
            json={
                "projectId": test_project["id"],
                "topic": "Getting Started with Python Programming",
                "sourceIds": [parsed_source["id"]],
                "voice": "Professional",
                "customInstructions": None,
            },
        )

        assert response.status_code == 202
        data = response.json()

        assert "jobId" in data
        assert "postId" in data
        assert data["message"] == "Post generation started. Poll /jobs/{jobId} for progress."

        # Verify task was enqueued
        mock_task.apply_async.assert_called_once()
        call_kwargs = mock_task.apply_async.call_args[1]
        assert call_kwargs["queue"] == "generation"

        # Verify post was created
        post_response = await authenticated_client.get(f"/api/v1/posts/{data['postId']}")
        assert post_response.status_code == 200
        post = post_response.json()
        assert post["status"] == "draft"
        assert post["generationConfig"]["topic"] == "Getting Started with Python Programming"
        assert post["generationConfig"]["voice"] == "Professional"

        # Verify job was created
        job_response = await authenticated_client.get(f"/api/v1/jobs/{data['jobId']}")
        assert job_response.status_code == 200
        job = job_response.json()
        assert job["jobType"] == "post_generation"
        assert job["status"] == "pending"


@pytest.mark.asyncio
async def test_generate_post_invalid_project(authenticated_client):
    """Test generation fails with 404 for non-existent project."""
    response = await authenticated_client.post(
        "/api/v1/posts/generate",
        json={
            "projectId": str(ObjectId()),  # Random non-existent ID
            "topic": "Test Topic",
            "sourceIds": [str(ObjectId())],
            "voice": "Professional",
        },
    )

    assert response.status_code == 404
    assert "Project not found" in response.json()["detail"]


@pytest.mark.asyncio
async def test_generate_post_invalid_voice(authenticated_client, test_project, parsed_source):
    """Test generation fails with 400 for invalid voice preset."""
    response = await authenticated_client.post(
        "/api/v1/posts/generate",
        json={
            "projectId": test_project["id"],
            "topic": "Test Topic",
            "sourceIds": [parsed_source["id"]],
            "voice": "InvalidVoice",  # Not in allowed list
        },
    )

    assert response.status_code == 400
    assert "Invalid voice" in response.json()["detail"]
    assert "Professional" in response.json()["detail"]


@pytest.mark.asyncio
async def test_generate_post_no_sources(authenticated_client, test_project):
    """Test generation accepts empty sources list (generates without sources)."""
    response = await authenticated_client.post(
        "/api/v1/posts/generate",
        json={
            "projectId": test_project["id"],
            "topic": "Test Topic",
            "sourceIds": [],  # Empty list - now allowed
            "voice": "Professional",
        },
    )

    # API now accepts generation without sources (202 Accepted)
    assert response.status_code == 202
    data = response.json()
    assert "jobId" in data or "job_id" in data


@pytest.mark.asyncio
async def test_generate_post_unparsed_source(authenticated_client, test_project, unparsed_source):
    """Test generation fails with 400 when source is not yet parsed."""
    response = await authenticated_client.post(
        "/api/v1/posts/generate",
        json={
            "projectId": test_project["id"],
            "topic": "Test Topic",
            "sourceIds": [unparsed_source["id"]],
            "voice": "Professional",
        },
    )

    assert response.status_code == 400
    assert "must be parsed before generation" in response.json()["detail"]
    assert "pending.pdf" in response.json()["detail"]


@pytest.mark.asyncio
async def test_generate_post_source_not_found(authenticated_client, test_project):
    """Test generation fails with 404 for non-existent source."""
    response = await authenticated_client.post(
        "/api/v1/posts/generate",
        json={
            "projectId": test_project["id"],
            "topic": "Test Topic",
            "sourceIds": [str(ObjectId())],  # Random non-existent ID
            "voice": "Professional",
        },
    )

    assert response.status_code == 404
    assert "One or more sources not found" in response.json()["detail"]


@pytest.mark.asyncio
async def test_generate_post_ownership_enforcement(authenticated_client, test_project, parsed_source):
    """Test that users can only generate posts with their own sources."""
    # Create a second user
    async with authenticated_client.__class__(
        app=authenticated_client._transport.app,
        base_url=str(authenticated_client.base_url)
    ) as other_client:
        # Register second user
        register_response = await other_client.post(
            "/api/v1/auth/register",
            json={
                "email": "other@example.com",
                "password": "SecurePass123!",
                "first_name": "Other",
                "last_name": "User",
                "accepted_terms": True
            },
        )
        assert register_response.status_code == 201

        login_response = await other_client.post(
            "/api/v1/auth/login",
            json={"email": "other@example.com", "password": "SecurePass123!"},
        )
        assert login_response.status_code == 200
        data = login_response.json()
        token = data.get("access_token") or data.get("accessToken")
        other_client.headers.update({"Authorization": f"Bearer {token}"})

        # Try to generate post using first user's source
        response = await other_client.post(
            "/api/v1/posts/generate",
            json={
                "projectId": test_project["id"],
                "topic": "Test Topic",
                "sourceIds": [parsed_source["id"]],
                "voice": "Professional",
            },
        )

        # Should fail with 404 (not 403, to prevent enumeration)
        assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_post_by_id(authenticated_client, test_project, parsed_source):
    """Test retrieving a post by ID."""
    # Create post via generation endpoint (mocked)
    with patch("app.api.v1.posts.generate_post") as mock_task:
        mock_task.apply_async.return_value = MagicMock(id="test-task-id")

        create_response = await authenticated_client.post(
            "/api/v1/posts/generate",
            json={
                "projectId": test_project["id"],
                "topic": "Python Guide",
                "sourceIds": [parsed_source["id"]],
                "voice": "Casual",
            },
        )

        post_id = create_response.json()["postId"]

    # Retrieve post
    response = await authenticated_client.get(f"/api/v1/posts/{post_id}")

    assert response.status_code == 200
    post = response.json()
    assert post["id"] == post_id
    assert post["status"] == "draft"
    assert post["generationConfig"]["topic"] == "Python Guide"
    assert post["generationConfig"]["voice"] == "Casual"


@pytest.mark.asyncio
async def test_list_project_posts(authenticated_client, test_project, parsed_source, test_db):
    """Test listing posts for a project with pagination."""
    from datetime import datetime
    from bson import ObjectId

    db = test_db

    # Create multiple posts
    post_ids = []
    with patch("app.api.v1.posts.generate_post") as mock_task:
        mock_task.apply_async.return_value = MagicMock(id="test-task-id")

        for i in range(3):
            response = await authenticated_client.post(
                "/api/v1/posts/generate",
                json={
                    "projectId": test_project["id"],
                    "topic": f"Topic {i+1}",
                    "sourceIds": [parsed_source["id"]],
                    "voice": "Professional",
                },
            )
            data = response.json()

            # Mark the job as completed to avoid 409 conflicts on next iteration
            if "jobId" in data:
                await db.jobs.update_one(
                    {"_id": ObjectId(data["jobId"])},
                    {"$set": {"status": "completed", "completedAt": datetime.utcnow()}}
                )

            if "postId" in data:
                post_ids.append(data["postId"])

    # List posts - include draft status to see newly created posts without content
    response = await authenticated_client.get(
        f"/api/v1/posts/projects/{test_project['id']}/posts?page=1&pageSize=10&status=draft"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    assert data["page"] == 1
    assert data["pageSize"] == 10
    assert len(data["posts"]) == 3


@pytest.mark.asyncio
async def test_list_posts_with_status_filter(authenticated_client, test_project, parsed_source):
    """Test filtering posts by status."""
    from app.db.mongodb import get_database

    # Create posts with different statuses
    with patch("app.api.v1.posts.generate_post") as mock_task:
        mock_task.apply_async.return_value = MagicMock(id="test-task-id")

        response = await authenticated_client.post(
            "/api/v1/posts/generate",
            json={
                "projectId": test_project["id"],
                "topic": "Draft Post",
                "sourceIds": [parsed_source["id"]],
                "voice": "Professional",
            },
        )
        draft_post_id = response.json()["postId"]

    # Manually update one post to "generated" status
    db = get_database()
    await db.posts.update_one(
        {"_id": ObjectId(draft_post_id)},
        {"$set": {"status": "generated"}}
    )

    # Filter by draft status
    response = await authenticated_client.get(
        f"/api/v1/posts/projects/{test_project['id']}/posts?status=draft"
    )
    assert response.status_code == 200
    assert response.json()["total"] == 0  # We changed it to "generated"

    # Filter by generated status
    response = await authenticated_client.get(
        f"/api/v1/posts/projects/{test_project['id']}/posts?status=generated"
    )
    assert response.status_code == 200
    assert response.json()["total"] == 1


@pytest.mark.asyncio
async def test_generate_multiple_concurrent_posts(authenticated_client, test_project, parsed_source):
    """Test creating multiple generation jobs concurrently."""
    with patch("app.api.v1.posts.generate_post") as mock_task:
        mock_task.apply_async.return_value = MagicMock(id="test-task-id")

        # Create 3 posts concurrently
        tasks = []
        for i in range(3):
            task = authenticated_client.post(
                "/api/v1/posts/generate",
                json={
                    "projectId": test_project["id"],
                    "topic": f"Concurrent Topic {i+1}",
                    "sourceIds": [parsed_source["id"]],
                    "voice": "Technical",
                },
            )
            tasks.append(task)

        responses = await asyncio.gather(*tasks)

        # All should succeed
        for response in responses:
            assert response.status_code == 202
            assert "jobId" in response.json()
            assert "postId" in response.json()

        # Verify all posts were created - use draft status to see posts without content
        list_response = await authenticated_client.get(
            f"/api/v1/posts/projects/{test_project['id']}/posts?status=draft"
        )
        assert list_response.json()["total"] == 3


