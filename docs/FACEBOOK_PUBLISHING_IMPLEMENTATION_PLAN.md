# Facebook Publishing Implementation Plan

## Current State Analysis

### ✅ What We Have

1. **Facebook OAuth Connection** - COMPLETE
   - `FacebookService` class with full OAuth implementation
   - Users can connect Facebook Pages (not just profiles)
   - Long-lived token exchange (60-day tokens)
   - Multiple pages can be connected per user
   - Located: `backend/app/services/facebook_service.py`

2. **Facebook Page Management** - COMPLETE
   - `get_user_pages()` - List all pages user manages
   - `get_page_info()` - Get detailed page information
   - `handle_oauth_callback()` - Complete OAuth flow and save all pages
   - Profile images fetched and stored

3. **Facebook Publishing Methods** - COMPLETE (But NOT Used)
   - `publish_post()` - Text/link posts (immediate or scheduled)
   - `publish_photo()` - Image posts with captions
   - `delete_post()` - Remove published posts
   - `get_post_engagement()` - Fetch likes, comments, shares

4. **API Endpoint** - EXISTS but NOT IMPLEMENTED
   - `POST /api/v1/social/publish` endpoint exists
   - **Line 1161-1169**: Hardcoded response "Facebook publishing not yet implemented"
   - Immediately returns failure for Facebook accounts

### ❌ What's Missing

1. **Facebook Publishing Logic in API Endpoint**
   - The `/publish` endpoint has a stub for Facebook (line 1161)
   - Need to call `FacebookService.publish_post()` instead of returning error

2. **Facebook Service Integration**
   - `get_facebook_service()` dependency not instantiated in publish endpoint
   - Only LinkedIn service is currently created (line 1114)

3. **Facebook-Specific Data Mapping**
   - Need to map request data to Facebook API format
   - Facebook uses `page_id` and `page_access_token`
   - LinkedIn uses `author_urn` - Facebook needs different field mapping

## Implementation Comparison

### LinkedIn Flow (WORKING)
```python
# Line 1130-1158
if platform == "linkedin":
    access_token = oauth_service.decrypt_token(account["encrypted_access_token"])
    author_urn = account.get("author_urn")

    publish_result = await linkedin_service.publish_ugc_post(
        access_token=access_token,
        author_urn=author_urn,
        text=data.content,
        link_url=data.link_url,
        # ...
    )

    await increment_quota(str(user["_id"]), "posts", db)
    # Return success result
```

### Facebook Flow (NEEDED)
```python
# What needs to be added at line 1161
elif platform == "facebook":
    # Get Facebook service
    facebook_service = get_facebook_service(oauth_service)

    # Get decrypted page access token
    page_access_token = oauth_service.decrypt_token(account["encrypted_access_token"])
    page_id = account.get("account_id")  # From account_data.id

    if not page_id:
        raise ValueError("Account missing page_id")

    # Publish via Facebook service
    publish_result = await facebook_service.publish_post(
        page_id=page_id,
        page_access_token=page_access_token,
        message=data.content,
        link=data.link_url,
        # Note: scheduled_publish_time is optional for now
    )

    # Increment quota for successful publish
    await increment_quota(str(user["_id"]), "posts", db)

    # Return success result
    results.append(PublishResult(
        account_id=account_id_str,
        platform=platform,
        account_name=account_name,
        success=True,
        platform_post_id=publish_result["id"],
        post_url=publish_result["post_url"],
    ))
    success_count += 1
```

## Data Model Analysis

### ConnectedAccount Schema (Facebook)
```python
{
    "_id": ObjectId("..."),
    "user_id": ObjectId("..."),
    "platform": "facebook",
    "encrypted_access_token": "...",  # Encrypted page access token
    "token_expires_at": datetime,
    "account_name": "Page Name",
    "account_id": "123456789",  # Facebook Page ID
    "account_type": "page",
    "profile_image_url": "https://...",
    "scopes": ["pages_manage_posts", "pages_read_engagement"],
    "status": "active",
    "created_at": datetime,
    "updated_at": datetime
}
```

**Key Fields for Publishing:**
- `account_id` → `page_id` for Facebook API
- `encrypted_access_token` → Page access token (already page-specific, not user token)

### ConnectedAccount Schema (LinkedIn)
```python
{
    "_id": ObjectId("..."),
    "user_id": ObjectId("..."),
    "platform": "linkedin",
    "encrypted_access_token": "...",
    "author_urn": "urn:li:person:...",  # LinkedIn URN
    # ...
}
```

**Key Difference:**
- LinkedIn stores `author_urn` separately
- Facebook stores `account_id` (page ID) in same field

## Implementation Plan

### Step 1: Add Facebook Service Dependency
**Location:** `backend/app/api/v1/social.py` line ~1114

**Current:**
```python
# Get LinkedIn service
linkedin_service = get_linkedin_service(oauth_service)
```

**Add:**
```python
# Get LinkedIn and Facebook services
linkedin_service = get_linkedin_service(oauth_service)
facebook_service = get_facebook_service(oauth_service)
```

### Step 2: Replace Facebook Stub
**Location:** `backend/app/api/v1/social.py` lines 1161-1169

**Replace:**
```python
elif platform == "facebook":
    # Facebook publishing not yet implemented
    results.append(PublishResult(...))
    failure_count += 1
```

**With:**
```python
elif platform == "facebook":
    try:
        # Get decrypted page access token
        page_access_token = oauth_service.decrypt_token(account["encrypted_access_token"])
        page_id = account.get("account_id")

        if not page_id:
            raise ValueError("Account missing page_id")

        # Publish via Facebook service
        publish_result = await facebook_service.publish_post(
            page_id=page_id,
            page_access_token=page_access_token,
            message=data.content,
            link=data.link_url,
        )

        # Increment quota for successful publish
        await increment_quota(str(user["_id"]), "posts", db)

        results.append(PublishResult(
            account_id=account_id_str,
            platform=platform,
            account_name=account_name,
            success=True,
            platform_post_id=publish_result["id"],
            post_url=publish_result.get("post_url"),
        ))
        success_count += 1
        logger.info(f"Published to Facebook page {account_id_str}: {publish_result['id']}")

    except FacebookAPIError as e:
        logger.error(f"Facebook API error for account {account_id_str}: {e}")
        results.append(PublishResult(
            account_id=account_id_str,
            platform=platform,
            account_name=account_name,
            success=False,
            error_message=f"Facebook error: {str(e)}"
        ))
        failure_count += 1
```

### Step 3: Test Cases

**Before Testing:**
1. ✅ Verify Facebook OAuth works (already tested)
2. ✅ Verify Facebook page is connected in UI
3. ✅ Check `social_accounts` collection has `account_id` field

**Test Scenarios:**
1. **Publish Text-Only Post**
   - Content: "Test post from Serelo"
   - Expected: Post appears on Facebook Page

2. **Publish Post with Link**
   - Content: "Check out our new feature!"
   - Link: "https://serelo.artemisinnovations.co.za"
   - Expected: Link preview appears on Facebook

3. **Multiple Accounts**
   - Select 2+ Facebook pages
   - Expected: Post appears on all selected pages

4. **Error Handling**
   - Disconnect Facebook page, try to publish
   - Expected: Clear error message about expired/invalid token

5. **Quota Enforcement**
   - Publish multiple times to reach quota
   - Expected: 429 error when quota exceeded

## Risk Assessment

### Low Risk ✅
- Facebook service already exists and tested
- OAuth flow working (users can connect pages)
- Data model supports Facebook (account_id field exists)
- Similar pattern to LinkedIn (proven to work)

### Medium Risk ⚠️
- Token expiration edge cases
  - Mitigation: FacebookService already has token validation
  - Long-lived tokens are 60 days (auto-refresh in place)

### No Breaking Changes 🛡️
- Adding Facebook publishing doesn't affect LinkedIn
- OAuth connection flow unchanged
- API endpoint already exists
- Frontend already sends requests to `/publish` endpoint

## Frontend Impact

### No Changes Required ✅
The frontend already:
- Lists Facebook connected accounts
- Includes Facebook accounts in publisher modal
- Sends requests to `/publish` endpoint
- Handles success/failure results per account

**Current Flow:**
1. User opens PublisherModal
2. Selects content + Facebook page(s)
3. Clicks "Publish Now"
4. Frontend calls `POST /api/v1/social/publish`
5. Currently receives: `{success: false, error_message: "Facebook publishing not yet implemented"}`
6. **After fix**: Will receive `{success: true, platform_post_id: "...", post_url: "..."}`

## Timeline Estimate

- **Code Changes:** 30 minutes
- **Testing:** 1 hour
- **Edge Cases:** 30 minutes
- **Total:** ~2 hours

## Checklist

### Implementation
- [ ] Import `get_facebook_service` at top of `social.py`
- [ ] Instantiate `facebook_service` before publish loop
- [ ] Replace Facebook stub with actual publishing logic
- [ ] Add Facebook-specific error handling (`FacebookAPIError`)
- [ ] Test with single Facebook page
- [ ] Test with multiple Facebook pages
- [ ] Test with mixed LinkedIn + Facebook accounts
- [ ] Test quota enforcement

### Validation
- [ ] Check Facebook page after publish (post visible?)
- [ ] Verify post URL is correct
- [ ] Check post ID is returned
- [ ] Verify quota increments correctly
- [ ] Test token expiration scenario
- [ ] Test invalid page ID error handling

### Documentation
- [ ] Update `SOCIAL_PUBLISHING_PROGRESS.md`
- [ ] Mark Facebook publishing as COMPLETE
- [ ] Add example curl request to docs
- [ ] Update frontend documentation if needed

## Next Steps After Facebook

Once Facebook publishing works:

1. **Photo Support** (Optional Enhancement)
   - Add `image_url` handling for Facebook
   - Use `facebook_service.publish_photo()` instead of `publish_post()`

2. **Scheduled Publishing** (Future Feature)
   - Already supported in `FacebookService.publish_post()`
   - Need to add `scheduled_publish_time` parameter mapping

3. **Post Analytics** (Future Feature)
   - Use `facebook_service.get_post_engagement()`
   - Fetch likes, comments, shares after publishing

4. **Post Management** (Future Feature)
   - Use `facebook_service.delete_post()` to remove posts
   - Edit/update posts (if Facebook API supports)

## Conclusion

**The implementation is straightforward:**
- 95% of code already exists
- Only missing: 20 lines in the publish endpoint
- Same pattern as LinkedIn (already working)
- No breaking changes to other features
- Low risk, high impact feature completion

**User Benefit:**
- Can publish to Facebook Pages (personal and business)
- Same workflow as LinkedIn
- Multi-platform publishing in one click
