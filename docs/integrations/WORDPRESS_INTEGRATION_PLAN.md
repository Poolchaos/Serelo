# WordPress Publishing Integration - Technical Specification

**Date**: October 11, 2025
**Status**: Research & Planning Phase
**Priority**: High (43% market share)
**Estimated Implementation**: 2-3 weeks

---

## Executive Summary

WordPress powers 43% of all websites, making it the highest-priority publishing integration. This document outlines the technical approach for allowing users to publish Artemis-generated posts directly to WordPress sites (both WordPress.com and self-hosted).

---

## Table of Contents

1. [Authentication Approaches](#authentication-approaches)
2. [WordPress REST API Overview](#wordpress-rest-api-overview)
3. [Technical Architecture](#technical-architecture)
4. [Data Mapping](#data-mapping)
5. [Implementation Phases](#implementation-phases)
6. [Security Considerations](#security-considerations)
7. [Testing Strategy](#testing-strategy)
8. [UI/UX Design](#uiux-design)

---

## Authentication Approaches

### Option 1: Application Passwords (Recommended ⭐)

**Overview**: WordPress 5.6+ includes built-in Application Passwords feature

**Pros**:
- ✅ Simple implementation - no OAuth flow needed
- ✅ Works with both WordPress.com and self-hosted
- ✅ User-friendly - just username + app password
- ✅ Scoped permissions - can be revoked easily
- ✅ No external dependencies

**Cons**:
- ❌ Requires WordPress 5.6+ (Dec 2020)
- ❌ User must manually create app password
- ❌ Credentials stored in database (need encryption)

**How It Works**:
```
1. User goes to WordPress dashboard → Users → Profile
2. Scrolls to "Application Passwords" section
3. Creates new app password named "Artemis Post Generator"
4. Copies 24-character password (e.g., "abcd 1234 efgh 5678 ijkl 9012")
5. Enters in Artemis: WordPress URL, username, app password
6. Artemis stores encrypted credentials
7. API calls use HTTP Basic Auth with app password
```

**Example API Call**:
```bash
curl -X POST "https://example.com/wp-json/wp/v2/posts" \
  -u "username:abcd 1234 efgh 5678 ijkl 9012" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "My Post",
    "content": "<p>Post content</p>",
    "status": "draft"
  }'
```

---

### Option 2: OAuth 2.0

**Overview**: WordPress.com offers OAuth 2.0 for third-party apps

**Pros**:
- ✅ No password storage needed
- ✅ Industry standard
- ✅ Token-based authentication
- ✅ Automatic refresh tokens

**Cons**:
- ❌ Only works with WordPress.com (not self-hosted)
- ❌ Requires app registration at WordPress.com
- ❌ More complex implementation
- ❌ Callback URL needed (hosting requirement)

**Flow**:
```
1. User clicks "Connect WordPress.com"
2. Redirected to WordPress.com authorization page
3. User grants permission
4. WordPress.com redirects back with auth code
5. Artemis exchanges code for access token
6. Token stored (expires in 2 weeks)
7. Refresh token for long-term access
```

---

### Recommendation: Application Passwords

**Why**:
- Simpler implementation
- Works with self-hosted WordPress (larger market)
- No external dependencies
- Faster time to market

**Security**: Use AES-256 encryption for stored credentials

---

## WordPress REST API Overview

### API Endpoints

WordPress REST API v2 is available at: `https://example.com/wp-json/wp/v2/`

**Key Endpoints**:

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/wp/v2/posts` | GET | List posts |
| `/wp/v2/posts` | POST | Create post |
| `/wp/v2/posts/{id}` | PUT | Update post |
| `/wp/v2/posts/{id}` | DELETE | Delete post |
| `/wp/v2/categories` | GET | List categories |
| `/wp/v2/tags` | GET | List tags |
| `/wp/v2/media` | POST | Upload image |
| `/wp/v2/users/me` | GET | Get current user |

---

### Post Object Structure

**Creating a Post**:
```json
{
  "title": "Post Title",
  "content": "<p>HTML content here</p>",
  "excerpt": "Post excerpt/summary",
  "status": "draft", // or "publish", "pending", "private"
  "author": 1,
  "categories": [5, 8],
  "tags": [12, 15, 18],
  "featured_media": 123, // Media ID
  "slug": "post-slug",
  "meta": {
    "_yoast_wpseo_title": "SEO Title",
    "_yoast_wpseo_metadesc": "SEO Description",
    "_yoast_wpseo_focuskw": "focus keyword"
  }
}
```

**Response**:
```json
{
  "id": 456,
  "date": "2025-10-11T12:00:00",
  "link": "https://example.com/post-slug",
  "title": {"rendered": "Post Title"},
  "content": {"rendered": "<p>HTML content</p>"},
  "status": "draft",
  "author": 1,
  "categories": [5, 8],
  "tags": [12, 15, 18],
  "featured_media": 123
}
```

---

### Testing API Access

**Check if API is available**:
```bash
curl "https://example.com/wp-json/wp/v2"
```

**Response indicates API is enabled**:
```json
{
  "name": "Site Name",
  "description": "Site tagline",
  "url": "https://example.com",
  "namespaces": ["wp/v2", "wp/v1"]
}
```

---

## Technical Architecture

### Database Schema

**New Collection: `wordpressConnections`**

```javascript
{
  _id: ObjectId,
  userId: ObjectId,
  name: String,              // User-defined name (e.g., "My Blog")
  siteUrl: String,           // https://example.com
  username: String,          // WP username
  appPassword: String,       // Encrypted app password
  isActive: Boolean,
  createdAt: Date,
  updatedAt: Date,
  lastUsedAt: Date,

  // Cached data (refreshed periodically)
  siteInfo: {
    name: String,
    description: String,
    timezone: String
  },

  // Validation
  lastValidated: Date,
  isValid: Boolean,
  validationError: String
}
```

**New Collection: `wordpressPublications`**

```javascript
{
  _id: ObjectId,
  userId: ObjectId,
  postId: ObjectId,          // Reference to Artemis post
  wpConnectionId: ObjectId,  // Reference to WP connection

  // WordPress IDs
  wpPostId: Number,          // WordPress post ID
  wpPostUrl: String,         // Published URL

  // Publication status
  status: String,            // draft, published, failed
  publishedAt: Date,

  // Sync tracking
  lastSyncedAt: Date,
  localHash: String,         // Hash of Artemis content
  remoteHash: String,        // Hash of WP content
  needsSync: Boolean,        // True if Artemis content changed

  // Metadata
  wpCategoryIds: [Number],
  wpTagIds: [Number],
  wpFeaturedMediaId: Number,

  // Error tracking
  errorMessage: String,
  retryCount: Number,

  createdAt: Date,
  updatedAt: Date
}
```

---

### Backend API Endpoints

**Connection Management**:

```
POST   /api/v1/wordpress/connections
       - Create new WordPress connection
       - Validates credentials immediately
       - Returns connection object

GET    /api/v1/wordpress/connections
       - List user's WP connections
       - Include validation status

PUT    /api/v1/wordpress/connections/{id}
       - Update connection (e.g., new app password)
       - Re-validates credentials

DELETE /api/v1/wordpress/connections/{id}
       - Delete connection
       - Optionally keep publication records

POST   /api/v1/wordpress/connections/{id}/validate
       - Test connection validity
       - Returns site info
```

**Publishing**:

```
POST   /api/v1/wordpress/publish
       Body: {
         postId: "...",
         connectionId: "...",
         wpCategoryIds: [1, 2],
         wpTagIds: [5, 6],
         status: "draft" // or "publish"
       }
       - Publishes Artemis post to WordPress
       - Returns WP post ID and URL

GET    /api/v1/wordpress/publications
       Query: postId, connectionId
       - List publication records
       - Shows which posts published where

PUT    /api/v1/wordpress/publications/{id}/sync
       - Updates WP post with latest Artemis content
       - Only if needsSync = true

DELETE /api/v1/wordpress/publications/{id}
       - Unlink publication (keeps WP post)
       - Or option to delete from WP too
```

**Category/Tag Discovery**:

```
GET    /api/v1/wordpress/connections/{id}/categories
       - Fetches categories from WordPress
       - Cached for 1 hour

GET    /api/v1/wordpress/connections/{id}/tags
       - Fetches tags from WordPress
       - Cached for 1 hour

POST   /api/v1/wordpress/connections/{id}/categories
       Body: { name: "New Category" }
       - Creates category in WordPress
       - Returns category ID
```

---

### Frontend Components

**New Pages**:
1. `/settings/wordpress` - Manage WP connections
2. `/posts/{id}/publish` - Publish post to WP

**New Components**:
```
WordPressConnectionList
├── WordPressConnectionCard
│   ├── ConnectionStatus (valid/invalid indicator)
│   ├── EditConnectionButton
│   └── DeleteConnectionButton
└── AddConnectionButton

WordPressPublishModal
├── ConnectionSelector (dropdown)
├── CategoryMultiSelect (fetched from WP)
├── TagMultiSelect (fetched from WP)
├── StatusRadio (draft/publish)
└── PublishButton

PublicationHistory
└── PublicationCard
    ├── WPSiteName
    ├── PublishedDate
    ├── ViewOnWPButton
    └── SyncStatusIndicator
```

---

## Data Mapping

### Content Conversion

**Artemis → WordPress**:

| Artemis Field | WordPress Field | Notes |
|--------------|----------------|-------|
| `title` | `title` | Direct mapping |
| `content` (Markdown) | `content` (HTML) | Convert MD → HTML |
| `metaDescription` | `excerpt` | WP excerpt field |
| `slug` | `slug` | Ensure uniqueness in WP |
| `status` | `status` | Map: published→publish, draft→draft |
| `keywords` | `tags` | Parse comma-separated, create if needed |
| - | `categories` | User selects from WP categories |
| `featuredImage` | `featured_media` | Upload to WP media library first |

---

### SEO Metadata (Yoast/RankMath)

**Yoast SEO Plugin** (most popular):
```json
{
  "meta": {
    "_yoast_wpseo_title": "{{metaTitle}}",
    "_yoast_wpseo_metadesc": "{{metaDescription}}",
    "_yoast_wpseo_focuskw": "{{primaryKeyword}}",
    "_yoast_wpseo_canonical": "{{canonicalUrl}}"
  }
}
```

**Rank Math SEO Plugin** (alternative):
```json
{
  "meta": {
    "rank_math_title": "{{metaTitle}}",
    "rank_math_description": "{{metaDescription}}",
    "rank_math_focus_keyword": "{{primaryKeyword}}",
    "rank_math_canonical_url": "{{canonicalUrl}}"
  }
}
```

**Detection Strategy**:
1. Check which SEO plugin is active
2. Use appropriate meta field names
3. Fall back to standard WP fields if no plugin

---

### Markdown to HTML Conversion

**Options**:

1. **marked.js** (current, frontend)
   - Already in use for previews
   - Lightweight, fast
   - Good for basic Markdown

2. **unified + remark + rehype** (backend)
   - More powerful
   - Better for complex content
   - Can sanitize HTML

**Recommendation**: Use `marked.js` with sanitization

```javascript
import { marked } from 'marked';
import DOMPurify from 'dompurify';

const htmlContent = DOMPurify.sanitize(marked(markdownContent));
```

---

## Implementation Phases

### Phase 1: Connection Management (Week 1)

**Backend**:
- [ ] Create `wordpressConnections` collection
- [ ] Implement encryption for app passwords (AES-256)
- [ ] Create connection CRUD endpoints
- [ ] Add connection validation logic
- [ ] Implement credential testing

**Frontend**:
- [ ] Create WordPress settings page
- [ ] Build connection management UI
- [ ] Add connection form with validation
- [ ] Show connection status indicators
- [ ] Add connection testing feature

**Deliverables**:
- Users can add/edit/delete WP connections
- Connections are validated on save
- Encrypted storage of credentials

---

### Phase 2: Basic Publishing (Week 2)

**Backend**:
- [ ] Create `wordpressPublications` collection
- [ ] Implement POST `/api/v1/wordpress/publish` endpoint
- [ ] Add Markdown → HTML conversion
- [ ] Handle category/tag mapping
- [ ] Store publication records

**Frontend**:
- [ ] Add "Publish to WordPress" button on PostDetailPage
- [ ] Create publish modal with connection selector
- [ ] Add category/tag selection UI
- [ ] Show publication status
- [ ] Display published post URL

**Deliverables**:
- Users can publish posts to WordPress
- Posts created as drafts or published
- Basic category/tag support

---

### Phase 3: Advanced Features (Week 3)

**Backend**:
- [ ] Implement featured image upload to WP
- [ ] Add SEO metadata mapping (Yoast/RankMath)
- [ ] Create sync endpoint for updates
- [ ] Add batch publishing
- [ ] Implement error recovery

**Frontend**:
- [ ] Add publication history view
- [ ] Show sync status (content changed)
- [ ] Add "Update on WordPress" button
- [ ] Display publication analytics
- [ ] Add bulk publish UI

**Deliverables**:
- Featured images uploaded automatically
- SEO metadata preserved
- Content can be synced after edits
- Complete publishing workflow

---

### Phase 4: Polish & Optimization (Ongoing)

**Features**:
- [ ] Auto-sync on post update (optional)
- [ ] Schedule publishing (combine with WP schedule)
- [ ] Preview post before publishing
- [ ] Custom field mapping
- [ ] Multi-site publishing (one post → multiple sites)
- [ ] Publication templates (save category/tag preferences)

---

## Security Considerations

### Credential Storage

**Encryption Requirements**:
```python
from cryptography.fernet import Fernet
import os

# Generate encryption key (store in .env)
WORDPRESS_ENCRYPTION_KEY = os.getenv('WORDPRESS_ENCRYPTION_KEY')

def encrypt_app_password(password: str) -> str:
    f = Fernet(WORDPRESS_ENCRYPTION_KEY)
    encrypted = f.encrypt(password.encode())
    return encrypted.decode()

def decrypt_app_password(encrypted: str) -> str:
    f = Fernet(WORDPRESS_ENCRYPTION_KEY)
    decrypted = f.decrypt(encrypted.encode())
    return decrypted.decode()
```

**Key Management**:
- Generate key: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
- Store in `.env`: `WORDPRESS_ENCRYPTION_KEY=your-key-here`
- Never commit key to git
- Rotate keys periodically

---

### API Security

**Rate Limiting**:
```python
# Limit WordPress API calls per user
@router.post("/wordpress/publish")
@rate_limit("10/minute")  # Max 10 publishes per minute
async def publish_to_wordpress(...):
    pass
```

**Validation**:
```python
# Always validate connection before use
connection = await validate_wordpress_connection(connection_id)
if not connection.isValid:
    raise HTTPException(status_code=400, detail="WordPress connection is invalid")
```

**Error Handling**:
```python
try:
    response = await wordpress_api_call(...)
except WordPressAuthError:
    # Mark connection as invalid
    await mark_connection_invalid(connection_id, "Authentication failed")
    raise HTTPException(status_code=401, detail="WordPress authentication failed")
```

---

### User Permissions

**WordPress User Requirements**:
- Minimum role: **Author** (can create posts)
- Recommended role: **Editor** (can publish posts)
- Not required: Administrator

**Check Permissions**:
```bash
curl "https://example.com/wp-json/wp/v2/users/me" \
  -u "username:app-password"
```

Response includes user role - validate before allowing publishing.

---

## Testing Strategy

### Unit Tests

**Backend**:
```python
# Test encryption/decryption
def test_encrypt_decrypt_app_password():
    original = "abcd 1234 efgh 5678"
    encrypted = encrypt_app_password(original)
    decrypted = decrypt_app_password(encrypted)
    assert decrypted == original

# Test connection validation
@pytest.mark.asyncio
async def test_validate_wordpress_connection():
    connection = create_test_connection()
    is_valid = await validate_connection(connection)
    assert is_valid == True
```

**Frontend**:
```typescript
// Test connection form validation
describe('WordPressConnectionForm', () => {
  it('validates URL format', () => {
    const invalidUrl = 'not-a-url';
    const valid = validateWordPressUrl(invalidUrl);
    expect(valid).toBe(false);
  });
});
```

---

### Integration Tests

**WordPress.com Test Site**:
- Create free WordPress.com blog for testing
- Use test credentials
- Automate publishing tests

**Self-Hosted Test Site**:
- Run WordPress in Docker container
- Use local environment for integration tests
- Test different WP versions (5.6, 6.0, 6.3, etc.)

**Docker Compose for Testing**:
```yaml
wordpress_test:
  image: wordpress:6.3
  environment:
    WORDPRESS_DB_HOST: db_test
    WORDPRESS_DB_USER: wordpress
    WORDPRESS_DB_PASSWORD: wordpress
    WORDPRESS_DB_NAME: wordpress
  ports:
    - "8080:80"
```

---

### Manual Testing Checklist

**Connection Setup**:
- [ ] Add WordPress.com site
- [ ] Add self-hosted WordPress site
- [ ] Test invalid credentials (should fail gracefully)
- [ ] Test invalid URL (should show error)
- [ ] Edit connection and update credentials
- [ ] Delete connection

**Publishing**:
- [ ] Publish post as draft
- [ ] Publish post as published
- [ ] Publish with categories
- [ ] Publish with tags
- [ ] Publish with featured image
- [ ] Verify SEO metadata in WordPress

**Sync**:
- [ ] Edit post in Artemis
- [ ] See "Needs Sync" indicator
- [ ] Click "Update on WordPress"
- [ ] Verify changes appear in WordPress

**Error Handling**:
- [ ] Publish with invalid connection
- [ ] Publish to site that's down
- [ ] Publish with network timeout
- [ ] Verify error messages are helpful

---

## UI/UX Design

### WordPress Settings Page

**Layout**:
```
┌─────────────────────────────────────────┐
│ WordPress Connections                    │
├─────────────────────────────────────────┤
│                                          │
│  [+ Add WordPress Site]                 │
│                                          │
│  ┌──────────────────────────────────┐   │
│  │ ✓ My Personal Blog               │   │
│  │   https://myblog.com             │   │
│  │   Connected 2 days ago           │   │
│  │                                  │   │
│  │   [Test Connection] [Edit] [×]   │   │
│  └──────────────────────────────────┘   │
│                                          │
│  ┌──────────────────────────────────┐   │
│  │ ⚠ Company Blog                    │   │
│  │   https://company.wordpress.com  │   │
│  │   Authentication failed          │   │
│  │                                  │   │
│  │   [Reconnect] [Edit] [×]         │   │
│  └──────────────────────────────────┘   │
│                                          │
└─────────────────────────────────────────┘
```

---

### Add Connection Modal

```
┌─────────────────────────────────────────┐
│ Add WordPress Site                   [×] │
├─────────────────────────────────────────┤
│                                          │
│  Connection Name *                       │
│  ┌────────────────────────────────────┐ │
│  │ My Blog                            │ │
│  └────────────────────────────────────┘ │
│                                          │
│  WordPress URL *                         │
│  ┌────────────────────────────────────┐ │
│  │ https://example.com                │ │
│  └────────────────────────────────────┘ │
│                                          │
│  Username *                              │
│  ┌────────────────────────────────────┐ │
│  │ admin                              │ │
│  └────────────────────────────────────┘ │
│                                          │
│  Application Password *                  │
│  ┌────────────────────────────────────┐ │
│  │ ••••••••••••••••••••••••          │ │
│  └────────────────────────────────────┘ │
│                                          │
│  ℹ How to create an Application Password│
│  └─> [View Instructions]                │
│                                          │
│         [Cancel]  [Test & Save]          │
│                                          │
└─────────────────────────────────────────┘
```

---

### Publish to WordPress Button

**On PostDetailPage**, add button next to export dropdown:

```typescript
<div className="flex gap-2">
  {/* Existing export dropdown */}
  <DropdownMenu>...</DropdownMenu>

  {/* New WordPress button */}
  <button
    onClick={() => setShowPublishModal(true)}
    className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
  >
    <Wordpress className="w-5 h-5" />
    Publish to WordPress
  </button>
</div>
```

---

### Publish Modal

```
┌─────────────────────────────────────────┐
│ Publish to WordPress                 [×] │
├─────────────────────────────────────────┤
│                                          │
│  Select WordPress Site *                 │
│  ┌────────────────────────────────────┐ │
│  │ My Personal Blog              ▼   │ │
│  └────────────────────────────────────┘ │
│                                          │
│  Categories                              │
│  ┌────────────────────────────────────┐ │
│  │ [×] Technology  [×] Tutorial       │ │
│  │ + Add Category                     │ │
│  └────────────────────────────────────┘ │
│                                          │
│  Tags                                    │
│  ┌────────────────────────────────────┐ │
│  │ [×] Python  [×] AI  [×] FastAPI    │ │
│  │ + Add Tag                          │ │
│  └────────────────────────────────────┘ │
│                                          │
│  Status                                  │
│  ○ Publish immediately                   │
│  ● Save as draft                         │
│                                          │
│  ☑ Upload featured image                │
│  ☑ Include SEO metadata                 │
│                                          │
│         [Cancel]  [Publish]              │
│                                          │
└─────────────────────────────────────────┘
```

---

### Publication Status Indicator

**On PostDetailPage**, show publication status:

```
Published to:
┌────────────────────────────────────┐
│ ✓ My Personal Blog                 │
│   https://myblog.com/my-post-slug  │
│   Published 2 hours ago            │
│   [View on WordPress] [Update]     │
└────────────────────────────────────┘

┌────────────────────────────────────┐
│ ⚠ Company Blog                      │
│   Needs sync (content changed)     │
│   Last synced 3 days ago           │
│   [Sync Now] [Unlink]              │
└────────────────────────────────────┘
```

---

## API Documentation Examples

### Create Connection

**Request**:
```http
POST /api/v1/wordpress/connections
Authorization: Bearer {jwt_token}
Content-Type: application/json

{
  "name": "My Blog",
  "siteUrl": "https://example.com",
  "username": "admin",
  "appPassword": "abcd 1234 efgh 5678 ijkl 9012"
}
```

**Response** (201 Created):
```json
{
  "id": "67e9116a13c25ae6fc42a794",
  "name": "My Blog",
  "siteUrl": "https://example.com",
  "username": "admin",
  "isActive": true,
  "isValid": true,
  "siteInfo": {
    "name": "My Personal Blog",
    "description": "Just another WordPress site",
    "timezone": "America/New_York"
  },
  "createdAt": "2025-10-11T10:00:00Z"
}
```

---

### Publish Post

**Request**:
```http
POST /api/v1/wordpress/publish
Authorization: Bearer {jwt_token}
Content-Type: application/json

{
  "postId": "68ea078bb6fba78b44ed7b02",
  "connectionId": "67e9116a13c25ae6fc42a794",
  "wpCategoryIds": [5, 8],
  "wpTagIds": [12, 15, 18],
  "status": "draft",
  "uploadFeaturedImage": true,
  "includeSeoMetadata": true
}
```

**Response** (202 Accepted):
```json
{
  "publicationId": "68ea123bb6fba78b44ed7c45",
  "wpPostId": 456,
  "wpPostUrl": "https://example.com/my-post-slug",
  "status": "draft",
  "publishedAt": "2025-10-11T11:00:00Z",
  "message": "Post published successfully as draft"
}
```

---

## Dependencies

### Backend (Python)

**New**:
```
cryptography==41.0.5    # For password encryption
requests==2.31.0        # For WordPress API calls
```

**Existing** (already in project):
- FastAPI
- Pydantic
- Motor (MongoDB async driver)

---

### Frontend (TypeScript/React)

**New**:
```
@wordpress/icons         # Official WordPress icons (optional)
```

**Existing**:
- lucide-react (for UI icons)
- axios (for API calls)
- marked (for Markdown → HTML)

---

## Success Metrics

### Phase 1 (Connections)
- [ ] Users can add 3+ WP sites on average
- [ ] 95% connection validation success rate
- [ ] < 2 second connection test time

### Phase 2 (Publishing)
- [ ] 80% of posts published successfully on first try
- [ ] < 5 second publish time (draft)
- [ ] < 10 second publish time (with featured image)

### Phase 3 (Advanced)
- [ ] 90% SEO metadata preserved correctly
- [ ] 75% of users use sync feature
- [ ] < 3 second sync time

---

## Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| WordPress API changes | Low | High | Version checking, graceful degradation |
| Credential theft | Medium | High | Encryption, rate limiting, audit logs |
| Site compatibility issues | Medium | Medium | Support WP 5.6+, test multiple versions |
| Network timeouts | High | Low | Retry logic, clear error messages |
| SEO plugin detection failure | Medium | Low | Fall back to standard fields |

---

## Next Steps

### Immediate (This Session)
1. ✅ Complete research document
2. ⏳ Review with team
3. ⏳ Decide on timeline
4. ⏳ Set up test WordPress sites

### Week 1
1. Backend: Connection management
2. Frontend: Settings page
3. Testing: Validation logic

### Week 2
1. Backend: Publishing endpoint
2. Frontend: Publish modal
3. Testing: End-to-end publishing

### Week 3
1. Backend: Advanced features
2. Frontend: Publication history
3. Testing: Full regression suite
4. Documentation: User guide

---

## References

- [WordPress REST API Handbook](https://developer.wordpress.org/rest-api/)
- [Application Passwords](https://make.wordpress.org/core/2020/11/05/application-passwords-integration-guide/)
- [WordPress.com REST API](https://developer.wordpress.com/docs/api/)
- [Yoast SEO API](https://developer.yoast.com/customization/apis/)
- [Rank Math API](https://rankmath.com/kb/wordpress-api/)

---

**Author**: GitHub Copilot
**Date**: October 11, 2025
**Status**: Ready for implementation
**Estimated Effort**: 2-3 weeks
