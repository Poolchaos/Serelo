# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Seed System Templates
Creates 20+ pre-built content templates for all users
"""
import asyncio
import sys
from pathlib import Path
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings


# System Templates Data
SYSTEM_TEMPLATES = [
    # ==================== BLOG TEMPLATES ====================
    {
        "name": "Product Launch Announcement",
        "description": "Announce a new product or feature with excitement and clear benefits",
        "category": "blog",
        "tags": ["product", "launch", "announcement"],
        "structure": {
            "promptTemplate": """Write a blog post announcing the launch of {{productName}}.

Product Description: {{productDescription}}
Target Audience: {{targetAudience}}
Key Benefits: {{keyBenefits}}

The post should:
- Start with an attention-grabbing hook
- Clearly explain what the product does
- Highlight 3-5 key benefits
- Include a strong call-to-action
- Maintain an {{tone}} tone throughout""",
            "variables": [
                {"name": "productName", "label": "Product Name", "type": "text", "required": True, "placeholder": "e.g., Acme Analytics Pro"},
                {"name": "productDescription", "label": "Product Description", "type": "textarea", "required": True, "placeholder": "What does your product do?"},
                {"name": "targetAudience", "label": "Target Audience", "type": "text", "required": True, "placeholder": "e.g., small business owners"},
                {"name": "keyBenefits", "label": "Key Benefits", "type": "textarea", "required": True, "placeholder": "List 3-5 main benefits"},
                {"name": "tone", "label": "Tone", "type": "select", "required": True, "defaultValue": "professional", "options": ["professional", "casual", "excited", "technical"]}
            ],
            "tone": "professional",
            "wordCount": 600
        }
    },
    {
        "name": "How-To Guide",
        "description": "Step-by-step tutorial or instructional content",
        "category": "blog",
        "tags": ["how-to", "tutorial", "guide"],
        "structure": {
            "promptTemplate": """Write a comprehensive how-to guide on: {{topic}}

Target Audience: {{audience}}
Difficulty Level: {{difficultyLevel}}
Key Steps: {{mainSteps}}

The guide should:
- Include a clear introduction explaining why this matters
- Break down the process into {{numberOfSteps}} clear steps
- Use actionable language ("First, do this..." "Next, do that...")
- Include tips and common mistakes to avoid
- End with a summary and next steps""",
            "variables": [
                {"name": "topic", "label": "Topic", "type": "text", "required": True, "placeholder": "e.g., Set up Google Analytics 4"},
                {"name": "audience", "label": "Target Audience", "type": "text", "required": True, "placeholder": "e.g., beginners"},
                {"name": "difficultyLevel", "label": "Difficulty Level", "type": "select", "required": True, "options": ["beginner", "intermediate", "advanced"]},
                {"name": "mainSteps", "label": "Main Steps (Brief List)", "type": "textarea", "required": True, "placeholder": "List the key steps"},
                {"name": "numberOfSteps", "label": "Number of Steps", "type": "text", "required": True, "defaultValue": "5"}
            ],
            "wordCount": 800
        }
    },
    {
        "name": "Listicle (Top 10 Style)",
        "description": "Engaging list-based article with numbered items",
        "category": "blog",
        "tags": ["listicle", "top-10", "list"],
        "structure": {
            "promptTemplate": """Write an engaging listicle: "{{listTitle}}"

Topic: {{topic}}
Number of Items: {{numberOfItems}}
Target Audience: {{audience}}

Each item should:
- Have a clear, descriptive subheading
- Include 2-3 sentences of explanation
- Be practical and actionable
- Flow logically from one to the next

Start with an engaging introduction and end with a memorable conclusion.""",
            "variables": [
                {"name": "listTitle", "label": "List Title", "type": "text", "required": True, "placeholder": "e.g., 10 Ways to Boost Your Productivity"},
                {"name": "topic", "label": "Topic/Theme", "type": "text", "required": True, "placeholder": "What is this list about?"},
                {"name": "numberOfItems", "label": "Number of Items", "type": "text", "required": True, "defaultValue": "10"},
                {"name": "audience", "label": "Target Audience", "type": "text", "required": True, "placeholder": "e.g., remote workers"}
            ],
            "wordCount": 1200
        }
    },
    {
        "name": "Case Study",
        "description": "Success story showcasing results and methodology",
        "category": "blog",
        "tags": ["case-study", "success-story", "results"],
        "structure": {
            "promptTemplate": """Write a compelling case study about {{companyName}}.

Challenge: {{challenge}}
Solution: {{solution}}
Results: {{results}}
Timeline: {{timeline}}

Structure the case study with:
1. Executive Summary
2. The Challenge (What problem did they face?)
3. The Solution (How did they solve it?)
4. Implementation (How was it executed?)
5. Results (What were the outcomes?)
6. Key Takeaways

Use quotes from stakeholders if possible.""",
            "variables": [
                {"name": "companyName", "label": "Company/Client Name", "type": "text", "required": True},
                {"name": "challenge", "label": "The Challenge", "type": "textarea", "required": True, "placeholder": "What problem did they face?"},
                {"name": "solution", "label": "The Solution", "type": "textarea", "required": True, "placeholder": "How did you help them?"},
                {"name": "results", "label": "Results/Outcomes", "type": "textarea", "required": True, "placeholder": "Quantifiable results"},
                {"name": "timeline", "label": "Timeline", "type": "text", "required": True, "placeholder": "e.g., 3 months"}
            ],
            "wordCount": 1000
        }
    },
    {
        "name": "Company News Update",
        "description": "Professional announcement of company news or milestones",
        "category": "blog",
        "tags": ["news", "announcement", "company"],
        "structure": {
            "promptTemplate": """Write a company news announcement about: {{newsTitle}}

Details: {{newsDetails}}
Impact: {{impact}}
Quote from: {{quoteSource}}

The announcement should:
- Start with the most important information (inverted pyramid style)
- Provide context and background
- Explain why this matters to readers
- Include a quote from leadership
- End with what's next""",
            "variables": [
                {"name": "newsTitle", "label": "News Title", "type": "text", "required": True},
                {"name": "newsDetails", "label": "News Details", "type": "textarea", "required": True},
                {"name": "impact", "label": "Impact/Significance", "type": "textarea", "required": True},
                {"name": "quoteSource", "label": "Quote Source", "type": "text", "required": True, "placeholder": "e.g., CEO, Founder"}
            ],
            "wordCount": 500
        }
    },

    # ==================== SOCIAL MEDIA TEMPLATES ====================
    {
        "name": "LinkedIn Thought Leadership Post",
        "description": "Professional insight or opinion piece for LinkedIn",
        "category": "social_media",
        "tags": ["linkedin", "thought-leadership", "professional"],
        "structure": {
            "promptTemplate": """Create a LinkedIn thought leadership post about: {{topic}}

Your Perspective: {{perspective}}
Target Audience: {{audience}}

The post should:
- Start with a hook or controversial question
- Share personal experience or insight
- Provide 2-3 actionable takeaways
- End with a question to encourage engagement
- Be authentic and conversational
- Use line breaks for readability
- Include 3-5 relevant hashtags""",
            "variables": [
                {"name": "topic", "label": "Topic", "type": "text", "required": True},
                {"name": "perspective", "label": "Your Perspective/Angle", "type": "textarea", "required": True},
                {"name": "audience", "label": "Target Audience", "type": "text", "required": True}
            ],
            "wordCount": 200
        }
    },
    {
        "name": "Twitter Thread Starter",
        "description": "Engaging first tweet for a Twitter/X thread",
        "category": "social_media",
        "tags": ["twitter", "thread", "engagement"],
        "structure": {
            "promptTemplate": """Create a compelling first tweet for a thread about: {{threadTopic}}

Key Points to Cover:
{{keyPoints}}

The first tweet should:
- Hook readers with a surprising statement or question
- Promise value ("In this thread, you'll learn...")
- Be under 280 characters
- End with "🧵👇" or similar thread indicator
- Make people want to keep reading

Then create 3-4 follow-up tweets that expand on the topic.""",
            "variables": [
                {"name": "threadTopic", "label": "Thread Topic", "type": "text", "required": True},
                {"name": "keyPoints", "label": "Key Points", "type": "textarea", "required": True, "placeholder": "List 3-4 main points"}
            ],
            "wordCount": 150
        }
    },
    {
        "name": "Instagram Caption with Hashtags",
        "description": "Engaging Instagram caption optimized for reach",
        "category": "social_media",
        "tags": ["instagram", "caption", "hashtags"],
        "structure": {
            "promptTemplate": """Write an Instagram caption for: {{postDescription}}

Brand Voice: {{brandVoice}}
Target Audience: {{targetAudience}}
Call-to-Action: {{cta}}

The caption should:
- Start with a hook in the first line (before "more...")
- Tell a story or share value
- Include emojis naturally 🎯
- End with a clear call-to-action
- Include 15-20 relevant hashtags (mix of popular and niche)
- Be authentic and relatable""",
            "variables": [
                {"name": "postDescription", "label": "What's the post about?", "type": "textarea", "required": True},
                {"name": "brandVoice", "label": "Brand Voice", "type": "select", "required": True, "options": ["professional", "casual", "fun", "inspirational"]},
                {"name": "targetAudience", "label": "Target Audience", "type": "text", "required": True},
                {"name": "cta", "label": "Call-to-Action", "type": "text", "required": True, "placeholder": "e.g., Tag a friend, Visit link in bio"}
            ],
            "wordCount": 150
        }
    },
    {
        "name": "Facebook Product Showcase",
        "description": "Product promotion post for Facebook business page",
        "category": "social_media",
        "tags": ["facebook", "product", "promotion"],
        "structure": {
            "promptTemplate": """Create a Facebook post showcasing: {{productName}}

Product Benefits: {{benefits}}
Special Offer: {{offer}}
Target Audience: {{audience}}

The post should:
- Lead with the benefit, not the feature
- Create urgency if there's a limited offer
- Include a clear call-to-action
- Be conversational and friendly
- Ask an engaging question
- Include 3-4 relevant emojis""",
            "variables": [
                {"name": "productName", "label": "Product Name", "type": "text", "required": True},
                {"name": "benefits", "label": "Key Benefits", "type": "textarea", "required": True},
                {"name": "offer", "label": "Special Offer (if any)", "type": "text", "required": False},
                {"name": "audience", "label": "Target Audience", "type": "text", "required": True}
            ],
            "wordCount": 100
        }
    },
    {
        "name": "LinkedIn Poll Question",
        "description": "Engaging poll question to boost LinkedIn engagement",
        "category": "social_media",
        "tags": ["linkedin", "poll", "engagement"],
        "structure": {
            "promptTemplate": """Create a LinkedIn poll about: {{pollTopic}}

Context/Industry: {{context}}
Target Audience: {{audience}}

Create:
1. A compelling question (avoid yes/no)
2. 4 poll options that are:
   - Mutually exclusive
   - Comprehensive (cover main scenarios)
   - Balanced (no obvious "right" answer)
3. A 2-3 sentence intro explaining why this matters
4. A teaser for what you'll share after the poll ends

Make people curious about the results!""",
            "variables": [
                {"name": "pollTopic", "label": "Poll Topic", "type": "text", "required": True},
                {"name": "context", "label": "Context/Industry", "type": "text", "required": True},
                {"name": "audience", "label": "Target Audience", "type": "text", "required": True}
            ],
            "wordCount": 100
        }
    },

    # ==================== EMAIL TEMPLATES ====================
    {
        "name": "Newsletter Introduction",
        "description": "Welcome email for new newsletter subscribers",
        "category": "email",
        "tags": ["email", "newsletter", "welcome"],
        "structure": {
            "promptTemplate": """Write a welcome email for new subscribers to: {{newsletterName}}

What They'll Get: {{newsletterValue}}
Send Frequency: {{frequency}}
Your Company: {{companyName}}

The email should:
- Warmly welcome them
- Set expectations (what they'll receive and when)
- Deliver immediate value (link to best content)
- Introduce yourself/your brand briefly
- Include a clear call-to-action
- Have a personal, friendly tone
- End with a question or invitation to reply""",
            "variables": [
                {"name": "newsletterName", "label": "Newsletter Name", "type": "text", "required": True},
                {"name": "newsletterValue", "label": "What Value Will They Get?", "type": "textarea", "required": True},
                {"name": "frequency", "label": "Send Frequency", "type": "text", "required": True, "placeholder": "e.g., weekly, bi-weekly"},
                {"name": "companyName", "label": "Your Company Name", "type": "text", "required": True}
            ],
            "wordCount": 250
        }
    },
    {
        "name": "Product Update Email",
        "description": "Announce new features or improvements to existing users",
        "category": "email",
        "tags": ["email", "product", "update"],
        "structure": {
            "promptTemplate": """Write a product update email announcing: {{updateTitle}}

New Features: {{newFeatures}}
Benefits: {{benefits}}
How to Access: {{howToAccess}}

Structure:
- Subject line (exciting, benefit-driven)
- Personal greeting
- What's new (brief overview)
- Why it matters (benefits to them)
- How to get started
- Visual callouts for key features
- Support/help resources
- Thank them for being a customer""",
            "variables": [
                {"name": "updateTitle", "label": "Update Title", "type": "text", "required": True},
                {"name": "newFeatures", "label": "New Features", "type": "textarea", "required": True},
                {"name": "benefits", "label": "Benefits to Users", "type": "textarea", "required": True},
                {"name": "howToAccess", "label": "How to Access", "type": "text", "required": True}
            ],
            "wordCount": 300
        }
    },
    {
        "name": "Event Invitation",
        "description": "Invite recipients to a webinar, conference, or event",
        "category": "email",
        "tags": ["email", "event", "invitation"],
        "structure": {
            "promptTemplate": """Create an event invitation email for: {{eventName}}

Date & Time: {{dateTime}}
Format: {{format}}
Key Speakers/Topics: {{highlights}}
Target Audience: {{audience}}

The invitation should:
- Lead with the biggest benefit/draw
- Include all critical details (what, when, where, who)
- Highlight key speakers or session topics
- Create FOMO (limited spots, exclusive content, etc.)
- Have a prominent CTA button
- Include an "Add to Calendar" link
- End with a reminder of value""",
            "variables": [
                {"name": "eventName", "label": "Event Name", "type": "text", "required": True},
                {"name": "dateTime", "label": "Date & Time", "type": "text", "required": True},
                {"name": "format", "label": "Format", "type": "select", "required": True, "options": ["webinar", "in-person", "hybrid", "virtual conference"]},
                {"name": "highlights", "label": "Key Highlights", "type": "textarea", "required": True},
                {"name": "audience", "label": "Target Audience", "type": "text", "required": True}
            ],
            "wordCount": 250
        }
    },
    {
        "name": "Customer Success Story",
        "description": "Share a customer win or testimonial via email",
        "category": "email",
        "tags": ["email", "testimonial", "customer-success"],
        "structure": {
            "promptTemplate": """Write an email sharing a customer success story.

Customer: {{customerName}}
Challenge They Faced: {{challenge}}
How Your Product Helped: {{solution}}
Results Achieved: {{results}}

The email should:
- Start with a relatable problem
- Tell the story of transformation
- Include a direct quote from the customer
- Highlight quantifiable results
- Connect their story to the reader's potential needs
- End with a soft CTA
- Be inspiring but not salesy""",
            "variables": [
                {"name": "customerName", "label": "Customer Name/Company", "type": "text", "required": True},
                {"name": "challenge", "label": "Their Challenge", "type": "textarea", "required": True},
                {"name": "solution", "label": "How You Helped", "type": "textarea", "required": True},
                {"name": "results", "label": "Results Achieved", "type": "textarea", "required": True}
            ],
            "wordCount": 300
        }
    },
    {
        "name": "Re-engagement Campaign",
        "description": "Win back inactive subscribers or customers",
        "category": "email",
        "tags": ["email", "re-engagement", "winback"],
        "structure": {
            "promptTemplate": """Write a re-engagement email for inactive {{customerType}}.

Last Active: {{timePeriod}}
Your Company: {{companyName}}
Special Offer: {{offer}}

The email should:
- Acknowledge their absence warmly (no guilt trips)
- Show what they've missed (new features, content, etc.)
- Include a compelling reason to come back
- Offer an incentive if appropriate
- Make it easy to re-engage (clear, simple CTA)
- Give them an "out" option (unsubscribe is okay)
- Be personal and human""",
            "variables": [
                {"name": "customerType", "label": "Customer Type", "type": "select", "required": True, "options": ["subscribers", "customers", "users"]},
                {"name": "timePeriod", "label": "Time Since Last Active", "type": "text", "required": True, "placeholder": "e.g., 3 months"},
                {"name": "companyName", "label": "Your Company Name", "type": "text", "required": True},
                {"name": "offer", "label": "Special Offer (if any)", "type": "text", "required": False}
            ],
            "wordCount": 200
        }
    },

    # ==================== LANDING PAGE TEMPLATES ====================
    {
        "name": "Product Feature Page",
        "description": "Detailed page describing a specific product feature",
        "category": "landing_page",
        "tags": ["landing-page", "feature", "product"],
        "structure": {
            "promptTemplate": """Write compelling copy for a product feature page: {{featureName}}

Product: {{productName}}
Target Audience: {{audience}}
Main Benefit: {{mainBenefit}}
How It Works: {{howItWorks}}

Structure:
- Hero Headline (benefit-driven, clear)
- Subheadline (elaborate on the benefit)
- The Problem Section (pain points)
- How It Works (3-4 simple steps)
- Key Benefits (3-5 bullet points)
- Use Cases (2-3 scenarios)
- Social Proof (testimonial placeholder)
- CTA Section

Keep it scannable with short paragraphs.""",
            "variables": [
                {"name": "featureName", "label": "Feature Name", "type": "text", "required": True},
                {"name": "productName", "label": "Product Name", "type": "text", "required": True},
                {"name": "audience", "label": "Target Audience", "type": "text", "required": True},
                {"name": "mainBenefit", "label": "Main Benefit", "type": "text", "required": True},
                {"name": "howItWorks", "label": "How It Works (Brief)", "type": "textarea", "required": True}
            ],
            "wordCount": 600
        }
    },
    {
        "name": "Pricing Page Copy",
        "description": "Persuasive copy for a pricing page",
        "category": "landing_page",
        "tags": ["landing-page", "pricing", "saas"],
        "structure": {
            "promptTemplate": """Write pricing page copy for: {{productName}}

Pricing Tiers: {{pricingTiers}}
Target Market: {{targetMarket}}
Unique Value: {{uniqueValue}}

Include:
- Page headline emphasizing value, not price
- Intro paragraph explaining pricing philosophy
- Features to highlight for each tier
- FAQ section addressing common objections:
  * Can I change plans later?
  * Is there a free trial?
  * What's included in support?
  * Money-back guarantee?
- Trust elements (security, testimonials)
- Final CTA

Tone: Transparent, confident, customer-focused""",
            "variables": [
                {"name": "productName", "label": "Product Name", "type": "text", "required": True},
                {"name": "pricingTiers", "label": "Pricing Tiers (Names)", "type": "text", "required": True, "placeholder": "e.g., Basic, Pro, Enterprise"},
                {"name": "targetMarket", "label": "Target Market", "type": "text", "required": True},
                {"name": "uniqueValue", "label": "Your Unique Value", "type": "textarea", "required": True}
            ],
            "wordCount": 500
        }
    },
    {
        "name": "About Us Page",
        "description": "Company story and mission for About page",
        "category": "landing_page",
        "tags": ["landing-page", "about", "company"],
        "structure": {
            "promptTemplate": """Write an About Us page for: {{companyName}}

Founded: {{foundedYear}}
Mission: {{mission}}
Origin Story: {{originStory}}
Team Size: {{teamSize}}

Structure:
- Opening paragraph (who you are, what you do)
- Origin story (why you started)
- Mission & values (what drives you)
- What makes you different
- Team section intro
- Culture highlights
- Looking forward (vision)
- CTA (join team, learn more, etc.)

Make it personal and authentic.""",
            "variables": [
                {"name": "companyName", "label": "Company Name", "type": "text", "required": True},
                {"name": "foundedYear", "label": "Founded Year", "type": "text", "required": True},
                {"name": "mission", "label": "Company Mission", "type": "textarea", "required": True},
                {"name": "originStory", "label": "Origin Story (Brief)", "type": "textarea", "required": True},
                {"name": "teamSize", "label": "Team Size", "type": "text", "required": False}
            ],
            "wordCount": 500
        }
    },

    # ==================== AD COPY TEMPLATES ====================
    {
        "name": "Google Ads Template",
        "description": "Search ad copy optimized for Google Ads",
        "category": "ad_copy",
        "tags": ["google-ads", "ppc", "search-ads"],
        "structure": {
            "promptTemplate": """Create Google Search Ad copy for: {{product}}

Target Keyword: {{keyword}}
Unique Selling Point: {{usp}}
Target Audience: {{audience}}
Landing Page: {{landingPage}}

Create 3 ad variations with:
- Headline 1 (30 chars max) - Include keyword
- Headline 2 (30 chars max) - Highlight benefit
- Headline 3 (30 chars max) - Add urgency/CTA
- Description 1 (90 chars max) - Main benefit
- Description 2 (90 chars max) - Secondary benefit/trust element

Focus on benefits, not features. Include numbers when possible.""",
            "variables": [
                {"name": "product", "label": "Product/Service", "type": "text", "required": True},
                {"name": "keyword", "label": "Target Keyword", "type": "text", "required": True},
                {"name": "usp", "label": "Unique Selling Point", "type": "text", "required": True},
                {"name": "audience", "label": "Target Audience", "type": "text", "required": True},
                {"name": "landingPage", "label": "Landing Page URL", "type": "text", "required": True}
            ],
            "wordCount": 150
        }
    },
    {
        "name": "Facebook Ad Template",
        "description": "Engaging ad copy for Facebook/Instagram ads",
        "category": "ad_copy",
        "tags": ["facebook-ads", "social-ads", "meta-ads"],
        "structure": {
            "promptTemplate": """Create Facebook Ad copy for: {{product}}

Target Audience: {{targetAudience}}
Main Benefit: {{mainBenefit}}
Offer: {{offer}}
Ad Objective: {{objective}}

Create:
- Primary Text (125 chars for mobile feed, but write full version first)
- Headline (27 chars max)
- Description (30 chars max)
- Call-to-Action button text

Variations:
1. Problem-focused (identify pain point)
2. Benefit-focused (emphasize outcome)
3. Social proof (testimonial/stats)

Use emojis strategically 🎯
Create thumb-stopping hooks.""",
            "variables": [
                {"name": "product", "label": "Product/Service", "type": "text", "required": True},
                {"name": "targetAudience", "label": "Target Audience", "type": "text", "required": True},
                {"name": "mainBenefit", "label": "Main Benefit", "type": "text", "required": True},
                {"name": "offer", "label": "Offer/Promotion", "type": "text", "required": True},
                {"name": "objective", "label": "Ad Objective", "type": "select", "required": True, "options": ["awareness", "consideration", "conversion"]}
            ],
            "wordCount": 150
        }
    }
]


async def seed_system_templates():
    """Create system templates in the database."""
    print("🌱 Seeding system templates...")

    # Connect to MongoDB
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB_NAME]

    try:
        # Check existing system templates
        existing_count = await db.templates.count_documents({"type": "system"})
        print(f"📊 Found {existing_count} existing system templates")

        # Create templates
        created_count = 0
        updated_count = 0

        for template_data in SYSTEM_TEMPLATES:
            # Check if template already exists (by name)
            existing = await db.templates.find_one({
                "name": template_data["name"],
                "type": "system"
            })

            now = datetime.utcnow()

            if existing:
                # Update existing template
                await db.templates.update_one(
                    {"_id": existing["_id"]},
                    {
                        "$set": {
                            **template_data,
                            "type": "system",
                            "userId": None,
                            "is_active": True,
                            "isDeleted": False,
                            "updatedAt": now,
                            "version": existing.get("version", 1) + 1
                        }
                    }
                )
                updated_count += 1
                print(f"  ✏️  Updated: {template_data['name']}")
            else:
                # Create new template
                await db.templates.insert_one({
                    **template_data,
                    "type": "system",
                    "userId": None,
                    "is_active": True,
                    "isDeleted": False,
                    "usageCount": 0,
                    "version": 1,
                    "createdAt": now,
                    "updatedAt": now
                })
                created_count += 1
                print(f"  ✅ Created: {template_data['name']}")

        print(f"\n✨ Template seeding complete!")
        print(f"   Created: {created_count}")
        print(f"   Updated: {updated_count}")
        print(f"   Total system templates: {created_count + existing_count}")

        # Create indexes
        print("\n📇 Creating database indexes...")
        try:
            await db.templates.create_index([("userId", 1), ("name", 1)])
            await db.templates.create_index([("type", 1), ("category", 1)])
            await db.templates.create_index([("tags", 1)])
            await db.templates.create_index([("is_active", 1)])
            print("   ✅ Indexes created")
        except Exception as e:
            # Indexes might already exist
            print(f"   ℹ️  Indexes already exist")

    finally:
        client.close()


if __name__ == "__main__":
    asyncio.run(seed_system_templates())
