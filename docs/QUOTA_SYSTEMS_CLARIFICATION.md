# Quota System Clarification

## Two Separate Quota Systems

Serelo has **two independent quota systems** for different purposes:

### 1. Content Generation Quota (Main Billing Plans)
**Location:** Dashboard, Billing page
**What it controls:** AI-generated blog posts and content creation

| Plan | Monthly Limit | Label in UI |
|------|--------------|-------------|
| Free | 10 posts | "Content Posts Remaining" |
| Starter | 100 posts | "Content Posts Remaining" |
| Pro | 250 posts | "Content Posts Remaining" |

**Where you see it:**
- Dashboard: "Content Posts Remaining: X" (e.g., "100" for Starter)
- Projects page: Post count per project
- Generate page: Creation limits

---

### 2. Social Media Publishing Quota (Add-on Feature)
**Location:** Social Accounts page
**What it controls:** Publishing to connected social media accounts (Facebook, LinkedIn)

| Plan | Connected Accounts | Monthly Social Posts | Label in UI |
|------|-------------------|---------------------|-------------|
| Free | 0 | 0 | "Social Posts This Month" |
| Starter | 2 | 10 | "Social Posts This Month" |
| Pro | Unlimited | Unlimited | "Social Posts This Month" |

**Where you see it:**
- Social Accounts page: "Social Posts This Month: 0 / 10"
- Publishing profiles: Account selection limits

---

## Key Differences

| Aspect | Content Generation | Social Publishing |
|--------|-------------------|------------------|
| **Purpose** | Create blog posts with AI | Publish to social platforms |
| **Starter Plan** | **100 posts/month** | **10 posts/month** |
| **Consumed When** | Generating content | Publishing to LinkedIn/Facebook |
| **Quota Page** | Billing page | Social Accounts page |

---

## UI Labels (After Clarification)

### Before (Confusing):
- Dashboard: "Posts Remaining" → Could mean either quota
- Social Accounts: "Posts This Month" → Unclear which posts

### After (Clear):
- Dashboard: **"Content Posts Remaining"** → Clearly means AI-generated content
- Social Accounts: **"Social Posts This Month"** → Clearly means social media publishing
- Social Accounts note: _"This quota is for posts published to social media. Your content generation limit is separate."_

---

## Example: Starter Plan User

**Scenario:** User has Starter plan subscription

**Content Generation:**
- Can generate **100 blog posts** per month using AI
- Shows on Dashboard: "Content Posts Remaining: 100"

**Social Publishing:**
- Can connect **2 social accounts** (e.g., 1 LinkedIn + 1 Facebook)
- Can publish **10 social posts** per month to these accounts
- Shows on Social Accounts: "Connected Accounts: 2 / 2" and "Social Posts This Month: 0 / 10"

**Important:** Generating 50 blog posts does NOT consume social publishing quota. Publishing 8 times to LinkedIn does NOT consume content generation quota. They are completely independent.

---

## Related Files

### Frontend:
- `frontend/src/pages/DashboardPage.tsx` - Shows content generation quota
- `frontend/src/pages/SocialAccountsPage.tsx` - Shows social publishing quota
- `frontend/src/pages/BillingPage.tsx` - Shows plan limits

### Backend:
- `backend/app/models/billing.py` - Content generation limits (PLAN_DEFINITIONS)
- `backend/app/models/social_media.py` - Social publishing limits (PLAN_QUOTAS)
- `backend/app/api/v1/billing.py` - Content usage tracking
- `backend/app/api/v1/social.py` - Social publishing usage tracking

---

## User Feedback

> "shouldn't this also show 0.100 seeing as I have the starter plan?"
> "Is the 100 max posts on starter plan not the 0/10 I see there?"

**Answer:** No, they are different quotas:
- The **100** is for AI content generation (seen on Dashboard)
- The **10** is for social media publishing (seen on Social Accounts page)

The confusion arose from using generic labels like "Posts" without clarifying which type of posts. The UI has been updated to distinguish between:
- **"Content Posts Remaining"** (100 for Starter)
- **"Social Posts This Month"** (10 for Starter)
