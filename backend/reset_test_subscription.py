"""
Reset test user subscription to active status
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

async def reset():
    client = AsyncIOMotorClient('mongodb://mongodb:27017')
    db = client.serelo_db

    user = await db.users.find_one({'email': 'test@example.com'})
    if not user:
        print('❌ User not found')
        client.close()
        return

    print(f'✅ Found user: {user["email"]}')

    result = await db.subscriptions.update_one(
        {'user_id': user['_id']},
        {
            '$set': {
                'posts_used': 0,
                'status': 'active'
            },
            '$unset': {
                'cancelled_at': ''
            }
        }
    )

    print(f'✅ Modified {result.modified_count} subscription(s)')

    # Verify
    subscription = await db.subscriptions.find_one({'user_id': user['_id']})
    print(f'📊 Status: {subscription["status"]}, Posts: {subscription["posts_used"]}/{subscription["posts_limit"]}, Cancelled: {subscription.get("cancelled_at")}')

    client.close()

asyncio.run(reset())
