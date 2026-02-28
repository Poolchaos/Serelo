#!/usr/bin/env python3
"""
One-time migration script to add errorType to existing failed bulk job posts.

This script retroactively categorizes errors for bulk jobs that failed
before the error categorization feature was implemented.

Run in Docker:
    docker-compose exec api python migrate_add_error_types.py
"""
import asyncio
from pymongo import MongoClient
from app.core.config import settings
from app.core.error_categorization import categorize_error


def migrate_error_types():
    """Add errorType field to all failed posts in bulk jobs."""
    client = MongoClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB_NAME]

    # First, check what jobTypes exist
    job_types = db.jobs.distinct("jobType")
    print(f"Found job types: {job_types}")

    # Count total jobs
    total_jobs = db.jobs.count_documents({})
    bulk_gen_jobs = db.jobs.count_documents({"jobType": "bulk_generation"})
    jobs_with_posts = db.jobs.count_documents({"postsStatus": {"$exists": True}})
    print(f"Total jobs: {total_jobs}")
    print(f"Bulk generation jobs: {bulk_gen_jobs}")
    print(f"Jobs with postsStatus: {jobs_with_posts}")

    # Find all jobs with postsStatus (bulk generation jobs)
    bulk_jobs = db.jobs.find({
        "postsStatus": {"$exists": True}
    })

    updated_jobs = 0
    updated_posts = 0

    for job in bulk_jobs:
        job_id = job["_id"]
        posts_status = job.get("postsStatus", [])
        needs_update = False

        for i, post in enumerate(posts_status):
            # Only update failed posts without errorType
            if post.get("status") == "failed" and "errorType" not in post:
                error_message = post.get("errorMessage", "")

                # Categorize the error
                error_type = categorize_error(error_message)

                # Update in memory
                posts_status[i]["errorType"] = error_type
                needs_update = True
                updated_posts += 1

                print(f"  Row {post.get('rowIndex', i)}: '{error_message[:50]}...' -> {error_type}")

        if needs_update:
            # Update the entire postsStatus array
            db.jobs.update_one(
                {"_id": job_id},
                {"$set": {"postsStatus": posts_status}}
            )
            updated_jobs += 1
            print(f"✓ Updated job {job_id} with {sum(1 for p in posts_status if p.get('status') == 'failed')} failed posts")

    print(f"\n✅ Migration complete!")
    print(f"   Updated {updated_posts} posts across {updated_jobs} bulk jobs")

    client.close()


if __name__ == "__main__":
    print("🔄 Starting error type migration...")
    migrate_error_types()
