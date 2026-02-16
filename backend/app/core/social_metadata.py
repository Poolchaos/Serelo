# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Social metadata generation for Open Graph and Twitter Cards.

Generates structured metadata for social sharing previews based on post content.
"""
from typing import Optional, Dict, Any


def generate_open_graph(
    title: str,
    description: str,
    url_slug: Optional[str] = None,
    site_name: str = "Serelo",
    og_type: str = "article",
    image_url: Optional[str] = None,
    locale: str = "en_US",
) -> Dict[str, Any]:
    """
    Generate Open Graph metadata for Facebook, LinkedIn, etc.

    Args:
        title: The post title (og:title)
        description: Meta description (og:description) - truncated to 200 chars
        url_slug: URL path/slug for og:url (optional)
        site_name: Website name (og:site_name)
        og_type: Content type - "article", "website", etc.
        image_url: Featured image URL (og:image)
        locale: Content locale (og:locale)

    Returns:
        Dict with Open Graph key-value pairs ready for <meta> tags

    Example:
        >>> og = generate_open_graph("My Title", "My description")
        >>> og["og:title"]
        'My Title'
    """
    # Truncate description to 200 chars for OG
    og_description = description[:197] + "..." if len(description) > 200 else description

    og_meta = {
        "og:type": og_type,
        "og:title": title[:95] if len(title) > 95 else title,
        "og:description": og_description,
        "og:site_name": site_name,
        "og:locale": locale,
    }

    if url_slug:
        og_meta["og:url"] = url_slug

    if image_url:
        og_meta["og:image"] = image_url
        og_meta["og:image:alt"] = title[:100] if len(title) > 100 else title

    return og_meta


def generate_twitter_card(
    title: str,
    description: str,
    card_type: str = "summary_large_image",
    site_handle: Optional[str] = None,
    creator_handle: Optional[str] = None,
    image_url: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Generate Twitter Card metadata for enhanced tweet previews.

    Args:
        title: The post title (twitter:title) - max 70 chars
        description: Card description (twitter:description) - max 200 chars
        card_type: Card type - "summary", "summary_large_image", "app", "player"
        site_handle: @username for the website (twitter:site)
        creator_handle: @username for content creator (twitter:creator)
        image_url: Featured image URL (twitter:image)

    Returns:
        Dict with Twitter Card key-value pairs ready for <meta> tags

    Example:
        >>> tc = generate_twitter_card("My Title", "My description")
        >>> tc["twitter:card"]
        'summary_large_image'
    """
    # Twitter limits: title 70 chars, description 200 chars
    twitter_title = title[:67] + "..." if len(title) > 70 else title
    twitter_desc = description[:197] + "..." if len(description) > 200 else description

    twitter_meta = {
        "twitter:card": card_type,
        "twitter:title": twitter_title,
        "twitter:description": twitter_desc,
    }

    if site_handle:
        twitter_meta["twitter:site"] = site_handle

    if creator_handle:
        twitter_meta["twitter:creator"] = creator_handle

    if image_url:
        twitter_meta["twitter:image"] = image_url
        twitter_meta["twitter:image:alt"] = title[:420] if len(title) > 420 else title

    return twitter_meta


def generate_schema_article(
    title: str,
    description: str,
    author_name: Optional[str] = None,
    date_published: Optional[str] = None,
    date_modified: Optional[str] = None,
    image_url: Optional[str] = None,
    publisher_name: str = "Serelo",
    publisher_logo: Optional[str] = None,
    word_count: Optional[int] = None,
    keywords: Optional[list] = None,
    canonical_url: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Generate Schema.org Article JSON-LD for rich search results.

    Args:
        title: Article headline
        description: Article description/excerpt
        author_name: Author's name
        date_published: ISO 8601 publication date
        date_modified: ISO 8601 last modified date
        image_url: Featured image URL
        publisher_name: Publisher organization name
        publisher_logo: Publisher logo URL
        word_count: Article word count
        keywords: List of keywords/tags
        canonical_url: Canonical URL for the article

    Returns:
        Dict representing JSON-LD structured data for <script type="application/ld+json">

    Example:
        >>> schema = generate_schema_article("My Title", "My description")
        >>> schema["@type"]
        'Article'
    """
    schema = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": title[:110] if len(title) > 110 else title,
        "description": description[:300] if len(description) > 300 else description,
    }

    if canonical_url:
        schema["url"] = canonical_url
        schema["mainEntityOfPage"] = {
            "@type": "WebPage",
            "@id": canonical_url,
        }

    if author_name:
        schema["author"] = {
            "@type": "Person",
            "name": author_name,
        }

    if date_published:
        schema["datePublished"] = date_published

    if date_modified:
        schema["dateModified"] = date_modified

    if image_url:
        schema["image"] = {
            "@type": "ImageObject",
            "url": image_url,
        }

    # Publisher (required for AMP and recommended for Articles)
    schema["publisher"] = {
        "@type": "Organization",
        "name": publisher_name,
    }
    if publisher_logo:
        schema["publisher"]["logo"] = {
            "@type": "ImageObject",
            "url": publisher_logo,
        }

    if word_count:
        schema["wordCount"] = word_count

    if keywords:
        schema["keywords"] = keywords if isinstance(keywords, list) else [keywords]

    return schema


def generate_social_metadata(
    title: str,
    description: str,
    url_slug: Optional[str] = None,
    canonical_url: Optional[str] = None,
    image_url: Optional[str] = None,
    author_name: Optional[str] = None,
    date_published: Optional[str] = None,
    date_modified: Optional[str] = None,
    word_count: Optional[int] = None,
    keywords: Optional[list] = None,
    site_name: str = "Serelo",
    twitter_site: Optional[str] = None,
    twitter_creator: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Generate all social metadata (OG, Twitter, Schema.org) in one call.

    Args:
        title: Post title
        description: Meta description
        url_slug: URL path/slug
        canonical_url: Full canonical URL (takes precedence over url_slug for og:url)
        image_url: Featured image URL
        author_name: Author's name
        date_published: ISO 8601 publication date
        date_modified: ISO 8601 last modified date
        word_count: Article word count
        keywords: List of keywords
        site_name: Website name
        twitter_site: @handle for website
        twitter_creator: @handle for author

    Returns:
        Dict with 'og', 'twitter', 'schema', and 'canonical' keys
    """
    # Use canonical_url if provided, otherwise fall back to url_slug
    og_url = canonical_url or url_slug

    return {
        "og": generate_open_graph(
            title=title,
            description=description,
            url_slug=og_url,
            site_name=site_name,
            image_url=image_url,
        ),
        "twitter": generate_twitter_card(
            title=title,
            description=description,
            site_handle=twitter_site,
            creator_handle=twitter_creator,
            image_url=image_url,
        ),
        "schema": generate_schema_article(
            title=title,
            description=description,
            author_name=author_name,
            date_published=date_published,
            date_modified=date_modified,
            image_url=image_url,
            publisher_name=site_name,
            word_count=word_count,
            keywords=keywords,
            canonical_url=canonical_url,
        ),
        "canonical": canonical_url,
    }
