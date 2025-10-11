# Icon Migration - Visual Reference Guide

**Quick reference for developers working with the new icon system**

---

## 🎨 Icon Replacements at a Glance

### PostDetailPage - Export Menu

```tsx
// ❌ OLD (Emojis)
<button>📋 Copy</button>
<button>✓ Copied!</button>
<button>⬇️ Export ▼</button>
<span>📝</span> // Markdown
<span>🌐</span> // HTML
<span>📄</span> // Text
<span>📋</span> // Copy HTML

// ✅ NEW (Lucide Icons)
<button><Copy className="w-4 h-4" /> Copy</button>
<button><Check className="w-4 h-4" /> Copied!</button>
<button>
  <Download className="w-4 h-4" /> Export
  <ChevronDown className="w-4 h-4" />
</button>
<FileText className="w-5 h-5 text-gray-600" /> // Markdown
<Globe className="w-5 h-5 text-gray-600" /> // HTML
<FileCode className="w-5 h-5 text-gray-600" /> // Text
<Code2 className="w-5 h-5 text-gray-600" /> // Copy HTML
```

### ProjectDetailPage - Generate Button

```tsx
// ❌ OLD (Emojis)
<button>✨ Generate Post</button>
<button>✨ Generate Post from Brief</button>
{generating && 'Generating Post...'}
<p>✓ 3 sources selected</p>

// ✅ NEW (Lucide Icons)
<button>
  <Sparkles className="w-5 h-5" />
  Generate Post
</button>
<button>
  <Sparkles className="w-5 h-5" />
  Generate Post from Brief
</button>
{generating && (
  <>
    <Loader2 className="w-5 h-5 animate-spin" />
    Generating Post...
  </>
)}
<p>
  <Check className="w-4 h-4" />
  3 sources selected
</p>
```

---

## 📐 Size Reference

| Size Class | Pixels | Use Case | Example |
|------------|--------|----------|---------|
| `w-4 h-4` | 16px | Inline with text, tight spaces | Checkmarks, chevrons |
| `w-5 h-5` | 20px | Standard buttons, dropdowns | Primary actions |
| `w-6 h-6` | 24px | Headers, emphasis | Page titles |
| `w-8 h-8` | 32px | Hero sections, empty states | Large CTAs |

---

## 🎨 Color Reference

| Purpose | Class | Hex | When to Use |
|---------|-------|-----|-------------|
| Default | `text-gray-600` | #4b5563 | Neutral icons |
| Primary | `text-blue-600` | #2563eb | CTAs, active states |
| Success | `text-green-600` | #16a34a | Confirmations |
| Error | `text-red-600` | #dc2626 | Errors, warnings |
| Muted | `text-gray-400` | #9ca3af | Disabled states |

---

## 🔧 Common Patterns

### Button with Leading Icon
```tsx
<button className="flex items-center gap-2">
  <Sparkles className="w-5 h-5" />
  Generate
</button>
```

### Button with Trailing Icon
```tsx
<button className="flex items-center gap-2">
  Export
  <ChevronDown className="w-4 h-4" />
</button>
```

### Icon-Only Button (Needs aria-label!)
```tsx
<button aria-label="Copy to clipboard">
  <Copy className="w-5 h-5" />
</button>
```

### Loading State
```tsx
{loading ? (
  <Loader2 className="w-5 h-5 animate-spin" />
) : (
  <Download className="w-5 h-5" />
)}
```

### Status Indicator
```tsx
<div className="flex items-center gap-2">
  <CheckCircle className="w-5 h-5 text-green-600" />
  <span>Published</span>
</div>
```

### Dropdown Menu Item
```tsx
<button className="flex items-center gap-3 px-4 py-2">
  <FileText className="w-5 h-5 text-gray-600" />
  <div>
    <div>Markdown</div>
    <div className="text-xs text-gray-500">Export as .md</div>
  </div>
</button>
```

---

## 🚀 Quick Import Cheatsheet

```tsx
// Most commonly used icons
import {
  // Actions
  Copy,           // Copy to clipboard
  Download,       // Download/export
  Upload,         // Upload file
  Edit,           // Edit item
  Trash2,         // Delete item
  Save,           // Save changes

  // Navigation
  ChevronDown,    // Dropdown indicator
  ChevronRight,   // Next/forward
  ArrowLeft,      // Back/previous

  // Status
  Check,          // Success/selected
  CheckCircle,    // Success state
  X,              // Close/cancel
  AlertCircle,    // Error state
  AlertTriangle,  // Warning
  Info,           // Information

  // Content
  FileText,       // Document/markdown
  File,           // Generic file
  Folder,         // Directory/project
  Image,          // Image file
  Code2,          // Code/HTML
  Globe,          // Web/HTML
  FileCode,       // Plain text

  // UI
  Search,         // Search input
  Filter,         // Filter options
  Settings,       // Configuration
  User,           // Profile/account
  Menu,           // Hamburger menu
  MoreVertical,   // Three dots menu

  // Loading
  Loader2,        // Spinning loader (use with animate-spin)
  RefreshCw,      // Refresh/reload

  // AI/Special
  Sparkles,       // AI generation
  Zap,            // Fast/instant
  Star,           // Favorite
} from 'lucide-react';
```

---

## ⚠️ Common Mistakes

### ❌ DON'T: Mix emojis and icons
```tsx
<button>
  📝 <FileText className="w-5 h-5" /> Export
</button>
```

### ❌ DON'T: Inconsistent sizes
```tsx
<Copy className="w-4 h-4" />
<Download className="w-6 h-6" />  // Different size!
<Save className="w-5 h-5" />
```

### ❌ DON'T: Forget aria-labels
```tsx
<button>
  <Trash2 className="w-5 h-5" />  // Screen reader doesn't know what this does
</button>
```

### ✅ DO: Consistent, accessible patterns
```tsx
<button aria-label="Delete post" className="flex items-center gap-2">
  <Trash2 className="w-5 h-5" />
  <span>Delete</span>
</button>
```

---

## 📱 Responsive Considerations

Icons automatically scale with text size:

```tsx
// Mobile: smaller text = smaller icons
<button className="text-sm flex items-center gap-2">
  <Download className="w-4 h-4" />  // Proportional to text-sm
  Export
</button>

// Desktop: larger text = same icon size (or adjust)
<button className="text-lg flex items-center gap-2">
  <Download className="w-5 h-5" />  // Proportional to text-lg
  Export
</button>
```

---

## 🔗 Resources

- **Icon Library**: https://lucide.dev/icons
- **Documentation**: `docs/frontend/ICON_USAGE.md`
- **Migration Summary**: `docs/frontend/ICON_MIGRATION_SUMMARY.md`
- **Component Examples**: See PostDetailPage.tsx and ProjectDetailPage.tsx

---

**Last Updated**: October 11, 2025
