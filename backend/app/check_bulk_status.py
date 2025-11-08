import asyncio
from db.mongodb import connect_to_mongo, get_database

async def check():
    await connect_to_mongo()
    db = await get_database()

    bulk_id = "690c99389d090cbadc6ca950"

    # Check bulk job
    bulk = await db.bulk_jobs.find_one({"_id": bulk_id})
    if bulk:
        print(f"Bulk Job {bulk_id}:")
        print(f"  Status: {bulk.get('status')}")
        print(f"  Total: {bulk.get('totalPosts')}")
        print(f"  Completed: {bulk.get('completedPosts', 0)}")
        print(f"  Failed: {bulk.get('failedPosts', 0)}")
        print()
    else:
        print(f"Bulk job {bulk_id} NOT FOUND")
        return

    # Check individual jobs
    jobs = await db.jobs.find({"bulkJobId": bulk_id}).to_list(None)
    print(f"Individual Jobs ({len(jobs)} total):")
    for i, job in enumerate(jobs, 1):
        status = job.get("status")
        error = job.get("errorMessage", "")
        print(f"  Job {i}: {status}", end="")
        if error:
            print(f" - Error: {error[:80]}...")
        else:
            print()

asyncio.run(check())
