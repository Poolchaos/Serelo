"""
Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
All Rights Reserved

Test utilities API endpoints for E2E testing
"""
from datetime import datetime
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from bson import ObjectId

from app.api.v1.users import get_current_user
from app.db.mongodb import get_database

router = APIRouter(prefix="/test", tags=["test"])


class SeedPostRequest(BaseModel):
    projectId: str
    content: str


class SeedPostResponse(BaseModel):
    postId: str
    message: str


@router.post("/seed-post", response_model=SeedPostResponse)
async def seed_test_post(
    seed_request: SeedPostRequest,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Seed a test post for E2E testing.

    Only available in development/test environments.
    """
    user_id = current_user["_id"]

    # Verify project exists and belongs to user
    project = await db.projects.find_one({
        "_id": ObjectId(seed_request.projectId),
        "userId": user_id
    })

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or access denied"
        )

    # Create a test post
    post_doc = {
        "userId": user_id,
        "projectId": ObjectId(seed_request.projectId),
        "bodyMd": seed_request.content,  # Frontend expects bodyMd field
        "status": "published",
        "platform": ["all"],
        "voiceId": "professional",
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "publishedAt": datetime.utcnow(),
        "scheduledFor": None,
        "title": "E2E Test Post",
        "slug": f"e2e-test-post-{datetime.utcnow().timestamp()}",
        "tags": ["test", "e2e"],
        "seoScore": 85,
        "wordCount": len(seed_request.content.split()),
        "versions": [],
        "currentVersion": 1,
    }

    result = await db.posts.insert_one(post_doc)
    post_id = str(result.inserted_id)

    return SeedPostResponse(
        postId=post_id,
        message=f"Test post created successfully: {post_id}"
    )


@router.delete("/cleanup/{post_id}")
async def cleanup_test_post(
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db: Any = Depends(get_database),
):
    """
    Clean up a test post after E2E testing.
    """
    user_id = current_user["_id"]

    # Verify post belongs to user
    result = await db.posts.delete_one({
        "_id": ObjectId(post_id),
        "userId": user_id
    })

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found or access denied"
        )

    return {"message": f"Test post {post_id} deleted successfully"}
