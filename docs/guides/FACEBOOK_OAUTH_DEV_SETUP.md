# Facebook OAuth Development Setup

## Current Status

✅ **Fixed**: Facebook OAuth connection now works in development mode
⚠️ **Limitation**: Cannot publish posts yet (requires App Review)

## What Changed

### OAuth Scopes Updated

**File**: `backend/app/services/oauth_service.py`

```python
# Before (Requires App Review ❌)
"scopes": ["pages_manage_posts", "pages_read_engagement", "public_profile"]

# After (Works in Development ✅)
"scopes": ["public_profile", "email"]
```

### Why This Was Needed

Facebook has two permission types:

1. **Basic Permissions** (No Review Required):
   - `public_profile`
   - `email`
   - Available immediately in development mode
   - ✅ Works for testing OAuth flow

2. **Advanced Permissions** (Requires Review):
   - `pages_manage_posts` - Required to publish posts
   - `pages_read_engagement` - Required to read page insights
   - ❌ Requires Facebook App Review (2-4 weeks process)
   - ❌ Requires privacy policy, terms of service
   - ❌ Requires demo video showing app usage

## Testing the Calendar Without Publishing

You have **two options** for testing the calendar features:

### Option 1: Use Mock Data (Recommended)

Run the mock data script to create test scheduled posts:

```bash
# From the backend directory
cd backend
python create_mock_scheduled_posts.py
```

This will:
- Create 20 mock scheduled posts over the next 30 days
- Include posts with different statuses (scheduled, published, failed)
- Create mock LinkedIn and Facebook accounts
- Allow you to test all calendar features

### Option 2: Connect LinkedIn Instead

LinkedIn's OAuth doesn't require app review for publishing:

1. Go to https://www.linkedin.com/developers/apps
2. Create a new app
3. Add redirect URL: `http://localhost:8000/api/v1/social/auth/linkedin/callback`
4. Copy Client ID and Client Secret to `.env`:
   ```bash
   LINKEDIN_CLIENT_ID=your-client-id
   LINKEDIN_CLIENT_SECRET=your-client-secret
   ```
5. Restart containers: `docker-compose restart`
6. Connect LinkedIn in the app
7. Create and schedule real posts

## Getting Facebook Publishing Approved

To actually publish to Facebook, you need to submit your app for review:

### Prerequisites

1. **Privacy Policy URL**
   - Must be publicly accessible
   - Must explain what data you collect and how you use it
   - Example: https://yourapp.com/privacy

2. **Terms of Service URL**
   - Must be publicly accessible
   - Must explain user rights and responsibilities
   - Example: https://yourapp.com/terms

3. **App Icon**
   - 1024x1024 pixels
   - PNG or JPG format

4. **Demo Video**
   - Show how your app uses `pages_manage_posts`
   - Show how your app uses `pages_read_engagement`
   - Upload to YouTube (unlisted is fine)

### App Review Submission

1. Go to https://developers.facebook.com/apps/
2. Select your app
3. Go to **App Review** → **Permissions and Features**
4. Request:
   - `pages_manage_posts`
   - `pages_read_engagement`
5. Fill out the form:
   - Explain how you use each permission
   - Provide privacy policy URL
   - Provide terms of service URL
   - Upload demo video
6. Submit for review
7. Wait 2-4 weeks for approval

### After Approval

Once approved, update the scopes:

```python
# backend/app/services/oauth_service.py
FACEBOOK = {
    "scopes": ["pages_manage_posts", "pages_read_engagement", "public_profile", "email"],
    # ... rest of config
}
```

## Current Capabilities

### ✅ What Works Now

- Facebook OAuth connection flow
- Account selection and storage
- Calendar UI with all features:
  - Month/Week/Day views
  - Post detail modal
  - Platform filtering
  - Multi-post day badges
  - Empty states
- Mock data for testing
- LinkedIn publishing (if configured)

### ❌ What Doesn't Work Yet

- Publishing to Facebook (requires App Review)
- Reading Facebook page insights (requires App Review)

## Next Steps

1. **Test with Mock Data**:
   ```bash
   cd backend
   python create_mock_scheduled_posts.py
   ```

2. **View Calendar**:
   - Go to http://localhost:3000/calendar
   - Click "Refresh" to load posts
   - Test all interactive features

3. **Test Scheduling Flow**:
   - Go to any post detail page
   - Click "Publish"
   - Select mock accounts
   - Choose "Schedule for Later"
   - Select date/time
   - Click "Schedule Post"
   - View in calendar

4. **Optional - LinkedIn Setup**:
   - Follow Option 2 above for real publishing tests

5. **Future - Facebook App Review**:
   - When ready for production, follow the App Review process
   - Update scopes after approval
   - Enable Facebook publishing

## Troubleshooting

### "Invalid Scopes" Error Still Appears

If you still see the scopes error:

1. Make sure containers are restarted:
   ```bash
   docker restart serelo_api
   ```

2. Check the logs:
   ```bash
   docker logs serelo_api --tail 50
   ```

3. Verify the code change was applied:
   ```bash
   docker exec serelo_api cat /app/app/services/oauth_service.py | grep -A 5 "FACEBOOK ="
   ```

### Mock Data Script Issues

If the script fails:

1. Make sure MongoDB is running:
   ```bash
   docker ps | grep mongodb
   ```

2. Check your user ID is correct:
   ```bash
   # In MongoDB shell or Compass
   db.users.findOne({email: "your-email@example.com"})
   ```

3. Set environment variables if needed:
   ```bash
   set MONGODB_URL=mongodb://localhost:27017
   set MONGODB_DB_NAME=serelo_db
   python create_mock_scheduled_posts.py
   ```

## Resources

- [Facebook App Review Documentation](https://developers.facebook.com/docs/app-review)
- [Facebook Login Permissions Reference](https://developers.facebook.com/docs/permissions/reference)
- [LinkedIn OAuth Documentation](https://learn.microsoft.com/en-us/linkedin/shared/authentication/authentication)
- [Serelo Calendar Roadmap](docs/plans/SOCIAL_CALENDAR_ROADMAP.md)
