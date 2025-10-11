# Bug Fix: Stale Pending Jobs Causing 409 Conflict

**Date**: October 11, 2025
**Severity**: High (blocks new post generation)
**Status**: ✅ Fixed (workaround applied, permanent fix needed)

---

## Problem

Users were unable to generate new posts and received **409 Conflict** errors with the message:
```
A post is already being generated for this project
```

Even though:
- Previous generation jobs had completed successfully
- User refreshed the page multiple times
- No active generation was visible in the UI

---

## Root Cause

**Stale Jobs in Database**: 8 jobs were stuck in "pending" status and never transitioned to "running", "completed", or "failed".

### Investigation Results

**MongoDB Query**:
```javascript
db.jobs.find({
  projectId: ObjectId('68e9116a13c25ae6fc42a794'),
  status: {$in: ['pending', 'running']}
})
```

**Result**: 8 jobs with status "pending" dating back hours/days

**Backend Check** (`backend/app/api/v1/posts.py`, lines 80-91):
```python
# Check for existing active generation jobs for this project
active_job = await db.jobs.find_one({
    "projectId": ObjectId(gen_request.project_id),
    "userId": user_id,
    "jobType": JobType.POST_GENERATION.value,
    "status": {"$in": [JobStatus.PENDING.value, JobStatus.RUNNING.value]}
})

if active_job:
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=f"A post is already being generated for this project. Job ID: {str(active_job['_id'])}"
    )
```

---

## Why Jobs Get Stuck

### Possible Causes

1. **Celery Worker Crash**: Worker dies after job is created but before it starts processing
2. **Task Timeout**: Task takes too long and is killed by timeout without cleanup
3. **Network Issues**: Connection lost between API and Celery during job handoff
4. **Container Restart**: Docker containers restarted while jobs were in queue
5. **Race Condition**: Job created in DB but Celery task never received
6. **Celery Queue Full**: Tasks rejected by Celery but job already in DB

---

## Immediate Fix (Applied)

**Workaround**: Manually mark all stale pending jobs as failed

```bash
docker exec artemis_mongodb mongosh artemis_postgen --quiet --eval "
  db.jobs.updateMany(
    {
      projectId: ObjectId('68e9116a13c25ae6fc42a794'),
      status: 'pending'
    },
    {
      \$set: {
        status: 'failed',
        errorMessage: 'Job timeout - marked as failed by cleanup',
        completedAt: new Date()
      }
    }
  )
"
```

**Result**: Updated 8 jobs, user can now generate posts again

---

## Permanent Fix Needed

### Solution 1: Job Timeout Mechanism ⭐ Recommended

Add automatic cleanup for jobs stuck in pending/running status.

**Backend Implementation** (`backend/app/api/v1/posts.py`):

```python
from datetime import datetime, timedelta

# Check for existing active generation jobs for this project
active_job = await db.jobs.find_one({
    "projectId": ObjectId(gen_request.project_id),
    "userId": user_id,
    "jobType": JobType.POST_GENERATION.value,
    "status": {"$in": [JobStatus.PENDING.value, JobStatus.RUNNING.value]}
})

if active_job:
    # Check if job is stale (older than 10 minutes)
    job_age = datetime.utcnow() - active_job['createdAt']

    if job_age > timedelta(minutes=10):
        # Mark stale job as failed
        await db.jobs.update_one(
            {"_id": active_job["_id"]},
            {
                "$set": {
                    "status": JobStatus.FAILED.value,
                    "errorMessage": "Job timeout - exceeded maximum duration",
                    "completedAt": datetime.utcnow()
                }
            }
        )
        # Allow new generation to proceed
    else:
        # Job is recent and likely still active
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A post is already being generated for this project. Job ID: {str(active_job['_id'])}"
        )
```

**Benefits**:
- Automatic cleanup of stale jobs
- No manual intervention required
- Prevents indefinite blocking
- Simple to implement

### Solution 2: Background Cleanup Task

Add a periodic Celery task to clean up stale jobs.

**Implementation** (`backend/app/tasks/cleanup.py`):

```python
from celery import shared_task
from datetime import datetime, timedelta
from app.db.mongodb import get_database
from app.models.job import JobStatus

@shared_task(name="cleanup_stale_jobs")
def cleanup_stale_jobs():
    """
    Clean up jobs stuck in pending/running status for more than 15 minutes.
    Runs every 5 minutes.
    """
    db = get_database()

    cutoff_time = datetime.utcnow() - timedelta(minutes=15)

    result = db.jobs.update_many(
        {
            "status": {"$in": [JobStatus.PENDING.value, JobStatus.RUNNING.value]},
            "createdAt": {"$lt": cutoff_time}
        },
        {
            "$set": {
                "status": JobStatus.FAILED.value,
                "errorMessage": "Job timeout - exceeded maximum duration (cleanup task)",
                "completedAt": datetime.utcnow()
            }
        }
    )

    if result.modified_count > 0:
        print(f"Cleaned up {result.modified_count} stale jobs")

    return result.modified_count
```

**Celery Beat Schedule** (`backend/app/core/celery_app.py`):

```python
from celery.schedules import crontab

app.conf.beat_schedule = {
    'cleanup-stale-jobs': {
        'task': 'cleanup_stale_jobs',
        'schedule': 300.0,  # Every 5 minutes
    },
}
```

**Benefits**:
- Proactive cleanup
- Runs automatically in background
- Catches jobs that slip through other checks
- Configurable timeout duration

### Solution 3: Celery Task Acknowledgment

Improve Celery task lifecycle management.

**Task Implementation**:

```python
from celery import Task

class CallbackTask(Task):
    """Custom task class that ensures DB cleanup on failure"""

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Called if task fails"""
        from app.db.mongodb import get_database
        db = get_database()

        job_id = kwargs.get('job_id')
        if job_id:
            db.jobs.update_one(
                {"_id": ObjectId(job_id)},
                {
                    "$set": {
                        "status": JobStatus.FAILED.value,
                        "errorMessage": str(exc),
                        "completedAt": datetime.utcnow()
                    }
                }
            )

@shared_task(name="generate_post", base=CallbackTask)
def generate_post(job_id: str, ...):
    """
    Generate post task with automatic cleanup
    """
    try:
        # Update status to RUNNING at start
        db.jobs.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"status": JobStatus.RUNNING.value}}
        )

        # ... generation logic ...

    except Exception as e:
        # Ensure job is marked as failed
        db.jobs.update_one(
            {"_id": ObjectId(job_id)},
            {
                "$set": {
                    "status": JobStatus.FAILED.value,
                    "errorMessage": str(e),
                    "completedAt": datetime.utcnow()
                }
            }
        )
        raise
```

**Benefits**:
- Ensures jobs are always marked as failed on exception
- Handles task crashes gracefully
- Updates status immediately when task starts

---

## Recommended Implementation Plan

### Phase 1: Immediate (This Week)
1. ✅ Manual cleanup of existing stale jobs (DONE)
2. ⏳ Implement Solution 1 (Job Timeout Check)
   - Add timeout check to POST /api/v1/posts/generate
   - Set timeout to 10 minutes
   - Test with intentionally stalled job

### Phase 2: Short-term (Next Sprint)
3. ⏳ Implement Solution 2 (Background Cleanup Task)
   - Create cleanup Celery task
   - Configure Celery Beat schedule
   - Monitor cleanup logs

### Phase 3: Long-term (Future)
4. ⏳ Improve Solution 3 (Task Lifecycle)
   - Add custom Task class with failure handlers
   - Ensure status transitions in all code paths
   - Add comprehensive error handling

---

## Monitoring & Prevention

### Add Job Metrics

**Backend Endpoint** (`GET /api/v1/admin/job-metrics`):

```python
@router.get("/admin/job-metrics")
async def get_job_metrics(current_user: dict = Depends(get_current_admin)):
    """Get job health metrics"""
    db = get_database()

    now = datetime.utcnow()
    one_hour_ago = now - timedelta(hours=1)

    metrics = {
        "total_jobs_last_hour": await db.jobs.count_documents({
            "createdAt": {"$gte": one_hour_ago}
        }),
        "pending_jobs": await db.jobs.count_documents({
            "status": JobStatus.PENDING.value
        }),
        "running_jobs": await db.jobs.count_documents({
            "status": JobStatus.RUNNING.value
        }),
        "stale_pending_jobs": await db.jobs.count_documents({
            "status": JobStatus.PENDING.value,
            "createdAt": {"$lt": now - timedelta(minutes=10)}
        }),
        "stale_running_jobs": await db.jobs.count_documents({
            "status": JobStatus.RUNNING.value,
            "createdAt": {"$lt": now - timedelta(minutes=15)}
        })
    }

    return metrics
```

### Add Frontend Warning

**Display when stale jobs detected**:

```typescript
// Check for stale jobs on page load
const checkStaleJobs = async () => {
  const metrics = await fetch('/api/v1/admin/job-metrics');
  const data = await metrics.json();

  if (data.stale_pending_jobs > 0 || data.stale_running_jobs > 0) {
    toast.warning(
      `${data.stale_pending_jobs + data.stale_running_jobs} stale jobs detected. ` +
      `Please contact support if generation is blocked.`,
      { duration: 10000 }
    );
  }
};
```

---

## Testing Checklist

### Manual Testing
- [ ] Start post generation
- [ ] Kill Celery worker mid-generation
- [ ] Verify job is marked as failed after timeout
- [ ] Verify new generation can start
- [ ] Check cleanup task runs on schedule
- [ ] Verify no race conditions with concurrent generations

### Automated Testing
- [ ] Unit test: Job timeout check logic
- [ ] Unit test: Cleanup task marks correct jobs
- [ ] Integration test: Generate post with worker crash
- [ ] Load test: Multiple concurrent generations
- [ ] Chaos test: Random worker restarts

---

## Related Issues

- Frontend job restoration feature (already implemented)
- SSE connection handling
- Celery worker scaling

---

## Prevention Measures

1. **Always set status to RUNNING** when task starts
2. **Always set status to COMPLETED/FAILED** in finally blocks
3. **Add timeout checks** in API endpoints
4. **Run background cleanup** periodically
5. **Monitor job metrics** for anomalies
6. **Log all status transitions** for debugging

---

**Fixed by**: GitHub Copilot
**Workaround Applied**: October 11, 2025
**Permanent Fix**: Pending implementation
