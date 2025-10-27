# Creating Your First Project

**Last Updated:** October 24, 2025

Projects are the foundation of content organization in Serelo. Learn how to create, configure, and manage projects effectively.

---

## What is a Project?

A **Project** is a container that organizes your content generation by topic, client, or campaign. Think of it as a folder that holds:

- **Source files** - Reference documents for grounded content
- **Generated posts** - All your AI-created content
- **Link opportunities** - Internal linking configuration for SEO
- **Settings** - Project-specific preferences

### Why Use Projects?

**Organization**
- Keep client work separate
- Organize by topic or campaign
- Easy to find related content

**Efficiency**
- Upload sources once, use for multiple posts
- Reuse link opportunities across posts
- Consistent settings per project

**Collaboration** (Coming Soon)
- Share projects with team members
- Assign permissions and roles
- Track who created what

### Common Project Structures

**By Client:**
```
- Client ABC Marketing
- Client XYZ Blog Content
- Client Acme Product Descriptions
```

**By Topic:**
```
- Tech Tutorials Blog
- Marketing Strategy Content
- Product Documentation
```

**By Campaign:**
```
- Q1 2025 Product Launch
- Summer Sale Social Media
- Holiday Content Calendar
```

---

## Creating Your First Project

### Step 1: Access Project Creation

There are multiple ways to create a project:

**From Dashboard:**
1. Click the **"Create Project"** button (large blue button, usually center or top-right)

**From Projects Page:**
1. Click **"View All Projects"** in the dashboard
2. Click **"+ Create Project"** button

**Keyboard Shortcut:**
- Press `Ctrl+N` (Windows) or `Cmd+N` (Mac) from dashboard (coming soon)

[SCREENSHOT: Dashboard with Create Project button highlighted]

### Step 2: Fill in Project Details

A modal window appears with a simple form:

#### Project Name (Required)

**Field Details:**
- **Required:** Yes, cannot be empty
- **Character Limit:** 1-200 characters
- **Validation:** No special restrictions

**Naming Best Practices:**

✅ **Good Project Names:**
```
Tech Blog - Developer Tutorials
Acme Inc - Social Media Content
Q1 2025 Marketing Campaign
E-commerce Product Descriptions
Client Portfolio - January 2025
```

❌ **Bad Project Names:**
```
Project 1                    → Not descriptive
asdfgh                       → No meaning
My project                   → Too generic
Test                         → Not useful for organization
```

**Tips:**
- Be specific and descriptive
- Include client name or topic
- Add date/quarter for campaigns
- Use consistent naming convention
- Avoid generic names like "New Project"

#### Description (Optional)

**Field Details:**
- **Required:** No, can be left empty
- **Character Limit:** 0-1000 characters
- **Use For:** Additional context, notes, goals

**When to Use Description:**

✅ **Helpful Descriptions:**
```
"Technical tutorials for developers covering Python,
JavaScript, and DevOps topics. Target audience:
intermediate to advanced developers."

"Social media content for Acme Inc's Q1 product
launch. Focus on features, benefits, and customer
success stories."

"SEO-optimized blog posts for our B2B SaaS product.
Keywords: project management, team collaboration,
productivity tools."
```

**What to Include:**
- Target audience
- Content goals
- Key topics/keywords
- Voice/tone preferences
- Campaign details
- Any special requirements

[SCREENSHOT: Create Project modal with fields filled in]

### Step 3: Create the Project

1. Review your entries:
   - ✅ Name is clear and descriptive
   - ✅ Description provides useful context (if added)

2. Click **"Create Project"** button (blue button at bottom of modal)

3. Project is created instantly:
   - ✅ Green success toast appears: "Project created successfully!"
   - ✅ Modal closes automatically
   - ✅ You're redirected to the project detail page

**Creation Time:** Instant (< 1 second)

---

## Your New Project Page

After creation, you'll see your project's detail page with several sections:

### Navigation Tabs

**Dashboard Tab** (Default)
- Project overview and quick stats
- Recent posts and activity
- Quick action buttons

**Generate Tab**
- Single post generation form
- Brief-first approach
- All generation options

**Posts Tab**
- List of all generated posts
- Filtering and search
- Export and publish options

**Sources Tab**
- Uploaded files management
- Drag & drop upload
- Parsing status tracking

**Links Tab**
- Internal link opportunities
- CSV import for bulk links
- Linking configuration

**Settings Tab**
- Project name and description editing
- Default voice preset
- Custom instructions
- Delete project option

[SCREENSHOT: Project page with all tabs visible]

### Quick Action Buttons

**Generate Post**
- Primary action button (blue, prominent)
- Opens generation form
- Single post creation

**Bulk Generate** (Starter+ plans)
- Upload CSV for multiple posts
- Batch processing
- Campaign-ready

**Upload Sources**
- Add reference documents
- Drag & drop interface
- Supports DOCX, PDF, MD, CSV

---

## Project Dashboard Overview

The project dashboard shows key information at a glance:

### Project Header

**Project Name**
- Large, prominent heading
- Displays your project name

**Description**
- Shows below name (if added)
- Expandable if long

**Created Date**
- When project was created
- Format: "Created on October 24, 2025"

### Statistics Cards

**Sources**
- Count: "5 sources uploaded"
- Shows parsing status summary
- Click to view sources tab

**Generated Posts**
- Count: "12 posts generated"
- Shows total created
- Click to view posts tab

**Published Posts**
- Count: "3 posts published"
- Social media tracking
- Click for publish history

**Link Opportunities**
- Count: "8 links configured"
- Internal linking setup
- Click to manage links

[SCREENSHOT: Project dashboard with stats cards]

### Recent Posts Section

Shows your 5 most recent posts:

**Each Post Shows:**
- Post title
- Creation date
- Word count
- Status badge (Draft, Published, Scheduled)
- Quick actions (View, Edit, Delete)

**Actions:**
- **View Full Post** - See complete content
- **View All Posts** - Go to posts tab

---

## Managing Projects

### Editing Project Details

**To Edit Name/Description:**

1. Click **"Settings"** tab in project navigation
2. Update fields:
   - Project name (1-200 characters)
   - Description (0-1000 characters)
3. Click **"Save Changes"** button
4. Success toast: "Project updated successfully!"

**Note:** You can edit these anytime without restrictions.

[SCREENSHOT: Project settings page]

### Viewing All Projects

**From Dashboard:**
1. Click **"View All Projects"** button
2. See grid view of all your projects

**Each Project Card Shows:**
- Project name
- Description (first 100 characters)
- Sources count
- Posts count
- Creation date
- **View** button

**Sorting Options:**
- Newest first (default)
- Oldest first
- Most posts
- Most sources

[SCREENSHOT: All projects grid view]

### Deleting a Project

**⚠️ Warning:** This action is **permanent and irreversible**!

**What Gets Deleted:**
- The project itself
- All project settings
- Link opportunities configuration

**What You Keep:**
- ✅ All generated posts (moved to "Archived Posts")
- ✅ All source files (moved to "Archived Sources")
- ✅ Usage quota (posts already counted)

**How to Delete:**

1. Open project → **Settings** tab
2. Scroll to bottom: **"Danger Zone"** section
3. Click **"Delete Project"** button (red)
4. Confirmation modal appears:
   ```
   Are you sure you want to delete "Project Name"?

   This action cannot be undone. All posts and sources
   will be moved to your archives.
   ```
5. Type project name to confirm (safety measure)
6. Click **"Yes, Delete Project"** button

**Result:**
- Project deleted immediately
- Redirected to dashboard
- Toast: "Project deleted successfully"
- Posts/sources archived for 30 days

---

## Best Practices

### Naming Convention

**For Agencies:**
```
[Client Name] - [Content Type]
Examples:
- Acme Inc - Blog Content
- XYZ Corp - Social Media
- ABC Ltd - Product Descriptions
```

**For Personal Use:**
```
[Topic] - [Purpose/Platform]
Examples:
- Tech Tutorials - Developer Blog
- Marketing Tips - LinkedIn Posts
- Product Reviews - YouTube Scripts
```

**For Campaigns:**
```
[Campaign Name] - [Time Period]
Examples:
- Product Launch - Q1 2025
- Holiday Sale - Dec 2024
- Rebranding - January 2025
```

### Using Descriptions Effectively

**Include:**
- Target audience and demographics
- Key topics and themes
- Voice/tone preferences
- Content goals (traffic, engagement, conversions)
- Special requirements or constraints

**Example:**
```
Description: B2B SaaS blog targeting CTOs and
engineering managers. Focus on technical leadership,
team scaling, and DevOps best practices. Professional
tone with occasional technical deep-dives. Goal:
10,000 monthly visits by Q2 2025.
```

### Project Organization Strategies

**Strategy 1: Client-Based (Agencies)**
- One project per client
- Easy billing and reporting
- Clear separation of work

**Strategy 2: Topic-Based (Publishers)**
- One project per content category
- Consistent voice per topic
- Shared sources across similar content

**Strategy 3: Campaign-Based (Marketers)**
- One project per campaign
- Time-bound content
- Easy to archive after campaign

**Strategy 4: Hybrid**
- Main projects for ongoing work
- Sub-projects for campaigns
- Archive completed projects

---

## Common Questions

**How many projects can I create?**
Unlimited! All plans allow unlimited projects.

**Can I rename a project?**
Yes, go to Settings tab and change the name anytime.

**Can I move posts between projects?**
Not yet (coming soon). For now, posts stay in their original project.

**Can I duplicate a project?**
Not yet (coming soon). Currently, you need to recreate manually.

**Can I share projects with team members?**
Coming soon! Team collaboration is planned for BUSINESS and ENTERPRISE plans.

**Do deleted projects affect my quota?**
No. Generated posts already counted toward your quota, and deleting projects doesn't refund quota.

**Can I recover a deleted project?**
No, project deletion is permanent. However, posts and sources are archived for 30 days.

**Is there a project limit?**
No hard limit, but we recommend keeping active projects under 50 for best performance.

---

## Troubleshooting

### Problem: "Name is required" error
**Solution:** You must enter at least 1 character in the Name field. The field cannot be empty.

### Problem: "Name must be less than 200 characters"
**Solution:** Shorten your project name. Current length is shown as you type.

### Problem: "Description must be less than 1000 characters"
**Solution:** Reduce description length. Consider moving details to project documentation instead.

### Problem: Can't find my project
**Solution:**
- Check if you're on the correct account
- Use the "View All Projects" search feature
- Check if project was accidentally deleted (check archives)

### Problem: Project creation seems stuck
**Solution:**
- Check your internet connection
- Try refreshing the page
- Clear browser cache
- Contact support if issue persists

---

## Next Steps

Now that you have a project:

1. **Upload Sources** - Add reference documents
   - See: [Uploading Source Files](#)

2. **Generate Content** - Create your first post
   - See: [Generating Your First Post](#)

3. **Set Up Links** - Configure internal linking
   - See: [Internal Linking for SEO](#)

4. **Publish to Social** - Connect accounts
   - See: [Publishing to Social Media](#)

---

## Related Articles

- [Welcome to Serelo: Your First 5 Minutes](#) - Getting started guide
- [Uploading Source Files](#) - Add reference documents
- [Generating Your First Post](#) - Create content
- [Understanding Your Dashboard](#) - Navigate the platform

---

**Ready to create content?** Head to your project and click "Generate Post"!
