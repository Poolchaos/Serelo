import asyncio
from app.db.mongodb import connect_to_mongo, get_database

async def check_jobs():
    await connect_to_mongo()
    db = await get_database()

    # Check current bulk job
    bulk_job = await db.bulk_jobs.find_one({"_id": "690c99389d090cbadc6ca950"})
    if bulk_job:
        print(f"Bulk Job: {bulk_job['_id']}")
        print(f"  Status: {bulk_job.get('status')}")
        print(f"  Total: {bulk_job.get('totalPosts')}")
        print(f"  Completed: {bulk_job.get('completedPosts', 0)}")
        print(f"  Failed: {bulk_job.get('failedPosts', 0)}")
        print()

    # Check individual jobs
    jobs = await db.jobs.find({"bulkJobId": "690c99389d090cbadc6ca950"}).to_list(None)
    print(f"Found {len(jobs)} jobs:")
    for job in jobs:
        print(f"  Job {job['_id']}")
        print(f"    Status: {job.get('status')}")
        if job.get('errorMessage'):
            print(f"    Error: {job['errorMessage'][:100]}...")
        print()

asyncio.run(check_jobs())
