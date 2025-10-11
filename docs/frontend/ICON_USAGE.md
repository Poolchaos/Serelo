# Icon Usage Guidelines

**Last Updated**: October 11, 2025
**Status**: Standard
**Library**: Lucide React (v0.294.0+)

---

## 📋 Overview

This document establishes standards for icon usage across the Artemis Post Generator application. We use **Lucide React** as our primary icon library for consistency, accessibility, and maintainability.

### Why Lucide?
- **Lightweight**: Tree-shakeable, only imports icons you use
- **Consistent Design**: Clean, modern, professional aesthetic
- **Accessibility**: Built-in ARIA support
- **React Native**: Simple component-based API
- **Active Maintenance**: Regular updates, large icon set (1000+)
- **MIT Licensed**: Free for commercial use

### Migration from Emojis
Emojis are **deprecated** for UI elements due to:
- ❌ Inconsistent rendering across platforms/browsers
- ❌ Accessibility issues (screen readers)
- ❌ Poor scalability (size/color limitations)
- ❌ Unprofessional appearance
- ❌ No styling control

---

## 🎨 Icon Library Setup

### Installation
```bash
npm install lucide-react
```

### Import Pattern
```tsx
import { IconName } from 'lucide-react';

// Example
import { FileText, Download, Copy, Sparkles } from 'lucide-react';
```

### Basic Usage
```tsx
<FileText className="w-5 h-5 text-gray-600" />
```

---

## 📐 Icon Standards

### Size Classes
| Context | Class | Pixels | Use Case |
|---------|-------|--------|----------|
| Small | `w-4 h-4` | 16px | Inline text, tight spaces |
| Default | `w-5 h-5` | 20px | Buttons, navigation, cards |
| Medium | `w-6 h-6` | 24px | Headers, emphasis |
| Large | `w-8 h-8` | 32px | Empty states, hero sections |

### Color Palette
| Context | Class | Color | Use Case |
|---------|-------|-------|----------|
| Primary | `text-blue-600` | #2563eb | CTAs, active states |
| Secondary | `text-gray-600` | #4b5563 | Default icons |
| Muted | `text-gray-400` | #9ca3af | Disabled, subtle |
| Success | `text-green-600` | #16a34a | Success states |
| Error | `text-red-600` | #dc2626 | Errors, destructive |
| Warning | `text-yellow-600` | #ca8a04 | Warnings, alerts |

### Stroke Width
- Default: `strokeWidth={2}` (recommended)
- Thin: `strokeWidth={1.5}` (subtle icons)
- Bold: `strokeWidth={2.5}` (emphasis)

---

## 🗺️ Icon Mapping Reference

### Current Emoji → Lucide Migration

| Context | Old (Emoji) | New (Lucide) | Component | Reasoning |
|---------|------------|--------------|-----------|-----------|
| **Content Generation** |
| Generate Post | ✨ | `<Sparkles />` | ProjectDetailPage | Magic/AI generation |
| Generate button active | ✨ | `<Loader2 className="animate-spin" />` | ProjectDetailPage | Loading state |
| **Export/Download** |
| Copy to clipboard | 📋 | `<Copy />` | PostDetailPage | Standard copy action |
| Copy success | ✓ | `<Check />` | PostDetailPage | Success feedback |
| Export menu | ⬇️ | `<Download />` | PostDetailPage | Download action |
| Markdown file | 📝 | `<FileText />` | PostDetailPage | Text document |
| HTML file | 🌐 | `<Globe />` | PostDetailPage | Web/HTML content |
| Plain text | 📄 | `<FileCode />` | PostDetailPage | Plain file |
| Copy HTML | 📋 | `<Code />` | PostDetailPage | Code/markup |
| **Status Indicators** |
| Selected/checked | ✓ | `<Check />` | ProjectDetailPage | Confirmation |
| Success state | ✅ | `<CheckCircle />` | Various | Success indicator |
| In progress | 🔄 | `<RefreshCw className="animate-spin" />` | Various | Loading/processing |
| Pending | ⏳ | `<Clock />` | Various | Waiting state |
| **Navigation** |
| Back arrow | ← | `<ArrowLeft />` | Various | Navigation |
| Dropdown arrow | ▼ | `<ChevronDown />` | Menus | Expandable menu |
| **Content Types** |
| Post/Article | - | `<FileText />` | Posts list | Document |
| Project | - | `<Folder />` | Projects | Container |
| Source file | - | `<File />` | Sources | Generic file |
| Settings | - | `<Settings />` | Navigation | Configuration |
| User profile | - | `<User />` | Navigation | Account |
| **Actions** |
| Edit | - | `<Edit />` | Action buttons | Modify |
| Delete | - | `<Trash2 />` | Action buttons | Remove |
| Upload | - | `<Upload />` | File upload | Add file |
| Search | - | `<Search />` | Search bars | Find |
| Filter | - | `<Filter />` | Lists | Refine results |
| Sort | - | `<ArrowUpDown />` | Tables | Ordering |
| Info | - | `<Info />` | Tooltips | Information |
| Warning | - | `<AlertTriangle />` | Alerts | Caution |
| Error | - | `<AlertCircle />` | Errors | Problem |

---

## 🎯 Component Patterns

### Button with Icon
```tsx
// Leading icon
<button className="btn btn-primary flex items-center gap-2">
  <Sparkles className="w-5 h-5" />
  Generate Post
</button>

// Trailing icon
<button className="btn btn-secondary flex items-center gap-2">
  Export
  <Download className="w-4 h-4" />
</button>

// Icon only (square button)
<button className="btn btn-secondary p-2">
  <Copy className="w-5 h-5" />
</button>
```

### List Item with Icon
```tsx
<div className="flex items-center gap-3">
  <FileText className="w-5 h-5 text-gray-600" />
  <span>Document Title</span>
</div>
```

### Status Badge with Icon
```tsx
<span className="flex items-center gap-1.5 px-3 py-1 bg-green-100 text-green-700 rounded-full">
  <CheckCircle className="w-4 h-4" />
  Published
</span>
```

### Loading State
```tsx
<div className="flex items-center gap-2">
  <Loader2 className="w-5 h-5 animate-spin text-blue-600" />
  <span>Processing...</span>
</div>
```

### Dropdown Menu Item
```tsx
<button className="w-full flex items-center gap-3 px-4 py-2 hover:bg-gray-100">
  <FileText className="w-5 h-5 text-gray-600" />
  <div>
    <div className="font-medium">Markdown</div>
    <div className="text-xs text-gray-500">Export as .md</div>
  </div>
</button>
```

---

## ♿ Accessibility Guidelines

### Always Include aria-label for Icon-Only Buttons
```tsx
<button aria-label="Copy to clipboard" className="btn">
  <Copy className="w-5 h-5" />
</button>
```

### Use aria-hidden for Decorative Icons
```tsx
<div className="flex items-center gap-2">
  <CheckCircle className="w-5 h-5" aria-hidden="true" />
  <span>Success message</span> {/* Screen reader reads this */}
</div>
```

### Loading States
```tsx
<button disabled>
  <Loader2 className="w-5 h-5 animate-spin" aria-hidden="true" />
  <span className="sr-only">Loading...</span>
  <span aria-hidden="true">Processing</span>
</button>
```

---

## 🎨 Theming & Customization

### Hover States
```tsx
<button className="group">
  <Download className="w-5 h-5 text-gray-600 group-hover:text-blue-600 transition-colors" />
</button>
```

### Animated Icons
```tsx
// Spinning loader
<Loader2 className="w-5 h-5 animate-spin" />

// Refresh/sync
<RefreshCw className="w-5 h-5 animate-spin" />

// Pulse for attention
<Bell className="w-5 h-5 animate-pulse" />
```

### Conditional Styling
```tsx
<Check className={`w-5 h-5 ${isSuccess ? 'text-green-600' : 'text-gray-400'}`} />
```

---

## 📝 Common Use Cases

### Export Menu (PostDetailPage)
```tsx
import { Download, FileText, Globe, FileCode, Code, ChevronDown } from 'lucide-react';

<button className="btn btn-primary flex items-center gap-2">
  <Download className="w-4 h-4" />
  Export
  <ChevronDown className="w-4 h-4" />
</button>

<div className="dropdown-menu">
  <button className="dropdown-item">
    <FileText className="w-5 h-5 text-gray-600" />
    <div>
      <div>Markdown (.md)</div>
      <div className="text-xs text-gray-500">GitHub, Dev.to</div>
    </div>
  </button>

  <button className="dropdown-item">
    <Globe className="w-5 h-5 text-gray-600" />
    <div>
      <div>HTML (.html)</div>
      <div className="text-xs text-gray-500">Standalone webpage</div>
    </div>
  </button>

  <button className="dropdown-item">
    <FileCode className="w-5 h-5 text-gray-600" />
    <div>
      <div>Plain Text (.txt)</div>
      <div className="text-xs text-gray-500">No formatting</div>
    </div>
  </button>

  <button className="dropdown-item">
    <Code className="w-5 h-5 text-gray-600" />
    <div>
      <div>Copy as HTML</div>
      <div className="text-xs text-gray-500">For rich editors</div>
    </div>
  </button>
</div>
```

### Generate Button (ProjectDetailPage)
```tsx
import { Sparkles, Loader2 } from 'lucide-react';

<button className="btn btn-primary flex items-center gap-2">
  {generating ? (
    <Loader2 className="w-5 h-5 animate-spin" />
  ) : (
    <Sparkles className="w-5 h-5" />
  )}
  {generating ? 'Generating...' : 'Generate Post'}
</button>
```

### Status Indicators
```tsx
import { CheckCircle, Clock, AlertCircle, Loader2 } from 'lucide-react';

// Success
<div className="flex items-center gap-2 text-green-600">
  <CheckCircle className="w-5 h-5" />
  <span>Published</span>
</div>

// Pending
<div className="flex items-center gap-2 text-yellow-600">
  <Clock className="w-5 h-5" />
  <span>Pending</span>
</div>

// Processing
<div className="flex items-center gap-2 text-blue-600">
  <Loader2 className="w-5 h-5 animate-spin" />
  <span>Processing</span>
</div>

// Error
<div className="flex items-center gap-2 text-red-600">
  <AlertCircle className="w-5 h-5" />
  <span>Failed</span>
</div>
```

---

## 🚫 Anti-Patterns

### ❌ DON'T: Mix Emojis and Icons
```tsx
// Bad
<button>
  📝 <FileText className="w-5 h-5" /> Export
</button>
```

### ❌ DON'T: Inconsistent Sizes
```tsx
// Bad - different sizes for similar actions
<Copy className="w-4 h-4" />
<Download className="w-6 h-6" />
<Share className="w-5 h-5" />
```

### ❌ DON'T: Missing Accessibility
```tsx
// Bad - icon-only button without label
<button>
  <Trash2 className="w-5 h-5" />
</button>
```

### ✅ DO: Consistent Pattern
```tsx
// Good
<button aria-label="Delete post">
  <Trash2 className="w-5 h-5" />
</button>
```

---

## 🔄 Migration Checklist

- [ ] Install lucide-react: `npm install lucide-react`
- [ ] Create icon component wrapper (optional, for global defaults)
- [ ] Replace emojis in PostDetailPage export menu
- [ ] Replace emojis in ProjectDetailPage generate button
- [ ] Update all checkmarks (✓) to `<Check />` components
- [ ] Update loading indicators to `<Loader2 className="animate-spin" />`
- [ ] Add aria-labels to all icon-only buttons
- [ ] Test rendering in different browsers
- [ ] Update Storybook/component library (if applicable)
- [ ] Document new patterns in component docs

---

## 📚 Additional Resources

- **Lucide Icons**: https://lucide.dev/icons
- **Icon Search**: https://lucide.dev/icons (filterable by keyword)
- **React Documentation**: https://lucide.dev/guide/packages/lucide-react
- **Accessibility**: https://www.w3.org/WAI/WCAG21/Understanding/non-text-content.html

---

## 🎯 Future Enhancements

- [ ] Create reusable `<Icon>` wrapper component with default props
- [ ] Add icon animation utilities (spin, pulse, bounce)
- [ ] Implement icon sprite system for performance
- [ ] Add custom icon set for brand-specific needs
- [ ] Create icon documentation page in Storybook

---

**Note**: This is a living document. Update as new patterns emerge or requirements change.
