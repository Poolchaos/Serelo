# Troubleshooting Common Issues

**Last Updated:** October 25, 2025

Run into a problem? This guide covers solutions to the most common issues users face with Serelo.

---

## Getting Started Issues

### Problem: Can't create an account

**Error:** "Email already exists"
- **Cause:** Account with this email already created
- **Solution:** Try logging in instead, or use password reset

**Error:** "Invalid email format"
- **Cause:** Email address contains errors
- **Solution:** Check for typos, ensure format: user@domain.com

**Error:** "Weak password"
- **Cause:** Password doesn't meet requirements
- **Requirements:**
  - Minimum 8 characters
  - At least one uppercase letter
  - At least one number
  - At least one special character
- **Solution:** Create stronger password

**reCAPTCHA issues:**
- **Cause:** Bot detection triggered
- **Solution:**
  - Complete reCAPTCHA challenge
  - Disable VPN if active
  - Try different browser
  - Clear cookies and cache

### Problem: Can't log in

**Error:** "Invalid credentials"
- **Cause:** Wrong email or password
- **Solutions:**
  1. Verify email address (check for typos)
  2. Try password reset
  3. Check if caps lock is on
  4. Ensure correct account (work vs personal email)

**Error:** "Account locked"
- **Cause:** Multiple failed login attempts
- **Solution:** Wait 15 minutes, then retry, or contact support

**No error, just won't log in:**
- Check browser console for errors (F12)
- Disable browser extensions
- Try incognito/private mode
- Clear cookies for serelo.com
- Try different browser

---

## Project Issues

### Problem: Can't create project

**Error:** "Project name too long"
- **Cause:** Name exceeds 200 characters
- **Solution:** Shorten project name to 200 chars or less

**Error:** "Description too long"
- **Cause:** Description exceeds 1,000 characters
- **Solution:** Reduce description to 1,000 chars or less

**Project creation hangs:**
- **Solutions:**
  1. Refresh page
  2. Check internet connection
  3. Try again
  4. Clear browser cache

### Problem: Can't find my project

**Possible Causes:**

**Deleted accidentally:**
- Check if you or team member deleted it
- No recovery available (permanent deletion)
- Recreate if needed

**Wrong account:**
- Verify you're logged into correct account
- Check work email vs personal email

**Browser/device issue:**
- Clear cache and refresh
- Try different browser
- Check on mobile vs desktop

**Not created successfully:**
- Check project list carefully
- Sort by date created
- Search by project name

### Problem: Can't delete project

**Error:** "Project contains posts"
- **Cause:** Safety feature prevents accidental deletion
- **Solution:** Delete all posts first, then delete project, OR accept confirmation acknowledging post deletion

**Error:** "Permission denied"
- **Cause:** Account issue or bug
- **Solution:** Contact support

---

## Source File Issues

### Problem: Source file won't upload

**Error:** "File too large"
- **Cause:** File exceeds 20MB limit
- **Solutions:**
  1. Compress PDF (reduce image quality)
  2. Split into multiple documents
  3. Extract text to plain .md file
  4. Remove unnecessary images

**Error:** "Unsupported file type"
- **Cause:** File format not supported
- **Supported:** DOCX, PDF, MD (Markdown), CSV (bulk only)
- **Solution:** Convert to supported format

**Upload freezes at 99%:**
- **Cause:** Network issue or processing delay
- **Solutions:**
  1. Wait 30 seconds (might be processing)
  2. Cancel and retry
  3. Check file isn't corrupted
  4. Try smaller file first (test)

**Drag-drop not working:**
- **Solutions:**
  1. Use "Click to browse" button instead
  2. Check browser permissions
  3. Try different browser
  4. Ensure file type is supported

### Problem: Source stuck in "Parsing" status

**Normal Duration:** 5-30 seconds for most files

**Still parsing after 2 minutes:**
- **Cause:** Large file, complex formatting, or issue
- **Solutions:**
  1. Refresh page and check status
  2. If still "Parsing," wait another 5 minutes
  3. If stuck over 10 minutes, cancel and retry
  4. Try re-uploading file
  5. Simplify file (remove images, formatting)

**Returns to "Uploaded" status:**
- **Cause:** Parsing failed, retrying automatically
- **Action:** Wait for automatic retry (up to 3 attempts)

### Problem: Source parsing failed

**Error:** "Image-based PDF"
- **Cause:** PDF contains scanned images, not text
- **Solutions:**
  1. Find original document (Word, etc.)
  2. Use OCR software to convert to text
  3. Manually extract key information
  4. Create new .md file with extracted text

**Error:** "Corrupted file"
- **Cause:** File damaged or improperly formatted
- **Solutions:**
  1. Re-download original file
  2. Open in native app (Word, Acrobat)
  3. "Save As" to create fresh copy
  4. Convert to different format (DOCX → PDF or vice versa)

**Error:** "Parsing failed - generic error"
- **Cause:** Various issues (format, encoding, etc.)
- **Solutions:**
  1. Check file opens correctly in original app
  2. Remove special characters from filename
  3. Save with UTF-8 encoding
  4. Try different file format
  5. Simplify document (remove complex elements)

**PDF-specific issues:**
- Complex tables → Simplify or extract manually
- Password-protected → Remove password first
- Encrypted → Decrypt before uploading
- Form fields → Convert to static text

**DOCX-specific issues:**
- Track changes enabled → Accept all changes first
- Embedded objects → Remove or flatten
- Macros → Save as regular .docx (not .docm)

---

## Generation Issues

### Problem: Generation fails immediately

**Error:** "Topic required"
- **Cause:** Topic field empty
- **Solution:** Enter topic (1-200 characters)

**Error:** "Topic too long"
- **Cause:** Topic exceeds 200 characters
- **Solution:** Shorten topic to 200 chars or less

**Error:** "Custom instructions too long"
- **Cause:** Instructions exceed 2,000 characters
- **Solution:** Reduce to 2,000 chars, prioritize important instructions

**Error:** "Quota exceeded"
- **Cause:** Monthly quota used up
- **Solutions:**
  1. Upgrade plan for instant quota
  2. Wait for monthly reset (check dashboard)
  3. Delete failed generations if any

**Error:** "Voice not available on your plan"
- **Cause:** Using STARTER+ voice (Gen Z, Academic, etc.) on FREE plan
- **Solution:**
  - Choose FREE voice (Professional, Casual, Witty, Technical), or
  - Upgrade to STARTER+ plan

**Error:** "Already generating"
- **Cause:** Generation in progress for same topic
- **Solution:** Wait for current generation to complete (~60 seconds)

### Problem: Generation takes too long

**Normal Duration:** 45-90 seconds

**Over 2 minutes:**
- **Possible Causes:**
  - Server load (peak times)
  - Complex topic
  - Multiple sources (adds time)
  - Long custom instructions
- **Solutions:**
  1. Wait another 2-3 minutes (may still complete)
  2. Check job status page (if available)
  3. Refresh page to see if completed
  4. If over 5 minutes, likely stuck - contact support

**Optimization tips:**
- Reduce number of sources (use 2-3 max)
- Simplify custom instructions
- Shorten topic slightly
- Generate during off-peak hours

### Problem: Generated content is poor quality

**Issue:** Off-topic content
- **Cause:** Vague topic or conflicting instructions
- **Solutions:**
  - Be more specific in topic
  - Add context in custom instructions
  - Include relevant sources
  - Try regenerating with clearer brief

**Issue:** Wrong tone/voice
- **Cause:** Voice preset doesn't match content type
- **Solution:**
  - Review voice presets guide
  - Choose more appropriate voice
  - Regenerate

**Issue:** Missing key information
- **Cause:** Information not in sources or instructions
- **Solutions:**
  - Upload relevant source files
  - Add details in custom instructions
  - Specify what to include explicitly

**Issue:** Too short/long
- **Cause:** Default length not suitable
- **Solution:**
  - Use target length selector (Short/Medium/Long)
  - Specify word count in custom instructions
  - Regenerate

**Issue:** Factual errors
- **Cause:** AI knowledge limitations
- **Solutions:**
  - Upload source files with correct information
  - Verify facts after generation
  - Edit manually
  - Add fact-checking to workflow

---

## Bulk Generation Issues

### Problem: CSV won't upload

**Error:** "Invalid CSV format"
- **Cause:** File isn't proper CSV or has formatting issues
- **Solutions:**
  1. Verify first row has headers: `topic`, `voice`, `custom_instructions`
  2. Ensure comma-separated (not tab or semicolon)
  3. Save as "CSV UTF-8" from Excel
  4. Check no smart quotes or special characters
  5. Use template/example as starting point

**Error:** "Missing topic column"
- **Cause:** First column not named "topic"
- **Solution:** Ensure header row has exact name "topic" (lowercase)

**Error:** "CSV too large"
- **Cause:** Row count exceeds plan limit
- **Limits:** STARTER (100), PRO (500), BUSINESS (1,000)
- **Solutions:**
  - Split into multiple smaller CSVs
  - Upgrade plan
  - Remove excess rows

**CSV has validation errors:**
- **Check error message** - tells you exact row number
- **Common errors:**
  - Topic too long (> 200 chars) → Shorten
  - Invalid voice name → Use exact names
  - Instructions too long (> 2,000 chars) → Reduce
  - Voice not on your plan → Change voice or upgrade

### Problem: Some bulk posts failed

**Check failed posts:**
- Review error messages
- Common causes:
  - Quota ran out mid-batch
  - Invalid topic/instructions
  - Server error (rare)

**Solutions:**
1. Fix validation issues in CSV
2. Re-upload only failed rows
3. Regenerate individually with corrected settings
4. Contact support if persistent errors

### Problem: Bulk generation too slow

**Time estimates:**
- STARTER (3 concurrent): ~20 minutes per 50 posts
- PRO (10 concurrent): ~10 minutes per 100 posts
- BUSINESS (20 concurrent): ~25 minutes per 500 posts

**If slower than expected:**
- **Normal variation:** ±30% due to complexity
- **Peak times:** Slower during business hours
- **Complex topics:** Add time per post
- **Many sources:** Add 5-10 seconds per source

**Not an issue:**
- Background process - can close browser
- Check back later
- Notifications when complete (if enabled)

---

## Social Media Publishing Issues

### Problem: Can't connect Facebook

**OAuth popup blocked:**
- **Solution:** Allow popups for serelo.com in browser settings

**Error:** "Access denied"
- **Cause:** Didn't grant permissions during OAuth
- **Solution:** Retry and click "Allow" on all permissions

**Error:** "No pages found"
- **Cause:** Don't admin any Facebook Pages
- **Solution:** Create a Facebook Page first, then reconnect

**Can't find specific page:**
- **Cause:** Not an admin/editor of that page
- **Solution:** Get page admin permissions, then reconnect

### Problem: Can't connect LinkedIn

**Similar OAuth issues:**
- Allow popups
- Grant all permissions
- Ensure logged into correct LinkedIn account

**Company pages not showing:**
- Verify you're admin of company page
- Reconnect to refresh page list

### Problem: Post failed to publish

**Error:** "Token expired"
- **Cause:** OAuth connection expired (90 days typical)
- **Solution:** Reconnect account, retry publishing

**Error:** "Content policy violation"
- **Cause:** Platform flagged content
- **Solutions:**
  - Review platform guidelines
  - Edit content to comply
  - Remove prohibited elements
  - Retry

**Error:** "Rate limited"
- **Cause:** Too many posts in short time
- **Platform limits:**
  - Facebook: ~10-15 posts per hour
  - LinkedIn: ~10 posts per hour
- **Solution:** Wait 15-30 minutes, retry

**Scheduled post didn't publish:**
- Check OAuth token still valid
- Verify account still connected
- Check "Failed" posts tab
- Reschedule if needed

---

## Billing & Account Issues

### Problem: Payment failed

**Common causes:**
1. Insufficient funds
2. Expired card
3. Bank declined
4. 3D Secure failed
5. Wrong billing address

**Solutions:**
1. Verify card details correct
2. Ensure sufficient funds
3. Try different card
4. Contact bank if declined
5. Update billing address

**After failed payment:**
- Update payment method
- Click "Retry Payment"
- Or wait for automatic retry (3 attempts over 7 days)

### Problem: Charged wrong amount

**Check for:**
- **Prorated upgrade:** Credit for unused time on old plan
- **VAT included:** 15% added (South Africa)
- **Currency conversion:** If using non-ZAR card

**Verify:**
- Download invoice
- Review breakdown
- Calculate proration if upgraded mid-cycle
- Contact billing support if still incorrect

### Problem: Can't upgrade/downgrade

**Possible causes:**
- Payment method expired
- Failed payment outstanding
- Already on highest/lowest tier

**Solutions:**
1. Update payment method first
2. Resolve failed payments
3. Contact support for Enterprise plans

---

## Performance Issues

### Problem: Dashboard loads slowly

**Solutions:**
1. Clear browser cache
2. Disable browser extensions (AdBlock, etc.)
3. Check internet speed
4. Try different browser (Chrome recommended)
5. Try incognito mode

**Still slow:**
- Check system resources (CPU/RAM)
- Close other tabs
- Restart browser
- Contact support with browser details

### Problem: Page crashes or freezes

**Solutions:**
1. Refresh page (F5)
2. Clear browser cache
3. Disable extensions
4. Try incognito mode
5. Update browser to latest version
6. Try different browser

**Persistent crashes:**
- Check browser console (F12) for errors
- Screenshot error messages
- Contact support with details

---

## General Troubleshooting Steps

### First Steps (Fix 80% of issues)

1. **Refresh the page** (F5 or Ctrl+R)
2. **Clear browser cache**
   - Chrome: Ctrl+Shift+Delete
   - Firefox: Ctrl+Shift+Delete
   - Safari: Cmd+Option+E
3. **Try incognito/private mode**
   - Chrome: Ctrl+Shift+N
   - Firefox: Ctrl+Shift+P
   - Safari: Cmd+Shift+N
4. **Check internet connection**
   - Run speed test
   - Try different network
   - Disable VPN if active

### If Still Not Working

5. **Disable browser extensions**
   - AdBlock, privacy tools can interfere
   - Disable all, retry
   - Re-enable one by one to find culprit

6. **Try different browser**
   - Recommended: Chrome, Edge, Firefox (latest)
   - Not recommended: IE, old browser versions

7. **Check system time**
   - Ensure correct date/time
   - Token validation can fail if system clock wrong

8. **Update browser**
   - Use latest version
   - Some features require modern browsers

### Still Stuck?

**Before Contacting Support:**

**Gather Information:**
- What were you trying to do?
- Exact error message (screenshot)
- Browser and version
- Operating system
- Steps to reproduce

**Try to Reproduce:**
- Can you make it happen again?
- Does it happen every time?
- On different browser?

**Check Status:**
- Visit status.serelo.com (if available)
- Check if widespread issue

---

## Browser-Specific Issues

### Chrome Issues

**Extensions interfering:**
- Disable all extensions
- Retry
- Enable one by one

**Incognito works but normal doesn't:**
- Clear cookies for serelo.com
- Clear cache
- Reset Chrome settings

### Firefox Issues

**Enhanced Tracking Protection:**
- Can block OAuth flows
- Disable for serelo.com
- Settings → Privacy & Security

**Cookie settings:**
- Must allow cookies for serelo.com
- Check not in "Never allow" list

### Safari Issues

**Intelligent Tracking Prevention:**
- Can interfere with authentication
- Disable for serelo.com
- Safari → Preferences → Privacy

**Third-party cookie blocking:**
- Must allow for OAuth to work
- Temporarily disable if needed

---

## When to Contact Support

**Contact support if:**
- Tried all troubleshooting steps
- Issue persists across browsers
- Data loss or billing problem
- Bug or technical error
- Need account assistance

**How to Contact:**

**Email:** support@artemisinnovations.co.za

**Include:**
1. Your account email
2. Description of issue
3. Steps to reproduce
4. Screenshots of errors
5. Browser and OS
6. What you've tried

**Response Time:** 24-48 hours (faster for critical issues)

**Live Chat:** Coming soon

---

## Error Code Reference

### HTTP Errors

**500 - Internal Server Error**
- **Cause:** Server-side issue
- **Solution:** Retry in a few minutes, contact support if persistent

**503 - Service Unavailable**
- **Cause:** Maintenance or high load
- **Solution:** Wait and retry, check status page

**401 - Unauthorized**
- **Cause:** Not logged in or token expired
- **Solution:** Log out and log in again

**403 - Forbidden**
- **Cause:** Permission denied (quota, plan restrictions)
- **Solution:** Check quota, verify plan features

**404 - Not Found**
- **Cause:** Resource doesn't exist (deleted post/project)
- **Solution:** Verify URL, check if resource was deleted

### Common Validation Errors

**"TOPIC_TOO_LONG"** → Shorten to 200 chars
**"TOPIC_REQUIRED"** → Enter a topic
**"QUOTA_EXCEEDED"** → Upgrade or wait for reset
**"INVALID_VOICE"** → Use valid voice name
**"FILE_TOO_LARGE"** → Reduce to under 20MB
**"UNSUPPORTED_FILE_TYPE"** → Use DOCX, PDF, or MD

---

## Preventing Common Issues

### Best Practices

**Regular Maintenance:**
- Clear browser cache monthly
- Keep browser updated
- Disable unused extensions

**Save Work Frequently:**
- Projects auto-save
- But click "Save" when editing
- Export important content

**Monitor Quota:**
- Check usage weekly
- Enable quota alerts
- Upgrade before running out

**Test First:**
- Small test before bulk
- Verify settings
- Review quality

**Keep Backups:**
- Export important posts
- Download sources locally
- Save credentials securely

---

## Quick Reference

### Most Common Fixes

**Can't log in** → Reset password
**Can't create project** → Check name length (200 chars)
**Source won't parse** → Check file type and size (20MB)
**Generation failed** → Check quota and topic length
**Payment failed** → Update payment method
**Slow performance** → Clear cache, disable extensions

---

## Next Steps

If issue persists:

1. **Review Related Articles**
   - Specific feature guides
   - Detailed how-tos

2. **Contact Support**
   - support@artemisinnovations.co.za
   - Include details and screenshots

3. **Join Community** (Coming Soon)
   - User forums
   - Community solutions
   - Feature discussions

---

## Related Articles

- [Generating Your First Post](#) - Generation walkthrough
- [Uploading Source Files](#) - Source troubleshooting details
- [Managing Your Subscription](#) - Billing help
- [Frequently Asked Questions](#) - Quick answers

---

**Most issues have simple fixes.** Try the basics first, and don't hesitate to reach out if you're stuck!
