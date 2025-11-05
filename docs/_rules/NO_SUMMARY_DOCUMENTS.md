# Rule: No Summary Documents

**Rule**: Do NOT create markdown files to document changes or summarize work unless specifically requested by the user.

## Why This Rule Exists

- Developers want actual code changes, not documentation of what was changed
- Git commit history already tracks changes
- Summary documents clutter the repository
- They become outdated quickly and create maintenance burden
- Conversation history already contains the context

## What NOT to Do

❌ Don't create files like:
- `IMPLEMENTATION_SUMMARY.md`
- `CHANGES_MADE.md`
- `WORK_COMPLETED.md`
- `FEATURE_IMPLEMENTATION.md`
- `BUGFIX_REPORT.md`

## What TO Do Instead

✅ Make the actual code changes
✅ Update existing documentation if it exists and is relevant
✅ Write clear commit messages
✅ Update API documentation if API changes were made
✅ Update user-facing documentation if user features changed

## Exceptions

Only create summary/documentation files when:
1. User explicitly asks: "create a summary document"
2. User requests: "document this feature"
3. Adding to existing documentation structure (e.g., API docs, help center)
4. Creating technical specifications for future reference (if requested)
5. **Creating implementation or deployment plans** when user asks to "plan this out" or requests a comprehensive strategy

## Related Rules

- Focus on delivering working code
- Let git history be the source of truth for changes
- Documentation should serve users, not track implementation history
