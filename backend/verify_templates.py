"""Verify system templates in database."""
import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient


async def verify_templates():
    # Use environment variable to avoid hardcoded connection string
    mongodb_url = os.getenv("MONGODB_URL", "mongodb://mongodb:27017")
    mongodb_db = os.getenv("MONGODB_DB_NAME", "serelo_db")

    client = AsyncIOMotorClient(mongodb_url)
    db = client[mongodb_db]

    # Count system templates
    system_count = await db.templates.count_documents({"type": "system"})
    print(f"\n✅ Total system templates: {system_count}")

    # List templates by category
    templates = await db.templates.find({"type": "system"}).to_list(length=100)

    categories = {}
    for template in templates:
        category = template.get("category", "unknown")
        if category not in categories:
            categories[category] = []
        categories[category].append(template.get("name"))

    print("\n📚 Templates by category:")
    for category, names in sorted(categories.items()):
        print(f"\n  {category.upper()}:")
        for name in sorted(names):
            print(f"    • {name}")

    client.close()


if __name__ == "__main__":
    asyncio.run(verify_templates())
