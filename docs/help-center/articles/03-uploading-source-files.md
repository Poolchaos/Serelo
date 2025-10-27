# Uploading Source Files

**Last Updated:** October 24, 2025

Source files provide the factual foundation for your AI-generated content. Learn how to upload, manage, and troubleshoot document parsing in Serelo.

---

## What are Source Files?

**Source files** are reference documents you upload to ground your content in facts, data, and your specific information. They can include:

- Product documentation
- Research papers and case studies
- White papers and guides
- Company information and brand guidelines
- Technical specifications
- Marketing materials
- Previous content and blog posts
- Industry reports and statistics

### Why Use Sources?

**Factual Accuracy**
- Content based on real information
- Specific data points and statistics
- Reduced AI "hallucinations"

**Consistency**
- Terminology matches your documentation
- Brand voice consistency
- Accurate product/service descriptions

**Specificity**
- Your unique insights and data
- Company-specific information
- Technical details from docs

**Quality**
- More authoritative content
- Better SEO with specific facts
- Trusted by readers

---

## Supported File Types

Serelo supports four document formats:

### 1. Word Documents (.docx)

**Best For:**
- Company documents and reports
- Marketing materials
- Product documentation
- Formatted documents

**What Gets Extracted:**
- All paragraph text
- Headings and structure
- Lists (bullets and numbered)
- Tables (as text)

**Limitations:**
- Images not extracted
- Complex formatting simplified
- Embedded objects ignored

### 2. PDF Files (.pdf)

**Best For:**
- Published reports and white papers
- Research papers
- E-books and guides
- Official documents

**What Gets Extracted:**
- All selectable text
- Paragraph structure
- Headings and sections

**Requirements:**
- ⚠️ **Text must be selectable** (not scanned images)
- ⚠️ Must be text-based PDF, not image-based

**Image-Based PDFs:**
If you get an error about "image-based PDF", you need to:
1. Use OCR software to convert to text
2. Or use the original source document instead
3. Or manually extract text and save as .docx or .md

### 3. Markdown Files (.md)

**Best For:**
- Developer documentation
- README files
- Technical guides
- Plain text documentation

**What Gets Extracted:**
- All text content
- Markdown formatting preserved
- Code blocks included
- Links and structure maintained

**Advantages:**
- Fastest parsing (plain text)
- No formatting loss
- Perfect for technical content

### 4. CSV Files (.csv)

**Best For:**
- Bulk generation (multiple posts at once)
- Not used as source files for single posts

**Special Use:**
- CSV files are uploaded via Bulk Generate feature
- Not listed in regular sources
- See: [Bulk Generation with CSV](#)

---

## File Size Limits

**Maximum File Size:** 20 MB per file

**Typical Sizes:**
- Word document (50 pages): ~500 KB
- PDF (100 pages): ~2-5 MB
- Markdown file: Usually < 100 KB
- Research paper: ~1-3 MB

**If Your File is Too Large:**

1. **Split into multiple files**
   - Chapter by chapter
   - Section by section
   - Upload separately

2. **Remove images/media**
   - Images aren't extracted anyway
   - Reduces file size significantly

3. **Export as different format**
   - PDF → Word (often smaller)
   - Word → Markdown (smallest)

4. **Compress the PDF**
   - Use online PDF compressors
   - Reduce image quality
   - Remove unnecessary pages

---

## How to Upload Sources

### Method 1: Drag and Drop (Recommended)

1. **Navigate to Sources Tab**
   - Open your project
   - Click **"Sources"** tab

2. **Drag Files**
   - Open file explorer
   - Select one or more files
   - Drag over the upload zone
   - Drop when zone highlights

[SCREENSHOT: Drag and drop upload zone highlighted]

**Multiple Files:**
- You can drag multiple files at once
- All are queued for upload
- Parsed sequentially

### Method 2: Click to Browse

1. **Navigate to Sources Tab**
   - Open your project
   - Click **"Sources"** tab

2. **Click Upload Area**
   - Click anywhere in the upload zone
   - File picker dialog opens
   - Select file(s)
   - Click "Open"

3. **Upload Begins**
   - Progress bar shows upload status
   - File appears in sources list immediately

[SCREENSHOT: Upload button and file picker]

### Method 3: Upload During Generation

You can also upload sources directly from the Generate page:

1. Click **"Generate"** tab
2. Look for **"Select Sources"** section
3. Click **"Upload New Source"** button
4. Select file and upload
5. Use immediately in generation

---

## Understanding the Upload Process

### Stage 1: Upload to Storage (5-30 seconds)

**What Happens:**
- File uploaded to secure cloud storage (MinIO)
- Source document created in database
- Status: `uploaded`

**You See:**
- File appears in sources list immediately
- "Uploading..." indicator with progress bar
- File size and type displayed

### Stage 2: Parsing Queue (1-5 seconds)

**What Happens:**
- Parsing job created
- Celery worker picks up job
- Status transitions: `uploaded` → `parsing`

**You See:**
- Status badge changes to "Parsing"
- Loading spinner animation
- "Being processed..." message

### Stage 3: Text Extraction (5-30 seconds)

**What Happens:**
- Worker downloads file from storage
- Text extracted based on file type:
  - **DOCX:** `python-docx` extracts paragraphs
  - **PDF:** `pypdf` extracts text
  - **Markdown:** Direct text read
  - **CSV:** Plain text read
- Word count calculated
- Status: `parsed`

**You See:**
- Status badge turns green: "Parsed"
- Word count displayed (e.g., "1,247 words")
- Checkmark icon
- Ready to use in generation

[SCREENSHOT: Sources list showing all three statuses]

### Stage 4: Ready to Use

**Source is Now:**
- ✅ Fully parsed and indexed
- ✅ Available for selection in generation
- ✅ Text searchable and accessible
- ✅ Stored securely in your project

**Total Time:** 10-60 seconds depending on file size

---

## Source Status Indicators

### ✅ Parsed (Green)

**Meaning:** Text extraction successful, ready to use

**Appearance:**
- Green "Parsed" badge
- Checkmark icon
- Word count displayed
- Upload date shown

**Actions Available:**
- ✓ Select for generation
- ✓ View extracted text
- ✓ Download original file
- ✓ Delete source

### ⏳ Parsing (Yellow)

**Meaning:** Currently extracting text

**Appearance:**
- Yellow "Parsing" badge
- Loading spinner animation
- "Being processed..." message

**Actions Available:**
- Wait for completion (usually < 30 seconds)
- Cannot select for generation yet
- Can delete if needed

**Wait Time:**
- Small files (< 1 MB): 5-15 seconds
- Medium files (1-5 MB): 15-30 seconds
- Large files (5-20 MB): 30-60 seconds

### 📤 Uploaded (Blue)

**Meaning:** Uploaded to storage, waiting for parsing job

**Appearance:**
- Blue "Uploaded" badge
- Usually transitions to "Parsing" within seconds

**Actions Available:**
- Wait for parsing to begin
- This status is brief (1-5 seconds)

### ❌ Failed (Red)

**Meaning:** Text extraction failed

**Appearance:**
- Red "Failed" badge
- Error icon (X mark)
- Error message displayed
- "Retry" button available

**Common Reasons:**
- Image-based PDF (no selectable text)
- Corrupted file
- Unsupported format variant
- File too complex

**Actions Available:**
- View error details
- Retry parsing
- Delete and re-upload
- Upload different format

---

## Viewing Source Details

### Source List View

Each source shows:

**File Icon**
- 📄 Word icon for .docx
- 📕 PDF icon for .pdf
- 📝 Markdown icon for .md

**Filename**
- Original filename preserved
- Clickable to view details

**Word Count**
- Total words extracted
- Only shown after parsing
- Example: "1,247 words"

**Upload Date**
- When file was uploaded
- Format: "2 days ago" or "Oct 24, 2025"

**Status Badge**
- Color-coded status
- See status indicators above

**Actions Menu (⋮)**
- View extracted text
- Download original
- Delete source

[SCREENSHOT: Source list with details visible]

### Viewing Extracted Text

To see what text was extracted:

1. Click on source filename OR click ⋮ menu
2. Select **"View Extracted Text"**
3. Modal opens showing:
   - Full extracted text
   - Word count
   - Parsing details
   - Original filename

**Use Cases:**
- Verify extraction quality
- Check for errors or missing content
- Confirm correct file uploaded
- Understand what AI will see

[SCREENSHOT: Extracted text modal]

---

## Managing Sources

### Deleting Sources

**To Delete a Source:**

1. Find source in list
2. Click ⋮ menu (three dots)
3. Select **"Delete"**
4. Confirm deletion in modal
5. Source removed immediately

**⚠️ Warning:**
- Deletion is permanent
- Original file deleted from storage
- Extracted text deleted
- Cannot be recovered
- Does not affect already-generated posts

**When to Delete:**
- Wrong file uploaded
- Outdated information
- No longer needed
- Duplicate upload

### Downloading Original Files

**To Download:**

1. Click ⋮ menu on source
2. Select **"Download Original"**
3. File downloads to your computer
4. Opens with default application

**Use Cases:**
- Backup your files
- Share with team members
- Edit and re-upload
- Verify correct version

---

## Source Selection for Generation

### Selecting Sources

When generating a post:

1. Navigate to **Generate** tab
2. Find **"Select Sources (Optional)"** section
3. See all parsed sources with checkboxes
4. Check boxes next to sources you want to use
5. Can select multiple (recommended: 1-3)

[SCREENSHOT: Source selection checkboxes]

### Selection Best Practices

**How Many Sources?**

✅ **0 Sources (Brief-Only)**
- Best for: General evergreen content
- Pros: Fast, creative, broad
- Cons: Less specific, may lack depth

✅ **1 Source**
- Best for: Focused, specific topics
- Pros: Targeted, accurate, clear direction
- Cons: May lack breadth

✅ **2-3 Sources (Recommended)**
- Best for: Most content types
- Pros: Good balance, comprehensive, authoritative
- Cons: Slightly longer generation

❌ **4+ Sources**
- Cons: AI gets confused, inconsistency, slower
- Only if: Sources are short and complementary

### Source Relevance

**Match Sources to Topic:**

✅ **Good Match:**
```
Topic: "How to Implement OAuth 2.0 in Node.js"
Sources:
- OAuth 2.0 specification document
- Node.js security best practices guide
```

❌ **Poor Match:**
```
Topic: "OAuth 2.0 Implementation"
Sources:
- Company HR policies (irrelevant)
- Quarterly financial report (off-topic)
```

**Tips:**
- Sources should directly relate to topic
- More specific sources = better results
- General sources work for general topics
- Technical sources for technical topics

---

## Troubleshooting Parsing Errors

### Error: "Image-Based PDF"

**Full Error Message:**
```
"This PDF appears to be image-based (scanned document).
Please use PDFs with selectable text or convert using
OCR software."
```

**Cause:** PDF contains scanned images, not actual text

**Test:**
- Open PDF and try to select text with cursor
- If you can't select text, it's image-based

**Solutions:**

1. **Use OCR Software:**
   - Adobe Acrobat Pro (paid)
   - Online OCR tools (free)
   - Convert image to text

2. **Find Original Source:**
   - Get the original document (before scanning)
   - Export as Word or PDF from source

3. **Manual Extraction:**
   - Copy visible text manually
   - Save as .docx or .md file
   - Upload new file

### Error: "Corrupted File"

**Full Error Message:**
```
"The file appears to be corrupted or malformed.
Please check the file and try again."
```

**Cause:** File structure is damaged

**Solutions:**

1. **Re-Download:**
   - Download file again from source
   - File may have corrupted during download

2. **Open and Re-Save:**
   - Open in Word/PDF reader
   - Save as new file
   - Upload new version

3. **Convert Format:**
   - Open in original application
   - Export as different format
   - Try .docx or .md instead

### Error: "Parsing Failed"

**Generic Error Message:**
```
"Parsing failed. Please check the file format
and try again."
```

**Possible Causes:**
- Unsupported file format variant
- File too complex
- Protected/encrypted file
- Zero content in file

**Solutions:**

1. **Check File Type:**
   - Ensure .docx, .pdf, or .md extension
   - Not .doc (old Word format)
   - Not .pages (Mac format)

2. **Simplify File:**
   - Remove complex formatting
   - Remove embedded objects
   - Extract text to plain format

3. **Try Different Format:**
   - Convert to Markdown (simplest)
   - Or upload as plain .txt renamed to .md

### Problem: Parsing Takes Too Long

**Normal Times:**
- Small files: 5-15 seconds
- Medium files: 15-30 seconds
- Large files: 30-60 seconds

**If Longer than 2 Minutes:**

**Solutions:**

1. **Refresh Page:**
   - Check if status updated
   - Sometimes UI doesn't update

2. **Check File Size:**
   - Files near 20MB take longer
   - Consider splitting file

3. **Retry:**
   - Delete source
   - Re-upload file
   - Try during off-peak hours

4. **Contact Support:**
   - If consistently slow
   - May be system issue

### Problem: Word Count Seems Wrong

**Causes:**
- Headers/footers excluded
- Tables text included
- Special characters counted
- Images ignored (not counted)

**Not a Bug:**
- Word count is from extracted text only
- May differ from original document count
- This is expected behavior

**If Drastically Different:**
- View extracted text to verify
- Check if content missing
- May indicate parsing issue

---

## Best Practices

### 📁 File Organization

**Before Uploading:**
- Use descriptive filenames
- Example: `product-specs-v2.pdf` not `doc1.pdf`
- Organize files on your computer first
- Keep originals backed up

### 📄 Document Preparation

**Optimize for Parsing:**
- Remove unnecessary images
- Clean up formatting
- Use standard fonts
- Keep file size reasonable
- Test PDF text selection first

### 🎯 Source Selection Strategy

**Build a Knowledge Base:**
- Upload key documents once
- Reuse across multiple posts
- Update sources as content changes
- Archive outdated sources

**Categorize by Topic:**
- Group related sources per project
- Use consistent naming
- Easy to find relevant sources

### 💾 Backup Strategy

**Download Originals:**
- Periodically download all sources
- Keep local backups
- In case you need to re-upload

---

## Common Questions

**How many sources can I upload?**
Unlimited! All plans allow unlimited source uploads.

**Do sources count toward my quota?**
No. Only generated posts count toward your monthly limit.

**Can I use the same source in multiple projects?**
Not yet (coming soon). Currently, upload to each project separately.

**What happens to sources if I delete a project?**
Sources are archived for 30 days, then permanently deleted.

**Can I edit extracted text?**
Not directly. Edit the original file and re-upload.

**Do sources expire?**
No, sources remain in your project forever (unless you delete them).

**Can team members see my sources?**
Coming soon with team collaboration (BUSINESS+ plans).

**Is my content secure?**
Yes. All files stored encrypted. Only you can access them.

---

## Next Steps

Now that you have sources uploaded:

1. **Generate Content** - Use your sources in posts
   - See: [Generating Your First Post](#)

2. **Set Up Links** - Extract link opportunities from sources
   - See: [Internal Linking for SEO](#)

3. **Bulk Generation** - Use CSV with source references
   - See: [Bulk Generation with CSV](#)

---

## Related Articles

- [Generating Your First Post](#) - Use your sources
- [Writing Effective Briefs for Best Results](#) - Maximize source value
- [Bulk Generation with CSV](#) - Reference sources in bulk uploads
- [Troubleshooting Common Issues](#) - More parsing help

---

**Ready to generate?** Head to the Generate tab and select your sources!
