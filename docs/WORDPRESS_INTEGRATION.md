# WordPress Integration

**Direct publishing to your WordPress sites from Serelo**

## Overview

Serelo's WordPress integration allows you to publish content directly to your WordPress sites without copy/paste. Perfect for agencies managing multiple client sites or publishers maintaining their own WordPress blogs.

### Key Features

- ✅ **Direct Publishing**: Publish to WordPress with one click
- ✅ **Draft or Publish**: Choose draft (for review) or publish immediately
- ✅ **Categories & Tags**: Assign WordPress categories and tags
- ✅ **SEO Metadata**: Automatically sync meta titles and descriptions (Yoast SEO compatible)
- ✅ **Multiple Sites**: Connect unlimited WordPress sites
- ✅ **Organization Support**: Share WordPress connections across your team
- ✅ **Update Existing**: Update previously published posts
- ✅ **Secure**: Uses WordPress Application Passwords (OAuth-quality security)

## Requirements

- **WordPress Version**: 5.6 or higher (Application Passwords feature)
- **User Role**: Editor or Administrator on the WordPress site
- **Serelo Plan**: Available on all paid plans (Pro, Business, Enterprise)

## Setup Guide

### Step 1: Create an Application Password in WordPress

Application Passwords were introduced in WordPress 5.6 and provide secure, revocable access without exposing your main WordPress password.

1. **Log in to your WordPress admin dashboard**
   - Go to `https://yoursite.com/wp-admin`

2. **Navigate to your profile**
   - Click **Users** → **Profile** in the admin menu
   - Or go directly to `https://yoursite.com/wp-admin/profile.php`

3. **Find Application Passwords section**
   - Scroll down to the bottom of the page
   - You'll see a section titled **"Application Passwords"**

4. **Create a new Application Password**
   - In the "New Application Password Name" field, enter: `Serelo`
   - Click **"Add New Application Password"**

5. **Copy the password**
   - ⚠️ **IMPORTANT**: The password is shown **only once**
   - Copy the password (format: `xxxx xxxx xxxx xxxx xxxx xxxx`)
   - Store it securely - you'll need it for Serelo

**Example:**
```
New Application Password: abcd efgh ijkl mnop qrst uvwx
```

### Step 2: Connect WordPress in Serelo

1. **Go to WordPress Connections**
   - In Serelo, navigate to **Settings** → **WordPress Connections**
   - Or visit: `https://app.serelo.com/wordpress-connections`

2. **Click "Add Connection"**
   - Click the **"Add Connection"** button

3. **Fill in the connection form**
   - **WordPress Site URL**: `https://yoursite.com` (no trailing slash)
   - **Site Name**: (Optional) Friendly name like "My Blog" or "Client XYZ"
   - **Username**: Your WordPress admin/editor username
   - **Application Password**: Paste the password from Step 1

4. **Test the connection**
   - Click **"Connect"**
   - Serelo will test the connection and validate credentials
   - If successful, you'll see: ✅ "Successfully connected to WordPress!"

5. **Connection is ready**
   - Your WordPress site is now connected and ready for publishing

### Step 3: Publish Content to WordPress

1. **Open a post in Serelo**
   - Go to any generated post in Serelo

2. **Click "WordPress" button**
   - In the post toolbar, click the **"WordPress"** button (🌐 icon)

3. **Configure publish settings**
   - **WordPress Site**: Select your connected site
   - **Publish Status**:
     - **Save as Draft**: Post saved as draft in WordPress (not visible to public)
     - **Publish Immediately**: Post published and visible on your site
   - **Categories**: (Optional) Select WordPress categories
   - **Tags**: (Optional) Select WordPress tags
   - **Update existing**: Check if you want to update a previously published post

4. **Publish**
   - Click **"Publish Now"** or **"Save as Draft"**
   - Serelo publishes your content to WordPress
   - You'll see: ✅ "Published to WordPress successfully!"
   - Click **"View on WordPress"** to see your published post

## Features in Detail

### Draft vs. Publish

**Draft Status** (Recommended for first-time publishing):
- Post created in WordPress but **not visible** to public
- Perfect for reviewing formatting and layout in WordPress
- You can preview in WordPress admin before publishing
- Publish manually in WordPress when ready

**Publish Status**:
- Post **immediately visible** on your WordPress site
- Ideal for time-sensitive content or automated workflows
- Post appears in RSS feeds, search engines, etc.

### Categories and Tags

Serelo fetches your WordPress categories and tags automatically:

- **Categories**: Organize content hierarchically (e.g., "Technology" → "AI")
- **Tags**: Add descriptive keywords (e.g., "machine learning", "tutorial")
- Select multiple categories and tags
- Categories/tags are created in WordPress, not Serelo

**Pro Tip**: Keep your WordPress categories organized - Serelo shows up to 100 categories and tags.

### SEO Metadata

If you use **Yoast SEO** or **Rank Math**, Serelo automatically syncs:

- **Meta Title**: `_yoast_wpseo_title` or `rank_math_title`
- **Meta Description**: `_yoast_wpseo_metadesc` or `rank_math_description`
- **Focus Keyword**: `_yoast_wpseo_focuskw`

Your SEO work in Serelo carries over to WordPress seamlessly.

### Updating Posts

When you republish to the same WordPress site:

1. Check **"Update if previously published to this site"**
2. Serelo finds the existing WordPress post
3. Post content, title, categories, and tags are updated
4. WordPress post ID and URL remain the same
5. Perfect for iterative content improvement

### Organization Connections

**For Agencies and Teams**:

Organization owners can create **organization-wide connections**:

1. Connect a client's WordPress site
2. All team members can publish to it
3. Centralized credential management
4. Audit trail of who published what

**Setup**:
- When creating a connection, select your organization from the dropdown
- Only organization owners can add/delete organization connections
- All members can use organization connections to publish

## Troubleshooting

### Connection Test Failed

**Error**: "Invalid credentials" or "Authentication failed"

**Solutions**:
1. **Verify Application Password**
   - Copy/paste carefully (no extra spaces)
   - Format: `xxxx xxxx xxxx xxxx xxxx xxxx` (spaces are OK)
   - WordPress shows password only once - regenerate if lost

2. **Check WordPress version**
   - Must be WordPress 5.6 or higher
   - Run `wp --version` in terminal or check **Dashboard** → **Updates**

3. **Verify user role**
   - User must be **Editor** or **Administrator**
   - Check in **Users** → **All Users**

4. **Check site URL**
   - Must start with `http://` or `https://`
   - No trailing slash: ✅ `https://example.com` ❌ `https://example.com/`
   - Use the main site URL, not `/wp-admin`

5. **XML-RPC might be disabled**
   - Application Passwords require REST API access
   - Check with your hosting provider
   - Test endpoint: `https://yoursite.com/wp-json/wp/v2/users/me`

### Publishing Failed

**Error**: "Failed to publish to WordPress"

**Solutions**:
1. **Test connection first**
   - Go to **WordPress Connections**
   - Click **"Test Connection"**
   - Fix any connection issues before publishing

2. **Verify user permissions**
   - User must have `publish_posts` capability
   - Typically **Editor** or **Administrator** roles

3. **Check WordPress post limits**
   - Some hosts limit API requests
   - Try publishing smaller content first

4. **Review WordPress error logs**
   - Check WordPress **Debug Log** if enabled
   - `wp-content/debug.log`

### Categories/Tags Not Loading

**Error**: "Failed to load WordPress site information"

**Solutions**:
1. **Connection must be active**
   - Status must show ✅ **Connected**
   - Test connection if showing ❌ **Error**

2. **Check REST API access**
   - Visit: `https://yoursite.com/wp-json/wp/v2/categories`
   - Should return JSON list of categories
   - If blocked, contact hosting provider

3. **Too many categories/tags**
   - Serelo loads up to 100 categories and 100 tags
   - Consider consolidating unused categories in WordPress

## Security Best Practices

### Application Passwords are Secure

- ✅ **Separate from main password**: Application passwords don't expose your main WordPress password
- ✅ **Revocable**: Delete an application password anytime in WordPress profile
- ✅ **Limited scope**: Can be restricted to specific capabilities (future feature)
- ✅ **Audit trail**: WordPress logs application password usage

### Recommended Practices

1. **Use descriptive names**
   - Name: `Serelo - Production` or `Serelo - John Doe`
   - Helps track which password is for what

2. **Revoke unused passwords**
   - Delete old application passwords in WordPress profile
   - Especially when offboarding team members

3. **Regular rotation**
   - Regenerate application passwords every 90 days
   - Update in Serelo connections

4. **Monitor WordPress activity**
   - Use plugins like **WP Activity Log**
   - Track content changes and API access

5. **Limit user roles**
   - Only give **Editor** role to Serelo connections
   - **Administrator** has too many privileges for automation

## API Reference

For developers building on Serelo's WordPress integration:

### Endpoints

**Create Connection**
```http
POST /api/v1/wordpress/connections
Content-Type: application/json

{
  "site_url": "https://example.com",
  "site_name": "My Blog",
  "username": "admin",
  "application_password": "xxxx xxxx xxxx xxxx xxxx xxxx",
  "organization_id": "optional_org_id"
}
```

**List Connections**
```http
GET /api/v1/wordpress/connections?organization_id=optional_org_id
```

**Test Connection**
```http
POST /api/v1/wordpress/connections/{connection_id}/test
```

**Get Site Info** (categories and tags)
```http
GET /api/v1/wordpress/connections/{connection_id}/site-info
```

**Publish Post**
```http
POST /api/v1/wordpress/posts/{post_id}/publish
Content-Type: application/json

{
  "connection_id": "connection_id",
  "status": "draft" | "publish",
  "categories": [1, 2, 3],
  "tags": [10, 11, 12],
  "update_existing": false
}
```

**Delete Connection**
```http
DELETE /api/v1/wordpress/connections/{connection_id}
```

### WordPress REST API Endpoints Used

Serelo uses these WordPress REST API v2 endpoints:

- `GET /wp-json/wp/v2/users/me` - Test connection and get user info
- `GET /wp-json/wp/v2/categories` - Fetch categories
- `GET /wp-json/wp/v2/tags` - Fetch tags
- `POST /wp-json/wp/v2/posts` - Create new post
- `POST /wp-json/wp/v2/posts/{id}` - Update existing post
- `POST /wp-json/wp/v2/media` - Upload media (featured images)

## Use Cases

### Agency Publishing Client Content

**Scenario**: Marketing agency managing 20 client WordPress sites

1. **Setup**: Add all 20 client sites as organization connections
2. **Workflow**:
   - Generate content in Serelo
   - Each team member publishes to their assigned clients
   - Clients review drafts in WordPress
   - Clients publish when approved
3. **Benefits**:
   - No copy/paste errors
   - Consistent formatting
   - Audit trail of publications
   - SEO metadata preserved

### Publisher with Multiple Blogs

**Scenario**: Content creator maintaining 3 WordPress blogs

1. **Setup**: Connect all 3 blogs to Serelo
2. **Workflow**:
   - Write once in Serelo
   - Publish to all 3 blogs with different categories
   - Update posts across all blogs when editing
3. **Benefits**:
   - Cross-posting made easy
   - Consistent content quality
   - Centralized content hub

### Developer Building Automation

**Scenario**: Developer building a content pipeline

1. **Setup**: Use Serelo API to generate content
2. **Workflow**:
   - Generate via API: `POST /api/v1/jobs`
   - Wait for completion
   - Auto-publish via WordPress API
3. **Benefits**:
   - Fully automated content pipeline
   - No manual intervention
   - Scalable to hundreds of sites

## Roadmap

Planned WordPress integration enhancements:

- 🚀 **Media Upload**: Automatically upload featured images from Serelo
- 🚀 **Custom Fields**: Support for Advanced Custom Fields (ACF)
- 🚀 **Post Scheduling**: Schedule WordPress publish date/time
- 🚀 **WooCommerce**: Publish product descriptions
- 🚀 **Gutenberg Blocks**: Rich formatting with WordPress blocks
- 🚀 **Bulk Publishing**: Publish multiple posts at once
- 🚀 **Auto-sync**: Keep Serelo and WordPress posts in sync

## Support

Need help with WordPress integration?

- **Documentation**: [https://docs.serelo.com/wordpress](https://docs.serelo.com/wordpress)
- **Support Email**: support@artemisinnovations.co.za
- **Live Chat**: Available in-app (Business and Enterprise plans)

---

**Built with ❤️ by Serelo**
*Empowering content creators to publish everywhere, instantly.*
