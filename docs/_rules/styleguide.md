# AI Style Guide — Code, Architecture, and Delivery Standards

## 1) Code Fundamentals
- **Clarity over cleverness.** Small, single-purpose functions; readable control flow.
- **Naming:** intent-revealing; `camelCase` variables/functions, `PascalCase` types/classes, `SCREAMING_SNAKE_CASE` constants (adjust to project norms).
- **No magic values.** Use named constants/config with comments where rationale isn't obvious.
- **Formatting:** adopt project formatter/linter; zero warnings in CI.

## 2) Structure & Modularity
- **Separation of concerns:** keep UI, domain logic, and data access isolated.
- **SOLID & KISS:** simple, composable components/services; inject dependencies where practical.
- **DRY:** extract shared utilities; avoid duplication (prefer composition over inheritance).

## 3) Configuration & Environments
- **Never hardcode secrets or endpoints.** Use environment variables/config files.
- Feature flags for risky/optional behaviour; default to safe paths.
- Make builds reproducible (pinned versions where feasible).

## 4) Error Handling & Logging
- Fail **gracefully** with actionable messages; don't crash user flows.
- No silent catches; either handle or rethrow with context.
- Logs: informative but scrubbed of sensitive data; levels appropriate to env.

## 5) Testing Conventions
- **Unit** for pure logic, **integration** for boundaries, **e2e** for critical paths.
- Tests must be **deterministic**; stabilise time/randomness.
- Name tests by behaviour, not implementation.
- Cover happy path + key edge cases; at least one test proves each fix.

## 6) Performance & Assets
- Profile before optimising; document evidence when changing hot paths.
- Avoid unnecessary re-renders/allocations; memoise only where proven helpful.
- Manage asset sizes; prefer lazy loading and caching where appropriate.

## 7) Internationalisation (I18n)
- **All user-visible copy in resource files** (even if English-only now).
- Keep string interpolation and pluralisation ready for future locales.

## 8) Security & Privacy
- Input validation at trust boundaries; output encoding where needed.
- Principle of least privilege in code and infra.
- Avoid exposing stack traces or internal IDs to end users.

## 9) Version Control & CI
- Small, themed commits with clear messages ("fix: prevent null in asset mapper").
- Branch from current main; open PRs early if helpful; keep diffs reviewable.
- CI must run lint/build/tests; green before merge. Include brief release notes when user-visible.

## 10) Documentation & Comments
- Comment **why**, not **what**. Prefer self-explanatory code.
- Update READMEs/config docs when changing behaviour or envs.
- Link related tickets/issues in commits when applicable.

## 11) Platform Notes (apply as relevant)
- **Web/React:** avoid prop-driven re-render storms; memoise hot components; accessible semantics (labels, roles, focus).
- **Node/Python services:** graceful shutdown, health checks, timeouts/retries; backoff & idempotency for external calls.
- **Games:** fixed update loops where needed; cap expensive effects; preload critical assets; guard against frame drops.
- **Data/Reports:** no truncation of required content; pagination/wrapping instead of ellipses; export deterministically.

## 12) Pre-Merge Checklist
- [ ] Code compiles; lints are clean
- [ ] Tests added/updated; all pass
- [ ] No secrets/hardcoded strings
- [ ] Performance/security considerations addressed (if applicable)
- [ ] Docs/notes updated where needed
