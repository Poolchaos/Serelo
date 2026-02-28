# SEO & Internal Linking Engine - Technical Specification

**Date**: October 13, 2025
**Status**: Planning Phase
**Priority**: High (Core Feature)
**Architecture Decision**: Hybrid LLM + Deterministic Post-Processing
**Estimated Implementation**: 4-6 weeks (phased rollout)

---

## Executive Summary

This document outlines the design and implementation plan for Serelo's **world-class SEO and internal linking engine**. This is a foundational feature that will differentiate us in the AI content generation market by:

1. **Automated Internal Linking** - Building topical maps and ensuring new content integrates seamlessly with existing site structure
2. **Intelligent Anchor Text Management** - Context-aware placement with strict rule enforcement
3. **Content Briefs with SERP Analysis** - Competitive intelligence to match top-ranking content
4. **NLP Keyword Analysis** - Related terms and semantic keyword recommendations

### Architecture Philosophy

**Hybrid Approach: LLM Context + Deterministic Rules**

- **LLM Role**: Contextual understanding and opportunity identification
  - Suggests link opportunities: `[link_opportunity: topic="API security best practices"]`
  - Identifies semantic relationships in content
  - Proposes relevant related keywords

- **Post-Processor Role**: Rule enforcement and validation
  - Searches internal link graph for actual best URL
  - Applies diversity and density rules (e.g., 2-4 links per 1000 words)
  - Validates URLs, handles collisions, enforces accessibility
  - Deterministic, testable, verifiable

**Why This Approach:**
- ✅ Reliable: No LLM hallucination of URLs
- ✅ Verifiable: All rules are unit-testable
- ✅ Flexible: Rules can be updated without prompt engineering
- ✅ Transparent: Users see exactly why each link was added/rejected
- ❌ Rejects: Pure prompt-based linking (unreliable, violates verify-always principle)

---

## Table of Contents

1. [Competitive Intelligence Baseline](#competitive-intelligence-baseline)
2. [Feature Overview & Scope](#feature-overview--scope)
3. [Data Models](#data-models)
4. [Anchor & Linking Rules Engine](#anchor--linking-rules-engine)
5. [Internal Linking Strategy](#internal-linking-strategy)
6. [External Linking Policy](#external-linking-policy)
7. [Content Brief & SERP Analysis](#content-brief--serp-analysis)
8. [NLP Keyword Analysis](#nlp-keyword-analysis)
9. [UX Specifications](#ux-specifications)
10. [Implementation Plan](#implementation-plan)
11. [Test Strategy](#test-strategy)
12. [Prioritized Backlog](#prioritized-backlog)

---

## 1. Competitive Intelligence Baseline

### What World-Class Tools Provide

Based on industry analysis and competitive intelligence, leading SEO content tools excel in three core areas:

#### 1.1 Automated Internal Linking

**Capability**: Build a topical map of the user's site and ensure new content is strategically linked.

**Key Features**:
- Site crawling to discover existing content
- Topic clustering (group related content)
- Link opportunity identification (orphan pages, high-authority pages)
- Automatic anchor text suggestions based on target page content
- Link diversity rules (avoid over-optimization)

**Our Implementation Target**:
- ✅ Support CSV/manual URL import for internal link library
- ✅ Topic-based matching (semantic similarity)
- ✅ Configurable linking density (links per 1000 words)
- ✅ Collision handling (overlapping anchor text)
- 🔮 Future: Site crawling capability

#### 1.2 Content Briefs with SERP Analysis

**Capability**: Analyze top-ranking pages for target keyword and extract competitive intelligence.

**Key Features**:
- Top 10 SERP analysis for given keyword
- Word count ranges of top performers
- Heading structure analysis (H2/H3 patterns)
- Key topics/subtopics covered by competitors
- Questions being answered
- Media usage (images, videos, infographics)

**Our Implementation Target**:
- ✅ Phase 1: Manual content brief input (topics, keywords, structure)
- ✅ Phase 2: SERP scraping with respect to ToS/robots.txt
- ✅ Extract: word counts, headings, key topics
- 🔮 Future: Automated competitor content gap analysis

#### 1.3 Keyword Density & NLP Analysis

**Capability**: Ensure content includes semantically related terms for topical authority.

**Key Features**:
- Primary keyword density tracking
- NLP/LSI keyword suggestions (related terms)
- TF-IDF analysis (term importance)
- Keyword placement recommendations (title, H2s, first paragraph)
- Over-optimization warnings

**Our Implementation Target**:
- ✅ Primary keyword density calculation
- ✅ NLP keyword suggestions (via LLM)
- ✅ Placement verification (keyword in title, meta, first 100 words)
- ✅ Over-optimization warnings (density > 3%)
- 🔮 Future: TF-IDF competitive analysis

---

## 2. Feature Overview & Scope

### 2.1 Core Features (Phase 1 - This Release)

#### ✅ Anchor Text Rules Engine
- Multiple rule types: `link-all`, `link-first-n`, `link-range`, `link-none`
- Per-article and bulk configuration
- Density caps (default: 2-4 links per 1000 words)
- Collision handling (overlapping anchors, case sensitivity)
- Exclusion zones (headings, existing links, code blocks)

#### ✅ Internal Linking System
- Internal link library (CSV import or manual entry)
- URL validation and deduplication
- Semantic matching (LLM-suggested, rules-enforced)
- Whitelist/blacklist support
- Link diversity tracking (avoid linking same page repeatedly)

#### ✅ External Linking Policy
- Authoritative domain allowlist
- Max external links per article
- Automatic `rel="noopener noreferrer"` for security
- Broken link validation (optional pre-check)

#### ✅ Content Brief System
- Manual input: target keyword, topics, structure
- Suggested word count ranges
- Heading structure templates
- Required subtopics checklist

#### ✅ NLP Keyword Analysis
- Related keyword suggestions (LLM-powered)
- Keyword placement verification
- Density calculations and warnings

### 2.2 Future Features (Phase 2+)

- 🔮 Automated SERP analysis and scraping
- 🔮 Site crawler for automatic internal link discovery
- 🔮 TF-IDF competitive analysis
- 🔮 Content gap identification
- 🔮 Automatic image alt text generation
- 🔮 Schema markup generation

---

## 3. Data Models

### 3.1 New Database Collections

#### `internal_links` Collection

Stores the user's internal link library for a project.

```python
{
  "_id": ObjectId("..."),
  "projectId": ObjectId("..."),
  "userId": ObjectId("..."),
  "url": "https://example.com/api-security-guide",
  "title": "Complete API Security Guide",
  "description": "Comprehensive guide covering OAuth, JWT, rate limiting...",
  "topics": ["API security", "OAuth", "authentication", "JWT"],
  "keywords": ["API security", "REST API security", "API authentication"],
  "priority": "high",  # high, medium, low
  "status": "active",  # active, archived
  "linkCount": 0,  # How many times this URL has been linked to
  "lastLinkedAt": null,  # ISO timestamp
  "createdAt": "2025-10-13T10:00:00Z",
  "updatedAt": "2025-10-13T10:00:00Z"
}
```

**Indexes**:
- `{"projectId": 1, "status": 1}`
- `{"projectId": 1, "keywords": 1}`
- `{"url": 1}` (unique)

#### `link_rules` Collection

Stores anchor text and linking rules per project.

```python
{
  "_id": ObjectId("..."),
  "projectId": ObjectId("..."),
  "userId": ObjectId("..."),
  "name": "Default Internal Linking",
  "ruleType": "link-range",  # link-all, link-first-n, link-range, link-none
  "config": {
    "min": 2,
    "max": 4,
    "perWords": 1000,  # Links per 1000 words
    "caseSensitive": false,
    "matchPlurals": true,
    "excludeZones": ["heading", "existing_link", "code", "blockquote"],
    "openInNewTab": false,
    "relAttributes": ["noopener"]
  },
  "targets": [
    {
      "anchorText": "API security",
      "variations": ["API security", "securing APIs", "API protection"],
      "targetUrl": "https://example.com/api-security-guide",
      "priority": "high",
      "nofollow": false
    }
  ],
  "isDefault": true,
  "createdAt": "2025-10-13T10:00:00Z",
  "updatedAt": "2025-10-13T10:00:00Z"
}
```

#### `content_briefs` Collection

Stores SERP analysis and content requirements.

```python
{
  "_id": ObjectId("..."),
  "projectId": ObjectId("..."),
  "userId": ObjectId("..."),
  "targetKeyword": "API security best practices",
  "wordCountRange": {"min": 2000, "max": 3500},
  "headingStructure": [
    {"level": "h2", "text": "What is API Security?"},
    {"level": "h2", "text": "Top 10 API Security Threats"},
    {"level": "h3", "text": "1. Broken Authentication"}
  ],
  "requiredTopics": [
    "OAuth 2.0",
    "JWT tokens",
    "Rate limiting",
    "Input validation"
  ],
  "nlpKeywords": [
    "API authentication",
    "access control",
    "encryption",
    "API gateway"
  ],
  "serpAnalysis": {
    "analyzedAt": "2025-10-13T10:00:00Z",
    "topResults": [
      {
        "rank": 1,
        "url": "https://example.com/api-security",
        "title": "API Security Best Practices Guide",
        "wordCount": 2800,
        "headingCount": 15
      }
    ],
    "avgWordCount": 2600,
    "commonTopics": ["Authentication", "Authorization", "Encryption"]
  },
  "createdAt": "2025-10-13T10:00:00Z"
}
```

### 3.2 Enhanced Existing Models

#### Update `posts` Collection

Add new fields for linking tracking:

```python
{
  # ... existing fields ...
  "linkingMetadata": {
    "internalLinksAdded": 3,
    "externalLinksAdded": 1,
    "linkOpportunities": [
      {
        "suggestedAnchor": "API security best practices",
        "context": "When implementing REST APIs...",
        "status": "applied",  # applied, rejected, pending
        "targetUrl": "https://example.com/api-security",
        "appliedAt": "2025-10-13T10:00:00Z"
      }
    ],
    "linkDensity": 3.2,  # Links per 1000 words
    "keywordDensity": {
      "API security": 2.1,
      "authentication": 1.8
    }
  },
  "contentBriefId": ObjectId("...")  # Reference to content_briefs
}
```

---

## 4. Anchor & Linking Rules Engine

### 4.1 Rule Types

#### `link-none`
**Behavior**: No automatic linking. User manually adds all links.

**Use Case**: Maximum control, editorial content, legal/medical content requiring review.

**Configuration**: N/A

#### `link-all`
**Behavior**: Link every occurrence of anchor text (with exclusions).

**Use Case**: Aggressive SEO, cornerstone content linking, brand terms.

**Configuration**:
```python
{
  "ruleType": "link-all",
  "excludeZones": ["heading", "existing_link", "code"],
  "maxPerPage": null  # No cap
}
```

**Example**:
- Anchor: "dog shampoo"
- Content: "Best dog shampoo brands... Our dog shampoo review... Try natural dog shampoo"
- Result: All 3 instances linked

#### `link-first-n`
**Behavior**: Link the first N occurrences of anchor text.

**Use Case**: Natural-looking linking, avoid over-optimization.

**Configuration**:
```python
{
  "ruleType": "link-first-n",
  "n": 2,
  "prioritizeHeadings": false  # If true, prioritize heading proximity
}
```

**Example**:
- Anchor: "dog shampoo", n=2
- Content: "Best dog shampoo brands... Our dog shampoo review... Try natural dog shampoo"
- Result: First 2 instances linked, 3rd unlinked

#### `link-range`
**Behavior**: Link between min-max occurrences, distributed evenly.

**Use Case**: Natural distribution, density control.

**Configuration**:
```python
{
  "ruleType": "link-range",
  "min": 2,
  "max": 4,
  "perWords": 1000,  # Per 1000 words
  "distribution": "even"  # even, front-loaded, back-loaded
}
```

**Example**:
- Anchor: "dog shampoo", min=2, max=4, perWords=1000
- Content: 2500 words with 8 occurrences
- Result: Link 5-10 instances (2-4 per 1000 words), evenly distributed

### 4.2 Collision Handling

#### Overlapping Anchors

**Problem**: "API security best practices" and "API security" overlap.

**Solution**: Longest match wins (greedy algorithm).

```python
# Text: "Learn API security best practices for REST APIs"
# Rules:
# - "API security" → /api-security
# - "API security best practices" → /api-security-guide

# Result: Link "API security best practices" (longer)
# Output: "Learn <a href='/api-security-guide'>API security best practices</a> for REST APIs"
```

#### Case Sensitivity

**Configuration**:
```python
{
  "caseSensitive": false  # Default: case-insensitive
}
```

**Behavior**:
- `caseSensitive: false` → "API Security", "api security", "Api Security" all match
- `caseSensitive: true` → Only exact case matches

#### Plural/Singular Forms

**Configuration**:
```python
{
  "matchPlurals": true  # Default: true
}
```

**Behavior**:
- Anchor: "dog shampoo"
- Matches: "dog shampoo", "dog shampoos" (if enabled)

**Implementation**: Use simple regex `s?$` for English plurals.

### 4.3 Exclusion Zones

#### Zones Where Links Are Never Added

1. **Headings**: `<h1>`, `<h2>`, `<h3>`, `<h4>`, `<h5>`, `<h6>`
   - Reason: Headings should be clickable themselves, not contain nested links

2. **Existing Links**: `<a>` tags
   - Reason: Cannot nest links (invalid HTML)

3. **Code Blocks**: `<code>`, `<pre>`
   - Reason: Code examples should remain untouched

4. **Blockquotes**: `<blockquote>`
   - Reason: Quoted text should not be modified

5. **Strong/Em (optional)**: `<strong>`, `<em>`, `<b>`, `<i>`
   - Reason: User may want to avoid double-emphasis
   - Configuration: `excludeEmphasis: true/false`

**Implementation**: Parse HTML, identify zones, exclude from matching.

### 4.4 Density Caps

**Purpose**: Avoid over-linking (Google penalty risk).

**Industry Standard**: 2-4 internal links per 1000 words, 1-2 external links per 1000 words.

**Configuration**:
```python
{
  "densityCaps": {
    "internalLinksPerK": {"min": 2, "max": 4},
    "externalLinksPerK": {"min": 1, "max": 2},
    "enforcement": "soft"  # soft: warn, hard: block
  }
}
```

**Behavior**:
- Calculate article word count
- Calculate allowed link range
- If range exceeded, either warn (soft) or reject (hard)

**Example**:
- Article: 3000 words
- Internal cap: 2-4 per 1000 = 6-12 allowed
- If 15 opportunities exist, only apply top 12 by priority

### 4.5 Link Attributes

#### `rel` Attribute Options

```python
{
  "relAttributes": ["noopener", "noreferrer"],  # For external links
  "nofollow": false  # Per-link override
}
```

**Automatic Behavior**:
- External links: Always add `rel="noopener"` for security
- Optional: Add `noreferrer` to hide referrer
- Sponsored links: Add `rel="sponsored"`
- User-generated: Add `rel="ugc"`

#### `target` Attribute

```python
{
  "openInNewTab": true  # Opens external links in new tab
}
```

**Behavior**:
- Internal links: Same tab (default)
- External links: New tab if `openInNewTab: true`

#### Hash Fragments

```python
{
  "anchorText": "API authentication",
  "targetUrl": "https://example.com/api-guide#authentication"
}
```

**Support**: Yes, full fragment support.

### 4.6 URL Validation

#### Validation Rules

1. **Format**: Valid HTTP/HTTPS URL
2. **Duplicate Prevention**: Same URL max 2x per article (configurable)
3. **Broken Link Check** (optional): HTTP HEAD request to verify 200 status
4. **Internal vs External**: Domain matching to determine category

**Implementation**:
```python
from urllib.parse import urlparse

def validate_url(url: str, internal_domains: List[str]) -> dict:
    """Validate URL and categorize."""
    parsed = urlparse(url)

    # Format check
    if parsed.scheme not in ["http", "https"]:
        return {"valid": false, "error": "Invalid scheme"}

    # Categorize
    is_internal = parsed.netloc in internal_domains

    return {
        "valid": true,
        "category": "internal" if is_internal else "external",
        "url": url,
        "domain": parsed.netloc
    }
```

### 4.7 Accessibility

#### Link Text Clarity

**Rule**: Avoid vague anchor text like "click here", "read more", "this".

**Validation**:
```python
VAGUE_ANCHORS = ["click here", "here", "read more", "this", "link", "more"]

def validate_anchor_text(anchor: str) -> bool:
    """Check if anchor text is descriptive."""
    return anchor.lower() not in VAGUE_ANCHORS
```

**Behavior**: Warn if vague anchor detected, suggest alternative.

#### Alt Text for Link Images

If link contains `<img>` without `alt`, require alt text:

```html
<!-- Bad -->
<a href="/api-guide"><img src="icon.png"></a>

<!-- Good -->
<a href="/api-guide"><img src="icon.png" alt="API Security Guide"></a>
```

---

## 5. Internal Linking Strategy

### 5.1 Internal Link Library

#### Data Structure (see `internal_links` collection above)

**Key Fields**:
- `url`: Target URL
- `title`: Page title
- `topics`: List of topics (for semantic matching)
- `keywords`: List of keywords (for exact matching)
- `priority`: high/medium/low (determines selection in conflicts)
- `linkCount`: Tracking metric (avoid over-linking same page)

#### Import Methods

**1. CSV Import**

Format:
```csv
url,title,description,topics,keywords,priority
https://example.com/api-guide,API Security Guide,Complete guide...,API security|OAuth|JWT,API security|REST security,high
```

**2. Manual Entry**

Form fields:
- URL (required)
- Title (required)
- Description (optional)
- Topics (comma-separated)
- Keywords (comma-separated)
- Priority (dropdown: high/medium/low)

**3. Site Crawl** (Future)

Automatically discover pages via sitemap or crawler.

### 5.2 Semantic Matching

#### LLM Role: Suggest Opportunities

During content generation, LLM inserts markers:

```
[link_opportunity: topic="API security best practices" context="When implementing REST APIs, following security best practices is crucial..."]
```

**Prompt Addition**:
```
When writing, identify 3-5 opportunities where internal links would add value. Use this format:
[link_opportunity: topic="<topic>" context="<surrounding sentence>"]
```

#### Post-Processor Role: Find Best Match

```python
async def find_best_internal_link(
    opportunity: dict,
    internal_links: List[dict],
    already_linked: Set[str]
) -> Optional[dict]:
    """
    Find best matching internal link for opportunity.

    Args:
        opportunity: {topic, context}
        internal_links: Available internal links for project
        already_linked: URLs already used in this article

    Returns:
        Best matching link or None
    """
    topic = opportunity["topic"]

    # 1. Exact keyword match
    exact_matches = [
        link for link in internal_links
        if topic.lower() in [k.lower() for k in link["keywords"]]
    ]

    # 2. Topic similarity (semantic)
    topic_matches = [
        link for link in internal_links
        if any(t.lower() in topic.lower() or topic.lower() in t.lower()
               for t in link["topics"])
    ]

    # 3. Combine and prioritize
    candidates = exact_matches or topic_matches

    if not candidates:
        return None

    # 4. Apply selection criteria
    # - Prefer high priority
    # - Prefer less-linked pages (distribute link equity)
    # - Avoid already-linked URLs (max 2x per article)

    candidates = [c for c in candidates if c["url"] not in already_linked]
    candidates.sort(
        key=lambda x: (
            x["priority"] == "high",
            -x["linkCount"]  # Negative for ascending
        ),
        reverse=True
    )

    return candidates[0] if candidates else None
```

### 5.3 Whitelist/Blacklist

#### Whitelist

**Use Case**: Only link to approved pages (curated list).

```python
{
  "whitelistMode": true,
  "whitelistedUrls": [
    "https://example.com/api-guide",
    "https://example.com/security-checklist"
  ]
}
```

**Behavior**: Only URLs in whitelist are considered for linking.

#### Blacklist

**Use Case**: Never link to certain pages (competitors, outdated content).

```python
{
  "blacklistedUrls": [
    "https://example.com/old-guide",
    "https://competitor.com/*"
  ],
  "blacklistPatterns": ["*/draft/*", "*/preview/*"]
}
```

**Behavior**: URLs matching blacklist are excluded.

### 5.4 Link Diversity

**Problem**: Don't link to same page repeatedly across content.

**Solution**: Track `linkCount` in `internal_links` collection.

**Algorithm**:
```python
def calculate_link_score(link: dict) -> float:
    """
    Calculate priority score for link selection.
    Higher score = better candidate.
    """
    score = 0

    # Priority weight
    if link["priority"] == "high":
        score += 10
    elif link["priority"] == "medium":
        score += 5

    # Penalize frequently-linked pages
    score -= link["linkCount"] * 0.5

    # Boost recent updates
    days_since_update = (now() - link["updatedAt"]).days
    score += max(0, 30 - days_since_update) * 0.1

    return score
```

---

## 6. External Linking Policy

### 6.1 Authoritative Domain Allowlist

**Purpose**: Only link to trusted, authoritative sources.

**Configuration**:
```python
{
  "externalLinking": {
    "enabled": true,
    "allowlistMode": true,  # If true, only allowlisted domains
    "allowedDomains": [
      "developer.mozilla.org",
      "docs.python.org",
      "owasp.org",
      "wikipedia.org",
      "github.com"
    ],
    "autoApprove": ["gov", "edu", "org"]  # TLDs to auto-allow
  }
}
```

**Behavior**:
- If `allowlistMode: true`, only domains in `allowedDomains` are linked
- If `allowlistMode: false`, any domain except blacklisted
- Auto-approve: .gov, .edu, .org domains (configurable)

### 6.2 Density Limits

**Industry Standard**: 1-2 external links per 1000 words.

**Configuration**:
```python
{
  "externalLinksPerK": {"min": 1, "max": 2}
}
```

**Enforcement**:
- Calculate article word count
- Calculate allowed external link range
- Prioritize most authoritative domains if limit exceeded

### 6.3 Security Attributes

**Automatic Addition**:
```html
<a href="https://external.com" rel="noopener noreferrer" target="_blank">
```

**Attributes**:
- `rel="noopener"`: Prevents `window.opener` hijacking (security)
- `rel="noreferrer"`: Hides referrer (optional privacy)
- `target="_blank"`: Opens in new tab (UX preference)

**Exceptions**:
- Sponsored links: `rel="sponsored noopener"`
- User-generated: `rel="ugc noopener"`

### 6.4 Broken Link Prevention

**Optional Feature**: Pre-check external URLs before linking.

**Implementation**:
```python
import aiohttp
from typing import Optional

async def check_url_status(url: str, timeout: int = 5) -> dict:
    """
    Check if URL is accessible.

    Returns:
        {
          "url": str,
          "status": int,  # HTTP status code
          "accessible": bool,
          "error": Optional[str]
        }
    """
    try:
        async with aiohttp.ClientSession() as session:
            async with session.head(url, timeout=timeout) as response:
                return {
                    "url": url,
                    "status": response.status,
                    "accessible": response.status < 400,
                    "error": None
                }
    except Exception as e:
        return {
            "url": url,
            "status": 0,
            "accessible": False,
            "error": str(e)
        }
```

**Configuration**:
```python
{
  "brokenLinkCheck": {
    "enabled": false,  # Default: disabled (performance)
    "cacheResults": true,  # Cache results for 24h
    "timeout": 5  # Seconds
  }
}
```

### 6.5 External Link Selection Criteria

**When LLM Suggests External Link**:

Marker format:
```
[external_link: topic="OWASP API Security Top 10" authority="high"]
```

**Post-Processor Logic**:
1. Check if topic matches allowlisted domain
2. Construct likely URL (e.g., owasp.org for OWASP)
3. Validate URL accessibility (if enabled)
4. Apply density limit
5. Insert link with security attributes

**Example Flow**:
```python
# LLM suggests: [external_link: topic="OWASP API Security Top 10"]
# Post-processor:
# 1. Search allowlist for "owasp.org"
# 2. Construct URL: https://owasp.org/api-security/
# 3. Check accessibility (200 OK)
# 4. Check density: 1/2000 words = 0.5 per K (✓ within limit)
# 5. Insert: <a href="https://owasp.org/api-security/" rel="noopener" target="_blank">OWASP API Security Top 10</a>
```

---

## 7. Content Brief & SERP Analysis

### 7.1 Content Brief Structure

**Purpose**: Provide competitive intelligence and requirements before generation.

**Data Model**: See `content_briefs` collection above.

#### Manual Content Brief

**User Inputs**:
1. **Target Keyword** (required)
   - Primary keyword to rank for
   - Example: "API security best practices"

2. **Word Count Range** (optional)
   - Suggested range based on competitors
   - Example: 2000-3500 words

3. **Heading Structure** (optional)
   - Suggested H2/H3 outline
   - Example:
     ```
     ## What is API Security?
     ## Top 10 API Security Threats
     ### 1. Broken Authentication
     ### 2. Broken Authorization
     ## API Security Best Practices
     ### Use OAuth 2.0
     ### Implement Rate Limiting
     ```

4. **Required Topics** (optional)
   - Subtopics that must be covered
   - Example: ["OAuth 2.0", "JWT tokens", "Rate limiting"]

5. **NLP Keywords** (optional)
   - Related terms to include
   - Example: ["API authentication", "access control", "encryption"]

### 7.2 SERP Analysis (Future Phase 2)

**Automated Analysis Steps**:

1. **Query Google Search API** (or scrape with respect to robots.txt)
   - Target keyword
   - Get top 10 results

2. **Extract Metadata**:
   ```python
   {
     "rank": 1,
     "url": "https://example.com/api-security",
     "title": "API Security Best Practices Guide",
     "metaDescription": "Learn the top 10...",
     "wordCount": 2800,
     "headingCount": 15,
     "imageCount": 5,
     "videoCount": 1
   }
   ```

3. **Aggregate Insights**:
   - Average word count: 2600
   - Common topics: ["Authentication", "Authorization", "Encryption"]
   - Heading patterns: Most use "Top X" lists
   - Media usage: 80% include images

4. **Generate Recommendations**:
   ```python
   {
     "recommendedWordCount": {"min": 2400, "max": 3000},
     "suggestedHeadings": [...],
     "topicsToInclude": [...],
     "mediaRecommendations": {
       "images": {"min": 3, "max": 6},
       "videos": {"min": 0, "max": 1}
     }
   }
   ```

### 7.3 Integration with Generation

**Content Brief → Generation Prompt**:

```python
def build_generation_prompt_with_brief(
    topic: str,
    brief: dict,
    sources: List[str]
) -> str:
    """Build prompt incorporating content brief."""

    prompt = f"Write a comprehensive article about: {topic}\n\n"

    # Add word count guidance
    if brief.get("wordCountRange"):
        wc = brief["wordCountRange"]
        prompt += f"Target word count: {wc['min']}-{wc['max']} words\n"

    # Add heading structure
    if brief.get("headingStructure"):
        prompt += "\nFollow this structure:\n"
        for h in brief["headingStructure"]:
            indent = "  " * (int(h["level"][1]) - 2)
            prompt += f"{indent}- {h['text']}\n"

    # Add required topics
    if brief.get("requiredTopics"):
        prompt += "\nMust cover these topics:\n"
        for topic in brief["requiredTopics"]:
            prompt += f"- {topic}\n"

    # Add NLP keywords
    if brief.get("nlpKeywords"):
        prompt += "\nInclude these related terms naturally:\n"
        for kw in brief["nlpKeywords"]:
            prompt += f"- {kw}\n"

    # Add internal linking opportunities instruction
    prompt += "\n[LINKING INSTRUCTION: When writing, identify 3-5 "
    prompt += "opportunities where internal links would add value. "
    prompt += 'Use format: [link_opportunity: topic="<topic>" '
    prompt += 'context="<sentence>"]]\n'

    return prompt
```

---

## 8. NLP Keyword Analysis

### 8.1 Related Keyword Generation

**LLM Role**: Generate semantically related keywords.

**Prompt Template**:
```
Given the primary keyword "{primary_keyword}", generate 10-15 related keywords and phrases that should naturally appear in an article about this topic.

Focus on:
- Synonyms and variations
- Related concepts
- Technical terms
- Common questions

Return as JSON array: ["keyword1", "keyword2", ...]
```

**Example**:
```python
primary_keyword = "API security"
related_keywords = [
    "API authentication",
    "REST API security",
    "API authorization",
    "OAuth 2.0",
    "JWT tokens",
    "API rate limiting",
    "API encryption",
    "secure API design",
    "API access control",
    "API vulnerabilities"
]
```

### 8.2 Keyword Density Calculation

**Formula**:
```
Keyword Density (%) = (Keyword Count / Total Words) * 100
```

**Target Range**: 1-3% for primary keyword.

**Implementation**:
```python
import re
from typing import Dict

def calculate_keyword_density(
    content: str,
    keywords: List[str]
) -> Dict[str, float]:
    """
    Calculate keyword density for each keyword.

    Args:
        content: Article text
        keywords: List of keywords to analyze

    Returns:
        {keyword: density_percentage}
    """
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', content)

    # Count total words
    words = re.findall(r'\b\w+\b', text.lower())
    total_words = len(words)

    if total_words == 0:
        return {}

    densities = {}
    for keyword in keywords:
        # Count keyword occurrences (case-insensitive)
        count = content.lower().count(keyword.lower())
        density = (count / total_words) * 100
        densities[keyword] = round(density, 2)

    return densities
```

**Usage**:
```python
content = "<p>API security is crucial...</p>"  # 2000 words
keywords = ["API security", "authentication", "OAuth"]

densities = calculate_keyword_density(content, keywords)
# {
#   "API security": 2.1,
#   "authentication": 1.8,
#   "OAuth": 1.2
# }
```

### 8.3 Keyword Placement Verification

**Critical Placements**:
1. **Title**: Primary keyword should appear
2. **Meta Description**: Primary keyword should appear
3. **First 100 Words**: Primary keyword should appear
4. **H2 Headings**: Primary keyword or variation in at least one H2
5. **URL Slug**: Primary keyword (hyphenated)

**Implementation**:
```python
def verify_keyword_placement(
    content: dict,  # {title, body, seoMetadata}
    primary_keyword: str
) -> Dict[str, bool]:
    """
    Verify keyword appears in critical locations.

    Returns:
        {
          "inTitle": bool,
          "inMetaDescription": bool,
          "inFirst100Words": bool,
          "inH2": bool,
          "inSlug": bool,
          "score": int  # 0-5
        }
    """
    kw_lower = primary_keyword.lower()

    results = {
        "inTitle": kw_lower in content["title"].lower(),
        "inMetaDescription": kw_lower in content["seoMetadata"]["metaDescription"].lower(),
        "inFirst100Words": kw_lower in content["body"][:500].lower(),
        "inH2": False,  # Check H2 tags
        "inSlug": kw_lower.replace(" ", "-") in content["seoMetadata"]["slug"]
    }

    # Check H2 headings
    h2_pattern = re.compile(r'<h2[^>]*>(.*?)</h2>', re.IGNORECASE)
    h2_tags = h2_pattern.findall(content["body"])
    results["inH2"] = any(kw_lower in h2.lower() for h2 in h2_tags)

    # Calculate score
    results["score"] = sum(results.values() if isinstance(v, bool) else 0 for v in results.values())

    return results
```

### 8.4 Over-Optimization Warnings

**Warnings**:
1. **High Density**: Primary keyword >3%
2. **Exact Match Repetition**: Same phrase >5x in 100 words
3. **Unnatural Placement**: Keyword in every heading

**Implementation**:
```python
def check_over_optimization(
    content: str,
    primary_keyword: str,
    densities: Dict[str, float]
) -> List[str]:
    """
    Check for over-optimization signals.

    Returns:
        List of warning messages
    """
    warnings = []

    # Check density
    if densities.get(primary_keyword, 0) > 3.0:
        warnings.append(
            f"Primary keyword density ({densities[primary_keyword]}%) "
            f"exceeds recommended 3%. Consider reducing repetition."
        )

    # Check heading saturation
    h_pattern = re.compile(r'<h[1-6][^>]*>(.*?)</h[1-6]>', re.IGNORECASE)
    headings = h_pattern.findall(content)
    kw_in_headings = sum(1 for h in headings if primary_keyword.lower() in h.lower())

    if len(headings) > 0 and kw_in_headings / len(headings) > 0.5:
        warnings.append(
            f"Primary keyword appears in {kw_in_headings}/{len(headings)} "
            f"headings. Consider variation to avoid over-optimization."
        )

    return warnings
```

---

## 9. UX Specifications

### 9.1 Single Post Generation Flow

**Step 1: Content Brief (Optional)**

Fields:
- **Target Keyword** (text input, required if using brief)
  - Placeholder: "e.g., API security best practices"
- **Word Count Range** (min/max number inputs)
  - Defaults: min=1000, max=3000
- **Heading Structure** (textarea, optional)
  - Format: Markdown-style headings
  - Example:
    ```
    ## What is API Security?
    ## Top 10 Threats
    ### 1. Broken Authentication
    ```
- **Required Topics** (multi-line text, comma or newline separated)
  - Placeholder: "OAuth 2.0, JWT tokens, Rate limiting"
- **NLP Keywords** (multi-line text, comma or newline separated)
  - Placeholder: "API authentication, access control, encryption"

**Step 2: SEO & Linking Configuration**

Two Sections: **SEO Settings** and **Linking Rules**

#### SEO Settings
- **Primary Keyword** (text input, required)
  - Placeholder: "API security"
  - Helper text: "This keyword will be optimized in title, meta, and first 100 words"
- **Meta Description** (textarea, optional)
  - Max length: 160 characters
  - Character counter displayed
- **URL Slug** (text input, optional)
  - Auto-generated from title if empty
  - Format: lowercase-with-hyphens

#### Linking Rules (Collapsible "Advanced Options")
- **Enable Internal Linking** (checkbox, default: true)
- **Anchor Text Rules** (dropdown)
  - Options: link-all, link-first-n (n input), link-range (start/end inputs), link-none
  - Default: link-first-n (n=3)
- **Internal Links per 1000 Words** (min/max range slider)
  - Default: min=2, max=4
- **Enable External Linking** (checkbox, default: true)
- **External Links per 1000 Words** (min/max range slider)
  - Default: min=1, max=2
- **Allowed External Domains** (multi-line text, optional)
  - One domain per line
  - Example:
    ```
    developer.mozilla.org
    owasp.org
    wikipedia.org
    ```

**Step 3-6: Existing Flow**
- Step 3: Writing Style & Tone
- Step 4: Media Preferences
- Step 5: Generate
- Step 6: Export Options

**Preview During Generation**:
- Show "Analyzing keywords..." spinner during NLP analysis
- Show "Inserting internal links..." spinner during link post-processing
- Display link count in preview: "✓ 5 internal links, 2 external links added"

---

### 9.2 Bulk CSV Generation Flow

**Enhanced CSV Template**:

```csv
topic,sources,targetKeyword,wordCountMin,wordCountMax,primaryKeyword,anchorTextRule,internalLinksPerK_min,internalLinksPerK_max,externalLinksPerK_min,externalLinksPerK_max,allowedDomains
"API Security Best Practices","https://owasp.org/api-security/","API security",2000,3000,"API security","link-first-n:3",2,4,1,2,"owasp.org,developer.mozilla.org"
"OAuth 2.0 Guide","https://oauth.net/2/","OAuth 2.0",1500,2500,"OAuth 2.0","link-all",3,5,1,2,"oauth.net,tools.ietf.org"
```

**New Fields**:
- `targetKeyword`: Primary keyword to optimize for
- `wordCountMin` / `wordCountMax`: Target range
- `primaryKeyword`: Same as targetKeyword (legacy/alias)
- `anchorTextRule`: Rule type (e.g., "link-first-n:3", "link-all")
- `internalLinksPerK_min` / `internalLinksPerK_max`: Density range
- `externalLinksPerK_min` / `externalLinksPerK_max`: Density range
- `allowedDomains`: Comma-separated list

**Bulk Generation UI**:

1. **Upload CSV** (file input)
   - Validation: Check required columns
   - Show preview: First 3 rows

2. **Global Overrides** (optional, collapsible)
   - **Override Anchor Rule for All** (dropdown, optional)
     - Overrides CSV `anchorTextRule` column
   - **Override Internal Link Density** (range slider, optional)
   - **Override External Link Density** (range slider, optional)

3. **Template Management**
   - **Save Current Configuration as Template** (button)
     - Prompt: "Template Name" (text input)
     - Saves to `bulk_templates` collection
   - **Load Template** (dropdown)
     - Pre-fill CSV fields with template values

4. **Generate All** (button)
   - Shows progress: "Processing article 5 of 20..."
   - Real-time updates: "✓ Article 1 complete (7 links added)"

**Bulk Results Summary**:
```
✓ 20/20 articles generated successfully

Linking Summary:
- Total internal links: 87
- Total external links: 34
- Average keyword density: 2.3%
- Articles with warnings: 2 (over-optimization detected)
```

---

### 9.3 Internal Link Library Management

**New Page**: `/dashboard/link-library`

**Features**:

1. **Manual Entry**
   - **Source Page** (text input)
     - Format: "API Security Guide"
   - **Target URL** (text input)
     - Format: "/guides/api-security"
   - **Anchor Texts** (multi-line text)
     - One per line
     - Example:
       ```
       API security
       API security guide
       secure API design
       ```
   - **Priority** (dropdown: low, medium, high)

2. **CSV Import**
   - **Upload CSV** (file input)
   - Format:
     ```csv
     sourcePage,targetUrl,anchorTexts,priority
     "API Security Guide","/guides/api-security","API security|secure API design|API protection","high"
     ```
   - Delimiter for anchor texts: pipe (`|`)

3. **View/Edit Library**
   - **Table View**: All link opportunities
     - Columns: Source Page, Target URL, Anchor Texts (comma-separated), Priority, Actions
     - Actions: Edit (pencil icon), Delete (trash icon)
   - **Search/Filter**: By source page or target URL
   - **Sort**: By priority, source page (alphabetical)

4. **Future: Site Crawl**
   - Button: "Auto-Discover from Website"
   - Input: Website URL (e.g., "https://mysite.com")
   - Process:
     1. Crawl sitemap.xml
     2. Extract all pages
     3. For each page:
        - Extract title → source page
        - Extract URL → target URL
        - Generate anchor texts (LLM: "Given page title '{title}', suggest 3-5 anchor text variations")
   - Bulk import results

---

### 9.4 Keyword Density Dashboard (Future)

**Location**: Post preview/edit page

**Display**:
- **Primary Keyword Density**: 2.1% (green if 1-3%, orange if 3-4%, red if >4%)
- **Related Keywords**: Table
  | Keyword | Count | Density | Status |
  |---------|-------|---------|--------|
  | API authentication | 12 | 1.8% | ✓ |
  | OAuth 2.0 | 8 | 1.2% | ✓ |
  | JWT tokens | 5 | 0.7% | ⚠️ Low |

- **Placement Checklist**:
  - ✓ Primary keyword in title
  - ✓ Primary keyword in meta description
  - ✓ Primary keyword in first 100 words
  - ✓ Primary keyword in at least one H2
  - ✓ Primary keyword in URL slug

- **Warnings** (if any):
  - ⚠️ Primary keyword density (3.5%) exceeds recommended 3%
  - ⚠️ Primary keyword appears in 4/6 headings (consider variation)

---

## 10. Implementation Plan

### 10.1 Modules & Files to Modify

#### Backend Changes

**1. New Data Models** (`backend/app/models/`)

Create new files:
- `internal_link.py`: InternalLink model
- `link_rule.py`: LinkRule model
- `content_brief.py`: ContentBrief model

**2. Enhanced Schemas** (`backend/app/schemas/`)

Modify existing:
- `post.py`: Add `LinkingConfiguration`, `SEOConfiguration` to `PostGenerateRequest`
- `post.py`: Add `linkingMetadata` to `PostOut`

Create new:
- `linking.py`: `LinkingConfiguration`, `LinkMetadata`, `LinkOpportunity`
- `seo.py`: `SEOConfiguration`, `KeywordDensity`, `PlacementVerification`
- `content_brief.py`: `ContentBriefCreate`, `ContentBriefOut`

**3. New Endpoints** (`backend/app/api/v1/`)

Create new file: `link_library.py`
```python
@router.post("/link-library", response_model=InternalLinkOut)
async def create_link_opportunity(...)

@router.get("/link-library", response_model=List[InternalLinkOut])
async def list_link_opportunities(...)

@router.post("/link-library/csv-import")
async def import_link_opportunities_csv(...)
```

Modify existing: `posts.py`
- Update `generate_post()` to accept `LinkingConfiguration`
- Add keyword density calculation after generation
- Add placement verification

**4. Prompt Engineering** (`backend/app/prompts/`)

Modify: `generation_prompts.py`
- Update `build_generation_prompt()` to include:
  - Content brief instructions
  - Link opportunity markers instruction
  - Target keyword guidance

Example addition:
```python
if linking_config and linking_config.enableInternalLinking:
    prompt += """
    [LINKING INSTRUCTION]
    While writing, identify 3-5 opportunities where internal links would add value to the reader.
    Use this format: [link_opportunity: topic="<topic>" context="<surrounding sentence>"]

    Example: "Securing APIs requires [link_opportunity: topic="OAuth 2.0" context="implementing OAuth 2.0 for authentication"] and rate limiting."
    """
```

**5. Post-Processing** (`backend/app/tasks/`)

Create new file: `linking_processor.py`
```python
async def process_link_opportunities(
    content: str,
    link_library: List[InternalLink],
    linking_config: LinkingConfiguration
) -> Tuple[str, LinkMetadata]:
    """
    Extract [link_opportunity] markers, match against library, insert links.

    Returns:
        (updated_content, link_metadata)
    """
    # 1. Extract markers
    # 2. Semantic matching
    # 3. Apply anchor text rules
    # 4. Enforce density limits
    # 5. Insert links
    # 6. Return updated content + metadata
```

Modify existing: `generation.py`
- After LLM generates content, call `process_link_opportunities()`
- Calculate keyword density
- Verify keyword placement
- Check for over-optimization warnings

**6. Utility Functions** (`backend/app/core/`)

Create new file: `seo_utils.py`
```python
def calculate_keyword_density(content: str, keywords: List[str]) -> Dict[str, float]:
    """Calculate density for each keyword."""

def verify_keyword_placement(content: dict, primary_keyword: str) -> Dict[str, bool]:
    """Verify keyword in critical locations."""

def check_over_optimization(content: str, primary_keyword: str, densities: Dict[str, float]) -> List[str]:
    """Check for over-optimization signals."""
```

---

#### Frontend Changes

**1. New Components** (`frontend/src/components/`)

Create new directory: `frontend/src/components/linking/`
- `LinkingConfig.vue`: Linking configuration form
- `SEOConfig.vue`: SEO configuration form
- `ContentBriefForm.vue`: Content brief input form
- `LinkLibrary.vue`: Link library management page
- `KeywordDensityDashboard.vue`: Keyword analysis display

**2. Enhanced Forms** (`frontend/src/views/`)

Modify: `GeneratePost.vue`
- Add Step 1.5: Content Brief (optional, collapsible)
- Add Step 2: SEO & Linking Configuration
- Update generation API call to include new configurations

Modify: `BulkGeneration.vue`
- Update CSV template with new columns
- Add "Global Overrides" section
- Add "Template Management" (save/load)

**3. API Service** (`frontend/src/services/`)

Modify: `api.ts`
```typescript
export interface LinkingConfiguration {
  enableInternalLinking: boolean;
  anchorTextRule: string;
  internalLinksPerK: { min: number; max: number };
  enableExternalLinking: boolean;
  externalLinksPerK: { min: number; max: number };
  allowedDomains?: string[];
}

export interface SEOConfiguration {
  primaryKeyword: string;
  metaDescription?: string;
  urlSlug?: string;
}

export interface PostGenerateRequest {
  // ...existing fields
  seoConfig?: SEOConfiguration;
  linkingConfig?: LinkingConfiguration;
  contentBrief?: ContentBriefCreate;
}
```

**4. Routing** (`frontend/src/router/`)

Add new route:
```typescript
{
  path: '/dashboard/link-library',
  name: 'LinkLibrary',
  component: () => import('@/components/linking/LinkLibrary.vue')
}
```

---

### 10.2 Database Migrations

**New Collections**:
1. `internal_links`
2. `link_rules`
3. `content_briefs`
4. `bulk_templates` (for template save/load)

**Updated Collection**:
- `posts`: Add `linkingMetadata` field (optional)

**Migration Script** (`backend/app/db/migrations/`):
```python
# add_linking_collections.py

async def upgrade():
    """Create new collections for linking engine."""
    db = get_database()

    # Create collections
    await db.create_collection("internal_links")
    await db.create_collection("link_rules")
    await db.create_collection("content_briefs")
    await db.create_collection("bulk_templates")

    # Create indexes
    await db.internal_links.create_index([("projectId", 1), ("sourcePage", 1)])
    await db.link_rules.create_index([("projectId", 1), ("type", 1)])
    await db.content_briefs.create_index([("projectId", 1), ("targetKeyword", 1)])

    print("✓ Linking collections created successfully")
```

---

### 10.3 Feature Flag

**Configuration** (`backend/app/core/config.py`):
```python
class Settings(BaseSettings):
    # ...existing settings

    # SEO & Linking Feature Flag
    FEATURE_SEO_LINKING_V1: bool = Field(
        default=False,
        env="FEATURE_SEO_LINKING_V1"
    )
```

**Usage**:
```python
from app.core.config import settings

if settings.FEATURE_SEO_LINKING_V1:
    # Apply linking logic
    content, link_metadata = await process_link_opportunities(...)
else:
    # Skip linking
    link_metadata = None
```

**Environment Variable**:
```bash
# .env.development
FEATURE_SEO_LINKING_V1=true

# .env.production
FEATURE_SEO_LINKING_V1=false  # Until Phase 1 complete
```

---

### 10.4 Performance Considerations

**1. Caching Link Library**
```python
from functools import lru_cache
from datetime import datetime, timedelta

# Cache link library for 5 minutes
@lru_cache(maxsize=10)
def get_link_library_cached(project_id: str, cache_key: str) -> List[InternalLink]:
    """Cache link library to avoid repeated DB queries."""
    return await InternalLink.find({"projectId": project_id}).to_list()

# Invalidate cache on updates
def invalidate_link_library_cache(project_id: str):
    get_link_library_cached.cache_clear()
```

**2. Async Link Validation**
```python
import asyncio

async def validate_external_urls_batch(urls: List[str]) -> Dict[str, bool]:
    """Validate multiple URLs concurrently."""
    tasks = [check_url_status(url) for url in urls]
    results = await asyncio.gather(*tasks)
    return {r["url"]: r["accessible"] for r in results}
```

**3. Background Processing for Bulk**
```python
# Use existing Celery/background task system
@celery_app.task
def process_bulk_generation_with_linking(csv_data: List[dict], project_id: str):
    """Process bulk generation in background."""
    for row in csv_data:
        # Generate post
        # Apply linking
        # Save result
        # Update progress
```

---

## 11. Test Strategy

### 11.1 Unit Tests

#### Test Suite: `tests/test_anchor_rules.py`

**Purpose**: Test anchor text rule engine.

```python
import pytest
from backend.app.tasks.linking_processor import apply_anchor_rule

def test_link_none_rule():
    """link-none should return empty list."""
    anchors = ["API security", "secure APIs", "API protection"]
    rule = {"type": "link-none"}

    result = apply_anchor_rule(anchors, rule)
    assert result == []

def test_link_all_rule():
    """link-all should return all anchors."""
    anchors = ["API security", "secure APIs", "API protection"]
    rule = {"type": "link-all"}

    result = apply_anchor_rule(anchors, rule)
    assert result == anchors

def test_link_first_n_rule():
    """link-first-n should return first N anchors."""
    anchors = ["API security", "secure APIs", "API protection", "API best practices"]
    rule = {"type": "link-first-n", "n": 2}

    result = apply_anchor_rule(anchors, rule)
    assert result == ["API security", "secure APIs"]

def test_link_range_rule():
    """link-range should return anchors in range."""
    anchors = ["first", "second", "third", "fourth", "fifth"]
    rule = {"type": "link-range", "start": 1, "end": 3}

    result = apply_anchor_rule(anchors, rule)
    assert result == ["second", "third"]

def test_link_first_n_exceeds_length():
    """link-first-n with n > len should return all."""
    anchors = ["first", "second"]
    rule = {"type": "link-first-n", "n": 10}

    result = apply_anchor_rule(anchors, rule)
    assert result == anchors
```

---

#### Test Suite: `tests/test_link_insertion.py`

**Purpose**: Test link insertion and collision handling.

```python
import pytest
from backend.app.tasks.linking_processor import insert_links

def test_simple_link_insertion():
    """Insert link into content without collisions."""
    content = "Learn about API security best practices."
    link = {"anchor": "API security", "url": "/api-security"}

    result = insert_links(content, [link])
    assert '<a href="/api-security">API security</a>' in result

def test_overlapping_anchors_longest_first():
    """Longer anchor should take precedence."""
    content = "API security best practices are important."
    links = [
        {"anchor": "API security best practices", "url": "/full-guide"},
        {"anchor": "API security", "url": "/api-security"}
    ]

    result = insert_links(content, links)
    assert '<a href="/full-guide">API security best practices</a>' in result
    assert result.count('<a') == 1  # Only one link

def test_case_insensitive_matching():
    """Anchor matching should be case-insensitive."""
    content = "Learn about api SECURITY."
    link = {"anchor": "API Security", "url": "/api-security"}

    result = insert_links(content, [link])
    assert '<a href="/api-security">api SECURITY</a>' in result

def test_plurals_not_matched():
    """Plural forms should not match singular anchors."""
    content = "APIs are secure."
    link = {"anchor": "API", "url": "/api-guide"}

    result = insert_links(content, [link])
    assert '<a' not in result  # No link inserted

def test_exclusion_zones_headings():
    """Should not insert links in headings."""
    content = "<h2>API Security Guide</h2><p>API Security is important.</p>"
    link = {"anchor": "API Security", "url": "/api-security"}

    result = insert_links(content, [link])
    assert result.count('<a') == 1  # Only in <p>, not <h2>

def test_exclusion_zones_existing_links():
    """Should not insert links within existing links."""
    content = '<a href="/oauth">OAuth and API security</a>'
    link = {"anchor": "API security", "url": "/api-security"}

    result = insert_links(content, [link])
    assert result.count('<a') == 1  # Original link only

def test_density_limit_enforcement():
    """Should respect max links per 1000 words."""
    content = " ".join(["word"] * 1000)  # 1000 words
    links = [{"anchor": "word", "url": f"/link{i}"} for i in range(10)]

    config = {"maxInternalLinksPerK": 4}
    result = insert_links(content, links, config)
    assert result.count('<a') <= 4
```

---

#### Test Suite: `tests/test_keyword_density.py`

**Purpose**: Test keyword density calculation and placement verification.

```python
import pytest
from backend.app.core.seo_utils import (
    calculate_keyword_density,
    verify_keyword_placement,
    check_over_optimization
)

def test_keyword_density_calculation():
    """Calculate accurate keyword density."""
    content = " ".join(["word"] * 100) + " API security " * 3
    keywords = ["API security", "word"]

    densities = calculate_keyword_density(content, keywords)
    assert densities["API security"] == pytest.approx(3.0 / 103 * 100, rel=0.1)
    assert densities["word"] == pytest.approx(100.0 / 103 * 100, rel=0.1)

def test_keyword_in_title():
    """Verify keyword appears in title."""
    content = {
        "title": "API Security Best Practices",
        "body": "<p>Content here...</p>",
        "seoMetadata": {
            "metaDescription": "Learn API security",
            "slug": "api-security-guide"
        }
    }

    result = verify_keyword_placement(content, "API security")
    assert result["inTitle"] is True
    assert result["inMetaDescription"] is True
    assert result["inSlug"] is True

def test_over_optimization_high_density():
    """Warn when density exceeds 3%."""
    content = " ".join(["API security"] * 50 + ["word"] * 100)
    densities = {"API security": 4.5}

    warnings = check_over_optimization(content, "API security", densities)
    assert len(warnings) > 0
    assert "exceeds recommended 3%" in warnings[0]
```

---

### 11.2 Integration Tests

#### Test Suite: `tests/test_single_post_with_linking.py`

**Purpose**: Test full single post generation flow with linking.

```python
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

@pytest.fixture
async def setup_link_library(test_project_id):
    """Create test link library."""
    links = [
        {
            "projectId": test_project_id,
            "sourcePage": "OAuth 2.0 Guide",
            "targetUrl": "/guides/oauth",
            "anchorTexts": ["OAuth", "OAuth 2.0", "OAuth authentication"],
            "priority": "high"
        }
    ]
    for link in links:
        await InternalLink(**link).insert()

async def test_generate_post_with_linking(auth_headers, test_project_id, setup_link_library):
    """Generate post with internal linking enabled."""
    request_data = {
        "topic": "API Security",
        "sources": ["https://owasp.org/api-security/"],
        "seoConfig": {
            "primaryKeyword": "API security"
        },
        "linkingConfig": {
            "enableInternalLinking": True,
            "anchorTextRule": "link-first-n:3",
            "internalLinksPerK": {"min": 2, "max": 4}
        }
    }

    response = client.post(
        f"/api/v1/projects/{test_project_id}/posts/generate",
        json=request_data,
        headers=auth_headers
    )

    assert response.status_code == 200
    data = response.json()

    # Verify content has links
    assert '<a href="/guides/oauth"' in data["body"]

    # Verify linking metadata
    assert data["linkingMetadata"] is not None
    assert data["linkingMetadata"]["internalLinksInserted"] > 0
    assert data["linkingMetadata"]["densityPerK"] >= 2

async def test_keyword_density_in_response(auth_headers, test_project_id):
    """Verify keyword density calculation in response."""
    request_data = {
        "topic": "API Security",
        "sources": [],
        "seoConfig": {
            "primaryKeyword": "API security"
        }
    }

    response = client.post(
        f"/api/v1/projects/{test_project_id}/posts/generate",
        json=request_data,
        headers=auth_headers
    )

    assert response.status_code == 200
    data = response.json()

    # Verify SEO metadata
    assert data["seoMetadata"]["keywordDensity"] is not None
    assert "API security" in data["seoMetadata"]["keywordDensity"]
```

---

#### Test Suite: `tests/test_bulk_generation_with_linking.py`

**Purpose**: Test bulk CSV generation with linking.

```python
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

async def test_bulk_generation_csv_with_linking(auth_headers, test_project_id):
    """Bulk generate from CSV with linking config."""
    csv_content = """topic,sources,targetKeyword,anchorTextRule,internalLinksPerK_min,internalLinksPerK_max
API Security,https://owasp.org,API security,link-first-n:3,2,4
OAuth Guide,https://oauth.net,OAuth,link-all,3,5"""

    files = {"file": ("bulk.csv", csv_content, "text/csv")}

    response = client.post(
        f"/api/v1/projects/{test_project_id}/posts/bulk-generate",
        files=files,
        headers=auth_headers
    )

    assert response.status_code == 200
    data = response.json()

    # Verify job created
    assert data["jobId"] is not None

    # Poll job status (in real test, use celery test utils)
    # ...

    # Verify posts have linking metadata
    posts = await Post.find({"projectId": test_project_id}).to_list()
    assert len(posts) == 2
    assert all(p.linkingMetadata is not None for p in posts)
```

---

### 11.3 End-to-End Tests

#### Test Suite: `tests/e2e/test_linking_flow.py`

**Purpose**: Test full user flow from configuration to generation.

```python
import pytest
from playwright.sync_api import Page, expect

def test_configure_link_library_and_generate(page: Page, logged_in_user):
    """
    E2E: Configure link library → Generate post → Verify links.
    """
    # 1. Navigate to link library
    page.goto("/dashboard/link-library")
    expect(page.locator("h1")).to_contain_text("Link Library")

    # 2. Add link opportunity
    page.click("button:has-text('Add Link')")
    page.fill('input[name="sourcePage"]', "OAuth Guide")
    page.fill('input[name="targetUrl"]', "/guides/oauth")
    page.fill('textarea[name="anchorTexts"]', "OAuth\nOAuth 2.0")
    page.select_option('select[name="priority"]', "high")
    page.click("button:has-text('Save')")

    # Verify added
    expect(page.locator("table")).to_contain_text("OAuth Guide")

    # 3. Navigate to generate post
    page.goto("/dashboard/generate")

    # 4. Fill SEO & Linking config
    page.fill('input[name="topic"]', "API Security Best Practices")
    page.fill('input[name="primaryKeyword"]', "API security")

    # Expand advanced linking options
    page.click("button:has-text('Advanced Linking Options')")
    page.check('input[name="enableInternalLinking"]')
    page.select_option('select[name="anchorTextRule"]', "link-first-n:3")

    # 5. Generate
    page.click("button:has-text('Generate Post')")

    # Wait for generation
    expect(page.locator(".spinner")).to_be_hidden(timeout=60000)

    # 6. Verify links in preview
    preview = page.locator(".post-preview")
    expect(preview).to_contain_text('<a href="/guides/oauth">OAuth</a>')

    # 7. Verify linking metadata displayed
    expect(page.locator(".linking-stats")).to_contain_text("internal links added")
```

---

### 11.4 Negative Tests

#### Test Suite: `tests/test_edge_cases.py`

**Purpose**: Test edge cases and error handling.

```python
import pytest

def test_max_density_limit_enforced():
    """Should not exceed max density even with many opportunities."""
    content = " ".join(["word"] * 1000)  # 1000 words
    links = [{"anchor": "word", "url": f"/link{i}"} for i in range(100)]
    config = {"maxInternalLinksPerK": 4}

    result = insert_links(content, links, config)
    assert result.count('<a') == 4  # Hard limit

def test_invalid_url_rejected():
    """Should reject invalid URLs."""
    link = {"anchor": "click here", "url": "not-a-url"}

    with pytest.raises(ValueError, match="Invalid URL"):
        validate_link(link)

def test_nested_links_prevented():
    """Should not create nested <a> tags."""
    content = '<a href="/outer">Outer link with API security</a>'
    link = {"anchor": "API security", "url": "/api-security"}

    result = insert_links(content, [link])
    assert result.count('<a') == 1  # Original link only

def test_empty_anchor_text_rejected():
    """Should reject empty anchor texts."""
    link = {"anchor": "", "url": "/link"}

    with pytest.raises(ValueError, match="Anchor text cannot be empty"):
        validate_link(link)

def test_overlapping_external_domains_allowlist():
    """Should only link to allowlisted domains."""
    content = "Visit example.com for more info."
    link = {"anchor": "example.com", "url": "https://example.com"}
    config = {
        "allowlistMode": True,
        "allowedDomains": ["owasp.org", "wikipedia.org"]
    }

    result = insert_links(content, [link], config)
    assert '<a' not in result  # Domain not allowed
```

---

### 11.5 Internationalization Tests

#### Test Suite: `tests/test_i18n_linking.py`

**Purpose**: Ensure no hardcoded strings in UI.

```python
import pytest
from backend.app.api.v1.posts import generate_post

def test_no_hardcoded_error_messages():
    """Error messages should use i18n keys."""
    # Trigger validation error (e.g., invalid anchor rule)
    request_data = {
        "topic": "Test",
        "linkingConfig": {
            "anchorTextRule": "invalid-rule"
        }
    }

    with pytest.raises(ValidationError) as exc_info:
        await generate_post(request_data)

    error_msg = str(exc_info.value)
    # Should NOT contain hardcoded English
    assert "Invalid" not in error_msg
    # Should contain i18n key
    assert "errors.linking.invalid_rule" in error_msg
```

---

### 11.6 Test Data

**Fixtures** (`tests/fixtures/linking_fixtures.py`):

```python
import pytest

@pytest.fixture
def sample_link_library():
    """Sample internal links for testing."""
    return [
        {
            "sourcePage": "OAuth 2.0 Guide",
            "targetUrl": "/guides/oauth",
            "anchorTexts": ["OAuth", "OAuth 2.0", "OAuth authentication"],
            "priority": "high"
        },
        {
            "sourcePage": "API Security",
            "targetUrl": "/guides/api-security",
            "anchorTexts": ["API security", "secure APIs", "API protection"],
            "priority": "high"
        },
        {
            "sourcePage": "Rate Limiting",
            "targetUrl": "/guides/rate-limiting",
            "anchorTexts": ["rate limiting", "API throttling"],
            "priority": "medium"
        }
    ]

@pytest.fixture
def sample_content_brief():
    """Sample content brief for testing."""
    return {
        "targetKeyword": "API security",
        "wordCountRange": {"min": 2000, "max": 3000},
        "headingStructure": [
            {"level": "h2", "text": "What is API Security?"},
            {"level": "h2", "text": "Top 10 API Threats"},
            {"level": "h3", "text": "1. Broken Authentication"}
        ],
        "requiredTopics": ["OAuth 2.0", "JWT tokens", "Rate limiting"],
        "nlpKeywords": ["API authentication", "access control", "encryption"]
    }
```

---

### 11.7 Test Execution

**Run All Tests**:
```bash
pytest tests/ -v --cov=backend/app --cov-report=html
```

**Run Specific Suites**:
```bash
# Unit tests only
pytest tests/test_anchor_rules.py tests/test_keyword_density.py -v

# Integration tests only
pytest tests/test_single_post_with_linking.py -v

# E2E tests only
pytest tests/e2e/ -v --headed  # Run with visible browser
```

**Coverage Target**: >90% for new linking modules.

---

## 12. Prioritized Backlog (Scrum-Ready)

### Phase 1: Core Linking Engine (Release 0.6)

---

#### **User Story 1**: Anchor Text Rules v1 (Single Post)

**As a** content creator
**I want to** configure anchor text rules for internal links
**So that** I can control which anchor text variations are used in my generated articles

**Acceptance Criteria**:
- [ ] User can select anchor rule: `link-none`, `link-all`, `link-first-n`, `link-range`
- [ ] System enforces selected rule during post-processing
- [ ] For `link-first-n`, user specifies `n` (default: 3)
- [ ] For `link-range`, user specifies `start` and `end`
- [ ] Collision handling: Longer anchors take precedence
- [ ] Case-insensitive matching preserves original case
- [ ] Links not inserted in headings, existing links, code blocks

**Definition of Done**:
- [ ] Backend: `apply_anchor_rule()` function implemented with all 4 rule types
- [ ] Backend: `insert_links()` handles collisions and exclusion zones
- [ ] Frontend: Anchor rule dropdown in SEO & Linking config step
- [ ] Tests: Unit tests for all rule types (pass rate: 100%)
- [ ] Tests: Edge case tests (overlapping, case sensitivity, plurals)
- [ ] Documentation: Updated README with anchor rule examples
- [ ] Code review: Approved by 1+ team member
- [ ] CI/CD: All tests green

**Estimate**: Small/Medium (3-5 days)

---

#### **User Story 2**: Internal & External Linking v1

**As a** content creator
**I want** the system to automatically insert internal and external links based on my link library
**So that** my articles are well-linked without manual effort

**Acceptance Criteria**:
- [ ] User can enable/disable internal linking (checkbox)
- [ ] User can enable/disable external linking (checkbox)
- [ ] User configures internal link density: min/max per 1000 words
- [ ] User configures external link density: min/max per 1000 words
- [ ] System enforces density limits (hard cap)
- [ ] External links get `rel="noopener noreferrer"` automatically
- [ ] Generated post includes `linkingMetadata` (counts, density)
- [ ] Preview displays link count: "✓ 5 internal, 2 external links added"

**Definition of Done**:
- [ ] Backend: `process_link_opportunities()` extracts markers, matches library
- [ ] Backend: Density enforcement with hard caps
- [ ] Backend: External URL validation (optional broken link check)
- [ ] Frontend: Linking config form (enable/disable, density sliders)
- [ ] Frontend: Display linking metadata in preview
- [ ] Tests: Integration test for single post with linking
- [ ] Tests: Density limit enforcement test
- [ ] Tests: External URL security attributes test
- [ ] Documentation: Linking configuration guide
- [ ] Code review: Approved
- [ ] CI/CD: All tests green

**Estimate**: Medium (5-7 days)

---

#### **User Story 3**: Link Library Management v1

**As a** content manager
**I want to** create and manage a library of internal link opportunities
**So that** the system knows which pages to link to

**Acceptance Criteria**:
- [ ] User can manually add link opportunity (source page, target URL, anchor texts, priority)
- [ ] User can view all link opportunities in table view
- [ ] User can edit/delete link opportunities
- [ ] User can import link opportunities from CSV
- [ ] CSV format: `sourcePage,targetUrl,anchorTexts,priority` (pipe-separated anchors)
- [ ] System validates: URL format, non-empty anchors
- [ ] Frontend route: `/dashboard/link-library`

**Definition of Done**:
- [ ] Backend: CRUD endpoints for `internal_links` collection
- [ ] Backend: CSV import endpoint with validation
- [ ] Backend: Data model: `InternalLink` (MongoDB document)
- [ ] Frontend: Link library page (table view, add/edit forms)
- [ ] Frontend: CSV upload with preview
- [ ] Tests: CRUD operation tests
- [ ] Tests: CSV import validation tests
- [ ] Documentation: Link library user guide with CSV template
- [ ] Code review: Approved
- [ ] CI/CD: All tests green

**Estimate**: Medium (5-7 days)

---

#### **User Story 4**: Keyword Density & Placement v1

**As an** SEO specialist
**I want to** see keyword density and placement verification after generation
**So that** I can ensure on-page SEO quality

**Acceptance Criteria**:
- [ ] User specifies primary keyword in SEO config
- [ ] System calculates keyword density (% of total words)
- [ ] System verifies keyword placement: title, meta, first 100 words, H2, slug
- [ ] Results displayed in preview:
  - Density percentage (green if 1-3%, orange if 3-4%, red if >4%)
  - Placement checklist (✓ or ✗ for each location)
- [ ] Warning displayed if density >3%

**Definition of Done**:
- [ ] Backend: `calculate_keyword_density()` function
- [ ] Backend: `verify_keyword_placement()` function
- [ ] Backend: `check_over_optimization()` warnings
- [ ] Frontend: Keyword density dashboard component
- [ ] Frontend: Display warnings/recommendations
- [ ] Tests: Unit tests for density calculation
- [ ] Tests: Placement verification tests
- [ ] Tests: Over-optimization warning tests
- [ ] Documentation: SEO optimization guide
- [ ] Code review: Approved
- [ ] CI/CD: All tests green

**Estimate**: Small/Medium (3-5 days)

---

#### **User Story 5**: Bulk CSV Enhancements for Linking

**As a** content manager
**I want to** specify linking configuration per article in bulk CSV
**So that** I can customize linking settings for each article

**Acceptance Criteria**:
- [ ] CSV template includes new columns:
  - `targetKeyword`, `anchorTextRule`, `internalLinksPerK_min/max`, `externalLinksPerK_min/max`, `allowedDomains`
- [ ] User can override linking config globally (applies to all rows)
- [ ] System validates: anchor rule format, density ranges (0-10)
- [ ] Bulk generation job includes linking metadata in results
- [ ] Bulk results summary displays: "Total internal links: 87"

**Definition of Done**:
- [ ] Backend: Update `BulkGenerationRequest` schema with linking fields
- [ ] Backend: CSV parser validates linking columns
- [ ] Backend: Global override logic (if provided, overrides CSV)
- [ ] Frontend: Updated CSV template with new columns
- [ ] Frontend: Global override form (collapsible)
- [ ] Frontend: Bulk results display linking summary
- [ ] Tests: Bulk generation with linking config test
- [ ] Tests: Global override test
- [ ] Documentation: Updated bulk CSV guide
- [ ] Code review: Approved
- [ ] CI/CD: All tests green

**Estimate**: Medium (5-7 days)

---

### Phase 2: Advanced Features (Release 0.7+)

---

#### **User Story 6**: Content Brief Input v1

**As a** content strategist
**I want to** provide a content brief before generation
**So that** articles align with competitive research

**Acceptance Criteria**:
- [ ] User can optionally input content brief:
  - Target keyword, word count range, heading structure, required topics, NLP keywords
- [ ] System incorporates brief into generation prompt
- [ ] Generated article follows suggested structure (if provided)
- [ ] Data model: `content_briefs` collection

**Estimate**: Medium (5-7 days)

---

#### **User Story 7**: SERP Analysis Automation (Future)

**As an** SEO analyst
**I want** the system to automatically analyze top-ranking pages
**So that** I have data-driven recommendations without manual research

**Acceptance Criteria**:
- [ ] User inputs target keyword
- [ ] System queries Google Search API (or scrapes respectfully)
- [ ] System extracts: word count, headings, topics, media usage from top 10
- [ ] System generates recommendations: word count range, suggested topics, media count
- [ ] Recommendations pre-fill content brief form

**Estimate**: Large (10-14 days)

---

#### **User Story 8**: Site Crawl for Link Discovery (Future)

**As a** content manager
**I want** the system to auto-discover internal link opportunities from my website
**So that** I don't have to manually create the entire link library

**Acceptance Criteria**:
- [ ] User inputs website URL
- [ ] System crawls sitemap.xml
- [ ] For each page:
  - Extract title → source page
  - Extract URL → target URL
  - LLM generates 3-5 anchor text variations
- [ ] User reviews/edits discovered links before bulk import
- [ ] System imports to `internal_links` collection

**Estimate**: Large (10-14 days)

---

#### **User Story 9**: WordPress Publishing with Anchors (Phase 2)

**As a** WordPress site owner
**I want** generated articles with internal links to publish directly to WordPress
**So that** my workflow is fully automated

**Acceptance Criteria**:
- [ ] System preserves internal links when publishing to WordPress
- [ ] External links include security attributes (noopener)
- [ ] Published post URLs match target URLs in link library
- [ ] System validates: No broken internal links after publish

**Estimate**: Large (14-21 days, depends on WordPress integration completion)

---

### Prioritization Rationale

**Phase 1 (Release 0.6)**:
1. **User Story 1-2**: Core linking engine (highest value, foundation)
2. **User Story 3**: Link library (required for linking to work)
3. **User Story 4**: SEO metrics (high value, low effort)
4. **User Story 5**: Bulk enhancements (extends existing bulk feature)

**Phase 2 (Release 0.7+)**:
- User Stories 6-9: Advanced features, built on Phase 1 foundation
- SERP analysis and site crawl: Higher complexity, can be delayed
- WordPress integration: Already planned, linking adds minimal complexity

---

### Sprint Planning Recommendation

**Sprint 1 (2 weeks)**:
- User Story 1: Anchor rules (5 days)
- User Story 3: Link library (5 days)

**Sprint 2 (2 weeks)**:
- User Story 2: Linking v1 (7 days)
- User Story 4: Keyword density (3 days)

**Sprint 3 (2 weeks)**:
- User Story 5: Bulk enhancements (7 days)
- Buffer for bug fixes and refinements (3 days)

**Release 0.6**: After Sprint 3 (6 weeks total)

---

## 13. Success Metrics

### 13.1 Quantitative Metrics

**Adoption**:
- % of single posts using internal linking: Target >70% by month 3
- % of bulk generations using linking: Target >50% by month 3
- Link library size: Target >100 entries per project by month 6

**Quality**:
- Average internal links per article: Target 3-5
- Average keyword density: Target 1.5-2.5%
- % of articles with keyword in title: Target >95%

**Performance**:
- Linking post-processing time: Target <2 seconds per article
- Bulk generation with linking: Target <30 seconds for 20 articles

### 13.2 Qualitative Metrics

**User Satisfaction**:
- Feature feedback score: Target >4.5/5
- "Saves me time" rating: Target >4.7/5
- Feature request rate: Monitor for linking-related requests

**SEO Impact** (Long-term, requires WordPress integration):
- Organic traffic increase: Track after publishing linked content
- Average time on page: Expect increase due to internal linking
- Bounce rate: Expect decrease

---

## 14. Risks & Mitigations

### 14.1 Technical Risks

**Risk**: LLM suggests irrelevant link opportunities
**Mitigation**: Post-processor validates against link library (semantic matching), user reviews in preview

**Risk**: Performance degradation with large link libraries (>1000 entries)
**Mitigation**: Implement caching (5-minute TTL), index MongoDB by `projectId + sourcePage`

**Risk**: Overlapping anchors cause incorrect link insertion
**Mitigation**: Comprehensive collision detection, longest-match-first algorithm, extensive unit tests

### 14.2 UX Risks

**Risk**: Users overwhelmed by too many configuration options
**Mitigation**: Hide advanced options behind collapsible sections, provide sensible defaults

**Risk**: Users don't understand anchor text rules
**Mitigation**: Inline help text, example outputs, video tutorial in docs

### 14.3 Compliance Risks

**Risk**: SERP scraping violates Google ToS
**Mitigation**: Use official Google Search API (paid), respect robots.txt, add rate limiting

**Risk**: External link validation causes GDPR concerns (tracking user behavior)
**Mitigation**: Make broken link check opt-in, don't store external site data, anonymize requests

---

## 15. Future Enhancements (Post-Release 0.6)

### 15.1 AI-Powered Features
- **Smart Link Suggestions**: LLM analyzes content, suggests which internal pages to create next (gap analysis)
- **Anchor Text Optimization**: A/B test different anchor texts, track which drive more clicks
- **Semantic Link Clustering**: Group related articles, suggest cross-linking opportunities

### 15.2 Advanced Analytics
- **Link Performance Dashboard**: Track which internal links get clicked most
- **Broken Link Monitoring**: Periodic check of all published articles, alert if external links break
- **SEO Score**: Composite score based on keyword density, placement, linking, readability

### 15.3 Integrations
- **Google Search Console Integration**: Pull real keyword rankings, suggest optimizations
- **Ahrefs/SEMrush Integration**: Import backlink data, competitor analysis
- **Yoast SEO Integration**: Export articles with Yoast-compatible metadata

---

## 16. Conclusion

This **SEO & Internal Linking Engine** plan provides a **comprehensive, actionable roadmap** for implementing world-class SEO features in our application.

**Key Takeaways**:
1. **Hybrid Architecture**: LLM suggests, post-processor enforces (best of both worlds)
2. **Phase 1 Focus**: Core linking engine (Release 0.6, 6 weeks)
3. **Phase 2 Extensions**: Content briefs, SERP analysis, site crawl (Release 0.7+)
4. **Test-Driven**: >90% coverage, comprehensive unit/integration/E2E tests
5. **Scrum-Ready**: 9 user stories with acceptance criteria, DoD, estimates

**Immediate Next Steps**:
1. **Review & Approve**: Team reviews this plan, provides feedback
2. **Sprint Planning**: Schedule Sprint 1 (User Stories 1 & 3)
3. **Feature Flag**: Enable `FEATURE_SEO_LINKING_V1=true` in development
4. **Git Commit**: Commit this plan to `docs/plans/seo-linking-engine.md`
5. **Kickoff**: Begin User Story 1 (Anchor Rules v1)

**Competitive Advantage**:
By implementing this plan, our application will offer **automated internal linking**, **keyword optimization**, and **content brief-driven generation**-features currently only found in premium SEO tools like seowriting.ai, Surfer SEO, and Clearscope. This positions us as a **world-class, all-in-one content generation platform**.

---

**Document Version**: 1.0
**Last Updated**: 2025-01-XX
**Status**: Ready for Implementation
**Estimated Completion**: Release 0.6 (6 weeks from start)

---

*This plan is a living document. Update as implementation progresses and new insights emerge.*
