#!/usr/bin/env python3
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

async def check_users():
    client = AsyncIOMotorClient('mongodb://mongodb:27017')
    db = client.serelo_db

    # Get all users
    users = await db.users.find({}).to_list(100)
    print('\n👥 ALL USERS:')
    for u in users:
        email = u.get('email', 'no-email')
        plan = u.get('plan', 'no-plan')
        user_id = u.get('_id')
        print(f'  {email}: plan={plan} | id={user_id}')

    # Get all subscriptions
    subs = await db.subscriptions.find({}).to_list(100)
    print('\n📋 ALL SUBSCRIPTIONS:')
    for s in subs:
        user_id = s.get('user_id')
        plan_type = s.get('plan_type')
        status = s.get('status')
        print(f'  user_id={user_id}: plan_type={plan_type} status={status}')

    await client.close()

if __name__ == '__main__':
    asyncio.run(check_users())
