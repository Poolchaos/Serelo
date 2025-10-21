# Implementation Plan 57: XML Sitemap Generation

**Target Gap:** GAP-SEO07
**Priority:** LOW - SEO (Future Feature)
**Estimated Effort:** 1 day
**Owner:** Backend team

## Overview

Auto-generate XML sitemap for published blog posts to improve search engine discoverability.

## Objectives

1. Generate sitemap.xml with all published posts
2. Update sitemap when posts published/unpublished
3. Submit to Google Search Console
4. Support sitemap index for large sites (50,000+ URLs)
5. Include priority and change frequency hints

## Current State

**Problems:**
- ❌ No sitemap exists
- ❌ Search engines must crawl to discover content
- ❌ No way to indicate priority/frequency

**Context:**
- This is LOW priority because Serelo is a content creation tool, not a CMS/blog platform
- Most users will publish to their own sites (WordPress, Medium, etc.)
- However, if we add a "hosted blog" feature in future, sitemap becomes essential

## When to Implement

Implement this **only if** we add:
- Public blog hosting (user.serelo.com/blog)
- Direct publishing to Serelo-hosted pages
- Serelo becoming a blog platform (not just content creator)

Until then, **defer this feature**.

## Implementation (Future)

### Basic Sitemap Generation

**Endpoint:** `GET /sitemap.xml`

**File:** `backend/app/routers/sitemap.py`

```python
from fastapi import APIRouter
from fastapi.responses import Response
from datetime import datetime

router = APIRouter()

@router.get("/sitemap.xml")
async def generate_sitemap():
    """Generate XML sitemap for all published posts."""

    # Query published posts only
    posts = await db.posts.find({
        "status": "published",
        "visibility": "public"
    }).sort("publishedAt", -1).to_list(50000)  # Max 50k URLs per sitemap

    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]

    for post in posts:
        # Assume posts are hosted at https://blog.serelo.com/{username}/{slug}
        url = f"https://blog.serelo.com/{post.username}/{post.slug}"
        lastmod = post.publishedAt.strftime('%Y-%m-%d')

        # Priority based on post age (newer = higher)
        days_old = (datetime.utcnow() - post.publishedAt).days
        if days_old < 7:
            priority = "1.0"
            changefreq = "daily"
        elif days_old < 30:
            priority = "0.8"
            changefreq = "weekly"
        else:
            priority = "0.6"
            changefreq = "monthly"

        xml_lines.extend([
            '  <url>',
            f'    <loc>{url}</loc>',
            f'    <lastmod>{lastmod}</lastmod>',
            f'    <changefreq>{changefreq}</changefreq>',
            f'    <priority>{priority}</priority>',
            '  </url>',
        ])

    xml_lines.append('</urlset>')

    return Response(
        content='\n'.join(xml_lines),
        media_type='application/xml'
    )
```

### Sitemap Index (Large Sites)

If more than 50,000 URLs, split into multiple sitemaps:

```python
@router.get("/sitemap.xml")
async def sitemap_index():
    """Generate sitemap index pointing to sub-sitemaps."""

    total_posts = await db.posts.count_documents({"status": "published"})

    if total_posts <= 50000:
        return await generate_sitemap()  # Single sitemap

    # Generate index
    num_sitemaps = (total_posts // 50000) + 1

    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]

    for i in range(num_sitemaps):
        xml_lines.extend([
            '  <sitemap>',
            f'    <loc>https://api.serelo.com/sitemap-{i}.xml</loc>',
            f'    <lastmod>{datetime.utcnow().strftime("%Y-%m-%d")}</lastmod>',
            '  </sitemap>',
        ])

    xml_lines.append('</sitemapindex>')

    return Response(content='\n'.join(xml_lines), media_type='application/xml')

@router.get("/sitemap-{page}.xml")
async def sitemap_page(page: int):
    """Generate specific sitemap page."""
    skip = page * 50000
    posts = await db.posts.find({"status": "published"}).skip(skip).limit(50000).to_list(50000)

    # Same generation logic as above
    # ...
```

### Automatic Updates

**Option 1: Regenerate on publish**

```python
async def publish_post(post_id: str):
    # ... publish logic

    # Invalidate sitemap cache
    await cache.delete("sitemap.xml")

    # Optionally: ping Google
    await ping_google_sitemap()

async def ping_google_sitemap():
    """Notify Google of sitemap update."""
    import httpx

    sitemap_url = "https://api.serelo.com/sitemap.xml"
    ping_url = f"https://www.google.com/ping?sitemap={sitemap_url}"

    async with httpx.AsyncClient() as client:
        await client.get(ping_url)
```

**Option 2: Scheduled regeneration**

```python
# Celery task (runs hourly)
@celery_app.task
def regenerate_sitemap():
    """Regenerate sitemap every hour."""
    # Generate and cache sitemap
    posts = db.posts.find({"status": "published"}).to_list(50000)
    xml = generate_sitemap_xml(posts)
    cache.set("sitemap.xml", xml, ttl=3600)
```

### Submit to Search Engines

**Google Search Console:**
1. Go to https://search.google.com/search-console
2. Add property: `https://blog.serelo.com`
3. Verify ownership (DNS TXT record)
4. Submit sitemap: `https://api.serelo.com/sitemap.xml`

**Bing Webmaster Tools:**
1. Go to https://www.bing.com/webmasters
2. Add site
3. Submit sitemap

### robots.txt

**Endpoint:** `GET /robots.txt`

```python
@router.get("/robots.txt")
async def robots_txt():
    """Generate robots.txt with sitemap reference."""
    content = """User-agent: *
Allow: /

Sitemap: https://api.serelo.com/sitemap.xml
"""
    return Response(content=content, media_type='text/plain')
```

## Testing

### Manual Tests

1. **Generate sitemap:**
   ```bash
   curl https://api.serelo.com/sitemap.xml
   ```

2. **Validate XML:**
   - Use https://www.xml-sitemaps.com/validate-xml-sitemap.html
   - Check for proper formatting

3. **Test with Google:**
   - Submit to Search Console
   - Check for errors

### Validation Checklist

- [ ] Sitemap includes all published posts
- [ ] XML validates against schema
- [ ] Priority/changefreq set correctly
- [ ] Sitemap updates when posts published
- [ ] robots.txt references sitemap
- [ ] Submitted to Google/Bing

## Rollout

**Only implement when:**
- [ ] Hosted blog feature added
- [ ] Public post URLs exist
- [ ] SEO becomes priority

**If implementing:**
- Day 1: Basic sitemap endpoint (4 hours)
- Day 1: Sitemap index for large sites (2 hours)
- Day 1: robots.txt (1 hour)
- Day 1: Submit to search engines (1 hour)

## Success Criteria

- ✅ Sitemap.xml endpoint works
- ✅ Includes all published posts
- ✅ Validates against XML schema
- ✅ Submitted to Google Search Console
- ✅ Posts indexed by Google within 1 week

## Dependencies

- Public blog hosting feature (doesn't exist yet)
- Google Search Console access

## Future Enhancements

1. **Image sitemap:** Include post images
2. **Video sitemap:** If posts have embedded videos
3. **News sitemap:** For time-sensitive content
4. **Multi-language sitemaps:** Separate sitemaps per language
5. **hreflang tags:** For multilingual SEO

## Note

**DEFER THIS FEATURE** until Serelo becomes a blog hosting platform. Currently, users publish to external platforms (WordPress, Medium), so Serelo sitemap provides no value.

Priority should be:
1. Content generation quality (HIGH)
2. Publishing integrations (MEDIUM)
3. SEO of Serelo's own site (LOW)
4. **This feature (VERY LOW - future)**
