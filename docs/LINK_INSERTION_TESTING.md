# Link Insertion Testing Guide

This guide provides step-by-step instructions and example data for testing the automatic link insertion feature.

## Quick Test (5 minutes)

### Step 1: Import Link Library

Use the bulk import endpoint or UI to create these links:

**CSV Format:**
```csv
target_url,anchor_texts,priority,is_external,source_page
/guides/oauth-authentication,"OAuth 2.0|OAuth authentication",high,false,OAuth Guide
/guides/jwt-tokens,"JWT tokens|JSON Web Tokens",high,false,JWT Guide
/guides/api-security,"API Security|API security practices",high,false,API Security
/guides/rest-api,"REST API|RESTful API",medium,false,REST API Guide
/guides/cors,"CORS|Cross-Origin Resource Sharing",medium,false,CORS Guide
https://oauth.net/2/,"OAuth 2.0 specification",high,true,OAuth Spec
https://jwt.io/,"JWT standard",medium,true,JWT Spec
```

**Import via API:**
```bash
curl -X POST "http://localhost:3000/api/v1/projects/{PROJECT_ID}/links/import" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@links.csv" \
  -b "cookies.txt"
```

### Step 2: Generate Test Post

**API Request:**
```bash
curl -X POST "http://localhost:3000/api/v1/projects/{PROJECT_ID}/posts/generate" \
  -H "Content-Type: application/json" \
  -b "cookies.txt" \
  -d '{
    "topic": "OAuth 2.0 Authentication and API Security",
    "target_length": "feature",
    "voice": "professional",
    "custom_instructions": "Write about OAuth 2.0, JWT tokens, API Security, REST API design, and CORS configuration. Focus on security best practices.",
    "source_ids": [],
    "linking_config": {
      "enableLinking": true,
      "maxInternalLinksPerPost": 5,
      "maxExternalLinksPerPost": 3,
      "linkDensityPercent": 2.0,
      "prioritizeInternalLinks": true
    }
  }'
```

**Via UI:**
1. Go to your project
2. Click "New Post"
3. Fill in:
   - **Topic**: "OAuth 2.0 Authentication and API Security"
   - **Length**: Feature (800-1200 words)
   - **Voice**: Professional
   - **Instructions**: "Write about OAuth 2.0, JWT tokens, API Security, REST API design, and CORS. Focus on security."
4. Enable "Automatic Linking" in advanced settings
5. Click "Generate"

### Step 3: Verify Results

The generated post should contain:

✅ **5-8 total links** (respecting density limits)
✅ **More internal than external links** (if prioritization enabled)
✅ **Links on first occurrence only**
✅ **External links have `rel="noopener noreferrer"`**
✅ **No links in headings**
✅ **No nested links**
✅ **Link density around 2%**

**Example output:**
```markdown
# OAuth 2.0 Authentication Guide

[OAuth 2.0](/guides/oauth-authentication) is an authorization framework...

## Understanding JWT

[JWT tokens](/guides/jwt-tokens) provide a compact way to securely transmit...

## Best Practices

[API Security](/guides/api-security) is crucial. When building a
[REST API](/guides/rest-api), follow these principles...
```

---

## Detailed Testing Scenarios

### Scenario 1: High-Priority Internal Links

**Setup:**
- Create 5 high-priority internal links
- Set `prioritizeInternalLinks: true`
- Set `maxInternalLinksPerPost: 5`

**Expected:**
- All 5 internal links should be inserted (if opportunities exist)
- External links should only fill remaining slots

### Scenario 2: External Link Attribution

**Setup:**
- Create 3 external links to authoritative sources
- Set `maxExternalLinksPerPost: 3`

**Expected:**
- External links have `rel="noopener noreferrer"`
- Links point to actual external domains
- Priority affects insertion order

### Scenario 3: Density Limits

**Setup:**
- Create 20 possible links
- Set `linkDensityPercent: 2.0`
- Generate 500-word post

**Expected:**
- Maximum ~10 words can be links (2% of 500)
- If 10 words = 5 two-word anchor texts, max 5 links
- System should respect this limit

### Scenario 4: Anchor Text Matching

**Setup:**
- Link with anchors: ["OAuth 2.0", "OAuth authentication"]
- Content has: "OAuth 2.0" 3 times, "OAuth authentication" 2 times

**Expected:**
- First occurrence of "OAuth 2.0" is linked
- Other occurrences remain unlinked
- Case-insensitive matching works

### Scenario 5: Exclusion Zones

**Setup:**
- Content with headings, code blocks, existing links
- Create links that might match in these zones

**Expected:**
- No links inserted in `# Headings`
- No links inserted in ` ```code blocks``` `
- No nested links `[text [nested] link]`
- Links in blockquotes are OK

---

## Automated Test

Run the automated integration test:

```bash
# From project root
docker-compose exec api pytest tests/test_link_integration_manual.py -v

# Or from backend directory
cd backend
pytest tests/test_link_integration_manual.py -v
```

This test will:
1. Process example content with sample link library
2. Verify link insertion logic
3. Check density and priority rules
4. Print detailed results

**Expected output:**
```
================================================================================
LINK INSERTION TEST RESULTS
================================================================================
Total links inserted: 7
Internal links: 5
External links: 2
Link density: 1.85%
Opportunities found: 23
Opportunities matched: 12
Skipped (density): 5
================================================================================
```

---

## Manual Test Helper

Run the manual test helper to get instructions and test data:

```bash
cd backend
python -m tests.test_link_integration_manual
```

This will print:
- Detailed setup instructions
- CSV data for bulk import
- JSON request for post generation
- Expected results and verification checklist

---

## Troubleshooting

### No Links Inserted

**Check:**
1. Is `enableLinking: true` in linking config?
2. Do anchor texts match content (case-insensitive)?
3. Are opportunities found but not matched?
4. Check logs for "Link insertion" messages

### Too Few Links

**Check:**
1. Link density might be limiting insertions
2. Priority ordering might skip low-priority links
3. Content might not contain anchor text opportunities
4. Max links per post might be too low

### Links in Wrong Places

**Check:**
1. Are exclusion zones working (headings, code blocks)?
2. Is first-occurrence logic working?
3. Are word boundaries respected?

### External Links Missing Attributes

**Check:**
1. Is `isExternal: true` set correctly?
2. Are `rel` attributes being added?
3. Check the link insertion code in `link_processor.py`

---

## Link Library Best Practices

### Anchor Text Selection

✅ **Good anchor texts:**
- "OAuth 2.0"
- "JWT tokens"
- "API Security best practices"
- "REST API design"

❌ **Poor anchor texts:**
- "click here"
- "read more"
- "this guide"
- Single generic words ("security", "api")

### Priority Assignment

- **HIGH**: Your most important internal pages, cornerstone content
- **MEDIUM**: Supporting content, related articles
- **LOW**: Peripheral content, external references

### URL Structure

✅ **Internal links:**
- `/guides/oauth-authentication`
- `/blog/api-security-checklist`
- `/docs/rest-api-design`

✅ **External links:**
- `https://oauth.net/2/`
- `https://jwt.io/`
- `https://owasp.org/...`

---

## Configuration Examples

### Conservative (Low Link Density)
```json
{
  "enableLinking": true,
  "maxInternalLinksPerPost": 3,
  "maxExternalLinksPerPost": 2,
  "linkDensityPercent": 1.5,
  "prioritizeInternalLinks": true
}
```

### Balanced (Recommended)
```json
{
  "enableLinking": true,
  "maxInternalLinksPerPost": 5,
  "maxExternalLinksPerPost": 3,
  "linkDensityPercent": 2.0,
  "prioritizeInternalLinks": true
}
```

### Aggressive (High Link Density)
```json
{
  "enableLinking": true,
  "maxInternalLinksPerPost": 8,
  "maxExternalLinksPerPost": 5,
  "linkDensityPercent": 3.0,
  "prioritizeInternalLinks": true
}
```

---

## API Endpoints Reference

### Import Links
```
POST /api/v1/projects/{project_id}/links/import
Content-Type: multipart/form-data
Body: file (CSV)
```

### Create Single Link
```
POST /api/v1/projects/{project_id}/links
Content-Type: application/json
Body: {
  "targetUrl": "/guides/example",
  "anchorTexts": ["example", "example link"],
  "priority": "high",
  "isExternal": false
}
```

### List Links
```
GET /api/v1/projects/{project_id}/links?page=1&limit=50
```

### Generate Post with Linking
```
POST /api/v1/projects/{project_id}/posts/generate
Content-Type: application/json
Body: {
  "topic": "...",
  "target_length": "feature",
  "linking_config": { ... }
}
```

---

## Next Steps

After verifying link insertion works:

1. **Scale Up**: Import your full link library (100s of links)
2. **Monitor**: Check link insertion rates and density
3. **Optimize**: Adjust priority and anchor texts based on results
4. **Iterate**: Refine your link library over time

For questions or issues, check:
- `/docs/plans/link-insertion.md` - Architecture documentation
- `backend/app/core/linking/` - Implementation code
- `tests/test_link_*.py` - Test files
