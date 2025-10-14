# Content Linking Guide

## Overview

The **Automatic Linking** feature intelligently inserts internal and external links into your generated content based on your Link Library. This improves SEO, enhances user experience, and maintains consistent interlinking across your content.

## How It Works

### 1. Link Processing Pipeline

When you generate a post with linking enabled, the system:

1. **Extracts Opportunities** - Scans the content for potential link anchor text using pattern matching
2. **Matches Library** - Finds relevant links from your Link Library using fuzzy matching (70% confidence threshold)
3. **Enforces Density** - Applies your configured min/max limits (per 1000 words)
4. **Inserts Links** - Places HTML links with proper security attributes

### 2. Pattern Matching

The system identifies link opportunities using these patterns:

- **Capitalized Terms**: "OAuth 2.0", "API Security", "Machine Learning"
- **Technical Acronyms**: API, HTTP, REST, JSON, XML, SQL, NoSQL, JWT, OAuth, CORS, XSS, CSRF
- **Noun Phrases**: "content management system", "database optimization"

### 3. Priority System

Links are selected based on their priority:

1. **HIGH** - Critical pages (product features, key guides)
2. **MEDIUM** - Important content (tutorials, documentation)
3. **LOW** - Supporting pages (blog posts, references)

When density limits are exceeded, lower-priority links are dropped first.

---

## Configuration Options

### Enable/Disable Linking

- **Enable Internal Linking**: Insert links to your own content from the Link Library
- **Enable External Linking**: Insert links to external trusted sources

You can enable both, one, or neither depending on your content strategy.

### Density Settings

Configure how many links to insert per 1000 words:

| Setting | Recommended | Range | Description |
|---------|-------------|-------|-------------|
| **Internal Min** | 2 | 0-10 | Minimum internal links per 1000 words |
| **Internal Max** | 4 | 0-10 | Maximum internal links per 1000 words |
| **External Min** | 1 | 0-10 | Minimum external links per 1000 words |
| **External Max** | 2 | 0-10 | Maximum external links per 1000 words |

#### Example Calculations

For a **1500-word** post with defaults (2-4 internal, 1-2 external):

```
Internal: 1.5 × 2 = 3 min, 1.5 × 4 = 6 max → Insert 3-6 internal links
External: 1.5 × 1 = 1.5 = 1 min, 1.5 × 2 = 3 max → Insert 1-3 external links
```

For a **500-word** post (short):

```
Internal: 0.5 × 2 = 1 min, 0.5 × 4 = 2 max → Insert 1-2 internal links
External: 0.5 × 1 = 0.5 = 0 min, 0.5 × 2 = 1 max → Insert 0-1 external links
```

---

## Best Practices

### Density Recommendations by Content Type

| Content Type | Internal (min-max) | External (min-max) | Notes |
|--------------|--------------------|--------------------|-------|
| **Blog Posts** | 2-4 | 1-2 | Balanced approach |
| **Product Pages** | 3-5 | 0-1 | Focus on internal navigation |
| **Tutorials** | 2-3 | 2-4 | More external references |
| **News Articles** | 1-2 | 3-5 | Cite external sources heavily |
| **Landing Pages** | 1-2 | 0 | Minimal external distraction |

### Avoid Over-Linking

**❌ Don't do this:**
- Max > 8 per 1000 words (looks spammy)
- Min = Max (inflexible, may force poor links)
- External max > Internal max (dilutes internal SEO)

**✅ Do this:**
- Keep total density under 6 per 1000 words
- Allow flexibility: Max should be 2-3x Min
- Prioritize internal links for SEO value

### Link Library Quality

For best results, ensure your Link Library has:

1. **Diverse Anchor Texts** - Multiple variations per link (3-5 anchor texts)
2. **Clear Priorities** - Use HIGH/MEDIUM/LOW strategically
3. **Relevant Content** - Only add links related to your content topics
4. **Fresh External Links** - Update quarterly, remove dead links

---

## Security Features

### External Link Protection

All external links automatically receive:

```html
<a href="https://example.com" rel="noopener noreferrer">
  Example Site
</a>
```

- `noopener` - Prevents access to `window.opener` (security)
- `noreferrer` - Doesn't pass referrer information (privacy)

### Internal Link Handling

Internal links are inserted without `rel` attributes:

```html
<a href="/guides/api-security">API Security Guide</a>
```

---

## LinkMetadata Reference

After generation, each post stores linking metadata:

```typescript
interface LinkMetadata {
  internalLinksInserted: number;      // e.g., 5
  externalLinksInserted: number;      // e.g., 2
  densityPerK: number;                // Total links per 1000 words (4.2)
  internalDensityPerK: number;        // Internal links per 1000 words (3.0)
  externalDensityPerK: number;        // External links per 1000 words (1.2)
  opportunitiesFound: number;         // Total potential anchor texts found (15)
  opportunitiesMatched: number;       // Opportunities matched to library (8)
  warnings: string[];                 // e.g., ["External links below minimum"]
}
```

### Viewing Metadata

Link metadata appears as a badge in the post list:

- **🔗 5 internal, 2 external** (blue badge) - Successful linking
- **⚠️ 5 internal, 2 external** (yellow badge) - Warnings present (hover for details)

---

## Troubleshooting

### No Links Inserted

**Possible Causes:**

1. **Empty Link Library** - Add links to your project's Link Library
2. **Poor Anchor Text Match** - Library anchor texts don't match content topics
3. **Density Set to 0** - Min/Max both set to 0
4. **Linking Disabled** - Both internal and external linking unchecked

**Solution:** Check `warnings` in LinkMetadata for specific guidance.

### Too Many/Few Links

**If too many links inserted:**

- Reduce **Max** density settings
- Remove low-priority links from library
- Use more specific anchor texts (avoid generic terms)

**If too few links inserted:**

- Increase **Max** density settings
- Add more anchor text variations to library
- Use broader technical terms in anchor texts

### Wrong Links Inserted

**If irrelevant links appear:**

- Review anchor texts in Link Library (too generic?)
- Check link priorities (HIGH links may be forced)
- Verify fuzzy matching threshold (70% may be too low)

---

## Advanced Configuration

### Anchor Text Rules

Control which occurrences of anchor text get linked:

- `link-all` - Link every occurrence (can be spammy)
- `link-first-n:3` - Link first 3 occurrences only (recommended)
- `link-range:1:3` - Link occurrences 2nd through 4th (skip first)
- `link-none` - Don't link this anchor text (disable)

**Default:** `link-first-n:3` (balanced approach)

### External Domain Whitelist

Restrict external links to trusted domains:

```json
{
  "allowedExternalDomains": [
    "owasp.org",
    "developer.mozilla.org",
    "github.com"
  ]
}
```

If set, only these domains will be used for external linking.

---

## Performance Considerations

- **Processing Time**: Linking adds ~2-3 seconds to generation
- **Content Length**: Longer posts (3000+ words) may take 5-8 seconds
- **Library Size**: Large libraries (500+ links) may slow matching

**Optimization Tips:**

- Keep Link Library focused (<200 links per project)
- Use specific anchor texts (avoid "click here", "learn more")
- Disable linking for draft posts if speed is critical

---

## FAQs

### Can I edit links after generation?

Yes! Links are inserted as standard HTML `<a>` tags in the Markdown. Edit them manually in the post editor.

### Do links affect SEO?

**Yes!** Internal linking:
- Distributes page authority
- Helps search engines understand site structure
- Improves crawlability

**Best for SEO:** 2-4 internal links, 1-2 external links per 1000 words.

### Can I use the same Link Library across projects?

No, Link Libraries are project-scoped. This ensures links are relevant to each project's content domain.

### What happens if I delete a link from the library?

Existing posts keep their links (they're in the content). New posts won't use the deleted link.

---

## Example Workflows

### Workflow 1: SEO-Focused Blog

1. Add 50-100 internal links (your best pages) to Link Library
2. Set density: Internal 3-5, External 1-2
3. Use HIGH priority for cornerstone content
4. Enable both internal and external linking
5. Review link metadata after generation

### Workflow 2: Product Documentation

1. Add internal links to API endpoints, guides
2. Set density: Internal 2-4, External 2-4
3. Use external links for standard references (RFCs, MDN)
4. Enable both types of linking
5. Use `link-first-n:1` to avoid repetitive linking

### Workflow 3: News/Editorial Content

1. Minimal internal links (previous articles)
2. Set density: Internal 1-2, External 3-5
3. Focus on citing external sources
4. Consider disabling internal linking entirely

---

## API Reference

### Request Body

```json
POST /api/v1/posts/generate
{
  "projectId": "507f1f77bcf86cd799439011",
  "topic": "The benefits of AI in healthcare",
  "linkingConfig": {
    "enableInternalLinking": true,
    "enableExternalLinking": true,
    "internalLinksPerK": { "min": 2, "max": 4 },
    "externalLinksPerK": { "min": 1, "max": 2 }
  }
}
```

### Response (Post object)

```json
{
  "id": "507f1f77bcf86cd799439012",
  "title": "The Benefits of AI in Healthcare",
  "bodyMd": "# The Benefits of AI in Healthcare\n\n[AI-powered diagnostics](/guides/ai-diagnostics) are revolutionizing...",
  "wordCount": 1500,
  "linkMetadata": {
    "internalLinksInserted": 5,
    "externalLinksInserted": 2,
    "densityPerK": 4.67,
    "internalDensityPerK": 3.33,
    "externalDensityPerK": 1.33,
    "opportunitiesFound": 12,
    "opportunitiesMatched": 7,
    "warnings": []
  }
}
```

---

## Version History

- **v1.0** (Current) - Initial release with fuzzy matching, density enforcement, security attributes
- **Roadmap v1.1** - Custom confidence thresholds, context-aware matching
- **Roadmap v1.2** - AI-powered relevance scoring, auto-anchor text generation

---

## Support

For issues or feature requests, contact support or file a GitHub issue.

**Last Updated:** January 2025
