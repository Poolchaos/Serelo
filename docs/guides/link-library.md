# Link Library Management Guide

## Overview

The Link Library is a powerful feature in Serelo that helps you manage internal and external linking opportunities for your content strategy. It allows you to store, organize, and track links that can be incorporated into your AI-generated blog posts to improve SEO performance and user experience.

### Key Benefits

- **Centralized Link Management**: Store all your internal and external linking opportunities in one place
- **Organized by Priority**: Categorize links as high, medium, or low priority to focus on what matters most
- **Bulk Import**: Import multiple links at once using CSV files for efficient setup
- **Smart Search & Filtering**: Quickly find specific links using search and priority filters
- **Multiple Anchor Texts**: Define various anchor text options for each link to maintain natural language variation
- **SEO Optimization**: Improve your site's internal linking structure and authority building

## Getting Started

### Accessing the Link Library

1. Navigate to your project from the Projects page
2. Click the **"Manage Link Library"** card on the project detail page
3. You'll be taken to the Link Library page where you can view and manage all links for that project

### Understanding Link Properties

Each link in your library consists of:

- **Source Page**: The relative path where this link should be placed (e.g., `/blog/seo-guide`)
- **Target URL**: The full URL or relative path this link points to (e.g., `https://example.com/tools` or `/about`)
- **Anchor Texts**: Multiple text variations that can be used as clickable link text (e.g., "SEO tools", "check our tools", "learn more")
- **Priority**: Importance level (High, Medium, Low) to help prioritize link placement

## Managing Links

### Adding a Single Link

1. Click the **"Add Link"** button in the top right
2. Fill in the link details:
   - **Source Page**: Enter the page path (must start with `/`)
   - **Target URL**: Enter the complete URL (must include protocol like `https://`)
   - **Anchor Texts**: Add at least one anchor text, click "Add Another Anchor Text" for more variations
   - **Priority**: Select High, Medium, or Low
3. Click **"Add Link"** to save

**Example:**
```
Source Page: /blog/content-marketing-guide
Target URL: https://yoursite.com/seo-services
Anchor Texts: 
  - "SEO services"
  - "our SEO offerings"
  - "professional SEO help"
Priority: High
```

### Editing an Existing Link

1. Find the link in your list
2. Click the **Edit** icon (pencil) in the Actions column
3. Modify any fields as needed
4. Click **"Save Changes"**

### Deleting a Link

1. Find the link you want to remove
2. Click the **Delete** icon (trash can) in the Actions column
3. Click again to confirm deletion (the button turns red)
4. The link will be permanently removed

## Bulk Import via CSV

For efficient setup of multiple links, use the CSV import feature.

### CSV Format Requirements

Your CSV file must include these columns in order:

1. **source_page** - The page path (required, must start with `/`)
2. **target_url** - The destination URL (required, must include protocol)
3. **anchor_texts** - Pipe-separated list of anchor text options (required, at least one)
4. **priority** - Priority level: `high`, `medium`, or `low` (required)

### CSV Template

```csv
source_page,target_url,anchor_texts,priority
/blog/seo-basics,https://example.com/advanced-seo,"SEO guide|advanced SEO|learn more about SEO",high
/blog/content-tips,/services/content-marketing,"content marketing services|our services|get help",medium
/blog/social-media,https://example.com/social-tools,"social media tools|SM tools|check our tools",low
```

### Importing Links from CSV

1. Click the **"Import CSV"** button
2. Review the format requirements shown in the modal
3. Click **"Choose File"** and select your CSV file
4. Optionally uncheck **"Skip duplicate links"** if you want to attempt importing existing links
5. Click **"Import Links"**
6. Review the import results:
   - **Successfully imported**: Number of new links added
   - **Skipped (duplicates)**: Links that already exist (if skip duplicates enabled)
   - **Failed**: Links with validation errors

### CSV Import Tips

- **Use UTF-8 encoding** for special characters
- **Maximum file size**: 5MB
- **Anchor text separator**: Use the pipe character `|` to separate multiple anchor texts
- **Duplicate detection**: Based on source_page + target_url combination
- **Error handling**: Failed rows will be listed with specific error messages

## Search and Filtering

### Search Functionality

Use the search box to filter links by:
- Source page path
- Target URL
- Any part of the text in these fields

### Priority Filtering

Use the priority dropdown to show only:
- All priorities (default)
- High priority links
- Medium priority links
- Low priority links

## Best Practices

### Anchor Text Strategy

1. **Variety is Key**: Use 3-5 different anchor text variations per link to avoid over-optimization
2. **Natural Language**: Write anchor texts that flow naturally in sentences
3. **Descriptive**: Make anchor texts relevant to the target content
4. **Avoid Generic**: Instead of "click here", use descriptive phrases like "SEO best practices"

**Good Example:**
```
- "comprehensive SEO guide"
- "learn advanced SEO techniques"
- "our SEO optimization strategies"
```

**Avoid:**
```
- "click here"
- "read more"
- "link"
```

### Priority Guidelines

**High Priority** - Use for:
- Internal links to your most important pages
- Money pages (services, products)
- Cornerstone content
- Time-sensitive opportunities

**Medium Priority** - Use for:
- Supporting content pages
- Category or tag pages
- Related blog posts
- General resource links

**Low Priority** - Use for:
- Footer links
- Sidebar references
- Archive links
- Nice-to-have suggestions

### Source Page Organization

- Use consistent URL patterns (e.g., `/blog/post-title`)
- Group related pages with similar paths
- Include variations for both draft and published URLs if needed
- Consider including both `/` and `/index` versions if your CMS requires it

### Link Library Maintenance

1. **Regular Review**: Audit your links monthly to remove outdated opportunities
2. **Update Dead Links**: Check target URLs periodically and update broken links
3. **Refine Priorities**: Adjust priorities based on content performance
4. **Expand Anchor Texts**: Add new variations as you discover natural phrasings
5. **Organize by Campaign**: Consider using consistent source page prefixes for different campaigns

## Statistics Overview

The Link Library page displays helpful statistics:

- **Total Links**: Complete count of all link opportunities in your library
- **High Priority**: Number of high-priority linking opportunities
- **Medium Priority**: Number of medium-priority linking opportunities
- **Low Priority**: Number of low-priority linking opportunities

Use these stats to:
- Monitor your link library growth
- Balance your priority distribution
- Identify if you need more high-priority opportunities

## API Reference

For developers integrating with the Link Library programmatically:

### Endpoints

**List Links**
```
GET /api/v1/projects/{project_id}/internal-links
Query Parameters:
  - skip: int (pagination offset, default: 0)
  - limit: int (page size, default: 100, max: 1000)
  - priority: high|medium|low (filter by priority)
  - search: string (search source_page and target_url)
```

**Create Link**
```
POST /api/v1/projects/{project_id}/internal-links
Body: {
  "source_page": "/blog/post-title",
  "target_url": "https://example.com/page",
  "anchor_texts": ["anchor 1", "anchor 2"],
  "priority": "high"
}
```

**Get Link**
```
GET /api/v1/projects/{project_id}/internal-links/{link_id}
```

**Update Link**
```
PUT /api/v1/projects/{project_id}/internal-links/{link_id}
Body: {
  "source_page": "/blog/updated-title",
  "target_url": "https://example.com/new-page",
  "anchor_texts": ["new anchor"],
  "priority": "medium"
}
```

**Delete Link**
```
DELETE /api/v1/projects/{project_id}/internal-links/{link_id}
```

**Import CSV**
```
POST /api/v1/projects/{project_id}/internal-links/import-csv
Content-Type: multipart/form-data
Body:
  - file: CSV file
  - skip_duplicates: boolean (default: true)

Response: {
  "success_count": int,
  "skipped_count": int,
  "failed_count": int,
  "errors": [
    {
      "row": int,
      "source_page": string,
      "target_url": string,
      "error": string
    }
  ]
}
```

### Response Models

**Link Object**
```json
{
  "id": "string",
  "project_id": "string",
  "source_page": "/blog/post",
  "target_url": "https://example.com/page",
  "anchor_texts": ["text 1", "text 2"],
  "priority": "high",
  "created_at": "2025-10-13T10:00:00Z",
  "updated_at": "2025-10-13T10:00:00Z"
}
```

**List Response**
```json
{
  "items": [/* Link objects */],
  "total": 150,
  "skip": 0,
  "limit": 100
}
```

## Troubleshooting

### Common Issues

**"Link already exists" error**
- A link with the same source_page and target_url combination already exists
- Edit the existing link or use a different source_page

**CSV import fails**
- Check file format matches the template exactly
- Ensure all required fields are present
- Verify URLs include protocol (http:// or https://)
- Check source pages start with forward slash (/)

**Links not appearing in search**
- Try clearing filters
- Check spelling in search query
- Verify you're on the correct project

**Can't delete a link**
- Click the delete button twice (once to enable, once to confirm)
- Ensure you have proper permissions for the project

## Next Steps

Once your Link Library is populated:

1. **Start Content Generation**: When creating new blog posts, reference your link library to incorporate strategic links
2. **Monitor Performance**: Track which links get used most frequently
3. **Expand Coverage**: Continuously add new linking opportunities as you create more content
4. **Integrate with Workflow**: Make link library management part of your content planning process

---

For additional help or feature requests, please contact support or visit our documentation site.
