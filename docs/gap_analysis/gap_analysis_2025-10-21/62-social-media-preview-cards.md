# Implementation Plan 62: Social Media Preview Cards

**Target Gap:** Marketing & SEO Enhancement
**Priority:** LOW - Marketing
**Estimated Effort:** 3 days
**Owner:** Frontend + Backend team

## Overview

Generate beautiful social media preview cards when sharing Serelo-generated content on Twitter, LinkedIn, Facebook with custom Open Graph and Twitter Card meta tags.

## Objectives

1. Generate dynamic OG images for shared posts
2. Optimize meta tags for each platform
3. Preview cards before publishing
4. Track social engagement
5. A/B test different card designs

## Implementation

### Phase 1: Meta Tags Generator

**File:** `backend/app/services/social_preview.py`

```python
from typing import Dict, Optional
from app.models.post import Post

def generate_meta_tags(post: Post, platform: str = "generic") -> Dict[str, str]:
    """Generate platform-specific meta tags."""

    base_url = "https://app.serelo.artemisinnovations.co.za/"
    post_url = f"{base_url}/posts/{post.id}"

    # Common tags
    tags = {
        # Basic
        "title": post.title or "Untitled Post",
        "description": post.meta_description or post.excerpt or "AI-generated content",
        "url": post_url,

        # Open Graph (Facebook, LinkedIn)
        "og:title": post.title,
        "og:description": post.meta_description or post.excerpt,
        "og:url": post_url,
        "og:type": "article",
        "og:image": f"{base_url}/api/posts/{post.id}/og-image.png",
        "og:image:width": "1200",
        "og:image:height": "630",
        "og:site_name": "Serelo",

        # Twitter Card
        "twitter:card": "summary_large_image",
        "twitter:title": post.title,
        "twitter:description": post.meta_description or post.excerpt,
        "twitter:image": f"{base_url}/api/posts/{post.id}/twitter-image.png",
        "twitter:creator": f"@{post.author.twitter_handle}" if post.author.twitter_handle else "@Serelo",

        # Article metadata
        "article:published_time": post.published_at.isoformat() if post.published_at else None,
        "article:author": post.author.name,
        "article:section": post.category or "Technology",
        "article:tag": ",".join(post.tags) if post.tags else "",
    }

    # Platform-specific optimizations
    if platform == "linkedin":
        # LinkedIn prefers longer descriptions
        tags["description"] = post.excerpt[:200] if post.excerpt else tags["description"]

    elif platform == "twitter":
        # Twitter has character limits
        tags["twitter:title"] = post.title[:70] if len(post.title) > 70 else post.title
        tags["twitter:description"] = (post.excerpt[:200] if post.excerpt else tags["description"])

    return {k: v for k, v in tags.items() if v is not None}
```

### Phase 2: Dynamic OG Image Generation

**Dependencies:**
```bash
pip install pillow
```

**File:** `backend/app/services/og_image_generator.py`

```python
from PIL import Image, ImageDraw, ImageFont
import textwrap

def generate_og_image(
    title: str,
    author: str,
    category: str = "Blog",
    output_path: str = "og_image.png"
):
    """Generate Open Graph image (1200x630)."""

    # Create canvas
    img = Image.new('RGB', (1200, 630), color='#0066cc')
    draw = ImageDraw.Draw(img)

    # Load fonts
    try:
        title_font = ImageFont.truetype("arial.ttf", 60)
        author_font = ImageFont.truetype("arial.ttf", 30)
        category_font = ImageFont.truetype("arial.ttf", 25)
    except:
        title_font = ImageFont.load_default()
        author_font = ImageFont.load_default()
        category_font = ImageFont.load_default()

    # Draw title (wrapped)
    margin = 60
    max_width = 1200 - 2 * margin

    # Word wrap title
    wrapped_title = textwrap.wrap(title, width=30)
    y_text = 200

    for line in wrapped_title[:3]:  # Max 3 lines
        bbox = draw.textbbox((0, 0), line, font=title_font)
        text_width = bbox[2] - bbox[0]
        x = (1200 - text_width) / 2
        draw.text((x, y_text), line, font=title_font, fill='white')
        y_text += 80

    # Draw author
    author_text = f"By {author}"
    bbox = draw.textbbox((0, 0), author_text, font=author_font)
    author_width = bbox[2] - bbox[0]
    draw.text(((1200 - author_width) / 2, 500), author_text, font=author_font, fill='#cccccc')

    # Draw category badge
    draw.rectangle([50, 50, 200, 100], fill='white')
    draw.text((60, 60), category.upper(), font=category_font, fill='#0066cc')

    # Save
    img.save(output_path, 'PNG', optimize=True)
    return output_path
```

**Endpoint:** `GET /posts/{id}/og-image.png`

```python
from fastapi.responses import FileResponse
import os

@router.get("/{post_id}/og-image.png")
async def get_og_image(post_id: str):
    """Generate and return OG image for post."""
    post = await get_post(post_id)

    if not post:
        raise HTTPException(404, "Post not found")

    # Check cache
    cache_path = f"/tmp/og_images/{post_id}.png"
    if os.path.exists(cache_path):
        return FileResponse(cache_path, media_type="image/png")

    # Generate image
    os.makedirs("/tmp/og_images", exist_ok=True)
    generate_og_image(
        title=post.title,
        author=post.author.name,
        category=post.category or "Blog",
        output_path=cache_path
    )

    return FileResponse(cache_path, media_type="image/png")
```

### Phase 3: Frontend Preview Component

**File:** `frontend/src/components/SocialPreview.tsx`

```tsx
import { Card, CardContent, Tabs, Tab, Box } from '@mui/material';
import { useState } from 'react';

interface SocialPreviewProps {
  post: Post;
}

export function SocialPreview({ post }: SocialPreviewProps) {
  const [platform, setPlatform] = useState<'twitter' | 'facebook' | 'linkedin'>('twitter');

  const ogImageUrl = `${API_URL}/posts/${post.id}/og-image.png`;

  return (
    <Card>
      <CardContent>
        <Tabs value={platform} onChange={(e, v) => setPlatform(v)}>
          <Tab label="Twitter" value="twitter" />
          <Tab label="Facebook" value="facebook" />
          <Tab label="LinkedIn" value="linkedin" />
        </Tabs>

        <Box mt={2}>
          {platform === 'twitter' && (
            <TwitterPreview post={post} ogImage={ogImageUrl} />
          )}
          {platform === 'facebook' && (
            <FacebookPreview post={post} ogImage={ogImageUrl} />
          )}
          {platform === 'linkedin' && (
            <LinkedInPreview post={post} ogImage={ogImageUrl} />
          )}
        </Box>
      </CardContent>
    </Card>
  );
}

function TwitterPreview({ post, ogImage }: PreviewProps) {
  return (
    <Box
      sx={{
        border: '1px solid #ccc',
        borderRadius: 2,
        overflow: 'hidden',
        maxWidth: 500,
      }}
    >
      <img src={ogImage} alt="Preview" style={{ width: '100%', height: 'auto' }} />
      <Box p={2}>
        <Typography variant="subtitle1" fontWeight="bold">
          {post.title}
        </Typography>
        <Typography variant="body2" color="text.secondary">
          {post.meta_description || post.excerpt}
        </Typography>
        <Typography variant="caption" color="text.secondary" mt={1}>
          serelo.com
        </Typography>
      </Box>
    </Box>
  );
}

function FacebookPreview({ post, ogImage }: PreviewProps) {
  return (
    <Box sx={{ border: '1px solid #ddd', borderRadius: 1, maxWidth: 500 }}>
      <img src={ogImage} alt="Preview" style={{ width: '100%' }} />
      <Box p={2} bgcolor="#f0f2f5">
        <Typography variant="caption" color="text.secondary">
          SERELO.COM
        </Typography>
        <Typography variant="subtitle2" fontWeight="bold">
          {post.title}
        </Typography>
        <Typography variant="caption" color="text.secondary">
          {post.meta_description?.substring(0, 100)}...
        </Typography>
      </Box>
    </Box>
  );
}

function LinkedInPreview({ post, ogImage }: PreviewProps) {
  return (
    <Box sx={{ border: '1px solid #ccc', borderRadius: 1, maxWidth: 550 }}>
      <img src={ogImage} alt="Preview" style={{ width: '100%' }} />
      <Box p={2}>
        <Typography variant="subtitle1" fontWeight="bold">
          {post.title}
        </Typography>
        <Typography variant="body2" color="text.secondary" mt={1}>
          {post.meta_description}
        </Typography>
        <Typography variant="caption" color="text.secondary" mt={2}>
          serelo.com · {new Date(post.published_at).toLocaleDateString()}
        </Typography>
      </Box>
    </Box>
  );
}
```

### Phase 4: HTML Meta Tags Injection

**For hosted blog pages (if implemented):**

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <!-- Primary Meta Tags -->
    <title>{{ post.title }}</title>
    <meta name="title" content="{{ post.title }}">
    <meta name="description" content="{{ post.meta_description }}">

    <!-- Open Graph / Facebook -->
    <meta property="og:type" content="article">
    <meta property="og:url" content="https://app.serelo.artemisinnovations.co.za//posts/{{ post.id }}">
    <meta property="og:title" content="{{ post.title }}">
    <meta property="og:description" content="{{ post.meta_description }}">
    <meta property="og:image" content="https://app.serelo.artemisinnovations.co.za//api/posts/{{ post.id }}/og-image.png">

    <!-- Twitter -->
    <meta property="twitter:card" content="summary_large_image">
    <meta property="twitter:url" content="https://app.serelo.artemisinnovations.co.za//posts/{{ post.id }}">
    <meta property="twitter:title" content="{{ post.title }}">
    <meta property="twitter:description" content="{{ post.meta_description }}">
    <meta property="twitter:image" content="https://app.serelo.artemisinnovations.co.za//api/posts/{{ post.id }}/twitter-image.png">
</head>
<body>
    <!-- Post content -->
</body>
</html>
```

### Phase 5: Social Engagement Tracking

**Track when cards are clicked:**

```python
@router.post("/posts/{post_id}/track-share")
async def track_social_share(
    post_id: str,
    platform: str,
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """Track social media shares."""
    await db.social_shares.insert_one({
        "post_id": post_id,
        "platform": platform,
        "shared_by": current_user.id if current_user else None,
        "shared_at": datetime.utcnow()
    })

    # Update post share count
    await db.posts.update_one(
        {"_id": post_id},
        {"$inc": {f"social_stats.{platform}_shares": 1}}
    )

    return {"status": "tracked"}
```

## Testing

### Manual Tests

1. **Generate OG image:** Visit `/posts/{id}/og-image.png`
2. **Test meta tags:** Use https://www.opengraph.xyz/ validator
3. **Twitter preview:** Use https://cards-dev.twitter.com/validator
4. **Facebook preview:** Use https://developers.facebook.com/tools/debug/
5. **LinkedIn preview:** Share link in LinkedIn, check preview

### Validation Checklist

- [ ] OG image generates correctly
- [ ] Meta tags validated on all platforms
- [ ] Preview component shows accurate cards
- [ ] Tracking records shares
- [ ] Images cached for performance

## Rollout

**Day 1 (4 hours):** Meta tags generator + OG image endpoint
**Day 2 (4 hours):** Frontend preview component
**Day 3 (2 hours):** Social tracking + testing

## Success Criteria

- ✅ Beautiful social cards on Twitter/Facebook/LinkedIn
- ✅ Meta tags validate correctly
- ✅ Images generate in < 500ms
- ✅ Preview component works
- ✅ Share tracking operational

## Dependencies

- Pillow (Python image library)
- Fonts for OG image generation

## Future Enhancements

1. Customizable card templates
2. A/B test different designs
3. Video preview cards
4. Instagram story format
5. Animated GIF previews
