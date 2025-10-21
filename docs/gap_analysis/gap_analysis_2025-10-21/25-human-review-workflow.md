# Implementation Plan: Human Review Workflow for AI Content

**Gap ID:** GAP-PG02
**Priority:** HIGH (Quality Assurance & Brand Safety)
**Category:** Post Generator & AI
**Estimated Effort:** 2 days
**Dependencies:** GAP-PG01 (Prompt Injection Security)

---

## Overview

**Problem:** All AI-generated content goes directly to users without human review. This creates risks:
- AI generates subtly incorrect or misleading information
- Brand voice inconsistencies slip through
- Cultural insensitivity or inappropriate content
- No quality control mechanism
- No feedback loop to improve AI prompts

**Risk Level:** HIGH
- **Brand Reputation:** Poor quality AI content damages brand trust
- **Misinformation:** AI hallucinations published as fact
- **Legal Risk:** Defamatory or infringing content
- **User Frustration:** Users waste time editing bad AI output
- **Compliance:** GDPR Art. 22 requires human oversight of automated decisions

**Current Flow:**
```
User Request → OpenAI → User
(No review, no quality gate)
```

**Target Flow:**
```
User Request → OpenAI → Quality Check → User
                           ↓
                    [Flag for Review]
                           ↓
                    Human Reviewer → Approve/Reject
```

---

## Human Review Strategy

### When to Trigger Review

| Trigger | Severity | Review Required |
|---------|----------|-----------------|
| **Moderation API flagged** | HIGH | ✅ Always |
| **Prompt injection detected** | HIGH | ✅ Always |
| **User reported as inappropriate** | HIGH | ✅ Always |
| **First 10 posts by new user** | MEDIUM | ✅ Yes (onboarding) |
| **Sensitive topics detected** | MEDIUM | ✅ Yes |
| **Low confidence score** | MEDIUM | ⚠️ Optional |
| **High-value customer** | LOW | ❌ No (trusted) |
| **Random sampling (5%)** | LOW | ⚠️ Optional (QA) |

### Review Types

1. **Automated Review:** System checks (fast, always on)
2. **Async Human Review:** Reviewer checks later (24-hour SLA)
3. **Real-time Human Review:** Immediate review before publishing (rare)
4. **Post-publication Review:** User reports after publishing

---

## Implementation Plan

### Phase 1: Create Review Queue System (Day 1, 6 hours)

**Step 1.1: Add Review Status to Posts**

Update: `backend/app/models/post.py`

```python
from enum import Enum


class ReviewStatus(str, Enum):
    """Post review status."""
    NOT_REQUIRED = "not_required"  # Auto-approved
    PENDING = "pending"            # Awaiting review
    APPROVED = "approved"          # Human approved
    REJECTED = "rejected"          # Human rejected
    FLAGGED = "flagged"           # Needs attention


class ReviewReason(str, Enum):
    """Why post needs review."""
    MODERATION_FLAG = "moderation_flag"
    PROMPT_INJECTION = "prompt_injection"
    USER_REPORT = "user_report"
    NEW_USER_ONBOARDING = "new_user_onboarding"
    SENSITIVE_TOPIC = "sensitive_topic"
    LOW_CONFIDENCE = "low_confidence"
    RANDOM_SAMPLE = "random_sample"


class ReviewAction(str, Enum):
    """Reviewer's action."""
    APPROVE = "approve"
    REJECT = "reject"
    REQUEST_CHANGES = "request_changes"
    ESCALATE = "escalate"


class Post(BaseModel):
    # Existing fields...

    # Review fields
    review_status: ReviewStatus = ReviewStatus.NOT_REQUIRED
    review_reason: Optional[ReviewReason] = None
    review_requested_at: Optional[datetime] = None
    review_completed_at: Optional[datetime] = None
    reviewer_id: Optional[str] = None
    reviewer_notes: Optional[str] = None
    review_action: Optional[ReviewAction] = None

    # Quality scores
    ai_confidence_score: Optional[float] = None  # 0-1
    content_quality_score: Optional[float] = None  # 0-1

    # Flags
    is_sensitive_content: bool = False
    moderation_categories: Optional[dict] = None
```

**Step 1.2: Create Review Service**

Create: `backend/app/services/review_service.py`

```python
"""
Human review service for AI-generated content.
"""
from datetime import datetime, timedelta
from typing import Optional, List, Tuple
from motor.motor_asyncio import AsyncIOMotorDatabase
import logging

from app.models.post import Post, ReviewStatus, ReviewReason, ReviewAction
from app.models.user import User

logger = logging.getLogger(__name__)


class ReviewService:
    """
    Service for managing content review workflow.

    Responsibilities:
    - Determine if content needs review
    - Queue content for review
    - Assign reviewers
    - Track review SLA
    - Collect review metrics
    """

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.posts = db.posts
        self.users = db.users

    async def should_require_review(
        self,
        user: User,
        content: str,
        ai_confidence: float,
        moderation_flagged: bool,
        prompt_injection_detected: bool
    ) -> Tuple[bool, Optional[ReviewReason]]:
        """
        Determine if content should be reviewed.

        Returns:
            Tuple of (needs_review, reason)
        """

        # HIGH priority: Always review
        if moderation_flagged:
            return True, ReviewReason.MODERATION_FLAG

        if prompt_injection_detected:
            return True, ReviewReason.PROMPT_INJECTION

        # MEDIUM priority: New users (first 10 posts)
        user_post_count = await self.posts.count_documents({"user_id": user.id})
        if user_post_count < 10:
            return True, ReviewReason.NEW_USER_ONBOARDING

        # MEDIUM priority: Low confidence AI output
        if ai_confidence < 0.6:
            return True, ReviewReason.LOW_CONFIDENCE

        # MEDIUM priority: Sensitive topics
        if self._contains_sensitive_topics(content):
            return True, ReviewReason.SENSITIVE_TOPIC

        # LOW priority: Random sampling (5% for QA)
        import random
        if random.random() < 0.05:
            return True, ReviewReason.RANDOM_SAMPLE

        # No review needed
        return False, None

    def _contains_sensitive_topics(self, content: str) -> bool:
        """Check if content contains sensitive topics."""
        sensitive_keywords = [
            "politics", "election", "vote", "government",
            "religion", "religious", "church", "mosque", "temple",
            "controversial", "scandal", "crisis",
            "lawsuit", "legal action", "court",
            "layoff", "firing", "termination",
            "death", "died", "passed away",
            "war", "conflict", "violence"
        ]

        content_lower = content.lower()
        return any(keyword in content_lower for keyword in sensitive_keywords)

    async def queue_for_review(
        self,
        post: Post,
        reason: ReviewReason,
        priority: int = 1
    ) -> Post:
        """
        Queue post for human review.

        Args:
            post: Post to review
            reason: Why review is needed
            priority: 1=urgent, 2=normal, 3=low
        """
        post.review_status = ReviewStatus.PENDING
        post.review_reason = reason
        post.review_requested_at = datetime.utcnow()

        # Update in database
        await self.posts.update_one(
            {"_id": post.id},
            {
                "$set": {
                    "review_status": post.review_status,
                    "review_reason": post.review_reason,
                    "review_requested_at": post.review_requested_at
                }
            }
        )

        logger.info(
            f"Post {post.id} queued for review",
            extra={"reason": reason, "priority": priority}
        )

        return post

    async def get_review_queue(
        self,
        status: ReviewStatus = ReviewStatus.PENDING,
        limit: int = 50
    ) -> List[Post]:
        """
        Get posts awaiting review.

        Sorted by priority (moderation flags first) and age (oldest first).
        """
        # Priority sorting
        priority_order = {
            ReviewReason.MODERATION_FLAG: 1,
            ReviewReason.PROMPT_INJECTION: 2,
            ReviewReason.USER_REPORT: 3,
            ReviewReason.SENSITIVE_TOPIC: 4,
            ReviewReason.NEW_USER_ONBOARDING: 5,
            ReviewReason.LOW_CONFIDENCE: 6,
            ReviewReason.RANDOM_SAMPLE: 7
        }

        cursor = self.posts.find({"review_status": status}).limit(limit)
        posts = await cursor.to_list(length=limit)

        # Sort by priority then age
        posts.sort(
            key=lambda p: (
                priority_order.get(p.get("review_reason"), 99),
                p.get("review_requested_at", datetime.min)
            )
        )

        return [Post(**p) for p in posts]

    async def submit_review(
        self,
        post_id: str,
        reviewer_id: str,
        action: ReviewAction,
        notes: Optional[str] = None
    ) -> Post:
        """
        Submit review decision.

        Args:
            post_id: Post being reviewed
            reviewer_id: ID of reviewer
            action: Approve, reject, etc.
            notes: Reviewer's notes
        """
        # Update post
        update = {
            "review_status": (
                ReviewStatus.APPROVED if action == ReviewAction.APPROVE
                else ReviewStatus.REJECTED if action == ReviewAction.REJECT
                else ReviewStatus.FLAGGED
            ),
            "review_completed_at": datetime.utcnow(),
            "reviewer_id": reviewer_id,
            "review_action": action,
            "reviewer_notes": notes
        }

        result = await self.posts.find_one_and_update(
            {"_id": post_id},
            {"$set": update},
            return_document=True
        )

        logger.info(
            f"Review completed for post {post_id}",
            extra={"action": action, "reviewer": reviewer_id}
        )

        return Post(**result)

    async def get_review_metrics(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> dict:
        """Get review metrics for reporting."""
        pipeline = [
            {
                "$match": {
                    "review_requested_at": {
                        "$gte": start_date,
                        "$lte": end_date
                    }
                }
            },
            {
                "$group": {
                    "_id": "$review_status",
                    "count": {"$sum": 1},
                    "avg_review_time": {
                        "$avg": {
                            "$subtract": ["$review_completed_at", "$review_requested_at"]
                        }
                    }
                }
            }
        ]

        results = await self.posts.aggregate(pipeline).to_list(None)

        return {
            "total_reviews": sum(r["count"] for r in results),
            "by_status": {r["_id"]: r for r in results},
            "avg_review_time_hours": sum(
                r.get("avg_review_time", 0) for r in results
            ) / (1000 * 60 * 60)  # Convert ms to hours
        }
```

---

### Phase 2: Create Review Dashboard (Day 1, 6 hours)

**Step 2.1: Create Review Queue API**

Create: `backend/app/api/v1/admin/review.py`

```python
"""
Admin API for content review.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional

from app.models.post import Post, ReviewStatus, ReviewAction
from app.models.user import User
from app.services.review_service import ReviewService
from app.api.deps import get_current_admin_user, get_database

router = APIRouter()


@router.get("/queue", response_model=List[Post])
async def get_review_queue(
    status: ReviewStatus = ReviewStatus.PENDING,
    limit: int = 50,
    current_admin: User = Depends(get_current_admin_user),
    db = Depends(get_database)
):
    """
    Get posts awaiting review.

    Requires admin/moderator role.
    """
    review_service = ReviewService(db)
    posts = await review_service.get_review_queue(status=status, limit=limit)
    return posts


@router.get("/queue/{post_id}", response_model=Post)
async def get_post_for_review(
    post_id: str,
    current_admin: User = Depends(get_current_admin_user),
    db = Depends(get_database)
):
    """Get specific post for review with full context."""
    review_service = ReviewService(db)

    post = await review_service.posts.find_one({"_id": post_id})
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    return Post(**post)


@router.post("/queue/{post_id}/submit")
async def submit_review(
    post_id: str,
    action: ReviewAction,
    notes: Optional[str] = None,
    current_admin: User = Depends(get_current_admin_user),
    db = Depends(get_database)
):
    """
    Submit review decision.

    Actions:
    - approve: Post is good, allow publishing
    - reject: Post violates policies, block
    - request_changes: Post needs user edits
    - escalate: Escalate to senior reviewer
    """
    review_service = ReviewService(db)

    reviewed_post = await review_service.submit_review(
        post_id=post_id,
        reviewer_id=current_admin.id,
        action=action,
        notes=notes
    )

    # If rejected, notify user
    if action == ReviewAction.REJECT:
        # TODO: Send email notification
        pass

    return {
        "status": "success",
        "post": reviewed_post
    }


@router.get("/metrics")
async def get_review_metrics(
    days: int = 7,
    current_admin: User = Depends(get_current_admin_user),
    db = Depends(get_database)
):
    """Get review metrics for reporting."""
    from datetime import datetime, timedelta

    review_service = ReviewService(db)

    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)

    metrics = await review_service.get_review_metrics(start_date, end_date)

    return metrics
```

**Step 2.2: Create Review Dashboard UI**

Create: `frontend/src/pages/admin/ReviewQueue.tsx`

```tsx
/**
 * Review Queue Dashboard for moderators.
 *
 * Features:
 * - List posts awaiting review
 * - View post details and context
 * - Approve/reject with notes
 * - View review metrics
 */
import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import {
  Card,
  CardHeader,
  CardTitle,
  CardContent,
  CardFooter
} from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Alert, AlertDescription } from '@/components/ui/alert';
import {
  CheckCircle,
  XCircle,
  AlertTriangle,
  Clock,
  Flag
} from 'lucide-react';

interface Post {
  id: string;
  content: string;
  user_id: string;
  review_status: string;
  review_reason: string;
  review_requested_at: string;
  ai_confidence_score?: number;
  moderation_categories?: Record<string, boolean>;
}

export function ReviewQueue() {
  const [selectedPost, setSelectedPost] = useState<Post | null>(null);
  const [reviewNotes, setReviewNotes] = useState('');
  const queryClient = useQueryClient();

  // Fetch review queue
  const { data: posts, isLoading } = useQuery({
    queryKey: ['review-queue'],
    queryFn: async () => {
      const response = await api.get('/admin/review/queue');
      return response.data;
    },
    refetchInterval: 30000 // Auto-refresh every 30s
  });

  // Submit review mutation
  const submitReviewMutation = useMutation({
    mutationFn: async ({ postId, action, notes }: {
      postId: string;
      action: 'approve' | 'reject' | 'request_changes' | 'escalate';
      notes?: string;
    }) => {
      await api.post(`/admin/review/queue/${postId}/submit`, {
        action,
        notes
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries(['review-queue']);
      setSelectedPost(null);
      setReviewNotes('');
    }
  });

  const handleReview = (action: 'approve' | 'reject') => {
    if (!selectedPost) return;

    submitReviewMutation.mutate({
      postId: selectedPost.id,
      action,
      notes: reviewNotes
    });
  };

  const getReasonBadge = (reason: string) => {
    const config = {
      moderation_flag: { color: 'red', icon: Flag, label: 'Moderation Flag' },
      prompt_injection: { color: 'red', icon: AlertTriangle, label: 'Security' },
      sensitive_topic: { color: 'yellow', icon: AlertTriangle, label: 'Sensitive' },
      new_user_onboarding: { color: 'blue', icon: Clock, label: 'New User' },
      low_confidence: { color: 'yellow', icon: AlertTriangle, label: 'Low Confidence' },
      random_sample: { color: 'gray', icon: CheckCircle, label: 'QA Sample' }
    };

    const { color, icon: Icon, label } = config[reason] || config.random_sample;

    return (
      <Badge variant={color as any} className="gap-1">
        <Icon className="w-3 h-3" />
        {label}
      </Badge>
    );
  };

  if (isLoading) {
    return <div>Loading review queue...</div>;
  }

  return (
    <div className="container mx-auto p-6">
      <div className="mb-6">
        <h1 className="text-3xl font-bold">Review Queue</h1>
        <p className="text-muted-foreground">
          {posts?.length || 0} posts awaiting review
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Queue List */}
        <div className="lg:col-span-1 space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Pending Reviews</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {posts?.map((post: Post) => (
                <Card
                  key={post.id}
                  className={`cursor-pointer hover:border-primary transition-colors ${
                    selectedPost?.id === post.id ? 'border-primary' : ''
                  }`}
                  onClick={() => setSelectedPost(post)}
                >
                  <CardContent className="p-4">
                    <div className="flex justify-between items-start mb-2">
                      {getReasonBadge(post.review_reason)}
                      <span className="text-xs text-muted-foreground">
                        {new Date(post.review_requested_at).toLocaleTimeString()}
                      </span>
                    </div>
                    <p className="text-sm line-clamp-3">{post.content}</p>
                    {post.ai_confidence_score && (
                      <div className="mt-2 text-xs">
                        Confidence: {(post.ai_confidence_score * 100).toFixed(0)}%
                      </div>
                    )}
                  </CardContent>
                </Card>
              ))}

              {posts?.length === 0 && (
                <Alert>
                  <CheckCircle className="h-4 w-4" />
                  <AlertDescription>
                    All caught up! No posts awaiting review.
                  </AlertDescription>
                </Alert>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Review Panel */}
        <div className="lg:col-span-2">
          {selectedPost ? (
            <Card>
              <CardHeader>
                <div className="flex justify-between items-start">
                  <div>
                    <CardTitle>Review Post</CardTitle>
                    {getReasonBadge(selectedPost.review_reason)}
                  </div>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setSelectedPost(null)}
                  >
                    Close
                  </Button>
                </div>
              </CardHeader>

              <CardContent className="space-y-4">
                {/* Post Content */}
                <div>
                  <h3 className="font-semibold mb-2">Content:</h3>
                  <div className="p-4 bg-muted rounded-lg">
                    {selectedPost.content}
                  </div>
                </div>

                {/* AI Metadata */}
                {selectedPost.ai_confidence_score && (
                  <div>
                    <h3 className="font-semibold mb-2">AI Confidence:</h3>
                    <div className="flex items-center gap-2">
                      <div className="flex-1 bg-muted rounded-full h-2">
                        <div
                          className="bg-primary h-2 rounded-full"
                          style={{
                            width: `${selectedPost.ai_confidence_score * 100}%`
                          }}
                        />
                      </div>
                      <span className="text-sm font-medium">
                        {(selectedPost.ai_confidence_score * 100).toFixed(0)}%
                      </span>
                    </div>
                  </div>
                )}

                {/* Moderation Flags */}
                {selectedPost.moderation_categories && (
                  <div>
                    <h3 className="font-semibold mb-2">Moderation Flags:</h3>
                    <div className="flex flex-wrap gap-2">
                      {Object.entries(selectedPost.moderation_categories)
                        .filter(([_, flagged]) => flagged)
                        .map(([category]) => (
                          <Badge key={category} variant="destructive">
                            {category}
                          </Badge>
                        ))}
                    </div>
                  </div>
                )}

                {/* Review Notes */}
                <div>
                  <h3 className="font-semibold mb-2">Review Notes:</h3>
                  <Textarea
                    placeholder="Add notes about this review decision..."
                    value={reviewNotes}
                    onChange={(e) => setReviewNotes(e.target.value)}
                    rows={4}
                  />
                </div>
              </CardContent>

              <CardFooter className="flex justify-between">
                <Button
                  variant="outline"
                  onClick={() => handleReview('reject')}
                  disabled={submitReviewMutation.isPending}
                >
                  <XCircle className="w-4 h-4 mr-2" />
                  Reject
                </Button>

                <Button
                  onClick={() => handleReview('approve')}
                  disabled={submitReviewMutation.isPending}
                >
                  <CheckCircle className="w-4 h-4 mr-2" />
                  Approve
                </Button>
              </CardFooter>
            </Card>
          ) : (
            <Card>
              <CardContent className="flex items-center justify-center h-96">
                <div className="text-center text-muted-foreground">
                  <Clock className="w-12 h-12 mx-auto mb-4" />
                  <p>Select a post from the queue to review</p>
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
```

---

### Phase 3: Integration & Testing (Day 2, 8 hours)

**Step 3.1: Update Post Generation to Use Review**

Update: `backend/app/api/v1/posts/generate.py`

```python
from app.services.review_service import ReviewService

@router.post("/generate")
async def generate_post(
    input_data: PostGenerationInput,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    # ... existing generation code ...

    # After AI generation, check if review needed
    review_service = ReviewService(db)

    needs_review, reason = await review_service.should_require_review(
        user=current_user,
        content=generated_content,
        ai_confidence=response.choices[0].logprobs.top_logprobs[0] if hasattr(response.choices[0], 'logprobs') else 0.9,
        moderation_flagged=not output_safe,
        prompt_injection_detected=False  # Already checked earlier
    )

    # Create post record
    post = Post(
        user_id=current_user.id,
        content=generated_content,
        status="draft",
        review_status=ReviewStatus.PENDING if needs_review else ReviewStatus.NOT_REQUIRED,
        review_reason=reason,
        review_requested_at=datetime.utcnow() if needs_review else None,
        ai_confidence_score=0.9  # From AI response
    )

    # Save to database
    await db.posts.insert_one(post.dict())

    # Queue for review if needed
    if needs_review:
        await review_service.queue_for_review(post, reason)

    return {
        "content": generated_content,
        "post_id": post.id,
        "needs_review": needs_review,
        "review_reason": reason
    }
```

**Step 3.2: Add User Notification for Review Status**

```python
# Notify user when review complete
async def notify_review_complete(post: Post, action: ReviewAction):
    """Send email when review is complete."""
    if action == ReviewAction.APPROVE:
        subject = "Your post has been approved"
        body = f"""
        Good news! Your post has been approved by our content team.

        You can now publish it to your social accounts.

        View post: https://app.serelo.artemisinnovations.co.za//posts/{post.id}
        """
    else:
        subject = "Your post needs changes"
        body = f"""
        Our content team has reviewed your post and found it needs some changes.

        Reviewer notes: {post.reviewer_notes}

        Edit post: https://app.serelo.artemisinnovations.co.za//posts/{post.id}/edit
        """

    # Send email
    await send_email(user_email, subject, body)
```

---

## Verification Checklist

- [ ] Review status fields added to Post model
- [ ] ReviewService implemented
- [ ] Review queue API created
- [ ] Review dashboard UI created
- [ ] Post generation integrated with review
- [ ] Admin role permissions configured
- [ ] Email notifications implemented
- [ ] Review metrics tracked
- [ ] SLA monitoring configured
- [ ] Tested new user review workflow
- [ ] Tested moderation flag review
- [ ] Tested approve/reject flow
- [ ] Documentation updated

---

## Success Criteria

1. ✅ All flagged content goes to review queue
2. ✅ New users' first 10 posts reviewed
3. ✅ Review dashboard functional for admins
4. ✅ Approve/reject actions work correctly
5. ✅ Users notified of review decisions
6. ✅ Review metrics tracked (avg time, approval rate)
7. ✅ 24-hour SLA for reviews maintained
8. ✅ Random sampling for QA (5% of posts)
9. ✅ Integration tests passing
10. ✅ GDPR Art. 22 compliance (human oversight)

**Estimated Total Time:** 2 days (1 backend engineer + 1 frontend engineer)

---

## Related Gaps

- **GAP-PG01:** Prompt injection security (flags for review)
- **GAP-PG03:** A/B testing (test review vs auto-approve)
- **GAP-C01:** GDPR compliance (human oversight requirement)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
