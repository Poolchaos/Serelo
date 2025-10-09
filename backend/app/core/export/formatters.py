"""Post export formatters for Markdown and HTML."""
from datetime import datetime
from typing import Optional, Dict, Any
import yaml


def format_post_as_markdown(post: Dict[str, Any]) -> str:
    """
    Format post as Markdown with YAML frontmatter.
    
    Args:
        post: Post document from database
        
    Returns:
        Markdown string with YAML frontmatter
        
    Example Output:
        ---
        title: "Post Title"
        slug: "post-slug"
        status: "published"
        createdAt: "2025-10-09T10:00:00Z"
        wordCount: 1500
        metaTitle: "SEO Title"
        metaDescription: "SEO description"
        keywords: ["keyword1", "keyword2"]
        ---
        
        # Post Title
        
        Post content here...
    """
    # Build frontmatter dictionary
    frontmatter = {
        "title": post.get("title", "Untitled"),
        "status": post.get("status", "draft"),
        "createdAt": post.get("createdAt", datetime.utcnow()).isoformat() if isinstance(post.get("createdAt"), datetime) else post.get("createdAt"),
        "updatedAt": post.get("updatedAt", datetime.utcnow()).isoformat() if isinstance(post.get("updatedAt"), datetime) else post.get("updatedAt"),
        "wordCount": post.get("wordCount", 0),
    }
    
    # Add SEO metadata if present
    seo = post.get("seoMetadata", {})
    if seo:
        if seo.get("slug"):
            frontmatter["slug"] = seo["slug"]
        if seo.get("metaTitle"):
            frontmatter["metaTitle"] = seo["metaTitle"]
        if seo.get("metaDescription"):
            frontmatter["metaDescription"] = seo["metaDescription"]
        if seo.get("keywords"):
            frontmatter["keywords"] = seo["keywords"]
    
    # Add generation config if present (for reference)
    if post.get("generationConfig"):
        gen_config = post["generationConfig"]
        frontmatter["generatedFrom"] = {
            "topic": gen_config.get("topic"),
            "voice": gen_config.get("voice"),
            "sourceCount": len(gen_config.get("sourceIds", [])),
        }
    
    # Convert frontmatter to YAML
    yaml_frontmatter = yaml.dump(frontmatter, default_flow_style=False, sort_keys=False)
    
    # Get post body
    body = post.get("bodyMd", "")
    
    # Combine frontmatter and body
    markdown = f"---\n{yaml_frontmatter}---\n\n{body}"
    
    return markdown


def format_post_as_html(post: Dict[str, Any], template: str) -> str:
    """
    Format post as HTML using provided template.
    
    Args:
        post: Post document from database
        template: HTML template string with placeholders
        
    Returns:
        Rendered HTML string
        
    Template Placeholders:
        {{title}} - Post title
        {{content}} - Post content (Markdown converted to HTML)
        {{meta_title}} - SEO meta title
        {{meta_description}} - SEO meta description
        {{keywords}} - Comma-separated keywords
        {{created_at}} - Creation date
        {{word_count}} - Word count
        {{slug}} - URL slug
    """
    import markdown
    
    # Convert Markdown body to HTML
    body_md = post.get("bodyMd", "")
    body_html = markdown.markdown(
        body_md,
        extensions=['extra', 'codehilite', 'tables', 'fenced_code']
    )
    
    # Extract metadata
    seo = post.get("seoMetadata", {})
    
    # Build replacement dictionary
    replacements = {
        "{{title}}": post.get("title", "Untitled"),
        "{{content}}": body_html,
        "{{meta_title}}": seo.get("metaTitle", post.get("title", "Untitled")),
        "{{meta_description}}": seo.get("metaDescription", ""),
        "{{keywords}}": ", ".join(seo.get("keywords", [])),
        "{{created_at}}": post.get("createdAt", datetime.utcnow()).strftime("%B %d, %Y") if isinstance(post.get("createdAt"), datetime) else str(post.get("createdAt", "")),
        "{{word_count}}": str(post.get("wordCount", 0)),
        "{{slug}}": seo.get("slug", ""),
        "{{status}}": post.get("status", "draft"),
    }
    
    # Replace all placeholders
    html = template
    for placeholder, value in replacements.items():
        html = html.replace(placeholder, value)
    
    return html


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename for safe filesystem operations.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename (alphanumeric, hyphens, underscores only)
    """
    import re
    # Remove or replace invalid characters
    filename = re.sub(r'[^\w\s-]', '', filename)
    # Replace spaces with hyphens
    filename = re.sub(r'[-\s]+', '-', filename)
    # Lowercase
    filename = filename.lower()
    # Trim hyphens from edges
    filename = filename.strip('-')
    # Limit length
    return filename[:100] if filename else "untitled"
