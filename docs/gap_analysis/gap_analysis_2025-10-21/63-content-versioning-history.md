# Implementation Plan 63: Content Versioning & History

**Target Gap:** Post Management Enhancement
**Priority:** LOW - Feature Enhancement
**Estimated Effort:** 1 week
**Owner:** Backend team

## Overview

Implement version control for generated posts, allowing users to view history, compare versions, and restore previous versions.

## Objectives

1. Store all post versions in database
2. Show version history timeline
3. Compare versions (diff view)
4. Restore previous versions
5. Track who made changes
6. Implement version limits (storage management)

## Implementation

### Phase 1: Database Schema

**File:** `backend/app/models/post_version.py`

```python
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Dict, Any

class PostVersion(BaseModel):
    id: str
    post_id: str  # Parent post
    version_number: int  # 1, 2, 3, ...
    title: str
    body_md: str
    body_html: str
    meta_description: Optional[str] = None
    keywords: list[str] = []

    # Generation metadata
    generation_config: Dict[str, Any]  # Config used for this version
    ai_provider: Dict[str, Any]  # Model, tokens, cost

    # Change tracking
    created_by: str  # User ID
    created_at: datetime
    change_reason: Optional[str] = None  # "Initial generation", "Regenerated", "Manual edit"

    # Diff from previous
    changes_summary: Optional[Dict[str, int]] = None  # {additions: 100, deletions: 50}

    class Config:
        collection = "post_versions"
```

**MongoDB Index:**

```python
# Efficient querying
await db.post_versions.create_index([("post_id", 1), ("version_number", -1)])
await db.post_versions.create_index([("created_at", -1)])
```

### Phase 2: Version Creation Logic

**File:** `backend/app/services/version_manager.py`

```python
from app.models.post_version import PostVersion
from app.models.post import Post
from difflib import unified_diff
import hashlib

class VersionManager:
    """Manage post versioning."""

    @staticmethod
    async def create_version(
        post: Post,
        user_id: str,
        change_reason: str = "Updated"
    ) -> PostVersion:
        """Create new version from current post state."""

        # Get latest version number
        latest = await db.post_versions.find_one(
            {"post_id": post.id},
            sort=[("version_number", -1)]
        )
        version_number = (latest["version_number"] + 1) if latest else 1

        # Calculate diff from previous version
        changes_summary = None
        if latest:
            changes_summary = VersionManager._calculate_diff(
                latest["body_md"],
                post.body_md
            )

        # Create version
        version = PostVersion(
            id=generate_id(),
            post_id=post.id,
            version_number=version_number,
            title=post.title,
            body_md=post.body_md,
            body_html=post.body_html,
            meta_description=post.meta_description,
            keywords=post.keywords,
            generation_config=post.generation_config.dict() if post.generation_config else {},
            ai_provider=post.ai_provider,
            created_by=user_id,
            created_at=datetime.utcnow(),
            change_reason=change_reason,
            changes_summary=changes_summary
        )

        await db.post_versions.insert_one(version.dict())

        # Update post with latest version reference
        post.current_version = version_number
        post.updated_at = datetime.utcnow()
        await db.posts.update_one(
            {"_id": post.id},
            {"$set": {"current_version": version_number, "updated_at": post.updated_at}}
        )

        return version

    @staticmethod
    def _calculate_diff(old_text: str, new_text: str) -> Dict[str, int]:
        """Calculate additions/deletions between versions."""
        diff = list(unified_diff(
            old_text.splitlines(),
            new_text.splitlines(),
            lineterm=''
        ))

        additions = len([line for line in diff if line.startswith('+')])
        deletions = len([line for line in diff if line.startswith('-')])

        return {
            "additions": additions,
            "deletions": deletions,
            "total_changes": additions + deletions
        }

    @staticmethod
    async def get_version_history(post_id: str, limit: int = 10) -> list[PostVersion]:
        """Get version history for a post."""
        versions = await db.post_versions.find(
            {"post_id": post_id}
        ).sort("version_number", -1).limit(limit).to_list(limit)

        return [PostVersion(**v) for v in versions]

    @staticmethod
    async def restore_version(post_id: str, version_number: int, user_id: str) -> Post:
        """Restore post to a previous version."""
        # Get the version to restore
        version = await db.post_versions.find_one({
            "post_id": post_id,
            "version_number": version_number
        })

        if not version:
            raise ValueError(f"Version {version_number} not found")

        # Get current post
        post = await get_post(post_id)

        # Create new version from current state (before restore)
        await VersionManager.create_version(
            post,
            user_id,
            f"Before restoring to v{version_number}"
        )

        # Update post with restored content
        post.title = version["title"]
        post.body_md = version["body_md"]
        post.body_html = version["body_html"]
        post.meta_description = version["meta_description"]
        post.keywords = version["keywords"]
        post.updated_at = datetime.utcnow()

        await db.posts.update_one({"_id": post_id}, {"$set": post.dict()})

        # Create version for the restore
        await VersionManager.create_version(
            post,
            user_id,
            f"Restored from v{version_number}"
        )

        return post
```

### Phase 3: API Endpoints

**File:** `backend/app/routers/posts.py`

```python
@router.get("/{post_id}/versions")
async def get_post_versions(
    post_id: str,
    limit: int = 10,
    current_user: User = Depends(get_current_user)
):
    """Get version history for a post."""
    post = await get_post(post_id)

    if not post or post.user_id != current_user.id:
        raise HTTPException(404, "Post not found")

    versions = await VersionManager.get_version_history(post_id, limit)

    return {
        "post_id": post_id,
        "current_version": post.current_version,
        "total_versions": len(versions),
        "versions": versions
    }

@router.get("/{post_id}/versions/{version_number}")
async def get_specific_version(
    post_id: str,
    version_number: int,
    current_user: User = Depends(get_current_user)
):
    """Get specific version of a post."""
    version = await db.post_versions.find_one({
        "post_id": post_id,
        "version_number": version_number
    })

    if not version:
        raise HTTPException(404, "Version not found")

    return PostVersion(**version)

@router.post("/{post_id}/versions/{version_number}/restore")
async def restore_post_version(
    post_id: str,
    version_number: int,
    current_user: User = Depends(get_current_user)
):
    """Restore post to a previous version."""
    post = await get_post(post_id)

    if not post or post.user_id != current_user.id:
        raise HTTPException(404, "Post not found")

    restored_post = await VersionManager.restore_version(
        post_id,
        version_number,
        current_user.id
    )

    return {
        "status": "restored",
        "post": restored_post,
        "restored_version": version_number
    }

@router.get("/{post_id}/versions/{v1}/compare/{v2}")
async def compare_versions(
    post_id: str,
    v1: int,
    v2: int,
    current_user: User = Depends(get_current_user)
):
    """Compare two versions (diff view)."""
    version1 = await db.post_versions.find_one({
        "post_id": post_id,
        "version_number": v1
    })
    version2 = await db.post_versions.find_one({
        "post_id": post_id,
        "version_number": v2
    })

    if not version1 or not version2:
        raise HTTPException(404, "Version not found")

    # Generate diff
    from difflib import HtmlDiff
    differ = HtmlDiff()
    diff_html = differ.make_file(
        version1["body_md"].splitlines(),
        version2["body_md"].splitlines(),
        fromdesc=f"Version {v1}",
        todesc=f"Version {v2}",
        context=True,
        numlines=3
    )

    return {
        "version1": PostVersion(**version1),
        "version2": PostVersion(**version2),
        "diff_html": diff_html
    }
```

### Phase 4: Frontend Components

**File:** `frontend/src/components/VersionHistory.tsx`

```tsx
import { Timeline, TimelineItem, TimelineSeparator, TimelineConnector, TimelineContent, TimelineDot } from '@mui/lab';
import { IconButton, Typography, Button, Chip } from '@mui/material';
import { Restore, Compare } from '@mui/icons-material';

interface VersionHistoryProps {
  postId: string;
}

export function VersionHistory({ postId }: VersionHistoryProps) {
  const { data: versions } = useQuery({
    queryKey: ['versions', postId],
    queryFn: () => api.get(`/posts/${postId}/versions`),
  });

  const restoreMutation = useMutation({
    mutationFn: (versionNumber: number) =>
      api.post(`/posts/${postId}/versions/${versionNumber}/restore`),
    onSuccess: () => {
      toast.success('Version restored successfully');
      queryClient.invalidateQueries(['posts', postId]);
    },
  });

  return (
    <Box>
      <Typography variant="h6">Version History</Typography>
      <Typography variant="body2" color="text.secondary" gutterBottom>
        {versions?.total_versions} versions
      </Typography>

      <Timeline>
        {versions?.versions.map((version) => (
          <TimelineItem key={version.version_number}>
            <TimelineSeparator>
              <TimelineDot color={version.version_number === versions.current_version ? 'primary' : 'grey'} />
              <TimelineConnector />
            </TimelineSeparator>

            <TimelineContent>
              <Box display="flex" justifyContent="space-between" alignItems="center">
                <Box>
                  <Typography variant="subtitle2">
                    Version {version.version_number}
                    {version.version_number === versions.current_version && (
                      <Chip label="Current" size="small" color="primary" sx={{ ml: 1 }} />
                    )}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {formatRelativeTime(version.created_at)} • {version.change_reason}
                  </Typography>
                  {version.changes_summary && (
                    <Typography variant="caption" display="block" color="success.main">
                      +{version.changes_summary.additions} / -{version.changes_summary.deletions}
                    </Typography>
                  )}
                </Box>

                <Box>
                  {version.version_number !== versions.current_version && (
                    <IconButton
                      size="small"
                      onClick={() => restoreMutation.mutate(version.version_number)}
                      title="Restore this version"
                    >
                      <Restore />
                    </IconButton>
                  )}
                  <IconButton
                    size="small"
                    onClick={() => navigate(`/posts/${postId}/compare/${version.version_number}`)}
                    title="Compare versions"
                  >
                    <Compare />
                  </IconButton>
                </Box>
              </Box>
            </TimelineContent>
          </TimelineItem>
        ))}
      </Timeline>
    </Box>
  );
}
```

**Version Diff View:**

```tsx
function VersionCompare({ postId, v1, v2 }: CompareProps) {
  const { data: comparison } = useQuery({
    queryKey: ['compare', postId, v1, v2],
    queryFn: () => api.get(`/posts/${postId}/versions/${v1}/compare/${v2}`),
  });

  return (
    <Box>
      <Typography variant="h6">Compare Versions</Typography>
      <Grid container spacing={2}>
        <Grid item xs={6}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2">Version {v1}</Typography>
              <Typography variant="caption">{comparison?.version1.created_at}</Typography>
              <Divider sx={{ my: 2 }} />
              <Typography variant="body2" component="pre">
                {comparison?.version1.body_md}
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={6}>
          <Card>
            <CardContent>
              <Typography variant="subtitle2">Version {v2}</Typography>
              <Typography variant="caption">{comparison?.version2.created_at}</Typography>
              <Divider sx={{ my: 2 }} />
              <Typography variant="body2" component="pre">
                {comparison?.version2.body_md}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Render HTML diff */}
      <Box mt={4}>
        <Typography variant="h6">Changes</Typography>
        <div dangerouslySetInnerHTML={{ __html: comparison?.diff_html }} />
      </Box>
    </Box>
  );
}
```

### Phase 5: Auto-Versioning Hooks

**Trigger version creation automatically:**

```python
# On post generation
async def generate_post(...):
    post = await content_generator.generate(...)

    # Create initial version
    await VersionManager.create_version(
        post,
        user_id=current_user.id,
        change_reason="Initial generation"
    )

    return post

# On manual edit
@router.patch("/{post_id}")
async def update_post(post_id: str, updates: PostUpdate, current_user: User = ...):
    post = await get_post(post_id)

    # Create version before update
    await VersionManager.create_version(
        post,
        user_id=current_user.id,
        change_reason="Manual edit"
    )

    # Apply updates
    post.title = updates.title or post.title
    post.body_md = updates.body_md or post.body_md
    # ...

    await db.posts.update_one({"_id": post_id}, {"$set": post.dict()})

    # Create version after update
    await VersionManager.create_version(
        post,
        user_id=current_user.id,
        change_reason="Post updated"
    )

    return post
```

### Phase 6: Storage Management

**Limit versions per post to prevent database bloat:**

```python
MAX_VERSIONS_PER_POST = 50

async def cleanup_old_versions(post_id: str):
    """Keep only latest N versions."""
    versions = await db.post_versions.find(
        {"post_id": post_id}
    ).sort("version_number", -1).to_list(1000)

    if len(versions) > MAX_VERSIONS_PER_POST:
        # Delete oldest versions
        to_delete = versions[MAX_VERSIONS_PER_POST:]
        version_ids = [v["_id"] for v in to_delete]

        await db.post_versions.delete_many({"_id": {"$in": version_ids}})

        logger.info(f"Deleted {len(to_delete)} old versions for post {post_id}")
```

## Testing

### Manual Tests

1. **Create post:** Verify version 1 created
2. **Edit post:** Verify version 2 created
3. **View history:** See timeline of changes
4. **Restore version:** Rollback to v1
5. **Compare versions:** See diff view

### Validation Checklist

- [ ] Versions created automatically
- [ ] History timeline displays correctly
- [ ] Restore functionality works
- [ ] Diff view shows changes
- [ ] Storage limits enforced

## Rollout

**Days 1-2:** Backend versioning logic
**Days 3-4:** API endpoints + testing
**Day 5:** Frontend components

## Success Criteria

- ✅ All post changes versioned
- ✅ Users can view history
- ✅ Restore previous versions
- ✅ Compare versions (diff)
- ✅ Storage managed efficiently

## Dependencies

- MongoDB (existing)
- difflib (Python standard library)

## Future Enhancements

1. Branching (create alternate versions)
2. Collaborative editing with conflict resolution
3. Export version history
4. Automated backups of versions
5. Version tags/labels
