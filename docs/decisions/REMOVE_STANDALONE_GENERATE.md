# Decision: Remove Standalone `/generate` Route

**Date**: October 20, 2025
**Status**: Implemented

## Context

Serelo had two separate content generation interfaces:
1. **`/generate`** - Standalone generation page (older, simpler)
2. **`/projects/:id/generate`** - Project-based generation (modern, feature-rich)

## Problem

- **Duplicate functionality** causing confusion
- **Standalone page was outdated** with basic features
- **Missing project context** meant lower quality generation
- **Orphaned posts** without project association
- **No source grounding** for standalone generation

## Decision

**Remove the standalone `/generate` route** and redirect to `/projects`.

### Rationale

1. **Better UX Flow**
   - Forces users to create projects (provides organization)
   - Ensures content has proper context and sources
   - All posts are organized and findable

2. **Higher Quality Generation**
   - Project-based generation includes:
     - Source grounding
     - Link insertion configuration
     - Channel-specific optimization
     - Voice and tone settings
     - Target length control
     - Real-time SSE updates

3. **Simpler Codebase**
   - Eliminates duplicate generation logic
   - Single source of truth for content generation
   - Easier to maintain and enhance

4. **Forces Good Practices**
   - Users must add sources before generating
   - Content is always associated with a project
   - Better organization from the start

## Implementation

### Changes Made

1. **`frontend/src/App.tsx`**
   - Removed `GeneratePage` import
   - Changed route to redirect: `<Route path="/generate" element={<Navigate to="/projects" replace />} />`

2. **`frontend/src/components/layout/Header.tsx`**
   - Removed "Generate" from navigation menu
   - Navigation now: Dashboard → Projects → Calendar → Social Accounts → Billing

3. **`frontend/src/pages/DashboardPage.tsx`**
   - Updated "Generate Content" quick action to link to `/projects`

### User Flow

**Before:**
```
User → /generate → Simple form → Orphaned post
```

**After:**
```
User → /projects → Create Project → Add Sources → Generate (quality content)
```

## Alternative Considered

**Making projectId optional and sharing the component** - Rejected because:
- Sources are project-scoped
- Posts without projects are hard to organize
- Would require complex conditional logic
- Doesn't force good content organization practices

## Future Enhancements

To improve onboarding for new users:

1. **Auto-create default project** on first login
2. **Guided onboarding flow**: Create Project → Add Sources → Generate
3. **Dashboard CTA** that guides users through project creation
4. **Empty state** in projects page with clear next steps

## Related Files

- ✅ Kept: `frontend/src/pages/projects/ProjectGenerate.tsx` (active)
- ⚠️ Orphaned: `frontend/src/pages/GeneratePage.tsx` (can be deleted)
- ✅ Updated: `frontend/src/App.tsx` (route redirect)
- ✅ Updated: `frontend/src/components/layout/Header.tsx` (navigation)
- ✅ Updated: `frontend/src/pages/DashboardPage.tsx` (quick action)

## Migration Impact

- **No database changes needed** (no existing data affected)
- **No API changes needed** (backend unchanged)
- **Frontend-only change** (routes and navigation)
- **Backward compatible** - old `/generate` links redirect gracefully

## Outcome

- ✅ Simpler navigation structure
- ✅ Single, high-quality generation interface
- ✅ All content properly organized in projects
- ✅ Better user experience through guided workflow
- ✅ Less code to maintain
