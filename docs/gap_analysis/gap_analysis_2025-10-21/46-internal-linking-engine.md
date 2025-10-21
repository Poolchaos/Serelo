# Implementation Plan 46: Internal Linking Engine

**Target Gap:** GAP-SEO05
**Priority:** MEDIUM - SEO
**Estimated Effort:** 2-3 weeks (Backend engineer - complex feature)
**Owner:** Backend team

## Overview

Implement automated internal linking system to improve SEO site architecture. Data models exist but no linking logic or API endpoints implemented.

## Objectives

1. Build internal link library (CRUD operations)
2. Implement link suggestion engine (keyword matching)
3. Auto-insert links into post drafts with optimal density
4. Provide UI for manual link management
5. Track link performance metrics
6. Ensure natural link placement (avoid over-optimization)

## Current State

**Partial Implementation:**
- ✅ `InternalLink` model exists (`backend/app/models/internal_link.py`)
- ✅ `LinkMetadata` schema exists (`backend/app/schemas/linking.py`)
- ❌ No API endpoints
- ❌ No linking engine logic
- ❌ No UI for link management

**SEO Value:**
- Internal links distribute page authority
- Helps search engines understand site structure
- Improves user navigation
- Reduces bounce rate

## Implementation

### Phase 1: Internal Link Library API (3 days)

**File:** `backend/app/api/v1/internal_links.py`

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from app.models.internal_link import InternalLink
from app.schemas.linking import InternalLinkCreate, InternalLinkUpdate, InternalLinkResponse
from app.services.auth_service import get_current_user
from app.services.internal_link_service import InternalLinkService
from datetime import datetime

router = APIRouter(prefix="/internal-links", tags=["Internal Links"])

@router.post("/", response_model=InternalLinkResponse, status_code=201)
async def create_internal_link(
    link: InternalLinkCreate,
    current_user: User = Depends(get_current_user),
    link_service: InternalLinkService = Depends(get_internal_link_service)
):
    """
    Create new internal link in library.

    **Use Cases:**
    - Add important pages to link library (about, services, product pages)
    - Define target keywords (anchor text) for each page
    - Set link priority (high priority = suggested more often)

    **Example:**
    \`\`\`json
    {
      "target_url": "https://app.serelo.artemisinnovations.co.za//features/ai-content-generation",
      "anchor_texts": ["AI content generation", "automated content", "AI writing tool"],
      "description": "Main AI generation feature page",
      "priority": 8,
      "is_active": true
    }
    \`\`\`
    """
    new_link = await link_service.create(link, current_user.id)
    return new_link

@router.get("/", response_model=List[InternalLinkResponse])
async def list_internal_links(
    is_active: Optional[bool] = Query(None),
    priority_min: Optional[int] = Query(None, ge=1, le=10),
    search: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    offset: int = Query(0),
    current_user: User = Depends(get_current_user),
    link_service: InternalLinkService = Depends(get_internal_link_service)
):
    """
    List all internal links in library.

    **Filters:**
    - is_active: Only active links
    - priority_min: Links with priority >= value
    - search: Search in URL, anchor texts, description
    """
    links = await link_service.list(
        user_id=current_user.id,
        is_active=is_active,
        priority_min=priority_min,
        search=search,
        limit=limit,
        offset=offset
    )
    return links

@router.get("/{link_id}", response_model=InternalLinkResponse)
async def get_internal_link(
    link_id: str,
    current_user: User = Depends(get_current_user),
    link_service: InternalLinkService = Depends(get_internal_link_service)
):
    """Get single internal link by ID"""
    link = await link_service.get_by_id(link_id, current_user.id)
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    return link

@router.patch("/{link_id}", response_model=InternalLinkResponse)
async def update_internal_link(
    link_id: str,
    update: InternalLinkUpdate,
    current_user: User = Depends(get_current_user),
    link_service: InternalLinkService = Depends(get_internal_link_service)
):
    """Update internal link (URL, anchor texts, priority, etc.)"""
    updated_link = await link_service.update(link_id, update, current_user.id)
    if not updated_link:
        raise HTTPException(status_code=404, detail="Link not found")
    return updated_link

@router.delete("/{link_id}", status_code=204)
async def delete_internal_link(
    link_id: str,
    current_user: User = Depends(get_current_user),
    link_service: InternalLinkService = Depends(get_internal_link_service)
):
    """Delete internal link from library"""
    deleted = await link_service.delete(link_id, current_user.id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Link not found")
    return None

@router.post("/{link_id}/analytics")
async def track_link_click(
    link_id: str,
    source_post_id: Optional[str] = None,
    link_service: InternalLinkService = Depends(get_internal_link_service)
):
    """
    Track internal link click (for analytics).
    Called from frontend when user clicks internal link.
    """
    await link_service.track_click(link_id, source_post_id)
    return {"message": "Click tracked"}

@router.get("/analytics/performance")
async def get_link_performance(
    current_user: User = Depends(get_current_user),
    link_service: InternalLinkService = Depends(get_internal_link_service)
):
    """
    Get performance metrics for all internal links.

    **Returns:**
    - total_links: Count of links in library
    - total_clicks: All-time clicks
    - top_performing: Most clicked links (last 30 days)
    - least_used: Links with 0 clicks (candidates for removal)
    """
    metrics = await link_service.get_performance_metrics(current_user.id)
    return metrics
```

### Phase 2: Link Suggestion Engine (5 days)

**File:** `backend/app/services/linking_engine.py`

```python
from typing import List, Dict, Optional
import re
from collections import defaultdict
from difflib import SequenceMatcher
from app.models.internal_link import InternalLink
from app.models.post import Post

class LinkingEngine:
    def __init__(self, link_service: InternalLinkService):
        self.link_service = link_service
        self.min_similarity = 0.75  # Fuzzy matching threshold
        self.max_links_per_1000_words = 5  # SEO best practice: 3-5 links per 1000 words
        self.min_distance_between_links = 150  # Characters between links

    async def suggest_links(
        self,
        post: Post,
        user_id: str,
        max_suggestions: int = 20
    ) -> List[Dict]:
        """
        Analyze post content and suggest internal links.

        Returns list of suggestions with:
        - match_text: Text in post that matches anchor text
        - match_position: Character offset in post body
        - link_id: Internal link ID
        - target_url: Destination URL
        - anchor_text: Suggested anchor text
        - confidence: Match confidence (0.0-1.0)
        - priority: Link priority (1-10)
        """
        # Get all active internal links for user
        links = await self.link_service.list(
            user_id=user_id,
            is_active=True,
            limit=500
        )

        if not links:
            return []

        # Extract plain text from markdown
        plain_text = self._extract_plain_text(post.body_md)

        # Find potential matches
        suggestions = []
        for link in links:
            for anchor_text in link.anchor_texts:
                matches = self._find_matches(plain_text, anchor_text)

                for match in matches:
                    suggestions.append({
                        'match_text': match['text'],
                        'match_position': match['position'],
                        'link_id': link.id,
                        'target_url': link.target_url,
                        'anchor_text': anchor_text,
                        'confidence': match['confidence'],
                        'priority': link.priority,
                        'description': link.description,
                    })

        # Sort by priority (high to low), then confidence (high to low)
        suggestions.sort(key=lambda x: (x['priority'], x['confidence']), reverse=True)

        # Filter overlapping suggestions (keep highest priority)
        filtered_suggestions = self._filter_overlapping(suggestions)

        # Limit suggestions based on content length
        optimal_count = self._calculate_optimal_link_count(len(plain_text))
        filtered_suggestions = filtered_suggestions[:min(optimal_count, max_suggestions)]

        return filtered_suggestions

    def _extract_plain_text(self, markdown: str) -> str:
        """Convert markdown to plain text (remove syntax)"""
        # Remove code blocks
        text = re.sub(r'```[\s\S]*?```', '', markdown)
        # Remove inline code
        text = re.sub(r'`[^`]+`', '', text)
        # Remove headers
        text = re.sub(r'#+\s', '', text)
        # Remove emphasis
        text = re.sub(r'[*_]{1,2}([^*_]+)[*_]{1,2}', r'\1', text)
        # Remove existing links
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
        return text

    def _find_matches(self, text: str, anchor_text: str) -> List[Dict]:
        """
        Find all occurrences of anchor_text in text.
        Supports fuzzy matching for variations.
        """
        matches = []
        text_lower = text.lower()
        anchor_lower = anchor_text.lower()

        # Exact match
        start = 0
        while True:
            pos = text_lower.find(anchor_lower, start)
            if pos == -1:
                break

            matches.append({
                'text': text[pos:pos + len(anchor_text)],
                'position': pos,
                'confidence': 1.0  # Exact match
            })
            start = pos + len(anchor_text)

        # Fuzzy match (for plurals, variations)
        # E.g., "AI content generation" matches "AI content generators"
        words = anchor_lower.split()
        if len(words) > 1:
            # Look for partial matches (all words present within close proximity)
            for i in range(len(text_lower) - len(anchor_lower)):
                window = text_lower[i:i + len(anchor_lower) * 2]  # 2x window
                word_matches = sum(1 for word in words if word in window)

                if word_matches == len(words):
                    # All words found, check similarity
                    similarity = SequenceMatcher(None, anchor_lower, window[:len(anchor_lower)]).ratio()

                    if similarity >= self.min_similarity:
                        # Avoid duplicates with exact matches
                        if not any(abs(m['position'] - i) < 10 for m in matches):
                            matches.append({
                                'text': text[i:i + len(anchor_text)],
                                'position': i,
                                'confidence': similarity
                            })

        return matches

    def _filter_overlapping(self, suggestions: List[Dict]) -> List[Dict]:
        """
        Remove overlapping suggestions.
        If two links target the same text, keep the higher priority one.
        """
        filtered = []
        used_positions = set()

        for suggestion in suggestions:
            pos = suggestion['match_position']
            length = len(suggestion['match_text'])

            # Check if this position overlaps with already used positions
            overlaps = any(
                pos <= used_pos < pos + length or
                used_pos <= pos < used_pos + self.min_distance_between_links
                for used_pos in used_positions
            )

            if not overlaps:
                filtered.append(suggestion)
                used_positions.add(pos)

        return filtered

    def _calculate_optimal_link_count(self, text_length: int) -> int:
        """
        Calculate optimal number of internal links based on content length.
        SEO best practice: 3-5 links per 1000 words (~5000 characters).
        """
        words_approx = text_length / 5  # Rough estimate: 5 chars per word
        optimal = int((words_approx / 1000) * self.max_links_per_1000_words)
        return max(1, min(optimal, 10))  # Min 1, max 10 links

    async def auto_insert_links(
        self,
        post: Post,
        user_id: str,
        suggestions: Optional[List[Dict]] = None
    ) -> str:
        """
        Automatically insert internal links into post markdown.
        Returns updated markdown with links inserted.

        **Algorithm:**
        1. Get link suggestions (or use provided)
        2. Sort by position (descending) to avoid offset issues
        3. Insert markdown links: [anchor_text](target_url)
        4. Ensure no existing link is overwritten
        """
        if suggestions is None:
            suggestions = await self.suggest_links(post, user_id)

        if not suggestions:
            return post.body_md

        # Sort by position (descending) to avoid offset issues when inserting
        suggestions.sort(key=lambda x: x['match_position'], reverse=True)

        markdown = post.body_md

        for suggestion in suggestions:
            pos = suggestion['match_position']
            length = len(suggestion['match_text'])
            match_text = suggestion['match_text']
            target_url = suggestion['target_url']

            # Check if this text is already part of a link
            # Look backwards for '[' and forwards for ']('
            before = markdown[max(0, pos - 50):pos]
            after = markdown[pos + length:min(len(markdown), pos + length + 50)]

            if '[' in before and '](' in after:
                # Already a link, skip
                continue

            # Insert link
            link_markdown = f"[{match_text}]({target_url})"
            markdown = markdown[:pos] + link_markdown + markdown[pos + length:]

        return markdown
```

### Phase 3: Frontend - Link Manager UI (4 days)

**File:** `frontend/src/pages/links/InternalLinksPage.tsx`

```tsx
import React, { useState } from 'react';
import {
  Container, Button, Table, TableHead, TableBody, TableRow, TableCell,
  Chip, IconButton, Dialog, TextField, Box, Alert, LinearProgress
} from '@mui/material';
import { Add, Edit, Delete, TrendingUp } from '@mui/icons-material';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { linkService } from '@/services/api';

export function InternalLinksPage() {
  const queryClient = useQueryClient();
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [editingLink, setEditingLink] = useState(null);

  const { data: links, isLoading } = useQuery(['internal-links'], linkService.list);
  const { data: analytics } = useQuery(['link-analytics'], linkService.getAnalytics);

  const createMutation = useMutation({
    mutationFn: linkService.create,
    onSuccess: () => {
      queryClient.invalidateQueries(['internal-links']);
      setEditDialogOpen(false);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: linkService.delete,
    onSuccess: () => queryClient.invalidateQueries(['internal-links']),
  });

  if (isLoading) return <LinearProgress />;

  return (
    <Container>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 3 }}>
        <h1>Internal Link Library</h1>
        <Button
          variant="contained"
          startIcon={<Add />}
          onClick={() => {
            setEditingLink(null);
            setEditDialogOpen(true);
          }}
        >
          Add Link
        </Button>
      </Box>

      {/* Analytics Summary */}
      {analytics && (
        <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 2, mb: 3 }}>
          <Box sx={{ p: 2, bgcolor: '#f9f9f9', borderRadius: 2 }}>
            <div style={{ fontSize: '2rem', fontWeight: 'bold' }}>{analytics.total_links}</div>
            <div style={{ fontSize: '0.875rem', color: '#666' }}>Total Links</div>
          </Box>
          <Box sx={{ p: 2, bgcolor: '#f9f9f9', borderRadius: 2 }}>
            <div style={{ fontSize: '2rem', fontWeight: 'bold' }}>{analytics.total_clicks}</div>
            <div style={{ fontSize: '0.875rem', color: '#666' }}>Total Clicks</div>
          </Box>
          <Box sx={{ p: 2, bgcolor: '#f9f9f9', borderRadius: 2 }}>
            <div style={{ fontSize: '2rem', fontWeight: 'bold' }}>{analytics.avg_clicks_per_link}</div>
            <div style={{ fontSize: '0.875rem', color: '#666' }}>Avg Clicks/Link</div>
          </Box>
          <Box sx={{ p: 2, bgcolor: '#f9f9f9', borderRadius: 2 }}>
            <div style={{ fontSize: '2rem', fontWeight: 'bold' }}>{analytics.active_links}</div>
            <div style={{ fontSize: '0.875rem', color: '#666' }}>Active Links</div>
          </Box>
        </Box>
      )}

      {/* Links Table */}
      <Table>
        <TableHead>
          <TableRow>
            <TableCell>Target URL</TableCell>
            <TableCell>Anchor Texts</TableCell>
            <TableCell>Priority</TableCell>
            <TableCell>Clicks</TableCell>
            <TableCell>Status</TableCell>
            <TableCell>Actions</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {links?.map((link) => (
            <TableRow key={link.id}>
              <TableCell>
                <a href={link.target_url} target="_blank" rel="noopener noreferrer">
                  {link.target_url.replace('https://app.serelo.artemisinnovations.co.za/', '')}
                </a>
              </TableCell>
              <TableCell>
                {link.anchor_texts.slice(0, 2).map((text, i) => (
                  <Chip key={i} label={text} size="small" sx={{ mr: 0.5 }} />
                ))}
                {link.anchor_texts.length > 2 && (
                  <span style={{ fontSize: '0.75rem', color: '#666' }}>
                    +{link.anchor_texts.length - 2} more
                  </span>
                )}
              </TableCell>
              <TableCell>
                <Chip
                  label={link.priority}
                  size="small"
                  color={link.priority >= 7 ? 'error' : link.priority >= 4 ? 'warning' : 'default'}
                />
              </TableCell>
              <TableCell>
                <Box sx={{ display: 'flex', alignItems: 'center' }}>
                  <TrendingUp fontSize="small" sx={{ mr: 0.5, color: '#666' }} />
                  {link.click_count || 0}
                </Box>
              </TableCell>
              <TableCell>
                <Chip
                  label={link.is_active ? 'Active' : 'Inactive'}
                  size="small"
                  color={link.is_active ? 'success' : 'default'}
                />
              </TableCell>
              <TableCell>
                <IconButton
                  size="small"
                  onClick={() => {
                    setEditingLink(link);
                    setEditDialogOpen(true);
                  }}
                >
                  <Edit fontSize="small" />
                </IconButton>
                <IconButton
                  size="small"
                  color="error"
                  onClick={() => deleteMutation.mutate(link.id)}
                >
                  <Delete fontSize="small" />
                </IconButton>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>

      {/* Edit/Create Dialog */}
      <InternalLinkDialog
        open={editDialogOpen}
        onClose={() => setEditDialogOpen(false)}
        link={editingLink}
        onSave={(data) => createMutation.mutate(data)}
      />
    </Container>
  );
}
```

**File:** `frontend/src/components/posts/LinkSuggestionsPanel.tsx`

```tsx
import React from 'react';
import { Box, Button, List, ListItem, Chip, Alert, CircularProgress } from '@mui/material';
import { Link as LinkIcon, Check } from '@mui/icons-material';
import { useQuery, useMutation } from '@tanstack/react-query';
import { linkService } from '@/services/api';

interface LinkSuggestionsPanelProps {
  postId: string;
  onLinksInserted?: () => void;
}

export function LinkSuggestionsPanel({ postId, onLinksInserted }: LinkSuggestionsPanelProps) {
  const { data: suggestions, isLoading } = useQuery(
    ['link-suggestions', postId],
    () => linkService.getSuggestions(postId)
  );

  const insertMutation = useMutation({
    mutationFn: () => linkService.autoInsertLinks(postId),
    onSuccess: () => {
      onLinksInserted?.();
      alert('Links inserted successfully!');
    },
  });

  if (isLoading) return <CircularProgress />;

  if (!suggestions || suggestions.length === 0) {
    return (
      <Alert severity="info">
        No internal link suggestions found. Add links to your library to get suggestions.
      </Alert>
    );
  }

  return (
    <Box sx={{ border: '1px solid #ddd', borderRadius: 2, p: 2 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
        <h3 style={{ margin: 0 }}>Internal Link Suggestions</h3>
        <Button
          size="small"
          variant="contained"
          startIcon={<LinkIcon />}
          onClick={() => insertMutation.mutate()}
          disabled={insertMutation.isLoading}
        >
          {insertMutation.isLoading ? 'Inserting...' : 'Insert All'}
        </Button>
      </Box>

      <Alert severity="info" sx={{ mb: 2, fontSize: '0.875rem' }}>
        {suggestions.length} link{suggestions.length > 1 ? 's' : ''} suggested based on your content.
        Click "Insert All" to automatically add them.
      </Alert>

      <List dense>
        {suggestions.map((suggestion, index) => (
          <ListItem key={index} sx={{ display: 'flex', alignItems: 'flex-start', gap: 1 }}>
            <Check fontSize="small" sx={{ color: 'green', mt: 0.5 }} />
            <Box sx={{ flex: 1 }}>
              <div style={{ fontWeight: 'bold' }}>{suggestion.match_text}</div>
              <div style={{ fontSize: '0.875rem', color: '#666' }}>
                → {suggestion.target_url.replace('https://app.serelo.artemisinnovations.co.za/', '')}
              </div>
              <Box sx={{ mt: 0.5 }}>
                <Chip
                  label={`Priority: ${suggestion.priority}`}
                  size="small"
                  sx={{ mr: 0.5 }}
                />
                <Chip
                  label={`${Math.round(suggestion.confidence * 100)}% match`}
                  size="small"
                />
              </Box>
            </Box>
          </ListItem>
        ))}
      </List>
    </Box>
  );
}
```

## Testing

### Backend Testing

```python
# tests/unit/test_linking_engine.py
import pytest
from app.services.linking_engine import LinkingEngine

@pytest.mark.asyncio
async def test_suggest_links():
    engine = LinkingEngine(mock_link_service)
    post = Post(
        body_md="AI content generation is powerful. Use automated content tools for efficiency.",
        ...
    )

    suggestions = await engine.suggest_links(post, user_id="123")

    assert len(suggestions) > 0
    assert suggestions[0]['anchor_text'] in ['AI content generation', 'automated content']
    assert suggestions[0]['confidence'] >= 0.75

@pytest.mark.asyncio
async def test_auto_insert_links():
    engine = LinkingEngine(mock_link_service)
    post = Post(body_md="Learn about AI content generation today.")

    updated_md = await engine.auto_insert_links(post, user_id="123")

    assert '[AI content generation]' in updated_md
    assert '](https://app.serelo.artemisinnovations.co.za//features/ai)' in updated_md

@pytest.mark.asyncio
async def test_optimal_link_count():
    engine = LinkingEngine(mock_link_service)

    # Short post (500 words ~2500 chars) → 2-3 links
    assert engine._calculate_optimal_link_count(2500) == 2

    # Medium post (1500 words ~7500 chars) → 7-8 links
    assert engine._calculate_optimal_link_count(7500) == 7
```

### Manual Testing Checklist

- [ ] Create internal link in library
- [ ] Generate post with matching keywords
- [ ] View link suggestions panel
- [ ] Click "Insert All" - Links added to markdown
- [ ] Verify link density (3-5 per 1000 words)
- [ ] Check no overlapping links
- [ ] Track link clicks from published posts
- [ ] View link analytics dashboard

## Rollout

1. **Phase 1:** API endpoints (3 days) - Deploy backend
2. **Phase 2:** Linking engine (5 days) - Deploy backend
3. **Phase 3:** Frontend UI (4 days) - Deploy frontend
4. **Testing:** (2 days) - End-to-end testing

## Success Criteria

- ✅ Internal link library CRUD operations working
- ✅ Link suggestion engine finds relevant matches
- ✅ Auto-insert maintains optimal link density (3-5 per 1000 words)
- ✅ No overlapping links within 150 characters
- ✅ Link analytics tracking (clicks, top performers)
- ✅ User can manually add/edit/delete links in library
- ✅ Link suggestions shown in post editor

## Estimated Time

- **Total:** 2-3 weeks (1 backend engineer)
  - API endpoints: 3 days
  - Linking engine: 5 days
  - Frontend UI: 4 days
  - Testing: 2 days
  - Documentation: 1 day

## Dependencies

- Internal link data models (already exist)
- MongoDB for link storage
- Frontend integration in post editor

## Future Enhancements

1. **Broken Link Checker:** Crawl target URLs, alert on 404s
2. **Link Equity Distribution:** Visualize which pages receive most internal links
3. **Competitor Analysis:** Analyze competitor sites' internal linking strategy
4. **Contextual Relevance:** Use NLP to ensure links are contextually appropriate
5. **Link Anchor Diversity:** Warn if same anchor text overused (avoid over-optimization)
