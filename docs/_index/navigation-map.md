# Documentation Navigation Map

**Generated**: November 14, 2025
**Purpose**: High-level overview of Serelo documentation structure

---

## Quick Access

- **Root Documentation Files**: See below for entry points
- **Folder Details**: See separate folder reference files:
  - `folder-reference-planning.md` - Planning and research folders
  - `folder-reference-implementation.md` - Implementation and architecture folders
  - `folder-reference-operations.md` - Operations, deployment, and maintenance folders
  - `folder-reference-support.md` - User guides and help documentation

---

## Root Documentation Files

| File | Purpose | Audience |
|------|---------|----------|
| `README.md` | Main documentation hub with Trust & Safety focus | All users, developers |
| `index.md` | Complete documentation index with session history | All users |
| `API_DOCUMENTATION.md` | REST API endpoint reference | Backend developers |
| `DEVELOPMENT_GUIDE.md` | Local development setup and workflow | Developers, AI assistants |
| `PRODUCTION_DEPLOYMENT.md` | Production deployment procedures | DevOps, deployment engineers |
| `QUICK_REFERENCE.md` | Quick access to common commands and endpoints | All developers |
| `TEAM_FEATURES.md` | Organization and team collaboration features | Product managers, users |
| `WORDPRESS_INTEGRATION.md` | WordPress plugin integration guide | Integration developers |
| `roadmap.md` | Product roadmap and feature priorities | Product managers, stakeholders |

---

## Special Folders

### `_rules/` - Project Governance (DO NOT MODIFY)

Universal engineering standards and project-specific constraints.

**Files**:
- `core_rules.md` - Universal engineering standards (943 lines)
- `project_rules.md` - Serelo-specific constraints (597 lines)

**Purpose**: Source of truth for all development decisions, testing requirements, security standards, and compliance obligations.

---

### `_index/` - Documentation Organization


---

### `_work-has-to-do/` - Active Work Tracking

Current work items and migration tasks requiring action.

**Files**:
- `missing-features-backlog.md` - Feature backlog prioritization
- `test-failures-to-fix.md` - Known test failures requiring fixes
- `usage-model-migration.md` - Quota system migration plan

**Purpose**: Track active work, blockers, and migration tasks.

---

## Navigation Tips

1. **Starting point**: Begin with `docs/README.md` for overview
2. **Development**: See `DEVELOPMENT_GUIDE.md` for local setup
3. **Architecture**: Review `plans/blueprint.md` for system overview
4. **Features**: Check `features/` for implementation status
5. **Deployment**: Use `deployment/` for production procedures
6. **Help**: Browse `help-center/articles/` for user guidance
7. **Rules**: Consult `_rules/` for development standards (read-only)
8. **Active work**: Check `_work-has-to-do/` for current tasks

---

## Document Lifecycle

1. **Planning**: Documents created in `plans/`
2. **Implementation**: Progress tracked in `features/` and `implementations/`
3. **Testing**: Test documentation in `testing/`
4. **Deployment**: Deployment docs in `deployment/`
5. **Operations**: Ongoing maintenance in `operations/`
6. **Completion**: Completion reports in `features/`, then archived
7. **Archive**: Historical documents moved to `archive/`

---

## Maintenance

- **Weekly**: Review `_work-has-to-do/` for completed items
- **Monthly**: Archive completed feature documentation
- **Quarterly**: Audit documentation accuracy
- **Annually**: Purge obsolete archived documentation

---

**Last Updated**: November 14, 2025
**Maintained By**: AI Development Team
**Review Frequency**: Monthly
