# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""WordPress integration API endpoints."""
import logging
import markdown
from datetime import datetime
from typing import List
from bson import ObjectId

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.v1.users import get_current_user
from app.core.config import settings
from app.core.encryption import get_encryption_service
from app.core.feature_utils import get_user_plan
from app.db.mongodb import get_database
from app.models.billing import get_max_wordpress_sites_for_plan
from app.models.wordpress import (
    WordPressConnection,
    WordPressConnectionStatus,
    WordPressPublishRecord,
    WordPressPublishStatus,
    PyObjectId
)
from app.schemas.wordpress import (
    WordPressConnectionCreate,
    WordPressConnectionResponse,
    WordPressConnectionTestResponse,
    WordPressSiteInfo,
    WordPressCategoryTag,
    WordPressPublishRequest,
    WordPressPublishResponse,
    WordPressPublishRecordResponse
)
from app.services.wordpress_service import (
    WordPressService,
    WordPressAuthenticationError,
    WordPressConnectionError,
    WordPressPublishError
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/wordpress", tags=["WordPress Integration"])


# ========== WordPress Connection Endpoints ==========

@router.post("/connections", response_model=WordPressConnectionResponse, status_code=status.HTTP_201_CREATED)
async def create_wordpress_connection(
    connection_data: WordPressConnectionCreate,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Create a new WordPress site connection.

    Tests the connection before saving. Requires valid WordPress site URL,
    username, and application password.

    Application Password setup:
    1. Log in to WordPress admin
    2. Go to Users → Profile
    3. Scroll to "Application Passwords"
    4. Enter "Serelo" as name and click "Add New Application Password"
    5. Copy the generated password (shows only once)
    """
    connections_collection = db.wordpress_connections

    # Check if connection already exists for this site + user/org
    query = {
        "user_id": ObjectId(current_user["_id"]),
        "site_url": connection_data.site_url
    }

    if connection_data.organization_id:
        query["organization_id"] = ObjectId(connection_data.organization_id)
    else:
        query["organization_id"] = None

    existing = await connections_collection.find_one(query)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Connection already exists for this WordPress site"
        )

    # Enforce per-plan WordPress site limit
    user_plan = await get_user_plan(current_user, db)
    max_sites = get_max_wordpress_sites_for_plan(user_plan)
    if max_sites != -1:  # -1 means unlimited
        current_count = await connections_collection.count_documents(
            {"user_id": ObjectId(current_user["_id"])}
        )
        if current_count >= max_sites:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Your {user_plan.value} plan allows {max_sites} WordPress site(s). "
                       f"Upgrade your plan to connect more sites."
            )

    # Encrypt the application password before storing
    try:
        encryption_service = get_encryption_service(settings.ENCRYPTION_KEY)
        encrypted_password = encryption_service.encrypt(connection_data.application_password)
    except Exception as e:
        logger.error(f"Failed to encrypt WordPress password: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to secure credentials"
        )

    # Create connection object with encrypted password
    connection = WordPressConnection(
        user_id=ObjectId(current_user["_id"]),
        organization_id=ObjectId(connection_data.organization_id) if connection_data.organization_id else None,
        site_url=connection_data.site_url,
        site_name=connection_data.site_name,
        username=connection_data.username,
        application_password=encrypted_password,  # Encrypted in production
        status=WordPressConnectionStatus.TESTING
    )

    # Test connection before saving
    wp_service = WordPressService(connection)

    try:
        test_result = await wp_service.test_connection()

        # Update connection with WordPress site info
        connection.status = WordPressConnectionStatus.CONNECTED
        connection.last_tested_at = datetime.utcnow()
        connection.wp_version = test_result.get("wp_version")
        connection.wp_user_id = test_result.get("wp_user_id")
        connection.wp_user_roles = test_result.get("wp_user_roles")

        if not connection.site_name:
            connection.site_name = test_result.get("site_name", connection.site_url)

    except (WordPressAuthenticationError, WordPressConnectionError) as e:
        connection.status = WordPressConnectionStatus.ERROR
        connection.error_message = str(e)

        # Save failed connection for debugging
        await connections_collection.insert_one(connection.model_dump(by_alias=True, exclude={"id"}))

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    # Save successful connection
    result = await connections_collection.insert_one(
        connection.model_dump(by_alias=True, exclude={"id"})
    )
    connection.id = result.inserted_id

    logger.info(f"Created WordPress connection {connection.id} for user {current_user['_id']}")

    return WordPressConnectionResponse(
        id=str(connection.id),
        user_id=str(connection.user_id),
        organization_id=str(connection.organization_id) if connection.organization_id else None,
        site_url=connection.site_url,
        site_name=connection.site_name,
        username=connection.username,
        status=connection.status,
        last_tested_at=connection.last_tested_at,
        wp_version=connection.wp_version,
        wp_user_id=connection.wp_user_id,
        wp_user_roles=connection.wp_user_roles,
        created_at=connection.created_at,
        updated_at=connection.updated_at
    )


@router.get("/connections", response_model=List[WordPressConnectionResponse])
async def list_wordpress_connections(
    organization_id: str = None,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """List all WordPress connections for the current user or organization."""
    connections_collection = db.wordpress_connections

    query = {"user_id": ObjectId(current_user["_id"])}

    if organization_id:
        query["organization_id"] = ObjectId(organization_id)
    else:
        query["organization_id"] = None

    connection_docs = await connections_collection.find(query).sort("created_at", -1).to_list(100)

    return [
        WordPressConnectionResponse(
            id=str(conn["_id"]),
            user_id=str(conn["user_id"]),
            organization_id=str(conn["organization_id"]) if conn.get("organization_id") else None,
            site_url=conn["site_url"],
            site_name=conn.get("site_name"),
            username=conn["username"],
            status=conn["status"],
            last_tested_at=conn.get("last_tested_at"),
            last_sync_at=conn.get("last_sync_at"),
            error_message=conn.get("error_message"),
            wp_version=conn.get("wp_version"),
            wp_user_id=conn.get("wp_user_id"),
            wp_user_roles=conn.get("wp_user_roles"),
            created_at=conn["created_at"],
            updated_at=conn["updated_at"]
        )
        for conn in connection_docs
    ]


@router.get("/connections/{connection_id}", response_model=WordPressConnectionResponse)
async def get_wordpress_connection(
    connection_id: str,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Get a specific WordPress connection."""
    connections_collection = db.wordpress_connections

    connection_doc = await connections_collection.find_one({
        "_id": ObjectId(connection_id),
        "user_id": ObjectId(current_user["_id"])
    })

    if not connection_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="WordPress connection not found"
        )

    return WordPressConnectionResponse(
        id=str(connection_doc["_id"]),
        user_id=str(connection_doc["user_id"]),
        organization_id=str(connection_doc["organization_id"]) if connection_doc.get("organization_id") else None,
        site_url=connection_doc["site_url"],
        site_name=connection_doc.get("site_name"),
        username=connection_doc["username"],
        status=connection_doc["status"],
        last_tested_at=connection_doc.get("last_tested_at"),
        last_sync_at=connection_doc.get("last_sync_at"),
        error_message=connection_doc.get("error_message"),
        wp_version=connection_doc.get("wp_version"),
        wp_user_id=connection_doc.get("wp_user_id"),
        wp_user_roles=connection_doc.get("wp_user_roles"),
        created_at=connection_doc["created_at"],
        updated_at=connection_doc["updated_at"]
    )


@router.post("/connections/{connection_id}/test", response_model=WordPressConnectionTestResponse)
async def test_wordpress_connection(
    connection_id: str,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Test an existing WordPress connection.

    Verifies that the connection is still valid and updates status.
    """
    connections_collection = db.wordpress_connections

    connection_doc = await connections_collection.find_one({
        "_id": ObjectId(connection_id),
        "user_id": ObjectId(current_user["_id"])
    })

    if not connection_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="WordPress connection not found"
        )

    connection = WordPressConnection(**connection_doc)
    wp_service = WordPressService(connection)

    try:
        test_result = await wp_service.test_connection()

        # Update connection status
        await connections_collection.update_one(
            {"_id": ObjectId(connection_id)},
            {
                "$set": {
                    "status": WordPressConnectionStatus.CONNECTED,
                    "last_tested_at": datetime.utcnow(),
                    "error_message": None,
                    "wp_version": test_result.get("wp_version"),
                    "wp_user_id": test_result.get("wp_user_id"),
                    "wp_user_roles": test_result.get("wp_user_roles"),
                    "seo_plugin": test_result.get("seo_plugin"),
                    "updated_at": datetime.utcnow()
                }
            }
        )

        # Remove 'status' from test_result to avoid duplicate kwarg
        test_result.pop("status", None)
        return WordPressConnectionTestResponse(
            status="connected",
            message="Connection successful",
            **test_result
        )

    except (WordPressAuthenticationError, WordPressConnectionError) as e:
        # Update connection with error
        await connections_collection.update_one(
            {"_id": ObjectId(connection_id)},
            {
                "$set": {
                    "status": WordPressConnectionStatus.ERROR,
                    "error_message": str(e),
                    "last_tested_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow()
                }
            }
        )

        return WordPressConnectionTestResponse(
            status="error",
            message=str(e),
            tested_at=datetime.utcnow().isoformat()
        )


@router.delete("/connections/{connection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_wordpress_connection(
    connection_id: str,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Delete a WordPress connection."""
    connections_collection = db.wordpress_connections

    result = await connections_collection.delete_one({
        "_id": ObjectId(connection_id),
        "user_id": ObjectId(current_user["_id"])
    })

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="WordPress connection not found"
        )

    logger.info(f"Deleted WordPress connection {connection_id}")


@router.get("/connections/{connection_id}/site-info", response_model=WordPressSiteInfo)
async def get_wordpress_site_info(
    connection_id: str,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Get WordPress site information (categories and tags).

    Used to populate category/tag selection when publishing posts.
    """
    connections_collection = db.wordpress_connections

    connection_doc = await connections_collection.find_one({
        "_id": ObjectId(connection_id),
        "user_id": ObjectId(current_user["_id"])
    })

    if not connection_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="WordPress connection not found"
        )

    connection = WordPressConnection(**connection_doc)
    wp_service = WordPressService(connection)

    try:
        categories = await wp_service.get_categories()
        tags = await wp_service.get_tags()

        return WordPressSiteInfo(
            categories=[WordPressCategoryTag(**cat) for cat in categories],
            tags=[WordPressCategoryTag(**tag) for tag in tags]
        )

    except Exception as e:
        logger.error(f"Failed to fetch WordPress site info: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch site information: {str(e)}"
        )


# ========== WordPress Publishing Endpoints ==========

@router.post("/posts/{post_id}/publish", response_model=WordPressPublishResponse)
async def publish_post_to_wordpress(
    post_id: str,
    publish_data: WordPressPublishRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Publish a Serelo post to WordPress.

    Maps Serelo post to WordPress format and publishes via REST API.
    Supports:
    - Draft or publish status
    - Categories and tags
    - SEO metadata (if Yoast/RankMath installed)
    - Featured images
    - Updating existing posts
    """
    posts_collection = db.posts
    connections_collection = db.wordpress_connections
    publish_records_collection = db.wordpress_publish_records

    # Get Serelo post
    post_doc = await posts_collection.find_one({
        "_id": ObjectId(post_id),
        "userId": ObjectId(current_user["_id"])
    })

    if not post_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    # Get WordPress connection
    connection_doc = await connections_collection.find_one({
        "_id": ObjectId(publish_data.connection_id),
        "user_id": ObjectId(current_user["_id"])
    })

    if not connection_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="WordPress connection not found"
        )

    connection = WordPressConnection(**connection_doc)

    if connection.status != WordPressConnectionStatus.CONNECTED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"WordPress connection is not active: {connection.error_message}"
        )

    # Check if post was previously published
    existing_record = await publish_records_collection.find_one({
        "post_id": ObjectId(post_id),
        "connection_id": ObjectId(publish_data.connection_id)
    })

    wp_service = WordPressService(connection)

    try:
        # Convert markdown to HTML — WordPress REST API expects HTML content
        raw_md = post_doc.get("bodyMd", "")
        content = markdown.markdown(
            raw_md,
            extensions=["extra", "codehilite", "toc", "nl2br"]
        )

        # Strip leading heading if it duplicates the post title
        # WordPress renders its own title from the 'title' field, so a heading
        # with the same text (whether H1 or H2) causes visible duplication
        import re
        post_title = post_doc.get("title", "").strip()
        if post_title:
            # Match any leading h1-h3 whose text matches the post title
            heading_pattern = re.compile(
                r'^\s*<h[1-3][^>]*>\s*' + re.escape(post_title) + r'\s*</h[1-3]>\s*',
                re.IGNORECASE | re.DOTALL
            )
            content = heading_pattern.sub('', content, count=1)

        # Auto-detect SEO plugin if not yet known
        detected_plugin = connection.seo_plugin if hasattr(connection, 'seo_plugin') else None
        if not detected_plugin:
            try:
                test_result = await wp_service.test_connection()
                detected_plugin = test_result.get("seo_plugin")
                if detected_plugin:
                    logger.info(f"Auto-detected SEO plugin at publish time: {detected_plugin}")
                    # Persist for future publishes
                    await connections_collection.update_one(
                        {"_id": ObjectId(publish_data.connection_id)},
                        {"$set": {"seo_plugin": detected_plugin}}
                    )
            except Exception as e:
                logger.warning(f"Failed to auto-detect SEO plugin: {e}")

        # Auto-generate tags from post keywords if user didn't select any
        auto_tags = publish_data.tags or []
        if not auto_tags:
            tag_sources = []
            # Use focus keyword
            if post_doc.get("seoMetadata", {}).get("focusKeyword"):
                tag_sources.append(post_doc["seoMetadata"]["focusKeyword"])
            # Use post topic
            if post_doc.get("topic"):
                tag_sources.append(post_doc["topic"])
            # Extract tags from content block headings
            for block in post_doc.get("contentBlocks", []):
                heading = block.get("heading", "")
                if heading and len(heading.split()) <= 5:
                    tag_sources.append(heading)

            # Deduplicate and limit to 5 tags
            seen = set()
            unique_tags = []
            for tag in tag_sources:
                tag_lower = tag.strip().lower()
                if tag_lower and tag_lower not in seen and len(tag_lower) > 2:
                    seen.add(tag_lower)
                    unique_tags.append(tag.strip())
                if len(unique_tags) >= 5:
                    break

            # Create tags in WordPress
            for tag_name in unique_tags:
                tag_id = await wp_service.find_or_create_tag(tag_name)
                if tag_id:
                    auto_tags.append(tag_id)

            if auto_tags:
                logger.info(f"Auto-generated {len(auto_tags)} WordPress tags from post metadata")

        # Auto-generate category from post topic if user didn't select any
        auto_categories = publish_data.categories or []
        if not auto_categories and post_doc.get("topic"):
            # Use the post topic as a category
            topic = post_doc["topic"]
            # Extract a clean category name (first 3-4 meaningful words)
            topic_words = topic.split()
            category_name = " ".join(topic_words[:4]) if len(topic_words) > 4 else topic
            cat_id = await wp_service.find_or_create_category(category_name)
            if cat_id:
                auto_categories.append(cat_id)
                logger.info(f"Auto-created WordPress category from topic: {category_name}")

        # Prepare SEO metadata based on detected plugin
        seo_meta = {}
        seo_slug = None
        seo_excerpt = None
        canonical_url = None
        rankmath_seo = None  # Separate dict for Rank Math API
        seo_title = ""
        seo_desc = ""
        focus_kw = ""
        if post_doc.get("seoMetadata"):
            seo_data = post_doc["seoMetadata"]
            seo_title = seo_data.get("seoTitle", post_doc.get("title", ""))
            seo_desc = seo_data.get("metaDescription", "")
            focus_kw = seo_data.get("focusKeyword", "")
            seo_slug = seo_data.get("urlSlug")
            seo_excerpt = seo_desc  # Use meta description as WordPress excerpt
            canonical_url = seo_data.get("canonicalUrl")

            # Use detected_plugin from auto-detection above

            if detected_plugin == "rankmath":
                # Rank Math ignores standard WP meta — use its own API after post creation
                rankmath_seo = {
                    "title": seo_title,
                    "description": seo_desc,
                    "focus_keyword": focus_kw,
                    "canonical_url": canonical_url or "",
                }
                # Don't set seo_meta — Rank Math REST API handles it separately
            elif detected_plugin == "aioseo":
                seo_meta = {
                    "_aioseo_title": seo_title,
                    "_aioseo_description": seo_desc,
                    "_aioseo_keywords": focus_kw,
                }
                if canonical_url:
                    seo_meta["_aioseo_canonical_url"] = canonical_url
            else:
                # Default to Yoast (most common)
                seo_meta = {
                    "_yoast_wpseo_title": seo_title,
                    "_yoast_wpseo_metadesc": seo_desc,
                    "_yoast_wpseo_focuskw": focus_kw,
                }
                if canonical_url:
                    seo_meta["_yoast_wpseo_canonical"] = canonical_url

        if existing_record and publish_data.update_existing:
            # Update existing WordPress post
            wp_result = await wp_service.update_post(
                post_id=existing_record["wp_post_id"],
                title=post_doc.get("title"),
                content=content,
                status=publish_data.status,
                excerpt=seo_excerpt,
                slug=seo_slug,
                categories=auto_categories or None,
                tags=auto_tags or None,
                featured_media=publish_data.featured_image_id,
                meta=seo_meta if seo_meta else None
            )

            # Update publish record
            await publish_records_collection.update_one(
                {"_id": existing_record["_id"]},
                {
                    "$set": {
                        "wp_status": publish_data.status,
                        "last_updated_at": datetime.utcnow(),
                        "categories": auto_categories,
                        "featured_image_id": publish_data.featured_image_id,
                        "tags": auto_tags,
                        "error_message": None
                    }
                }
            )

            record_id = str(existing_record["_id"])

        else:
            # Create new WordPress post
            wp_result = await wp_service.create_post(
                title=post_doc.get("title"),
                content=content,
                status=publish_data.status,
                excerpt=seo_excerpt,
                slug=seo_slug,
                categories=auto_categories or None,
                tags=auto_tags or None,
                featured_media=publish_data.featured_image_id,
                meta=seo_meta if seo_meta else None
            )

            # Create publish record
            publish_record = WordPressPublishRecord(
                post_id=ObjectId(post_id),
                user_id=ObjectId(current_user["_id"]),
                organization_id=ObjectId(post_doc["organization_id"]) if post_doc.get("organization_id") else None,
                connection_id=ObjectId(publish_data.connection_id),
                wp_post_id=wp_result["id"],
                wp_post_url=wp_result["link"],
                wp_status=publish_data.status,
                categories=publish_data.categories,
                tags=publish_data.tags,
                featured_image_id=publish_data.featured_image_id
            )

            result = await publish_records_collection.insert_one(
                publish_record.model_dump(by_alias=True, exclude={"id"})
            )
            record_id = str(result.inserted_id)

        # Set Rank Math SEO metadata via its dedicated REST API
        # (standard WP post meta doesn't work for Rank Math)
        if rankmath_seo and wp_result.get("id"):
            await wp_service.set_rankmath_meta(
                wp_post_id=wp_result["id"],
                title=rankmath_seo.get("title", ""),
                description=rankmath_seo.get("description", ""),
                focus_keyword=rankmath_seo.get("focus_keyword", ""),
                canonical_url=rankmath_seo.get("canonical_url", ""),
            )

        logger.info(
            f"Published post {post_id} to WordPress: "
            f"{wp_result['id']} (status: {wp_result['status']})"
        )

        return WordPressPublishResponse(
            success=True,
            message=f"Post {'updated' if existing_record and publish_data.update_existing else 'published'} successfully",
            wp_post_id=wp_result["id"],
            wp_post_url=wp_result["link"],
            wp_status=wp_result["status"],
            published_at=datetime.utcnow(),
            record_id=record_id
        )

    except WordPressAuthenticationError as e:
        logger.error(f"WordPress authentication failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"WordPress authentication failed. Please reconnect your site. ({e})"
        )
    except WordPressConnectionError as e:
        logger.error(f"WordPress connection failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Could not reach WordPress site. Please check it is online. ({e})"
        )
    except WordPressPublishError as e:
        logger.error(f"Failed to publish post to WordPress: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/posts/{post_id}/publish-records", response_model=List[WordPressPublishRecordResponse])
async def get_post_publish_records(
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Get all WordPress publish records for a Serelo post.

    Shows where this post has been published and its status.
    """
    publish_records_collection = db.wordpress_publish_records

    records = await publish_records_collection.find({
        "post_id": ObjectId(post_id),
        "user_id": ObjectId(current_user["_id"])
    }).sort("published_at", -1).to_list(50)

    return [
        WordPressPublishRecordResponse(
            id=str(record["_id"]),
            post_id=str(record["post_id"]),
            connection_id=str(record["connection_id"]),
            wp_post_id=record["wp_post_id"],
            wp_post_url=record["wp_post_url"],
            wp_status=record["wp_status"],
            published_at=record["published_at"],
            last_updated_at=record.get("last_updated_at"),
            categories=record.get("categories"),
            tags=record.get("tags"),
            featured_image_id=record.get("featured_image_id"),
            error_message=record.get("error_message")
        )
        for record in records
    ]
