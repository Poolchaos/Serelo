"""Post data model with embedded SEO and links."""
from datetime import datetime
from enum import Enum
from typing import Optional, List

from pydantic import BaseModel, Field
from bson import ObjectId

from app.models.user import PyObjectId


class PostStatus(str, Enum):
    """Status of post generation."""
    DRAFT = "draft"
    GENERATED = "generated"
    FAILED = "failed"


class LinkType(str, Enum):
    """Type of link in post."""
    INTERNAL = "internal"
    EXTERNAL = "external"


class Link(BaseModel):
    """Embedded link information."""
    target_url: str = Field(alias="targetUrl")
    link_type: LinkType = Field(alias="linkType")
    anchor_text: str = Field(alias="anchorText")
    status_code: Optional[int] = Field(default=None, alias="statusCode")

    class Config:
        populate_by_name = True
        use_enum_values = True


class SEOData(BaseModel):
    """Embedded SEO metadata."""
    meta_description: Optional[str] = Field(default=None, alias="metaDescription")
    og_json: Optional[dict] = Field(default=None, alias="ogJson")
    twitter_json: Optional[dict] = Field(default=None, alias="twitterJson")
    schema_json: Optional[dict] = Field(default=None, alias="schemaJson")

    class Config:
        populate_by_name = True


class PostVersion(BaseModel):
    """Embedded version history."""
    version_num: int = Field(alias="versionNum")
    diff: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")

    class Config:
        populate_by_name = True


class Post(BaseModel):
    """Post model with embedded SEO data, links, and version history."""

    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    project_id: PyObjectId = Field(alias="projectId")
    user_id: PyObjectId = Field(alias="userId")
    status: PostStatus = PostStatus.DRAFT
    title: Optional[str] = None
    slug: Optional[str] = None
    body_md: Optional[str] = Field(default=None, alias="bodyMd")
    word_count: int = Field(default=0, alias="wordCount")

    # Embedded documents
    seo: Optional[SEOData] = None
    links: List[Link] = Field(default_factory=list)
    versions: List[PostVersion] = Field(default_factory=list)

    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        use_enum_values = True
