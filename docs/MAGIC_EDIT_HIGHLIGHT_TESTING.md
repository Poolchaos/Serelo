# Magic Edit Highlight Testing Guide

## Purpose
Verify that text highlights appear correctly during Magic Edit selection and disappear after replacement.

## Test Environment
- Browser: Chrome/Edge (latest)
- Screen: Various viewport sizes
- Post editor with markdown content

---

## Test Cases

### TC1: Basic Single-Line Selection
**Setup:**
```markdown
This is a simple paragraph with regular text.
```

**Steps:**
1. Select "simple paragraph" (middle of line)
2. Open Magic Edit toolbar
3. Click "Rewrite"

**Expected:**
- ✅ Blue highlight appears on selected text
- ✅ Highlight bounds match visual selection exactly
- ✅ Highlight stays visible during AI generation
- ✅ Highlight disappears after clicking "Accept"

---

### TC2: Multi-Line Selection
**Setup:**
```markdown
First line of text here.
Second line continues.
Third line ends the paragraph.
```

**Steps:**
1. Select from "text here" to "continues" (spans 2 lines)
2. Open Magic Edit toolbar
3. Click "Expand"

**Expected:**
- ✅ Multiple highlight rectangles appear (one per line)
- ✅ Each rectangle spans the correct width
- ✅ No gaps between line highlights
- ✅ All highlights disappear after "Accept"

---

### TC3: Selection with Bold/Italic Formatting
**Setup:**
```markdown
This text has **bold words** and *italic words* included.
```

**Steps:**
1. Select "has **bold words** and" (includes formatted text)
2. Open Magic Edit toolbar
3. Click "Simplify"

**Expected:**
- ✅ Highlight covers entire selection including markdown
- ✅ Bold and italic text remain highlighted properly
- ✅ No highlight offset/misalignment

---

### TC4: Selection at Start of Document
**Setup:**
```markdown
Beginning text here.

More content below.
```

**Steps:**
1. Select "Beginning text" (first words in document)
2. Open Magic Edit toolbar
3. Click "Shorten"

**Expected:**
- ✅ Highlight appears at correct position (no offset)
- ✅ Highlight covers selected text precisely
- ✅ No highlight artifacts remain after accept

---

### TC5: Selection at End of Document
**Setup:**
```markdown
Content above this.

Final paragraph at the end.
```

**Steps:**
1. Select "at the end" (last words)
2. Open Magic Edit toolbar
3. Click "Rewrite"

**Expected:**
- ✅ Highlight appears correctly at document end
- ✅ No scroll issues
- ✅ Highlight clears after replacement

---

### TC6: Long Multi-Paragraph Selection
**Setup:**
```markdown
First paragraph with several sentences. More text continues here. Even more content to make it longer.

Second paragraph starts here. Additional content. And more text.

Third paragraph concludes. Final sentences here.
```

**Steps:**
1. Select entire content (all 3 paragraphs)
2. Open Magic Edit toolbar
3. Click "Expand"

**Expected:**
- ✅ All selected text highlighted (multiple rectangles)
- ✅ Paragraph breaks respected
- ✅ Modal remains centered with scrollable content
- ✅ All highlights clear after accept

---

### TC7: Selection with Links
**Setup:**
```markdown
Check out [this link](https://example.com) for more information.
```

**Steps:**
1. Select "Check out [this link](https://example.com) for"
2. Open Magic Edit toolbar
3. Click "Simplify"

**Expected:**
- ✅ Highlight includes link markdown correctly
- ✅ Link syntax handled in offset calculation
- ✅ Replacement preserves or updates link as needed

---

### TC8: Selection with List Items
**Setup:**
```markdown
Features include:
- First feature here
- Second important feature
- Third feature item
```

**Steps:**
1. Select "Second important feature"
2. Open Magic Edit toolbar
3. Click "Expand"

**Expected:**
- ✅ Highlight appears on list item text
- ✅ List markers (dashes) handled correctly
- ✅ Replacement maintains list formatting

---

### TC9: Regenerate Button
**Setup:**
```markdown
Original text that needs improvement.
```

**Steps:**
1. Select "needs improvement"
2. Open Magic Edit toolbar
3. Click "Rewrite"
4. Wait for preview
5. Click "Regenerate" (DO NOT ACCEPT)
6. Wait for new preview

**Expected:**
- ✅ Highlight remains visible during regeneration
- ✅ New suggestion appears
- ✅ Highlight still covers same original text
- ✅ No offset drift

---

### TC10: Cancel and Reselect
**Setup:**
```markdown
First selection text. Second selection text.
```

**Steps:**
1. Select "First selection text"
2. Open Magic Edit toolbar
3. Close toolbar (X button)
4. Select "Second selection text"
5. Open Magic Edit toolbar again

**Expected:**
- ✅ First highlight disappears when toolbar closes
- ✅ Second highlight appears correctly
- ✅ No ghost highlights from previous selection

---

## Offset Calculation Edge Cases

### EC1: Markdown at Selection Boundary
```markdown
This is **bold text** here.
```
- Select exactly "**bold text**" (including markdown)
- Verify: Offsets correctly exclude or include markdown markers

### EC2: Nested Formatting
```markdown
Text with **bold and *italic* together** here.
```
- Select "bold and *italic* together"
- Verify: Complex nesting handled correctly

### EC3: Whitespace Handling
```markdown
Multiple    spaces    between    words.
```
- Select including extra spaces
- Verify: Whitespace preserved in offsets

### EC4: Line Breaks in Selection
```markdown
Line one
Line two

Line three
```
- Select across blank line
- Verify: Line breaks counted correctly

---

## Browser Compatibility Tests

### Chrome/Edge
- Test all TCs above
- Verify: Smooth rendering, no flicker

### Firefox
- Test TC1, TC2, TC6
- Verify: Highlight positioning consistent

### Safari (if available)
- Test TC1, TC2
- Verify: Highlight positioning consistent

---

## Performance Tests

### PT1: Large Document Selection
- Document: 5000+ words
- Select: 500 word range in middle
- Verify: Highlight appears without lag (<100ms)

### PT2: Rapid Selection Changes
- Rapidly select different text ranges (10 selections in 5 seconds)
- Verify: No memory leaks, smooth performance

---

## Regression Tests

### RT1: Highlight After Multiple Edits
- Make 3 sequential edits in same document
- Verify: Each edit highlights correctly, no offset drift

### RT2: Highlight After Undo (if implemented)
- Make edit, undo, make new edit
- Verify: Highlights work correctly after undo

---

## Sign-Off Criteria

✅ All 10 Test Cases pass
✅ All 4 Edge Cases pass
✅ Chrome/Edge fully tested
✅ At least 1 other browser tested
✅ Performance tests show <100ms highlight rendering
✅ No console errors during any test
✅ No visual artifacts or ghost highlights

---

## Bug Report Template

**Bug ID:** MEHL-XXX
**Test Case:** [TC number]
**Severity:** Critical/High/Medium/Low
**Browser:** [Browser + version]

**Description:**
[What went wrong]

**Steps to Reproduce:**
1. [Step 1]
2. [Step 2]

**Expected:**
[What should happen]

**Actual:**
[What actually happened]

**Screenshot:**
[Attach screenshot showing issue]

**Console Errors:**
```
[Any console errors]
```
