# Bulk Generation with CSV: Scale Your Content

**Last Updated:** October 25, 2025

Generate dozens or hundreds of posts at once using CSV bulk generation. Perfect for content calendars, product descriptions, and scaling your content production.

---

## What is Bulk Generation?

Create multiple posts in one batch from a CSV file containing your topics and settings.

### Why Use Bulk Generation?

**Scale Content Production:**
- Generate 10, 50, or 100+ posts at once
- Fill your content calendar for the month
- Batch-create product descriptions
- Scale without manual repetition

**Consistency:**
- Same settings for all posts
- Consistent voice and structure
- Systematic approach
- Quality at scale

**Time Savings:**
- One upload, many posts
- No manual clicking
- Unattended generation
- Focus on strategy, not execution

**Use Cases:**
- Monthly content calendars
- Product catalog content
- SEO topic clusters
- Multi-location content
- Seasonal campaigns

[SCREENSHOT: Bulk generation interface with CSV upload]

---

## Plan Limits

Bulk generation limits vary by plan:

| Plan | Bulk Limit | Concurrent |
|------|-----------|------------|
| **FREE** | ❌ Not available | - |
| **STARTER** | 100 rows per CSV | 3 posts at once |
| **PRO** | 500 rows per CSV | 10 posts at once |
| **BUSINESS** | 1,000 rows per CSV | 20 posts at once |
| **ENTERPRISE** | ♾️ Unlimited | Custom |

**Note:** These limits are per CSV file, not per month. You can upload multiple CSVs.

**Upgrade if needed:**
- See: [Understanding Plans and Pricing](#)

---

## CSV File Format

Your CSV must follow this exact structure.

### Required Columns

**Column 1: `topic`** (Required)
- What to write about
- 200 characters maximum
- Same as single generation topic

**Example:**
```
"How to Create a Content Marketing Strategy"
```

### Optional Columns

**Column 2: `voice`** (Optional)
- Voice preset name
- Default: Professional
- Must match exact voice names

**Valid Values:**
- `Professional`
- `Casual`
- `Witty`
- `Technical`
- `Gen Z` (STARTER+ plans)
- `Academic` (STARTER+ plans)
- `Corporate` (STARTER+ plans)
- `Storytelling` (STARTER+ plans)
- `Humorous` (STARTER+ plans)
- `Inspirational` (STARTER+ plans)
- `Conversational` (STARTER+ plans)

**Column 3: `custom_instructions`** (Optional)
- Specific requirements
- 2,000 characters maximum
- Same as single generation

**Example:**
```
"Include 3 case studies. Target audience: marketing managers. Add FAQ section."
```

### CSV Structure

**Minimal (topic only):**
```csv
topic
"How to Improve Your SEO"
"Content Marketing Best Practices"
"Social Media Strategy for 2025"
```

**With Voice:**
```csv
topic,voice
"How to Improve Your SEO","Professional"
"Content Marketing Best Practices","Conversational"
"Social Media Strategy for 2025","Witty"
```

**Full Format (all columns):**
```csv
topic,voice,custom_instructions
"How to Improve Your SEO","Professional","Include technical SEO tips. Target audience: developers."
"Content Marketing Best Practices","Conversational","Focus on small businesses. Include budget tips."
"Social Media Strategy for 2025","Witty","Make it engaging. Include trending platforms."
```

### CSV Best Practices

**Headers:**
- First row must be headers
- Exact names: `topic`, `voice`, `custom_instructions`
- Case-sensitive

**Quotes:**
- Wrap values with commas in quotes
- Excel/Google Sheets handle automatically
- Prevents parsing errors

**Encoding:**
- Save as UTF-8
- Ensures special characters work
- Standard in modern tools

**Line Breaks:**
- Avoid line breaks within cells
- Use spaces instead
- Prevents parsing errors

[SCREENSHOT: Properly formatted CSV in Excel]

---

## Creating Your CSV

### Method 1: Microsoft Excel

**Steps:**

1. **Create New Spreadsheet**
   - Open Excel
   - New blank workbook

2. **Add Headers**
   - Row 1, Column A: `topic`
   - Row 1, Column B: `voice`
   - Row 1, Column C: `custom_instructions`

3. **Add Topics**
   - One topic per row
   - Fill voice and instructions as needed

4. **Save as CSV**
   - File → Save As
   - Choose "CSV UTF-8 (Comma delimited) (*.csv)"
   - Save

[SCREENSHOT: Excel with bulk topics]

### Method 2: Google Sheets

**Steps:**

1. **Create New Sheet**
   - Google Sheets → Blank spreadsheet

2. **Add Headers**
   - Same as Excel method

3. **Add Topics**
   - One per row
   - Collaborate with team if needed

4. **Download as CSV**
   - File → Download → Comma Separated Values (.csv)
   - Save to computer

**Tip:** Google Sheets allows team collaboration on CSV creation

### Method 3: Text Editor

**For Advanced Users:**

**Steps:**

1. **Create New File**
   - Open Notepad, VS Code, or similar
   - Create `topics.csv`

2. **Add Content**
```csv
topic,voice,custom_instructions
"First topic here","Professional","Instructions if needed"
"Second topic here","Casual","More instructions"
"Third topic here","Witty",""
```

3. **Save as CSV**
   - File extension: `.csv`
   - Encoding: UTF-8

**Advantage:** Full control, no Excel needed

---

## Uploading Your CSV

### Upload Process

**Steps:**

1. **Open Project**
   - Navigate to your project
   - Click "Generate" tab

2. **Select "Bulk Generation"**
   - Toggle at top of generation form
   - Interface changes to CSV upload

3. **Upload CSV File**
   - Click "Choose File" or drag-drop
   - Select your CSV
   - File uploads instantly

4. **Validation Check**
   - System validates format
   - Shows row count
   - Lists any errors

5. **Review Settings**
   - Target length (applies to all)
   - Internal linking (if configured)
   - Channel (if publishing)

6. **Start Bulk Generation**
   - Click "Generate All"
   - Confirmation modal
   - Processing begins

[SCREENSHOT: Bulk generation upload interface]

### Validation Errors

**Common Errors:**

**"Missing topic column"**
```
Problem: First column not named "topic"
Fix: Ensure header row has exact column name "topic"
```

**"Invalid voice preset"**
```
Problem: Voice name doesn't match available voices
Fix: Use exact names: Professional, Casual, Witty, etc.
Row: Shows which row has error
```

**"Topic too long"**
```
Problem: Topic exceeds 200 characters
Fix: Shorten topic to 200 chars or less
Row: Shows which row
```

**"Instructions too long"**
```
Problem: Custom instructions exceed 2,000 characters
Fix: Reduce instructions to 2,000 chars or less
Row: Shows which row
```

**"CSV too large"**
```
Problem: Row count exceeds plan limit
Fix:
- Split into multiple CSVs, or
- Upgrade your plan
Current: Shows your row count
Limit: Shows your plan limit
```

**"Empty CSV"**
```
Problem: No data rows (only headers)
Fix: Add at least one topic row
```

**"Voice not available on your plan"**
```
Problem: Using STARTER+ voice (Gen Z, Academic, etc.) on FREE plan
Fix:
- Change to FREE voices (Professional, Casual, Witty, Technical), or
- Upgrade to STARTER+ plan
```

### Fixing Validation Errors

**Process:**

1. Note the error message
2. Note the row number
3. Open CSV in Excel/Sheets
4. Fix the specific row
5. Save CSV again
6. Re-upload

**Tip:** System shows first 5 errors. Fix those, re-upload to see if more exist.

---

## Bulk Generation Process

### What Happens After Upload

**Stage 1: Queue Creation (Instant)**
- System creates generation jobs
- One job per row
- All jobs queued

**Stage 2: Generation (Concurrent)**
- Processes based on plan concurrency
- STARTER: 3 at a time
- PRO: 10 at a time
- BUSINESS: 20 at a time
- ENTERPRISE: Custom limits

**Stage 3: Completion (45-90s per post)**
- Each post takes 45-90 seconds
- Shows progress in real-time
- Completed posts appear in project

### Progress Tracking

**Bulk Progress Dashboard:**

**Shows:**
- Total posts: 50
- Completed: 23
- In progress: 10
- Queued: 17
- Failed: 0

**Progress Bar:**
- Visual representation
- Percentage complete
- Estimated time remaining

**Status Updates:**
- Updates every 5 seconds
- Shows latest completions
- Highlights any failures

[SCREENSHOT: Bulk generation progress dashboard]

### Time Estimates

**Calculation:**
```
Total Time = (Row Count × 60 seconds) / Concurrent Limit
```

**Examples:**

**50 posts on STARTER (3 concurrent):**
```
(50 × 60) / 3 = 1,000 seconds ≈ 17 minutes
```

**100 posts on PRO (10 concurrent):**
```
(100 × 60) / 10 = 600 seconds ≈ 10 minutes
```

**500 posts on BUSINESS (20 concurrent):**
```
(500 × 60) / 20 = 1,500 seconds ≈ 25 minutes
```

**Note:** These are estimates. Actual time varies based on complexity.

---

## Managing Bulk Posts

### Viewing Generated Posts

**All Posts Appear in Project:**
- Posts dashboard
- Same as single-generated posts
- Filterable and searchable

**Post Metadata:**
- Topic used
- Voice used
- Generation date
- Status (completed/failed)

### Organizing Bulk Posts

**Tags (Coming Soon):**
- Tag by campaign
- Tag by CSV batch
- Filter by tag

**Current Workaround:**
- Use project names to organize
- One project per campaign
- Name posts systematically

### Exporting Bulk Posts

**Individual Export:**
- Click each post
- Export options: Markdown, DOCX, HTML
- Download individually

**Bulk Export (Coming Soon):**
- Select multiple posts
- Export all as ZIP
- Choose format for all

**Current Workaround:**
- Export posts individually
- Use scripts/automation for bulk

---

## Advanced Bulk Techniques

### Using Source Files with Bulk

**Limitation:** Sources apply to ALL posts in project

**Strategy:**

**Option 1: Project per Topic Cluster**
```
Project: "SEO Content"
Sources: SEO research documents
CSV: 20 SEO-related topics
Result: All posts use SEO sources
```

**Option 2: General Sources**
```
Project: "Company Blog"
Sources: Company info, style guide
CSV: Various topics
Result: All posts grounded in company context
```

**Option 3: No Sources**
```
Project: "General Content"
Sources: None
CSV: Diverse topics
Result: Each post relies on AI knowledge
```

**Note:** Source per-post assignment coming in future update

### Variable Replacement (Planned Feature)

**Coming Soon: Dynamic Fields**

**Future CSV Format:**
```csv
topic,voice,location,product
"Best Restaurants in {{location}}","Casual","New York","dining"
"Top Things to Do in {{location}}","Casual","Los Angeles","tourism"
```

**Will Generate:**
- "Best Restaurants in New York"
- "Top Things to Do in Los Angeles"

**Use Cases:**
- Multi-location businesses
- Product variations
- Personalized content
- A/B testing variants

**Status:** Planned for Q1 2026

### Scheduling Bulk Posts

**Current Process:**

1. Generate posts in bulk
2. Review and edit
3. Schedule individually or via API

**API Method (Advanced):**
```python
# Bulk schedule via API
for post_id in bulk_generated_posts:
    schedule_post(post_id, publish_date, channel)
```

**Future Feature:** Bulk scheduling UI planned

---

## Bulk Generation Best Practices

### 📋 Plan Your CSV

**Before Creating:**
- Brainstorm all topics
- Group by theme
- Decide on voices
- Draft any special instructions

**Use Spreadsheet:**
- Easy to edit
- Team collaboration
- Version control

### 🎯 Stay Focused

**One Theme Per CSV:**
```
✅ GOOD: "50 SEO topics for tech blog"
❌ BAD: "Random mix of SEO, recipes, and travel"
```

**Benefit:**
- Consistent voice
- Relevant sources
- Easier to organize

### 🔍 Test First

**Before Bulk:**
1. Test 2-3 topics individually
2. Review output quality
3. Adjust instructions
4. Then scale with CSV

**Avoid:**
- Generating 100 posts
- Realizing instructions were wrong
- Wasting quota

### 📊 Monitor Progress

**Don't Walk Away:**
- Watch first few completions
- Check for errors
- Ensure quality
- Cancel if needed

**Can Pause:**
- Close browser safely
- Generation continues
- Check back later

### ✅ Review Quality

**After Generation:**
- Sample 10% of posts
- Check for consistency
- Verify instructions followed
- Edit where needed

---

## Bulk Generation FAQ

**How long does bulk generation take?**
45-90 seconds per post, processed concurrently based on your plan. 100 posts on PRO (10 concurrent) takes ~10 minutes.

**Can I cancel bulk generation?**
Not yet. Cancel feature coming soon. Current workaround: Don't upload CSV until ready.

**Do bulk posts count toward my quota?**
Yes. Each generated post counts as 1 post toward your monthly limit.

**Can I use different sources for different rows?**
Not yet. Sources are project-level. Use separate projects for different source sets.

**What happens if some posts fail?**
Failed posts are marked. You can regenerate them individually or via new CSV.

**Can I edit CSV after uploading?**
No. Upload creates generation jobs immediately. Edit before uploading.

**Is there a row limit per CSV?**
Yes, based on plan: STARTER (100), PRO (500), BUSINESS (1,000), ENTERPRISE (unlimited).

**Can I upload multiple CSVs?**
Yes! Upload as many as needed, subject to monthly post quota.

**Do I need all columns?**
No. Only `topic` is required. Others are optional and use defaults if omitted.

**What if I exceed my monthly quota?**
Generation stops when quota reached. Upgrade plan or wait for monthly reset.

---

## Troubleshooting

### Problem: CSV won't upload

**Solutions:**
1. Check file extension is `.csv`
2. Ensure UTF-8 encoding
3. Verify file size under 10MB
4. Check format with template
5. Try re-saving from Excel/Sheets

### Problem: All posts failing

**Solutions:**
1. Check topics aren't too vague
2. Verify voice names are correct
3. Ensure instructions under 2,000 chars
4. Check you have quota remaining
5. Review first failed post error message

### Problem: Some posts failing randomly

**Causes:**
- API timeout (rare)
- Invalid characters in topic
- Overly complex instructions

**Solutions:**
1. Note which topics failed
2. Regenerate individually
3. Simplify instructions if needed
4. Contact support if persistent

### Problem: Taking longer than expected

**Normal Causes:**
- Server load
- Complex topics
- Many sources in project
- Long custom instructions

**Expected Variance:**
- ±30% from estimate
- Some posts finish in 45s
- Others take 90s
- Averages out

**When to Worry:**
- Stuck for 5+ minutes
- No progress updates
- Error messages

**Action:**
- Refresh page
- Check progress
- Contact support if truly stuck

---

## CSV Templates

### Basic Content Calendar

```csv
topic,voice
"January Marketing Trends for 2025","Professional"
"How to Plan Your Q1 Content Strategy","Conversational"
"Valentine's Day Marketing Ideas","Witty"
"Email Marketing Best Practices","Professional"
"Social Media Tips for Small Businesses","Casual"
```

**Use Case:** Monthly blog calendar

### Product Descriptions

```csv
topic,voice,custom_instructions
"Benefits of Wireless Bluetooth Headphones","Professional","Focus on audio quality and battery life. Include technical specs."
"Why Choose Noise-Cancelling Earbuds","Conversational","Target commuters. Emphasize comfort and noise reduction."
"Complete Guide to Gaming Headsets","Technical","Detail surround sound, mic quality, compatibility. Target gamers."
```

**Use Case:** E-commerce product content

### SEO Topic Cluster

```csv
topic,voice,custom_instructions
"Complete Guide to On-Page SEO","Professional","Pillar content. Comprehensive. 2000 words. Include internal links."
"How to Optimize Title Tags for SEO","Professional","Link to pillar. Focus on title tags specifically."
"Meta Description Best Practices","Professional","Link to pillar. Focus on meta descriptions."
"Header Tag Optimization Guide","Professional","Link to pillar. Focus on H1, H2, H3 tags."
"Image SEO: Alt Text and Optimization","Professional","Link to pillar. Focus on images."
```

**Use Case:** Topic cluster strategy

### Multi-Location Content

```csv
topic,voice,custom_instructions
"Best Pizza Restaurants in New York","Casual","Include top 5 restaurants with addresses. Focus on Manhattan."
"Best Pizza Restaurants in Chicago","Casual","Include top 5 restaurants with addresses. Focus on deep dish."
"Best Pizza Restaurants in Los Angeles","Casual","Include top 5 restaurants with addresses. Focus on variety."
```

**Use Case:** Local business content

---

## Next Steps

Master bulk generation:

1. **Download Template** - Start with sample CSV
   - Use examples above
   - Modify for your needs

2. **Plan Topics** - Brainstorm 10-20 topics
   - Content calendar
   - Keyword research
   - Customer questions

3. **Test Small Batch** - Start with 5-10 posts
   - Verify quality
   - Adjust approach
   - Scale gradually

4. **Scale Up** - Generate full calendar
   - Use learnings
   - Monitor quality
   - Iterate

---

## Related Articles

- [Writing Effective Content Briefs](#) - Apply to CSV topics
- [Understanding Plans and Pricing](#) - Check your bulk limits
- [Generating Your First Post](#) - Learn single generation first
- [Voice Presets Explained](#) - Choose voices for CSV

---

**Bulk generation is your secret weapon.** Plan once, generate at scale, and fill your content calendar with quality content!
