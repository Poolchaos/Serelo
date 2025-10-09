# Backend Completion Plan (Pre-Frontend)

**Date:** October 9, 2025
**Goal:** Complete all critical backend features before starting frontend development
**Current Status:** Release 0.5 Complete (AI Generation MVP)

---

## 🎯 Strategy: Backend-First Approach

### Why Complete Backend First?

1. **Stable API Contract:** Frontend won't need constant updates due to API changes
2. **Complete Feature Set:** Can build full user flows in frontend without placeholders
3. **Better Testing:** Backend fully tested before frontend integration testing
4. **Clearer Requirements:** Implementing features reveals UX requirements for frontend

### What We Have (Release 0.5 ✅)

- ✅ Authentication (JWT with refresh)
- ✅ Project CRUD
- ✅ File upload & storage (S3/MinIO)
- ✅ Document parsing (PDF, DOCX, Markdown, CSV)
- ✅ AI post generation (OpenAI GPT-4o, 3-stage pipeline)
- ✅ Job tracking for async operations
- ✅ 84 passing tests

---

## 📋 Remaining Backend Work (Pre-Frontend)

### Priority 1: Essential for MVP Frontend

These features are **required** for a functional frontend that delivers the core value proposition.

#### **Release 0.6: Post Management Enhancements**
**Time Estimate:** 1-2 weeks
**Business Value:** Users can edit, delete, and manage generated posts

**Features:**
- [ ] Update post content (PUT /api/v1/posts/{id})
  - Edit title, body, SEO metadata
  - Version tracking (save edit history)
  - Updated timestamp
- [ ] Delete post (DELETE /api/v1/posts/{id})
  - Soft delete with deletedAt timestamp
  - Ownership validation
- [ ] Post status transitions
  - draft → review → scheduled → published
  - Status update endpoint
- [ ] Regenerate post from same config
  - POST /api/v1/posts/{id}/regenerate
  - Creates new version, preserves old

**API Endpoints:**
```
PUT    /api/v1/posts/{id}              # Update post
DELETE /api/v1/posts/{id}              # Delete post
PATCH  /api/v1/posts/{id}/status       # Update status
POST   /api/v1/posts/{id}/regenerate   # Regenerate content
GET    /api/v1/posts/{id}/versions     # Get version history
```

**Tests:** 8-10 new tests

---

#### **Release 0.7: Export Functionality**
**Time Estimate:** 1 week
**Business Value:** Users can extract generated content (critical for non-Pro users)

**Features:**
- [ ] Export single post as Markdown
  - Includes YAML frontmatter with SEO metadata
  - Streaming download
- [ ] Export single post as HTML
  - Styled template with metadata
  - Social media tags included
- [ ] Export project posts as ZIP
  - All posts in chosen format
  - Folder structure by date or topic
- [ ] Copy to clipboard (simple text endpoint)

**API Endpoints:**
```
GET /api/v1/posts/{id}/export?format=markdown  # Download .md
GET /api/v1/posts/{id}/export?format=html      # Download .html
GET /api/v1/posts/projects/{id}/export?format=markdown  # ZIP of all posts
```

**Tests:** 6-8 new tests

---

#### **Release 0.8: User Profile & Settings**
**Time Estimate:** 3-5 days
**Business Value:** Users can manage their account

**Features:**
- [ ] Get user profile (GET /api/v1/users/me)
  - Already exists, enhance with stats
  - Total projects, sources, posts
  - Account creation date
- [ ] Update user profile (PUT /api/v1/users/me)
  - Name, email (with verification)
  - Notification preferences
- [ ] Change password (POST /api/v1/users/me/password)
  - Require current password
  - Validate new password strength
- [ ] API key management (for future API access)
  - Generate/revoke API keys
  - Scoped permissions

**API Endpoints:**
```
GET   /api/v1/users/me           # Get profile
PUT   /api/v1/users/me           # Update profile
POST  /api/v1/users/me/password  # Change password
GET   /api/v1/users/me/stats     # Usage statistics
```

**Tests:** 6-8 new tests

---

### Priority 2: Nice-to-Have (Can Build Frontend Without)

These features can be implemented **after** frontend development starts, as they're not blockers for core UX flows.

#### **Release 0.9: Advanced Features**
**Time Estimate:** 2-3 weeks (can be done in parallel with frontend)

**Features:**
- [ ] Bulk post generation (CSV upload)
- [ ] Link validation & health checks
- [ ] Internal linking suggestions
- [ ] Post search & filtering (full-text search)
- [ ] Post templates (save generation configs)
- [ ] Team collaboration (share projects)

---

### Priority 3: Pre-Launch Polish

#### **Release 1.0: Production Readiness**
**Time Estimate:** 1-2 weeks

**Features:**
- [ ] Rate limiting middleware
- [ ] Request logging and monitoring
- [ ] Error tracking integration (Sentry)
- [ ] Performance optimization
- [ ] Security audit
- [ ] Comprehensive API documentation (OpenAPI)
- [ ] Health check improvements
- [ ] Database migrations strategy
- [ ] Backup/restore procedures

---

## 🚀 Recommended Implementation Order

### **Phase 1: MVP Backend Complete (2-3 weeks)**

1. **Week 1:** Release 0.6 - Post Management
   - Update, delete, status, regenerate
   - Version tracking
   - Tests

2. **Week 2:** Release 0.7 - Export Functionality
   - Markdown/HTML export
   - ZIP archives
   - Tests

3. **Week 2-3:** Release 0.8 - User Profile
   - Profile CRUD
   - Password change
   - Stats endpoint
   - Tests

**Checkpoint:** API is feature-complete for MVP frontend

---

### **Phase 2: Frontend Development (4-6 weeks)**

Start building frontend with completed backend API. Backend work during this phase:

- Bug fixes from frontend integration
- API refinements based on UX needs
- Performance optimizations
- Additional endpoints as needed

---

### **Phase 3: Advanced Features (2-3 weeks)**

After MVP frontend is functional:

- Release 0.9: Bulk generation, link validation
- Polish and optimization
- Production hardening

---

### **Phase 4: Launch Prep (1-2 weeks)**

- Release 1.0: Billing integration (Stripe)
- Security audit
- Performance testing
- Deployment automation
- Monitoring setup

---

## 📊 Total Timeline Estimate

| Phase | Duration | Milestone |
|-------|----------|-----------|
| **Phase 1: MVP Backend** | 2-3 weeks | API complete for frontend |
| **Phase 2: Frontend** | 4-6 weeks | MVP UI functional |
| **Phase 3: Advanced Features** | 2-3 weeks | Full feature set |
| **Phase 4: Launch Prep** | 1-2 weeks | Production ready |
| **TOTAL** | **9-14 weeks** | **Public launch** |

---

## ✅ Next Steps

**Immediate Action (This Week):**

1. Start **Release 0.6: Post Management Enhancements**
2. Implement UPDATE and DELETE endpoints
3. Add version tracking to Post model
4. Write comprehensive tests

**Why This First?**

- Most critical CRUD operation (Update/Delete)
- Enables full post lifecycle in frontend
- Required for any post editing UI

---

## 📝 Decision Point

**Do you want to:**

**Option A: Complete all Priority 1 backend first (2-3 weeks)**
- Fully stable API
- No mid-frontend API changes
- Longer time until visible progress

**Option B: Start frontend after Release 0.6 (1 week)**
- Faster visible progress
- Build Releases 0.7-0.8 in parallel with frontend
- Some API additions during frontend development

**My Recommendation:** **Option A** - Complete Priority 1 backend (Releases 0.6-0.8) before frontend. This ensures:
1. No breaking API changes during frontend work
2. Complete feature set to build against
3. Better testing before integration

---

## 🎯 Success Criteria (Ready for Frontend)

- [x] Authentication & user management ✅
- [x] Project CRUD ✅
- [x] Source upload & parsing ✅
- [x] Post generation ✅
- [ ] Post update & delete
- [ ] Post export (Markdown/HTML)
- [ ] User profile & settings
- [ ] 100+ passing tests
- [ ] Complete API documentation

**When all checked:** Start frontend development (Sprint 1 from frontend-architecture.md)
