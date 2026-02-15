# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Tests for social metadata generation (Open Graph, Twitter Cards, Schema.org).
"""
import pytest
from app.core.social_metadata import (
    generate_open_graph,
    generate_twitter_card,
    generate_schema_article,
    generate_social_metadata,
)


class TestOpenGraphGeneration:
    """Tests for Open Graph metadata generation."""

    def test_basic_og_generation(self):
        """Basic OG metadata generation."""
        og = generate_open_graph(
            title="Test Article Title",
            description="This is a test description for the article.",
        )

        assert og["og:type"] == "article"
        assert og["og:title"] == "Test Article Title"
        assert og["og:description"] == "This is a test description for the article."
        assert og["og:site_name"] == "Serelo"
        assert og["og:locale"] == "en_US"

    def test_og_with_url_and_image(self):
        """OG metadata with URL and image."""
        og = generate_open_graph(
            title="Test Title",
            description="Test description",
            url_slug="/blog/test-article",
            image_url="https://example.com/image.jpg",
        )

        assert og["og:url"] == "/blog/test-article"
        assert og["og:image"] == "https://example.com/image.jpg"
        assert og["og:image:alt"] == "Test Title"

    def test_og_title_truncation(self):
        """OG title should be truncated to 95 characters."""
        long_title = "A" * 150
        og = generate_open_graph(title=long_title, description="Test")

        assert len(og["og:title"]) == 95

    def test_og_description_truncation(self):
        """OG description should be truncated to 200 characters."""
        long_desc = "B" * 300
        og = generate_open_graph(title="Test", description=long_desc)

        assert len(og["og:description"]) == 200
        assert og["og:description"].endswith("...")


class TestTwitterCardGeneration:
    """Tests for Twitter Card metadata generation."""

    def test_basic_twitter_card(self):
        """Basic Twitter Card generation."""
        tc = generate_twitter_card(
            title="Test Tweet Title",
            description="This is a test tweet description.",
        )

        assert tc["twitter:card"] == "summary_large_image"
        assert tc["twitter:title"] == "Test Tweet Title"
        assert tc["twitter:description"] == "This is a test tweet description."

    def test_twitter_with_handles(self):
        """Twitter Card with site and creator handles."""
        tc = generate_twitter_card(
            title="Test",
            description="Test",
            site_handle="@serelo_app",
            creator_handle="@author",
        )

        assert tc["twitter:site"] == "@serelo_app"
        assert tc["twitter:creator"] == "@author"

    def test_twitter_with_image(self):
        """Twitter Card with image."""
        tc = generate_twitter_card(
            title="Test",
            description="Test",
            image_url="https://example.com/image.jpg",
        )

        assert tc["twitter:image"] == "https://example.com/image.jpg"
        assert tc["twitter:image:alt"] == "Test"

    def test_twitter_title_truncation(self):
        """Twitter title should be truncated to 70 characters."""
        long_title = "C" * 100
        tc = generate_twitter_card(title=long_title, description="Test")

        assert len(tc["twitter:title"]) == 70
        assert tc["twitter:title"].endswith("...")

    def test_twitter_description_truncation(self):
        """Twitter description should be truncated to 200 characters."""
        long_desc = "D" * 300
        tc = generate_twitter_card(title="Test", description=long_desc)

        assert len(tc["twitter:description"]) == 200
        assert tc["twitter:description"].endswith("...")


class TestSchemaArticleGeneration:
    """Tests for Schema.org Article JSON-LD generation."""

    def test_basic_schema_article(self):
        """Basic Schema.org Article generation."""
        schema = generate_schema_article(
            title="Test Article",
            description="Test article description.",
        )

        assert schema["@context"] == "https://schema.org"
        assert schema["@type"] == "Article"
        assert schema["headline"] == "Test Article"
        assert schema["description"] == "Test article description."
        assert schema["publisher"]["@type"] == "Organization"
        assert schema["publisher"]["name"] == "Serelo"

    def test_schema_with_author(self):
        """Schema.org Article with author."""
        schema = generate_schema_article(
            title="Test",
            description="Test",
            author_name="John Doe",
        )

        assert schema["author"]["@type"] == "Person"
        assert schema["author"]["name"] == "John Doe"

    def test_schema_with_dates(self):
        """Schema.org Article with publication dates."""
        schema = generate_schema_article(
            title="Test",
            description="Test",
            date_published="2025-01-15T10:00:00Z",
            date_modified="2025-01-16T12:00:00Z",
        )

        assert schema["datePublished"] == "2025-01-15T10:00:00Z"
        assert schema["dateModified"] == "2025-01-16T12:00:00Z"

    def test_schema_with_image(self):
        """Schema.org Article with image."""
        schema = generate_schema_article(
            title="Test",
            description="Test",
            image_url="https://example.com/image.jpg",
        )

        assert schema["image"]["@type"] == "ImageObject"
        assert schema["image"]["url"] == "https://example.com/image.jpg"

    def test_schema_with_keywords(self):
        """Schema.org Article with keywords."""
        schema = generate_schema_article(
            title="Test",
            description="Test",
            keywords=["AI", "Machine Learning", "Python"],
        )

        assert schema["keywords"] == ["AI", "Machine Learning", "Python"]

    def test_schema_headline_truncation(self):
        """Schema headline should be truncated to 110 characters."""
        long_title = "E" * 150
        schema = generate_schema_article(title=long_title, description="Test")

        assert len(schema["headline"]) == 110


class TestGenerateSocialMetadata:
    """Tests for combined social metadata generation."""

    def test_generates_all_three(self):
        """Should generate OG, Twitter, and Schema metadata."""
        meta = generate_social_metadata(
            title="Complete Test Article",
            description="A comprehensive test description for all platforms.",
        )

        assert "og" in meta
        assert "twitter" in meta
        assert "schema" in meta

        assert meta["og"]["og:title"] == "Complete Test Article"
        assert meta["twitter"]["twitter:title"] == "Complete Test Article"
        assert meta["schema"]["headline"] == "Complete Test Article"

    def test_passes_all_optional_fields(self):
        """Should pass through all optional fields."""
        meta = generate_social_metadata(
            title="Test",
            description="Test description",
            url_slug="/test-slug",
            image_url="https://example.com/img.jpg",
            author_name="Author Test",
            date_published="2025-01-01T00:00:00Z",
            date_modified="2025-01-02T00:00:00Z",
            word_count=1000,
            keywords=["test", "keywords"],
            site_name="TestSite",
            twitter_site="@testsite",
            twitter_creator="@author",
        )

        assert meta["og"]["og:url"] == "/test-slug"
        assert meta["og"]["og:image"] == "https://example.com/img.jpg"
        assert meta["og"]["og:site_name"] == "TestSite"

        assert meta["twitter"]["twitter:site"] == "@testsite"
        assert meta["twitter"]["twitter:creator"] == "@author"
        assert meta["twitter"]["twitter:image"] == "https://example.com/img.jpg"

        assert meta["schema"]["author"]["name"] == "Author Test"
        assert meta["schema"]["datePublished"] == "2025-01-01T00:00:00Z"
        assert meta["schema"]["wordCount"] == 1000
        assert meta["schema"]["keywords"] == ["test", "keywords"]
