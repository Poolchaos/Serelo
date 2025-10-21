# Implementation Plan 44: Open Graph Image Support

**Target Gap:** GAP-SEO03
**Priority:** MEDIUM - SEO
**Estimated Effort:** 1 week (Backend + Frontend engineer)
**Owner:** Full-stack team

## Overview

Add featured image support with Open Graph metadata to improve social media sharing engagement. Currently, social shares show no preview image, reducing click-through rates.

## Objectives

1. Add `featured_image_url` field to Post model
2. Allow users to upload custom images
3. Integrate Unsplash API for auto-generated placeholders
4. Generate Open Graph image URLs
5. Populate OG tags in post metadata
6. Display image preview in post editor

## Current State

**Partial Implementation:**
- ✅ `og_json` field exists in Post model
- ❌ No `featured_image_url` field
- ❌ No image upload functionality
- ❌ No OG image generation

**Impact:**
- Social shares (LinkedIn, Twitter, Facebook) show no preview
- Lower engagement on shared posts
- Missed SEO opportunity (visual content drives clicks)

## Implementation

### Phase 1: Backend - Database Schema (1 day)

**Update Post Model:**

```python
# backend/app/models/post.py
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class Post(BaseModel):
    id: str
    user_id: str
    title: str
    body_md: str
    featured_image_url: Optional[str] = None  # NEW FIELD
    featured_image_alt: Optional[str] = None  # NEW FIELD (accessibility)
    og_json: Optional[dict] = Field(default_factory=dict)
    seo_score: float = 0.0
    status: str = "draft"  # draft, scheduled, published
    created_at: datetime
    updated_at: datetime

    def update_og_metadata(self):
        """Generate Open Graph metadata including image"""
        if not self.og_json:
            self.og_json = {}

        # Standard OG tags
        self.og_json.update({
            "og:title": self.title,
            "og:description": self.get_excerpt(160),
            "og:type": "article",
            "og:url": f"https://app.serelo.artemisinnovations.co.za//posts/{self.id}",
        })

        # Add image if available
        if self.featured_image_url:
            self.og_json.update({
                "og:image": self.featured_image_url,
                "og:image:width": "1200",
                "og:image:height": "630",
                "og:image:alt": self.featured_image_alt or self.title,
            })

            # Twitter Card tags
            self.og_json.update({
                "twitter:card": "summary_large_image",
                "twitter:image": self.featured_image_url,
                "twitter:image:alt": self.featured_image_alt or self.title,
            })
        else:
            # Fallback to summary card without image
            self.og_json["twitter:card"] = "summary"

    def get_excerpt(self, length: int = 160) -> str:
        """Extract plain text excerpt from markdown"""
        import re
        # Remove markdown syntax
        plain_text = re.sub(r'[#*`\[\]()]', '', self.body_md)
        return plain_text[:length] + '...' if len(plain_text) > length else plain_text
```

**Database Migration:**

```python
# backend/app/scripts/migrations/005_add_featured_image.py
from motor.motor_asyncio import AsyncIOMotorClient
import asyncio

async def run_migration():
    client = AsyncIOMotorClient("mongodb://localhost:27017")
    db = client.serelo_dev

    # Add new fields to existing posts
    result = await db.posts.update_many(
        {},
        {
            "$set": {
                "featured_image_url": None,
                "featured_image_alt": None,
            }
        }
    )

    print(f"Updated {result.modified_count} posts with new fields")

if __name__ == "__main__":
    asyncio.run(run_migration())
```

### Phase 2: Image Upload Service (1 day)

**File:** `backend/app/services/image_service.py`

```python
from fastapi import UploadFile
import boto3
from PIL import Image
import io
from typing import Optional
import uuid

class ImageService:
    def __init__(self):
        self.s3_client = boto3.client('s3')
        self.bucket = 'serelo-media'
        self.allowed_extensions = {'jpg', 'jpeg', 'png', 'webp'}
        self.max_size_mb = 5
        self.og_dimensions = (1200, 630)  # Open Graph recommended size

    async def upload_featured_image(
        self,
        file: UploadFile,
        post_id: str,
        user_id: str
    ) -> dict:
        """
        Upload and optimize featured image for post.
        Returns dict with url and alt text.
        """
        # Validate file type
        file_ext = file.filename.split('.')[-1].lower()
        if file_ext not in self.allowed_extensions:
            raise ValueError(f"Invalid file type. Allowed: {self.allowed_extensions}")

        # Read and validate file size
        contents = await file.read()
        if len(contents) > self.max_size_mb * 1024 * 1024:
            raise ValueError(f"File too large. Max {self.max_size_mb}MB")

        # Open image with PIL
        img = Image.open(io.BytesIO(contents))

        # Resize to Open Graph dimensions (if larger)
        if img.width > self.og_dimensions[0] or img.height > self.og_dimensions[1]:
            img.thumbnail(self.og_dimensions, Image.Resampling.LANCZOS)

        # Convert to RGB (handle RGBA, P, etc.)
        if img.mode != 'RGB':
            img = img.convert('RGB')

        # Compress to JPEG (good balance of quality/size)
        output = io.BytesIO()
        img.save(output, format='JPEG', quality=85, optimize=True)
        output.seek(0)

        # Generate unique filename
        file_key = f"posts/{post_id}/featured_image.jpg"

        # Upload to S3
        self.s3_client.upload_fileobj(
            output,
            self.bucket,
            file_key,
            ExtraArgs={
                'ContentType': 'image/jpeg',
                'CacheControl': 'max-age=31536000',  # 1 year cache
                'Metadata': {
                    'user_id': user_id,
                    'post_id': post_id,
                }
            }
        )

        # Generate public URL
        url = f"https://{self.bucket}.s3.amazonaws.com/{file_key}"

        return {
            'url': url,
            'width': img.width,
            'height': img.height,
            'format': 'jpeg',
            'size_bytes': output.tell()
        }

    async def generate_placeholder_image(self, query: str) -> str:
        """
        Fetch placeholder image from Unsplash API based on query.
        Returns image URL.
        """
        import httpx

        unsplash_access_key = os.getenv('UNSPLASH_ACCESS_KEY')
        if not unsplash_access_key:
            # Fallback to default placeholder service
            return f"https://via.placeholder.com/1200x630/4F46E5/FFFFFF?text={query}"

        async with httpx.AsyncClient() as client:
            response = await client.get(
                'https://api.unsplash.com/photos/random',
                params={
                    'query': query,
                    'orientation': 'landscape',
                    'client_id': unsplash_access_key,
                }
            )

            if response.status_code == 200:
                data = response.json()
                # Return regular size (1920x1080, good for OG)
                return data['urls']['regular']
            else:
                # Fallback
                return f"https://via.placeholder.com/1200x630/4F46E5/FFFFFF?text={query}"

    async def delete_image(self, image_url: str):
        """Delete image from S3"""
        # Extract key from URL
        key = image_url.split('.com/')[-1]
        self.s3_client.delete_object(Bucket=self.bucket, Key=key)
```

### Phase 3: API Endpoints (1 day)

**File:** `backend/app/api/v1/posts.py`

```python
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from app.services.image_service import ImageService
from app.services.auth_service import get_current_user
from app.models.post import Post

router = APIRouter()

@router.post("/{post_id}/featured-image")
async def upload_featured_image(
    post_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    image_service: ImageService = Depends(get_image_service),
    post_service: PostService = Depends(get_post_service)
):
    """
    Upload custom featured image for post.

    **Requirements:**
    - Image format: JPG, PNG, WebP
    - Max size: 5 MB
    - Recommended dimensions: 1200x630 (Open Graph standard)

    **Returns:**
    - url: Public URL of uploaded image
    - width/height: Final image dimensions
    """
    # Verify post ownership
    post = await post_service.get_by_id(post_id)
    if not post or post.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Post not found")

    try:
        # Upload and optimize image
        image_data = await image_service.upload_featured_image(
            file, post_id, current_user.id
        )

        # Update post with image URL
        post.featured_image_url = image_data['url']
        post.featured_image_alt = None  # User can set later
        post.update_og_metadata()

        await post_service.update(post)

        return {
            "image_url": image_data['url'],
            "width": image_data['width'],
            "height": image_data['height'],
            "size_bytes": image_data['size_bytes']
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/{post_id}/featured-image/placeholder")
async def generate_placeholder_image(
    post_id: str,
    query: str = None,
    current_user: User = Depends(get_current_user),
    image_service: ImageService = Depends(get_image_service),
    post_service: PostService = Depends(get_post_service)
):
    """
    Generate placeholder image from Unsplash API.

    **Parameters:**
    - query: Search term (defaults to post title)

    **Returns:**
    - image_url: Unsplash image URL
    """
    post = await post_service.get_by_id(post_id)
    if not post or post.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Post not found")

    # Use post title as query if not provided
    search_query = query or post.title

    # Fetch placeholder from Unsplash
    image_url = await image_service.generate_placeholder_image(search_query)

    # Update post
    post.featured_image_url = image_url
    post.featured_image_alt = f"Placeholder image for {post.title}"
    post.update_og_metadata()

    await post_service.update(post)

    return {"image_url": image_url}

@router.patch("/{post_id}/featured-image/alt-text")
async def update_alt_text(
    post_id: str,
    alt_text: str,
    current_user: User = Depends(get_current_user),
    post_service: PostService = Depends(get_post_service)
):
    """Update alt text for featured image (accessibility)"""
    post = await post_service.get_by_id(post_id)
    if not post or post.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Post not found")

    post.featured_image_alt = alt_text
    post.update_og_metadata()

    await post_service.update(post)

    return {"alt_text": alt_text}

@router.delete("/{post_id}/featured-image")
async def remove_featured_image(
    post_id: str,
    current_user: User = Depends(get_current_user),
    image_service: ImageService = Depends(get_image_service),
    post_service: PostService = Depends(get_post_service)
):
    """Remove featured image from post"""
    post = await post_service.get_by_id(post_id)
    if not post or post.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Post not found")

    if post.featured_image_url:
        # Delete from S3 (if hosted by us)
        if 'serelo-media.s3.amazonaws.com' in post.featured_image_url:
            await image_service.delete_image(post.featured_image_url)

    post.featured_image_url = None
    post.featured_image_alt = None
    post.update_og_metadata()

    await post_service.update(post)

    return {"message": "Featured image removed"}
```

### Phase 4: Frontend - Image Upload Component (2 days)

**File:** `frontend/src/components/posts/FeaturedImageUploader.tsx`

```tsx
import React, { useState } from 'react';
import { Box, Button, TextField, Alert, CircularProgress } from '@mui/material';
import { Upload, Image as ImageIcon, Search } from '@mui/icons-material';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { postService } from '@/services/api';

interface FeaturedImageUploaderProps {
  postId: string;
  currentImageUrl?: string;
  onImageUpdated?: (url: string) => void;
}

export function FeaturedImageUploader({
  postId,
  currentImageUrl,
  onImageUpdated
}: FeaturedImageUploaderProps) {
  const queryClient = useQueryClient();
  const [previewUrl, setPreviewUrl] = useState<string | null>(currentImageUrl || null);
  const [altText, setAltText] = useState('');
  const [placeholderQuery, setPlaceholderQuery] = useState('');

  const uploadMutation = useMutation({
    mutationFn: (file: File) => postService.uploadFeaturedImage(postId, file),
    onSuccess: (data) => {
      setPreviewUrl(data.image_url);
      onImageUpdated?.(data.image_url);
      queryClient.invalidateQueries(['post', postId]);
    },
  });

  const placeholderMutation = useMutation({
    mutationFn: (query: string) => postService.generatePlaceholderImage(postId, query),
    onSuccess: (data) => {
      setPreviewUrl(data.image_url);
      onImageUpdated?.(data.image_url);
      queryClient.invalidateQueries(['post', postId]);
    },
  });

  const altTextMutation = useMutation({
    mutationFn: (text: string) => postService.updateImageAltText(postId, text),
  });

  const removeMutation = useMutation({
    mutationFn: () => postService.removeFeaturedImage(postId),
    onSuccess: () => {
      setPreviewUrl(null);
      setAltText('');
      queryClient.invalidateQueries(['post', postId]);
    },
  });

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    // Validate file size (5MB max)
    if (file.size > 5 * 1024 * 1024) {
      alert('File too large. Max 5MB');
      return;
    }

    // Show preview
    const reader = new FileReader();
    reader.onload = (e) => setPreviewUrl(e.target?.result as string);
    reader.readAsDataURL(file);

    // Upload
    uploadMutation.mutate(file);
  };

  const handlePlaceholderGenerate = () => {
    if (!placeholderQuery.trim()) return;
    placeholderMutation.mutate(placeholderQuery);
  };

  const handleAltTextSave = () => {
    if (altText.trim()) {
      altTextMutation.mutate(altText);
    }
  };

  return (
    <Box sx={{ border: '1px solid #ddd', borderRadius: 2, p: 2 }}>
      <h3>Featured Image</h3>
      <p style={{ color: '#666', fontSize: '0.875rem' }}>
        Recommended size: 1200x630 pixels. Shown in social media previews.
      </p>

      {previewUrl && (
        <Box sx={{ mb: 2 }}>
          <img
            src={previewUrl}
            alt="Featured"
            style={{
              width: '100%',
              maxHeight: 300,
              objectFit: 'cover',
              borderRadius: 8
            }}
          />
          <Button
            size="small"
            color="error"
            onClick={() => removeMutation.mutate()}
            disabled={removeMutation.isLoading}
            sx={{ mt: 1 }}
          >
            Remove Image
          </Button>
        </Box>
      )}

      {!previewUrl && (
        <>
          <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
            <Button
              variant="outlined"
              component="label"
              startIcon={<Upload />}
              disabled={uploadMutation.isLoading}
            >
              {uploadMutation.isLoading ? <CircularProgress size={20} /> : 'Upload Image'}
              <input
                type="file"
                hidden
                accept="image/jpeg,image/png,image/webp"
                onChange={handleFileSelect}
              />
            </Button>
          </Box>

          <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
            <TextField
              size="small"
              placeholder="Search Unsplash (e.g., 'technology')"
              value={placeholderQuery}
              onChange={(e) => setPlaceholderQuery(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handlePlaceholderGenerate()}
              fullWidth
            />
            <Button
              variant="outlined"
              onClick={handlePlaceholderGenerate}
              disabled={placeholderMutation.isLoading || !placeholderQuery.trim()}
              startIcon={placeholderMutation.isLoading ? <CircularProgress size={16} /> : <Search />}
            >
              Generate
            </Button>
          </Box>
        </>
      )}

      {previewUrl && (
        <Box sx={{ mt: 2 }}>
          <TextField
            fullWidth
            size="small"
            label="Alt Text (for accessibility)"
            value={altText}
            onChange={(e) => setAltText(e.target.value)}
            onBlur={handleAltTextSave}
            placeholder="Describe the image for screen readers"
            helperText="Improves accessibility and SEO"
          />
        </Box>
      )}

      {uploadMutation.isError && (
        <Alert severity="error" sx={{ mt: 2 }}>
          Upload failed: {uploadMutation.error.message}
        </Alert>
      )}
    </Box>
  );
}
```

**Integrate into Post Editor:**

```tsx
// frontend/src/pages/posts/EditPostPage.tsx
import { FeaturedImageUploader } from '@/components/posts/FeaturedImageUploader';

export function EditPostPage() {
  const { postId } = useParams();
  const { data: post } = useQuery(['post', postId], () => postService.getById(postId));

  return (
    <Container>
      <h1>Edit Post</h1>

      {/* Title, body editor, etc. */}

      <FeaturedImageUploader
        postId={postId}
        currentImageUrl={post?.featured_image_url}
        onImageUpdated={(url) => console.log('Image updated:', url)}
      />

      {/* Save, Publish buttons */}
    </Container>
  );
}
```

### Phase 5: Open Graph Tags in Published Posts (1 day)

**Backend - Include OG JSON in API Response:**

```python
# backend/app/api/v1/posts.py
@router.get("/{post_id}/preview")
async def get_post_preview(post_id: str):
    """
    Get post with Open Graph metadata for rendering in meta tags.
    Public endpoint (no auth required) for social platform scrapers.
    """
    post = await post_service.get_by_id(post_id)
    if not post or post.status != 'published':
        raise HTTPException(status_code=404, detail="Post not found")

    post.update_og_metadata()  # Ensure OG data is current

    return {
        "id": post.id,
        "title": post.title,
        "excerpt": post.get_excerpt(160),
        "featured_image_url": post.featured_image_url,
        "og_metadata": post.og_json,
        "published_at": post.published_at,
    }
```

**Frontend - Dynamic Meta Tags:**

```tsx
// frontend/src/pages/posts/PublishedPostPage.tsx
import { Helmet } from 'react-helmet-async';

export function PublishedPostPage() {
  const { postId } = useParams();
  const { data: post } = useQuery(['post-preview', postId],
    () => postService.getPreview(postId)
  );

  if (!post) return <div>Loading...</div>;

  return (
    <>
      <Helmet>
        {/* Standard meta tags */}
        <title>{post.title} | Serelo</title>
        <meta name="description" content={post.excerpt} />

        {/* Open Graph tags */}
        <meta property="og:title" content={post.og_metadata['og:title']} />
        <meta property="og:description" content={post.og_metadata['og:description']} />
        <meta property="og:type" content="article" />
        <meta property="og:url" content={post.og_metadata['og:url']} />

        {post.featured_image_url && (
          <>
            <meta property="og:image" content={post.og_metadata['og:image']} />
            <meta property="og:image:width" content="1200" />
            <meta property="og:image:height" content="630" />
            <meta property="og:image:alt" content={post.og_metadata['og:image:alt']} />
          </>
        )}

        {/* Twitter Card tags */}
        <meta name="twitter:card" content={post.og_metadata['twitter:card']} />
        <meta name="twitter:title" content={post.title} />
        <meta name="twitter:description" content={post.excerpt} />
        {post.featured_image_url && (
          <>
            <meta name="twitter:image" content={post.featured_image_url} />
            <meta name="twitter:image:alt" content={post.og_metadata['twitter:image:alt']} />
          </>
        )}
      </Helmet>

      <article>
        {post.featured_image_url && (
          <img src={post.featured_image_url} alt={post.og_metadata['og:image:alt']} />
        )}
        <h1>{post.title}</h1>
        <div dangerouslySetInnerHTML={{ __html: post.body_html }} />
      </article>
    </>
  );
}
```

## Testing

### Backend Testing

```python
# tests/integration/test_featured_images.py
import pytest
from fastapi import UploadFile
import io

@pytest.mark.asyncio
async def test_upload_featured_image(test_client, auth_headers, test_post):
    # Create mock image file
    img_data = create_test_image(1200, 630)
    files = {'file': ('test.jpg', img_data, 'image/jpeg')}

    response = test_client.post(
        f"/api/v1/posts/{test_post.id}/featured-image",
        files=files,
        headers=auth_headers
    )

    assert response.status_code == 200
    assert 'image_url' in response.json()
    assert 'width' in response.json()

@pytest.mark.asyncio
async def test_generate_placeholder_image(test_client, auth_headers, test_post):
    response = test_client.post(
        f"/api/v1/posts/{test_post.id}/featured-image/placeholder",
        json={"query": "technology"},
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()['image_url'].startswith('http')

@pytest.mark.asyncio
async def test_og_metadata_generation(test_post):
    test_post.featured_image_url = "https://example.com/image.jpg"
    test_post.update_og_metadata()

    assert test_post.og_json['og:image'] == test_post.featured_image_url
    assert test_post.og_json['og:image:width'] == "1200"
    assert test_post.og_json['twitter:card'] == "summary_large_image"
```

### Frontend Testing

```typescript
// tests/components/FeaturedImageUploader.test.tsx
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { FeaturedImageUploader } from '@/components/posts/FeaturedImageUploader';

test('uploads image on file select', async () => {
  const onImageUpdated = vi.fn();
  render(<FeaturedImageUploader postId="123" onImageUpdated={onImageUpdated} />);

  const file = new File(['image'], 'test.jpg', { type: 'image/jpeg' });
  const input = screen.getByLabelText(/upload image/i);

  fireEvent.change(input, { target: { files: [file] } });

  await waitFor(() => {
    expect(onImageUpdated).toHaveBeenCalledWith(expect.stringContaining('http'));
  });
});

test('generates placeholder from Unsplash', async () => {
  render(<FeaturedImageUploader postId="123" />);

  const input = screen.getByPlaceholderText(/search unsplash/i);
  fireEvent.change(input, { target: { value: 'technology' } });

  const button = screen.getByText(/generate/i);
  fireEvent.click(button);

  await waitFor(() => {
    expect(screen.getByAltText(/featured/i)).toBeInTheDocument();
  });
});
```

### Manual Testing Checklist

- [ ] Upload JPG image (<5MB) - Shows preview
- [ ] Upload oversized image (>5MB) - Shows error
- [ ] Generate Unsplash placeholder - Fetches image
- [ ] Update alt text - Saves correctly
- [ ] Remove image - Clears preview
- [ ] Publish post with image - OG tags rendered
- [ ] Share on LinkedIn - Shows image preview
- [ ] Share on Twitter - Shows image card

## Rollout

1. **Phase 1:** Backend schema (1 day) - Deploy with migration
2. **Phase 2:** Image service (1 day) - Deploy backend
3. **Phase 3:** API endpoints (1 day) - Deploy backend
4. **Phase 4:** Frontend UI (2 days) - Deploy frontend
5. **Phase 5:** OG tags (1 day) - Deploy frontend

## Success Criteria

- ✅ Users can upload custom featured images
- ✅ Users can generate placeholder images from Unsplash
- ✅ Alt text editable for accessibility
- ✅ Open Graph tags include image URL
- ✅ Social shares show image preview (tested on LinkedIn, Twitter)
- ✅ Images optimized to 1200x630 (Open Graph standard)

## Estimated Time

- **Total:** 1 week (1 full-stack engineer)
  - Backend: 3 days
  - Frontend: 2 days
  - Testing: 1 day
  - Documentation: 1 day

## Dependencies

- S3 bucket for image storage (or MinIO)
- Unsplash API key (optional, has fallback)
- Helmet library for meta tags (React)

## Future Enhancements

1. **AI-Generated Images:** Use DALL-E 3 to auto-generate images from post title
2. **Image Cropping:** In-browser image cropping tool
3. **Multiple Images:** Gallery support (not just single featured image)
4. **Video Support:** OG video tags for YouTube embeds
