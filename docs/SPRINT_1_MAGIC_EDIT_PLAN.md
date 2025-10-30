# Sprint 1: Magic Edit Toolbar - Implementation Plan
**Status:** ✅ APPROVED - Ready to Execute  
**Duration:** Weeks 1-2 (Oct 30 - Nov 13, 2025)  
**Priority:** P0 (Critical Path)  
**Team:** Frontend Lead + Backend Lead + 1-2 Engineers

---

## Sprint Goal

Deliver the Magic Edit Toolbar feature that enables contextual, in-place editing of generated content through a floating toolbar with preset actions and custom commands, reducing full regeneration events by 40%.

---

## Success Criteria

✅ User can select text (10-500 words) and toolbar appears within 100ms  
✅ Preset actions (Rewrite, Shorten, Expand, Change Tone) work with <5s streaming response  
✅ Custom commands accept free-form instructions (5-100 chars)  
✅ Accept/Reject buttons update content and hide toolbar  
✅ Version history tracks last 10 edits with restore capability  
✅ E2E tests pass for all toolbar actions  
✅ Cross-browser support (Chromium + WebKit)

---

## Technical Architecture

### Backend Components

**1. SSE Streaming Endpoint**
```python
# backend/app/api/v1/posts.py

@router.post("/posts/{post_id}/edit")
async def edit_post_selection(
    post_id: str,
    request: EditSelectionRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Partial regeneration with streaming response.
    
    Request:
    {
        "selection": {"start": 245, "end": 389},
        "action": "rewrite" | "shorten" | "expand" | "tone",
        "custom_prompt": "make more technical",  # optional
        "context": "...surrounding text..."  # 200 chars before/after
    }
    
    Response: SSE stream with replacement text
    """
    # 1. Validate user owns post
    # 2. Extract selection text + context
    # 3. Build prompt based on action
    # 4. Stream OpenAI response
    # 5. Save version to history
    pass
```

**2. Version History Storage**
```python
# backend/app/models/post_version.py

class PostVersion(BaseModel):
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    post_id: PyObjectId
    version_num: int  # Auto-increment
    content_snapshot: str  # Full post content
    edit_type: str  # "rewrite" | "shorten" | "expand" | "tone" | "custom"
    custom_prompt: Optional[str]
    selection_range: dict  # {"start": int, "end": int}
    created_at: datetime
```

**3. Prompt Templates**
```python
# backend/app/prompts/edit_prompts.py

EDIT_PROMPTS = {
    "rewrite": """Rewrite the following text to be clearer and more engaging:

Original: {selection}

Context before: {context_before}
Context after: {context_after}

Rewritten version:""",
    
    "shorten": """Condense the following text by 40% while preserving all key points:

Original: {selection}

Shortened version:""",
    
    "expand": """Expand the following text with more detail, examples, and supporting information:

Original: {selection}

Expanded version:""",
    
    "tone": """Rewrite the following text in a {tone_type} tone:

Original: {selection}

Rewritten in {tone_type} tone:""",
    
    "custom": """The user has requested the following edit:

"{custom_instruction}"

Apply this edit to the following text:

Original: {selection}

Edited version:"""
}
```

---

### Frontend Components

**1. Text Selection Hook**
```typescript
// frontend/src/hooks/useTextSelection.ts

export function useTextSelection(editorRef: RefObject<HTMLDivElement>) {
  const [selection, setSelection] = useState<{
    text: string;
    start: number;
    end: number;
    rect: DOMRect | null;
  } | null>(null);

  useEffect(() => {
    const handleSelectionChange = () => {
      const sel = window.getSelection();
      if (!sel || sel.isCollapsed) {
        setSelection(null);
        return;
      }

      const selectedText = sel.toString().trim();
      if (selectedText.length < 10) {
        setSelection(null);
        return;
      }

      // Get character offsets relative to editor
      const range = sel.getRangeAt(0);
      const preSelectionRange = range.cloneRange();
      preSelectionRange.selectNodeContents(editorRef.current!);
      preSelectionRange.setEnd(range.startContainer, range.startOffset);
      const start = preSelectionRange.toString().length;

      setSelection({
        text: selectedText,
        start,
        end: start + selectedText.length,
        rect: range.getBoundingClientRect(),
      });
    };

    document.addEventListener('selectionchange', handleSelectionChange);
    return () => document.removeEventListener('selectionchange', handleSelectionChange);
  }, [editorRef]);

  return selection;
}
```

**2. Magic Edit Toolbar Component**
```typescript
// frontend/src/components/editor/MagicEditToolbar.tsx

interface MagicEditToolbarProps {
  selection: Selection;
  onEdit: (action: EditAction, customPrompt?: string) => void;
  onDismiss: () => void;
}

type EditAction = 'rewrite' | 'shorten' | 'expand' | 'tone' | 'custom';

export function MagicEditToolbar({ selection, onEdit, onDismiss }: MagicEditToolbarProps) {
  const [showCustomInput, setShowCustomInput] = useState(false);
  const [customPrompt, setCustomPrompt] = useState('');
  const [showToneMenu, setShowToneMenu] = useState(false);

  const toolbarRef = useRef<HTMLDivElement>(null);
  const position = useToolbarPosition(selection.rect, toolbarRef);

  return (
    <Portal>
      <div
        ref={toolbarRef}
        className="fixed z-50 bg-white rounded-lg shadow-2xl border border-gray-200 p-2 flex items-center gap-2"
        style={{
          top: position.top,
          left: position.left,
        }}
      >
        <button
          onClick={() => onEdit('rewrite')}
          className="px-3 py-1.5 text-sm hover:bg-gray-100 rounded"
        >
          ✨ Rewrite
        </button>
        
        <button
          onClick={() => onEdit('shorten')}
          className="px-3 py-1.5 text-sm hover:bg-gray-100 rounded"
        >
          📉 Shorten
        </button>
        
        <button
          onClick={() => onEdit('expand')}
          className="px-3 py-1.5 text-sm hover:bg-gray-100 rounded"
        >
          📈 Expand
        </button>
        
        <Dropdown
          trigger={
            <button className="px-3 py-1.5 text-sm hover:bg-gray-100 rounded">
              🎭 Tone
            </button>
          }
        >
          {['Professional', 'Casual', 'Technical', 'Friendly'].map(tone => (
            <DropdownItem key={tone} onClick={() => onEdit('tone', tone)}>
              {tone}
            </DropdownItem>
          ))}
        </Dropdown>
        
        <div className="w-px h-6 bg-gray-300" />
        
        {!showCustomInput ? (
          <button
            onClick={() => setShowCustomInput(true)}
            className="px-3 py-1.5 text-sm text-gray-600 hover:bg-gray-100 rounded"
          >
            💬 Custom...
          </button>
        ) : (
          <input
            type="text"
            value={customPrompt}
            onChange={(e) => setCustomPrompt(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && customPrompt.trim()) {
                onEdit('custom', customPrompt);
              }
            }}
            placeholder="e.g., make more technical"
            className="w-48 px-2 py-1 text-sm border border-gray-300 rounded"
            autoFocus
          />
        )}
        
        <button
          onClick={onDismiss}
          className="ml-2 text-gray-400 hover:text-gray-600"
        >
          ✕
        </button>
      </div>
    </Portal>
  );
}
```

**3. Streaming Edit Handler**
```typescript
// frontend/src/services/editService.ts

export async function streamEditSelection(
  postId: string,
  selection: { start: number; end: number; text: string },
  action: EditAction,
  customPrompt?: string,
  onToken: (token: string) => void
): Promise<void> {
  const response = await fetch(`/api/v1/posts/${postId}/edit`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${getAccessToken()}`,
    },
    body: JSON.stringify({
      selection: { start: selection.start, end: selection.end },
      action,
      custom_prompt: customPrompt,
    }),
  });

  const reader = response.body!.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    const chunk = decoder.decode(value);
    const lines = chunk.split('\n');

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const token = line.slice(6);
        onToken(token);
      }
    }
  }
}
```

**4. Version History Panel**
```typescript
// frontend/src/components/editor/VersionHistoryPanel.tsx

export function VersionHistoryPanel({ postId }: { postId: string }) {
  const { data: versions, isLoading } = useQuery(
    ['post-versions', postId],
    () => versionService.getVersions(postId)
  );

  const restoreMutation = useMutation(
    (versionId: string) => versionService.restoreVersion(postId, versionId),
    {
      onSuccess: () => {
        toast.success('Version restored');
        queryClient.invalidateQueries(['post', postId]);
      },
    }
  );

  return (
    <div className="w-80 border-l border-gray-200 p-4">
      <h3 className="font-semibold mb-4">Version History</h3>
      
      {isLoading ? (
        <Skeleton count={5} />
      ) : (
        <div className="space-y-2">
          {versions.map((version, index) => (
            <div
              key={version.id}
              className="p-3 border border-gray-200 rounded hover:bg-gray-50"
            >
              <div className="flex justify-between items-start mb-1">
                <span className="text-sm font-medium">
                  Version {versions.length - index}
                </span>
                <span className="text-xs text-gray-500">
                  {formatDistanceToNow(new Date(version.created_at))} ago
                </span>
              </div>
              
              <div className="text-xs text-gray-600 mb-2">
                {version.edit_type === 'custom' 
                  ? version.custom_prompt 
                  : `Action: ${version.edit_type}`}
              </div>
              
              <button
                onClick={() => restoreMutation.mutate(version.id)}
                className="text-xs text-blue-600 hover:underline"
              >
                Restore this version
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
```

---

## Implementation Tasks (2-Week Sprint)

### Week 1: Backend Foundation

**Backend Engineer**

- [ ] **Task 1.1**: Create `EditSelectionRequest` schema (0.5 days)
  - Define Pydantic models
  - Add validation for selection range
  - Test with pytest

- [ ] **Task 1.2**: Implement SSE streaming endpoint (1.5 days)
  - Create `/posts/{id}/edit` route
  - Build prompt templates for each action
  - Implement OpenAI streaming integration
  - Add error handling

- [ ] **Task 1.3**: Create `PostVersion` model (0.5 days)
  - Define MongoDB schema
  - Add indexes (post_id, created_at)
  - Create CRUD operations

- [ ] **Task 1.4**: Implement version management (1 day)
  - Save version on each edit
  - Auto-delete oldest when >10 versions
  - Create restore endpoint

- [ ] **Task 1.5**: Write unit tests (0.5 days)
  - Test prompt generation
  - Test version rollover
  - Test streaming response

---

### Week 1: Frontend Foundation

**Frontend Engineer**

- [ ] **Task 1.6**: Create `useTextSelection` hook (1 day)
  - Detect text selection
  - Calculate character offsets
  - Get selection bounding rect
  - Handle edge cases (partial words, etc.)

- [ ] **Task 1.7**: Build `MagicEditToolbar` component (1.5 days)
  - Floating portal positioning
  - Preset action buttons
  - Custom command input
  - Tone dropdown menu
  - Dismiss on outside click

- [ ] **Task 1.8**: Implement toolbar positioning logic (0.5 days)
  - Calculate optimal position (above/below selection)
  - Handle viewport overflow
  - Adjust for scrolling

- [ ] **Task 1.9**: Create `editService` with SSE handling (1 day)
  - Fetch API with streaming
  - Parse SSE events
  - Handle reconnection
  - Error handling

---

### Week 2: Integration & Polish

**Full Team**

- [ ] **Task 2.1**: Integrate toolbar into PostEditor (1 day)
  - Connect useTextSelection hook
  - Show/hide toolbar based on selection
  - Handle toolbar actions
  - Update editor content on accept

- [ ] **Task 2.2**: Build streaming UI feedback (1 day)
  - Loading indicator
  - Typewriter effect for replacement text
  - Accept/Reject buttons
  - Undo capability

- [ ] **Task 2.3**: Create VersionHistoryPanel component (1 day)
  - Fetch versions from API
  - Display version list with metadata
  - Implement restore functionality
  - Show diff preview (optional enhancement)

- [ ] **Task 2.4**: Write E2E tests (1.5 days)
  - Test all preset actions (Rewrite, Shorten, Expand, Tone)
  - Test custom commands
  - Test version history & restore
  - Test keyboard shortcuts (Escape to dismiss)
  - Cross-browser (Chromium + WebKit)

- [ ] **Task 2.5**: Performance optimization (0.5 days)
  - Debounce selection detection
  - Cache toolbar position calculations
  - Optimize version history queries

- [ ] **Task 2.6**: Bug bash & polish (1 day)
  - Fix edge cases found in testing
  - Improve error messages
  - Add loading states
  - Accessibility audit (keyboard navigation, ARIA labels)

---

## E2E Test Scenarios

```typescript
// frontend/e2e/magic-edit.spec.ts

test.describe('Magic Edit Toolbar', () => {
  test('shows toolbar on text selection', async ({ page }) => {
    await page.goto('/posts/abc123/edit');
    
    // Select text
    await page.locator('.editor p').first().click();
    await page.keyboard.down('Shift');
    await page.keyboard.press('ArrowRight');
    await page.keyboard.press('ArrowRight');
    await page.keyboard.up('Shift');
    
    // Toolbar should appear
    await expect(page.locator('[data-testid="magic-edit-toolbar"]')).toBeVisible();
  });
  
  test('rewrites selected text', async ({ page }) => {
    await page.goto('/posts/abc123/edit');
    
    // Select and rewrite
    await selectText(page, 'Original text here');
    await page.click('button:has-text("Rewrite")');
    
    // Wait for streaming
    await expect(page.locator('[data-testid="streaming-indicator"]')).toBeVisible();
    await page.waitForSelector('[data-testid="accept-button"]');
    
    // Accept changes
    await page.click('[data-testid="accept-button"]');
    
    // Text should be updated
    await expect(page.locator('.editor')).not.toContainText('Original text here');
  });
  
  test('custom command works', async ({ page }) => {
    await page.goto('/posts/abc123/edit');
    
    await selectText(page, 'Some paragraph');
    await page.click('button:has-text("Custom")');
    await page.fill('input[placeholder*="make more"]', 'add a statistic');
    await page.keyboard.press('Enter');
    
    await page.waitForSelector('[data-testid="accept-button"]');
    await page.click('[data-testid="accept-button"]');
    
    // Should contain a number (statistic)
    await expect(page.locator('.editor')).toContainText(/\d+/);
  });
  
  test('version history tracks edits', async ({ page }) => {
    await page.goto('/posts/abc123/edit');
    
    // Make 3 edits
    for (let i = 0; i < 3; i++) {
      await selectText(page, 'test text');
      await page.click('button:has-text("Rewrite")');
      await page.waitForSelector('[data-testid="accept-button"]');
      await page.click('[data-testid="accept-button"]');
    }
    
    // Open version history
    await page.click('[aria-label="Version history"]');
    
    // Should show 3 versions
    const versions = page.locator('[data-testid="version-item"]');
    await expect(versions).toHaveCount(3);
  });
  
  test('restores previous version', async ({ page }) => {
    await page.goto('/posts/abc123/edit');
    
    const originalText = await page.locator('.editor p').first().textContent();
    
    // Make an edit
    await selectText(page, originalText);
    await page.click('button:has-text("Rewrite")');
    await page.click('[data-testid="accept-button"]');
    
    // Open version history and restore
    await page.click('[aria-label="Version history"]');
    await page.click('button:has-text("Restore this version")');
    
    // Text should be back to original
    await expect(page.locator('.editor p').first()).toContainText(originalText);
  });
});
```

---

## Definition of Done

- ✅ All acceptance criteria met (from PRD)
- ✅ All E2E tests pass (Chromium + WebKit)
- ✅ Unit test coverage ≥80% for new code
- ✅ Performance targets met:
  - Toolbar appears <100ms after selection
  - SSE streaming <5s for 200-word edit
  - Version history loads <1s
- ✅ Accessibility audit passed (keyboard navigation, ARIA labels)
- ✅ Code reviewed and approved
- ✅ Deployed to staging environment
- ✅ Product owner demo completed

---

## Rollout Plan

**Days 11-12: Staging Deployment**
- Deploy backend + frontend to staging
- Run full E2E test suite
- Manual QA testing

**Day 13: Internal Beta**
- Enable feature flag for internal team (5-10 users)
- Collect feedback via Slack channel
- Monitor error logs + performance metrics

**Day 14: Production Release**
- Gradual rollout: 10% → 50% → 100% (over 3 days)
- Monitor dashboards:
  - Toolbar activation rate
  - Average edit latency
  - Accept/reject ratio
  - Version restore rate
- Prepare rollback plan if issues detected

---

## Parallel Work Tracks (Senior Engineers)

While Sprint 1 is in progress, senior engineers should begin **technical spikes** for Phase 2:

### Technical Spike 1: SERP Data Evaluation

**Goal**: Validate SERP data strategy before Sprint 5-6

**Tasks**:
- [ ] Test DataForSEO API (request trial key)
- [ ] Test Google Custom Search (free tier)
- [ ] Test Serper.dev (buy $50 credit)
- [ ] Build proof-of-concept: fetch SERP → extract headings → cluster by topic
- [ ] Measure: cost per query, data quality, rate limits
- [ ] **Deliverable**: Technical decision doc with recommendation

**Time Estimate**: 3 days (Nov 6-8)

---

### Technical Spike 2: Vector DB Setup

**Goal**: De-risk Brand Knowledge Hub infrastructure

**Tasks**:
- [ ] Sign up for Qdrant Cloud (free tier)
- [ ] Create collection with 1536-dimension vectors
- [ ] Upload 10 sample documents
- [ ] Test embedding generation (OpenAI text-embedding-3-small)
- [ ] Test RAG retrieval (query + top-5 results)
- [ ] Measure: query latency, relevance accuracy
- [ ] **Deliverable**: Working prototype + cost analysis

**Time Estimate**: 3 days (Nov 6-8)

---

## Design Work (UX/UI Team)

While engineering works on Magic Edit, designers should create **high-fidelity mockups** for Weeks 3-8:

### Design Deliverables (Due: Nov 13)

1. **Brand Knowledge Hub**
   - Knowledge Library page (table view)
   - Upload modal (drag-drop + form)
   - Asset preview modal
   - "Knowledge Used" panel in editor

2. **Brief & Outline Builder**
   - Create Brief form
   - Brief processing screen (with progress steps)
   - Brief Detail page (4 tabs: Overview, Outline, Fact Cards, SERP Data)
   - Outline editor (collapsible tree)
   - Briefs List page

3. **Design System Updates**
   - New components: FileUpload, OutlineTree, FactCard
   - Loading states for long-running operations
   - Empty states for new features

---

## Risk Register & Mitigation

| Risk | Impact | Mitigation |
|------|--------|------------|
| SSE streaming flaky in production | High | Add reconnection logic, fallback to polling |
| Toolbar positioning breaks on mobile | Medium | Use viewport detection, adjust for touch |
| Version history grows unbounded | Medium | Enforce 10-version limit with auto-cleanup |
| OpenAI API latency >5s | High | Show clear progress indicator, allow cancel |
| Selection detection interferes with native copy/paste | Medium | Use debouncing, respect native interactions |

---

## Metrics Dashboard (Monitor Post-Launch)

**Engagement**:
- Magic Edit toolbar activations per user per week
- Most used action (Rewrite vs Shorten vs Expand vs Custom)
- Custom command usage rate

**Performance**:
- p50, p95, p99 latency for SSE streaming
- Error rate (failed edits)
- Version history query time

**Quality**:
- Accept/reject ratio (target: >70% accept)
- User satisfaction rating (in-app survey)
- Full regeneration events (should decrease by 40%)

---

## Communication Plan

**Daily Standups** (15 min, 9:00 AM):
- What did you complete yesterday?
- What will you work on today?
- Any blockers?

**Mid-Sprint Review** (Day 7, Nov 6):
- Demo Magic Edit toolbar (even if incomplete)
- Review E2E test progress
- Adjust scope if behind schedule

**Sprint Review** (Day 14, Nov 13):
- Full demo to stakeholders
- Present metrics from staging
- Get approval for production rollout

**Retrospective** (Day 15, Nov 14):
- What went well?
- What could improve?
- Action items for Sprint 2

---

**Status**: ✅ APPROVED - Execution begins Oct 30, 2025  
**Next Milestone**: Sprint 1 Kickoff Meeting (Oct 30, 2:00 PM)

**Let's build this! 🚀**
