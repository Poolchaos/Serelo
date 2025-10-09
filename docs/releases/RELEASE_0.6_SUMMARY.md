# Release 0.6: Post Management Enhancements

**Release Date:** October 9, 2025  
**Focus:** Complete CRUD operations for posts with version tracking, soft delete, and status workflow management

---

## 🎯 Overview

Release 0.6 introduces comprehensive post management capabilities, enabling users to update, delete, and manage the lifecycle of generated posts. This release adds version tracking for edit history, soft delete functionality, and a structured status workflow from draft to publication.

---

## ✨ New Features

### 1. Post Update with Version Tracking

**Endpoint:** `PUT /api/v1/posts/{post_id}`

Edit post content with automatic version history snapshots.

**Features:**
- Update title, body markdown, and SEO metadata
- Automatic version snapshot before each edit
- Recalculates word count on content changes
- Tracks changed fields in version history
- Ownership validation (404 for unauthorized access)

**Request Body:**
```json
{
  "title": "Updated Post Title",
  "bodyMd": "# New Content\n\nUpdated post body...",
  "seoMetadata": {
    "metaTitle": "SEO Title",
    "metaDescription": "SEO description",
    "slug": "updated-post-slug",
    "keywords": ["keyword1", "keyword2"]
  }
}
```

**Response:** `200 OK` - Returns updated post with new `updatedAt` timestamp

---

### 2. Soft Delete

**Endpoint:** `DELETE /api/v1/posts/{post_id}`

Soft delete posts (sets `deletedAt` timestamp instead of removing from database).

**Features:**
- Non-destructive deletion (preserves data)
- Ownership validation
- Returns `204 No Content` on success
- Idempotent (deleting already-deleted post returns 404)

**Response:** `204 No Content`

---

### 3. Status Workflow Management

**Endpoint:** `PATCH /api/v1/posts/{post_id}/status`

Manage post lifecycle with validated status transitions.

**Status Workflow:**
```
draft → review → published
  ↓       ↓         ↓
generating → generated → review
  ↓
failed → draft (retry)

scheduled → published
```

**Allowed Transitions:**
- **draft**: → `review`, `generating`
- **generating**: → `generated`, `failed`
- **generated**: → `review`, `draft`
- **review**: → `scheduled`, `published`, `draft`
- **scheduled**: → `published`, `draft`
- **published**: → `draft` (unpublish)
- **failed**: → `draft` (retry)

**Request Body:**
```json
{
  "status": "review"
}
```

**Validation:**
- Invalid transitions return `400 Bad Request`
- Invalid status values return `422 Unprocessable Entity`

**Response:** `200 OK` - Returns updated post

---

### 4. Post Regeneration

**Endpoint:** `POST /api/v1/posts/{post_id}/regenerate`

Regenerate content from original generation configuration.

**Features:**
- Creates new post with same `generationConfig`
- Preserves original post (no overwrite)
- Enqueues Celery task for generation
- Requires post to have `generationConfig` (manually created posts fail)

**Response:** `202 Accepted`
```json
{
  "postId": "67890def...",
  "jobId": "12345abc...",
  "message": "Post regeneration started. Poll /jobs/{jobId} for progress."
}
```

**Error Cases:**
- `400 Bad Request` - Post has no generation config
- `404 Not Found` - Post doesn't exist or unauthorized

---

### 5. Version History

**Endpoint:** `GET /api/v1/posts/{post_id}/versions`

Retrieve complete edit history for a post.

**Features:**
- Sorted newest first (descending by version number)
- Includes content snapshots (title, bodyMd, seoMetadata)
- Tracks changed fields
- Shows editor user ID and timestamp

**Response:** `200 OK`
```json
[
  {
    "versionNum": 2,
    "title": "Second Edit Title",
    "bodyMd": "Updated content...",
    "seoMetadata": {...},
    "changedFields": ["title", "bodyMd"],
    "createdBy": "user123",
    "createdAt": "2025-10-09T14:30:00Z"
  },
  {
    "versionNum": 1,
    "title": "Original Title",
    "bodyMd": "Original content...",
    "seoMetadata": {...},
    "changedFields": ["title"],
    "createdBy": "user123",
    "createdAt": "2025-10-09T10:00:00Z"
  }
]
```

**Empty History:**
- Returns `[]` if post has never been edited

---

## 📊 Data Model Changes

### Post Model Extensions

**New Fields:**
```python
deletedAt: Optional[datetime] = None  # Soft delete timestamp
```

**Enhanced PostVersion Embedded Document:**
```python
class PostVersion:
    versionNum: int                      # Sequential version number
    title: Optional[str]                 # Title snapshot
    bodyMd: Optional[str]                # Body markdown snapshot
    seoMetadata: Optional[SEOMetadata]   # SEO metadata snapshot
    changedFields: List[str]             # Fields changed in this version
    createdBy: PyObjectId                # User who made the edit
    createdAt: datetime                  # Timestamp
```

**Version Tracking Logic:**
- Snapshots created **before** each edit
- Only changed fields tracked in `changedFields`
- First edit creates version 1 with original content
- Versions increment sequentially

---

## 🔄 API Schemas

### New Request Schemas

**PostUpdateRequest:**
```python
class PostUpdateRequest(BaseModel):
    title: Optional[str] = None
    bodyMd: Optional[str] = Field(default=None, alias="bodyMd")
    seoMetadata: Optional[SEOMetadataRequest] = Field(default=None, alias="seoMetadata")
```

**PostStatusUpdateRequest:**
```python
class PostStatusUpdateRequest(BaseModel):
    status: PostStatus
```

### New Response Schemas

**PostVersionResponse:**
```python
class PostVersionResponse(BaseModel):
    versionNum: int = Field(alias="versionNum")
    title: Optional[str] = None
    bodyMd: Optional[str] = Field(default=None, alias="bodyMd")
    seoMetadata: Optional[SEOMetadataResponse] = Field(default=None, alias="seoMetadata")
    changedFields: List[str] = Field(default_factory=list, alias="changedFields")
    createdBy: str = Field(alias="createdBy")
    createdAt: datetime = Field(alias="createdAt")
```

---

## 🧪 Testing

### Test Coverage

**18 new tests added** in `tests/test_post_management.py`:

**Update Operations (5 tests):**
- ✅ Successful update with version creation
- ✅ Partial update (only some fields)
- ✅ No-op update (no fields changed)
- ✅ Ownership validation (404 for other user's posts)
- ✅ Not found (404 for non-existent posts)

**Delete Operations (3 tests):**
- ✅ Successful soft delete (204 response)
- ✅ Ownership validation (404)
- ✅ Already deleted posts (404)

**Status Transitions (4 tests):**
- ✅ Valid transition (generated → review)
- ✅ Invalid transition rejected (generated → scheduled)
- ✅ Invalid status value (422 validation error)
- ✅ Ownership validation (404)

**Regenerate Operations (3 tests):**
- ✅ Successful regeneration with mocked Celery task
- ✅ Manual posts without config (400 error)
- ✅ Ownership validation (404)

**Version History (3 tests):**
- ✅ Retrieve version history after edits
- ✅ Empty history for unedited posts
- ✅ Ownership validation (404)

### Test Results
- **Total Tests:** 102 (84 existing + 18 new)
- **Status:** ✅ All passing
- **Coverage:** Complete CRUD operations for posts

---

## 🔧 Bug Fixes

### Fixed Test Issues from Previous Releases

1. **JobResponse Schema Aliases**
   - Added proper field aliases (userId, projectId, jobType, etc.)
   - Set `response_model_by_alias=True` in jobs endpoint
   - Fixed camelCase/snake_case consistency in API responses

2. **LLM Provider Error Handling**
   - Fixed OpenAI exception handling for updated SDK
   - Added proper mock signatures for RateLimitError and APIError
   - Fixed LLMValidationError and LLMInsufficientDataError propagation
   - Removed duplicate test and fixed error wrapping logic

3. **Test Infrastructure**
   - Fixed `test_db` fixture to return database instance
   - Updated test_parsing.py to use camelCase field names
   - All 102 tests now passing

---

## 🚀 Usage Examples

### Complete Post Lifecycle

```python
# 1. Generate a post
response = await client.post("/api/v1/posts/generate", json={
    "projectId": "project123",
    "topic": "Introduction to Python",
    "sourceIds": ["source1", "source2"],
    "voice": "Professional"
})
post_id = response.json()["postId"]

# 2. Wait for generation, then edit
await client.put(f"/api/v1/posts/{post_id}", json={
    "title": "Getting Started with Python - Updated",
    "bodyMd": "# Welcome\n\nRevised introduction..."
})

# 3. Move through workflow
await client.patch(f"/api/v1/posts/{post_id}/status", json={
    "status": "review"
})

# 4. View edit history
versions = await client.get(f"/api/v1/posts/{post_id}/versions")
print(f"Post has {len(versions.json())} versions")

# 5. Approve and publish
await client.patch(f"/api/v1/posts/{post_id}/status", json={
    "status": "published"
})

# 6. Later: Unpublish if needed
await client.patch(f"/api/v1/posts/{post_id}/status", json={
    "status": "draft"
})

# 7. Or regenerate from original config
response = await client.post(f"/api/v1/posts/{post_id}/regenerate")
new_post_id = response.json()["postId"]

# 8. Clean up old versions
await client.delete(f"/api/v1/posts/{post_id}")
```

---

## 🔒 Security & Permissions

All endpoints enforce **ownership validation**:
- Users can only manage their own posts
- Unauthorized access returns `404 Not Found` (not 403)
- This prevents information leakage about post existence

**Validation:**
- All endpoints check `post.userId == current_user._id`
- Soft deleted posts excluded from queries
- ObjectId format validation on all ID parameters

---

## 📈 Performance Considerations

**Version History:**
- Versions stored as embedded documents in Post collection
- No separate collection needed (simplifies queries)
- MongoDB document size limit (16MB) accommodates typical use cases
- Consider archiving strategy for posts with 100+ versions

**Query Performance:**
- Soft delete filter (`deletedAt: None`) added to all queries
- Indexed fields: `userId`, `projectId`, `status`, `deletedAt`
- Version sorting done in application (not database)

---

## 🔄 Migration Notes

**No database migration required**

Existing posts automatically compatible:
- `deletedAt` defaults to `None` (not deleted)
- `versions` array defaults to `[]` (no edit history)
- First edit will create version 1 snapshot

**Backward Compatibility:**
- All existing API endpoints unchanged
- New endpoints additive only
- No breaking changes to schemas

---

## 📝 API Summary

| Endpoint | Method | Purpose | Response |
|----------|--------|---------|----------|
| `/api/v1/posts/{id}` | PUT | Update post content | 200 OK |
| `/api/v1/posts/{id}` | DELETE | Soft delete post | 204 No Content |
| `/api/v1/posts/{id}/status` | PATCH | Update status | 200 OK |
| `/api/v1/posts/{id}/regenerate` | POST | Regenerate from config | 202 Accepted |
| `/api/v1/posts/{id}/versions` | GET | Get version history | 200 OK |

---

## 🎓 Lessons Learned

1. **Version Tracking Design**
   - Snapshot-before-edit ensures original state preserved
   - Changed fields tracking provides audit trail
   - Embedded documents simpler than separate collection

2. **Soft Delete Pattern**
   - Timestamp-based approach (not boolean flag)
   - Enables "deleted at" queries
   - Preserves data for audit/recovery

3. **Status Workflow**
   - Explicit transition validation prevents invalid states
   - Dictionary-based rules easy to extend
   - Clear error messages guide users

4. **Test Infrastructure**
   - Fixture design critical for maintainability
   - Field alias consistency (camelCase) essential
   - Comprehensive ownership tests prevent security issues

---

## 🔮 Next Steps

**Release 0.7: Export Functionality**
- Markdown export
- HTML export with templates
- ZIP export with assets
- Export history tracking

**Release 0.8: Scheduling & Publishing**
- Schedule posts for future publication
- Integration with publishing platforms (WordPress, Medium)
- Automated status transitions
- Publication analytics

---

## 👥 Contributors

- Release implemented by GitHub Copilot
- Testing framework: pytest with AsyncClient
- All 102 tests passing ✅

---

**End of Release 0.6 Summary**
