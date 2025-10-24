# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Seed system templates into the database.
Run this script after deployment to populate initial templates.

Usage:
    python backend/scripts/seed_system_templates.py
"""

import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# System templates to seed
SYSTEM_TEMPLATES = [
    # Template 1: LinkedIn Thought Leadership Post
    {
        "name": "LinkedIn Thought Leadership Post",
        "description": "Professional post positioning you as an industry expert",
        "category": "social_media",
        "type": "system",
        "tags": ["linkedin", "professional", "thought-leadership"],
        "structure": {
            "promptTemplate": "Write a LinkedIn post about {{topic}} that demonstrates expertise in {{industry}}. The post should share {{insight_type}} and end with a question to drive engagement. Target audience: {{target_audience}}",
            "variables": [
                {
                    "name": "topic",
                    "label": "Topic",
                    "type": "text",
                    "required": True,
                    "placeholder": "AI in Healthcare, Remote Work Culture, etc."
                },
                {
                    "name": "industry",
                    "label": "Your Industry",
                    "type": "text",
                    "required": True,
                    "placeholder": "Tech, Finance, Marketing, etc."
                },
                {
                    "name": "insight_type",
                    "label": "Type of Insight",
                    "type": "select",
                    "required": True,
                    "options": ["a personal experience", "data and statistics", "a contrarian opinion", "practical advice"]
                },
                {
                    "name": "target_audience",
                    "label": "Target Audience",
                    "type": "text",
                    "required": True,
                    "placeholder": "Marketing managers, startup founders, etc."
                }
            ],
            "tone": "professional",
            "wordCount": 150
        },
        "userId": None,
        "isDeleted": False,
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "version": 1,
        "usageCount": 0
    },

    # Template 2: How-To Blog Post
    {
        "name": "How-To Blog Post",
        "description": "Step-by-step guide blog post with actionable tips",
        "category": "blog",
        "type": "system",
        "tags": ["how-to", "tutorial", "guide"],
        "structure": {
            "promptTemplate": "Write a comprehensive how-to guide on '{{guide_title}}'. Include {{num_steps}} clear steps. Target audience is {{skill_level}} who want to {{desired_outcome}}. Include practical examples and common pitfalls to avoid.",
            "variables": [
                {
                    "name": "guide_title",
                    "label": "Guide Title",
                    "type": "text",
                    "required": True,
                    "placeholder": "How to Build a Personal Brand on Twitter"
                },
                {
                    "name": "num_steps",
                    "label": "Number of Steps",
                    "type": "select",
                    "required": True,
                    "options": ["3", "5", "7", "10"]
                },
                {
                    "name": "skill_level",
                    "label": "Reader Skill Level",
                    "type": "select",
                    "required": True,
                    "options": ["beginners", "intermediate users", "advanced professionals"]
                },
                {
                    "name": "desired_outcome",
                    "label": "Desired Outcome",
                    "type": "text",
                    "required": True,
                    "placeholder": "grow their following, increase engagement, etc."
                }
            ],
            "tone": "educational",
            "wordCount": 800
        },
        "userId": None,
        "isDeleted": False,
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "version": 1,
        "usageCount": 0
    },

    # Template 3: Product Launch Email
    {
        "name": "Product Launch Email",
        "description": "Announcement email for new product or feature launch",
        "category": "email",
        "type": "system",
        "tags": ["product-launch", "announcement", "marketing"],
        "structure": {
            "promptTemplate": "Write a product launch email announcing {{product_name}}. The product solves {{problem}} for {{target_customer}}. Highlight {{key_benefit}} and include a clear call-to-action to {{cta_action}}. Tone should be {{email_tone}}.",
            "variables": [
                {
                    "name": "product_name",
                    "label": "Product Name",
                    "type": "text",
                    "required": True,
                    "placeholder": "Our new SaaS tool name"
                },
                {
                    "name": "problem",
                    "label": "Problem It Solves",
                    "type": "textarea",
                    "required": True,
                    "placeholder": "time-consuming manual data entry"
                },
                {
                    "name": "target_customer",
                    "label": "Target Customer",
                    "type": "text",
                    "required": True,
                    "placeholder": "small business owners, marketing teams, etc."
                },
                {
                    "name": "key_benefit",
                    "label": "Key Benefit",
                    "type": "text",
                    "required": True,
                    "placeholder": "saves 10 hours per week"
                },
                {
                    "name": "cta_action",
                    "label": "Call-to-Action",
                    "type": "select",
                    "required": True,
                    "options": ["sign up for free trial", "schedule a demo", "get early access", "learn more"]
                },
                {
                    "name": "email_tone",
                    "label": "Email Tone",
                    "type": "select",
                    "required": True,
                    "options": ["exciting and energetic", "professional and informative", "friendly and casual"]
                }
            ],
            "tone": "persuasive",
            "wordCount": 250
        },
        "userId": None,
        "isDeleted": False,
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "version": 1,
        "usageCount": 0
    },

    # Template 4: Twitter Thread
    {
        "name": "Twitter Thread",
        "description": "Multi-tweet thread to share insights or tell a story",
        "category": "social_media",
        "type": "system",
        "tags": ["twitter", "thread", "storytelling"],
        "structure": {
            "promptTemplate": "Create a Twitter thread ({{num_tweets}} tweets) about {{thread_topic}}. The thread should {{thread_goal}}. Start with a hook that grabs attention. Target audience: {{target_audience}}. Each tweet should be under 280 characters.",
            "variables": [
                {
                    "name": "thread_topic",
                    "label": "Thread Topic",
                    "type": "text",
                    "required": True,
                    "placeholder": "Lessons from building a startup, productivity tips, etc."
                },
                {
                    "name": "num_tweets",
                    "label": "Number of Tweets",
                    "type": "select",
                    "required": True,
                    "options": ["5", "7", "10"]
                },
                {
                    "name": "thread_goal",
                    "label": "Thread Goal",
                    "type": "select",
                    "required": True,
                    "options": ["educate readers", "share a personal story", "provide actionable tips", "spark discussion"]
                },
                {
                    "name": "target_audience",
                    "label": "Target Audience",
                    "type": "text",
                    "required": True,
                    "placeholder": "entrepreneurs, developers, marketers, etc."
                }
            ],
            "tone": "conversational",
            "wordCount": 200
        },
        "userId": None,
        "isDeleted": False,
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "version": 1,
        "usageCount": 0
    },

    # Template 5: Product Description (Landing Page)
    {
        "name": "Product Description for Landing Page",
        "description": "Compelling product description optimized for conversions",
        "category": "landing_page",
        "type": "system",
        "tags": ["product-description", "sales-copy", "conversion"],
        "structure": {
            "promptTemplate": "Write a compelling product description for {{product_name}}. The product is {{product_category}} that helps {{target_customer}} to {{main_benefit}}. Highlight these key features: {{key_features}}. Address the pain point of {{pain_point}}. Include social proof mentioning {{social_proof}}.",
            "variables": [
                {
                    "name": "product_name",
                    "label": "Product Name",
                    "type": "text",
                    "required": True
                },
                {
                    "name": "product_category",
                    "label": "Product Category",
                    "type": "text",
                    "required": True,
                    "placeholder": "a project management tool, an email marketing platform, etc."
                },
                {
                    "name": "target_customer",
                    "label": "Target Customer",
                    "type": "text",
                    "required": True,
                    "placeholder": "freelancers, agencies, startups, etc."
                },
                {
                    "name": "main_benefit",
                    "label": "Main Benefit",
                    "type": "text",
                    "required": True,
                    "placeholder": "streamline their workflow and save time"
                },
                {
                    "name": "key_features",
                    "label": "Key Features (comma-separated)",
                    "type": "textarea",
                    "required": True,
                    "placeholder": "real-time collaboration, automated reports, integrations"
                },
                {
                    "name": "pain_point",
                    "label": "Customer Pain Point",
                    "type": "text",
                    "required": True,
                    "placeholder": "juggling multiple tools and losing track of tasks"
                },
                {
                    "name": "social_proof",
                    "label": "Social Proof",
                    "type": "text",
                    "required": True,
                    "placeholder": "5,000+ happy customers, 4.8/5 star rating, etc."
                }
            ],
            "tone": "persuasive",
            "wordCount": 300
        },
        "userId": None,
        "isDeleted": False,
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "version": 1,
        "usageCount": 0
    },
]


async def seed_templates():
    """Insert system templates if they don't exist"""
    # Use MONGODB_URL instead of MONGODB_URI to match project's env var naming
    mongo_uri = os.getenv("MONGODB_URL", os.getenv("MONGODB_URI", "mongodb://localhost:27017"))
    client = AsyncIOMotorClient(mongo_uri)
    db = client[os.getenv("MONGODB_DB_NAME", "serelo")]

    templates_collection = db["templates"]

    print(f"\n📝 Seeding {len(SYSTEM_TEMPLATES)} system templates...")
    print("=" * 60)

    seeded_count = 0
    skipped_count = 0

    for template_data in SYSTEM_TEMPLATES:
        # Check if template already exists
        existing = await templates_collection.find_one({
            "name": template_data["name"],
            "type": "system"
        })

        if not existing:
            result = await templates_collection.insert_one(template_data)
            print(f"✅ Seeded: {template_data['name']}")
            print(f"   ID: {result.inserted_id}")
            print(f"   Category: {template_data['category']}")
            print(f"   Variables: {len(template_data['structure']['variables'])}")
            seeded_count += 1
        else:
            print(f"⏭️  Skipped: {template_data['name']} (already exists)")
            skipped_count += 1
        print()

    print("=" * 60)
    print(f"\n✅ Seeding complete!")
    print(f"   Seeded: {seeded_count} templates")
    print(f"   Skipped: {skipped_count} templates")
    print(f"   Total: {len(SYSTEM_TEMPLATES)} templates processed\n")

    client.close()


if __name__ == "__main__":
    print("\n🚀 Content Templates Seeding Script")
    print("=" * 60)
    asyncio.run(seed_templates())
