# Social Media Calendar & Collaboration Roadmap

**Version:** 1.0
**Date:** October 20, 2025
**Status:** Planning
**Owner:** Product & Engineering

---

## Executive Summary

### Problem Statement

Based on competitive analysis of Buffer, Hootsuite, Sprout Social, Agorapulse, Later, and Loomly, we've identified **critical table-stakes features** that are blocking our ability to compete in the social media management space:

1. **Visual Content Calendar** - 100% of competitors have this; we don't
2. **Approval Workflows** - 90% of competitors have this; we don't
3. **Platform-Specific Variants** - 100% have mature implementations; we have basic channel selection

**Business Impact:**
- ❌ **Cannot sell to agencies** without visual calendar (40% of market)
- ❌ **Cannot sell to teams of 3+** without approval workflows (30% of market)
- ⚠️ **Losing to competitors** on cross-posting efficiency without variants

### Strategic Assessment

**What We Do BETTER:**
- ✅ AI Generation Quality: 3-stage pipeline with quality gates vs. basic rewriting
- ✅ Brief-First Philosophy: Topic → Generate (under 10 min) vs. manual composition
- ✅ Publishing Infrastructure: LinkedIn + Facebook working with scheduling

**What We're MISSING:**
- ❌ Visual calendar (agency blocker)
- ❌ Approval workflows (team blocker)
- ⚠️ Platform variant customization (efficiency gap)

### Recommended Approach

**BUILD (9 weeks to table stakes):**
1. Phase 1: Visual Content Calendar - 4 weeks
2. Phase 2: Approval Workflows - 3 weeks
3. Phase 3: Platform-Specific Variants - 2 weeks

**DEFER (requires more data/users):**
- Analytics dashboard
- Best-time-to-post suggestions
- Drag-drop rescheduling

**DON'T BUILD (wrong direction):**
- "AI Brand Voice Learning" - our presets are sufficient
- "Evergreen Content Queues" - doesn't fit our AI-generated positioning
- "AI Performance Loop" - over-engineered for our stage

### Success Metrics

**Phase 1 (Calendar):**
- Calendar becomes #1 visited page (currently dashboard)
- 80% of users check calendar at least 2x per week
- Time-to-find-post decreases from 30s to 5s

**Phase 2 (Approvals):**
- 75% of team accounts use approval workflow within 30 days
- Average approval time < 4 hours
- 50% reduction in "oops, wrong post published" incidents

**Phase 3 (Variants):**
- 50% of cross-posted content uses platform customization
- LinkedIn posts avg 20% more professional language
- - Facebook posts avg 15% shorter (better engagement)

---

## Current State Analysis

### Existing Calendar Implementation

**Location:** `frontend/src/pages/calendar/CalendarPage.tsx`

**Current Capabilities:**
- ✅ Basic page structure exists
- ✅ Route configured (`/calendar`)
- ❌ No month/week/day view toggle
- ❌ No visual post grid
- ❌ No drag-drop functionality
- ❌ No post preview on hover
- ❌ No status color coding

**Code Assessment:**
```typescript
// Current implementation is essentially a placeholder
// No calendar UI library integrated (react-big-calendar, FullCalendar)
// No date-based post fetching
// No visual post cards
```

**Verdict:** Needs complete rebuild with proper calendar library.

---

### Social Publishing Capabilities

**Working Channels:**
- ✅ **LinkedIn**: Full OAuth flow, text + link posting
- ✅ **Facebook**: Full OAuth flow, text + link posting
- ✅ **Scheduling**: Celery Beat integration working

**API Endpoints (Ready to Use):**
- `GET /posts` - List posts with filters (status, dateRange, channel)
- `POST /posts` - Create new post
- `PATCH /posts/{id}` - Update post
- `DELETE /posts/{id}` - Soft delete post
- `POST /posts/{id}/publish` - Immediate publish
- `POST /posts/{id}/schedule` - Schedule for later

**Database Schema (`posts` collection):**
```json
{
  "userId": "ObjectId",
  "projectId": "ObjectId",
  "title": "string",
  "content": "string",
  "seoMetadata": { "title": "...", "description": "...", "slug": "..." },
  "status": "draft|generated|scheduled|published|failed",
  "channel": "blog|linkedin|facebook",
  "scheduledFor": "ISODate",
  "publishedAt": "ISODate",
  "socialMetadata": {
    "linkedinPostId": "string",
    "facebookPostId": "string"
  },
  "createdAt": "ISODate",
  "updatedAt": "ISODate",
  "deletedAt": "ISODate?"
}
```

**Verdict:** Publishing infrastructure is solid. Calendar just needs to visualize existing data.

---

### Approval Workflow Gap

**Current Reality:**
- ❌ No approval model/schema
- ❌ No approval UI
- ❌ No role-based permissions
- ❌ No approval notification system
- ❌ No approval history/audit log

**Required for Basic Approval Workflow:**
1. Database: `approvals` collection with workflow state machine
2. API: Endpoints for submit/approve/reject/request-changes
3. Permissions: Role system (creator, reviewer, admin)
4. Notifications: Email/in-app alerts for approval requests
5. UI: Approval queue page + inline approval buttons

**Estimated Effort:** Medium-High (new feature from scratch)

---

### Platform Variants Gap

**Current Implementation:**
- ✅ Channel selection dropdown (blog/linkedin/facebook)
- ✅ Different character limits per channel
- ✅ Social-specific formatting (`_format_for_social_media()` function)
- ❌ No per-platform content customization after generation
- ❌ No "customize this variant" button
- ❌ No variant preview side-by-side
- ❌ No independent editing of platform copies

**What Users Want:**
```
Generate → See 3 variants (LinkedIn/Facebook/Blog) → Customize each → Publish
```

**What We Have:**
```
Generate → Pick 1 channel → Get that version → Publish
```

**Gap:** Multi-variant generation + independent editing workflow.

**Estimated Effort:** Medium (extend existing generation task)

---

## Phase 1: Visual Content Calendar (4 Weeks)

### Overview

**Goal:** Build industry-standard visual calendar that makes Serelo competitive with Buffer/Hootsuite.

**Timeline:** 4 weeks
**Priority:** P0 (Agency Blocker)
**Dependencies:** None

---

### Week 1: Calendar UI Foundation

**Deliverables:**
- ✅ Calendar library integration (`react-big-calendar` or `FullCalendar`)
- ✅ Month/Week/Day view toggle
- ✅ Fetch posts by date range API integration
- ✅ Basic post card rendering (title + status badge)

**Technical Design:**

**Library Choice:** `react-big-calendar`
- ✅ Open source, MIT license
- ✅ Works with React 18
- ✅ Custom event rendering (we need post cards)
- ✅ Date range callbacks for data fetching

**Component Structure:**
```tsx
CalendarPage/
├── CalendarView.tsx          // Main calendar component
├── PostCard.tsx              // Visual post representation
├── CalendarToolbar.tsx       // View toggle + navigation
└── hooks/
    └── useCalendarPosts.ts   // Data fetching by date range
```

**API Integration:**
```typescript
// Existing endpoint supports this!
GET /posts?startDate=2025-10-01&endDate=2025-10-31&status=generated,scheduled,published

Response: {
  posts: [
    {
      _id: "...",
      title: "10 Tips for AI Content",
      scheduledFor: "2025-10-25T14:00:00Z",
      status: "scheduled",
      channel: "linkedin"
    }
  ]
}
```

**Post Card Design:**
```tsx
<PostCard>
  <StatusBadge color={statusColor} />       // Green=published, Blue=scheduled
  <Title truncate={30} />                    // "10 Tips for AI Cont..."
  <Time>2:00 PM</Time>
  <ChannelIcon />                            // LinkedIn/Facebook/Blog icon
</PostCard>
```

---

### Week 2: Interactive Features

**Deliverables:**
- ✅ Click post card → Open post detail modal
- ✅ Hover post card → Show preview tooltip
- ✅ Status color coding (published=green, scheduled=blue, draft=gray, failed=red)
- ✅ Channel icons (LinkedIn/Facebook/Blog)
- ✅ Multi-post days show count badge ("3 posts")

**Post Detail Modal:**
```tsx
<PostModal>
  <Header>
    <Title editable={status === 'draft'} />
    <StatusBadge />
    <CloseButton />
  </Header>

  <Body>
    <ContentPreview maxHeight={400} />      // Scrollable content
    <Metadata>
      <ScheduledTime editable />
      <Channel />
      <WordCount />
    </Metadata>
  </Body>

  <Footer>
    <Button variant="danger">Delete</Button>
    <Button variant="secondary">Edit</Button>
    <Button variant="primary">
      {status === 'scheduled' ? 'Publish Now' : 'Schedule'}
    </Button>
  </Footer>
</PostModal>
```

**Hover Preview:**
```tsx
// Show first 100 chars of content
// Show scheduled time
// Show channel
```

---

### Week 3: Drag-Drop Rescheduling

**Deliverables:**
- ✅ Drag post to new date/time
- ✅ Optimistic UI update (instant feedback)
- ✅ API call to update `scheduledFor` field
- ✅ Rollback on failure
- ✅ Confirmation toast ("Post rescheduled to Oct 25, 2:00 PM")

**Technical Implementation:**

**Library:** `react-big-calendar` has built-in drag-drop support

**Drag Validation:**
```typescript
const onEventDrop = async ({ event, start, end }) => {
  // Validation
  if (start < new Date()) {
    toast.error("Cannot schedule posts in the past");
    return;
  }

  if (event.status === 'published') {
    toast.error("Cannot reschedule published posts");
    return;
  }

  // Optimistic update
  updateLocalPost(event.id, { scheduledFor: start });

  try {
    await api.patch(`/posts/${event.id}`, {
      scheduledFor: start.toISOString()
    });
    toast.success(`Post rescheduled to ${formatDate(start)}`);
  } catch (error) {
    // Rollback
    revertLocalPost(event.id);
    toast.error("Failed to reschedule post");
  }
};
```

**Edge Cases:**
- ❌ Cannot drag published posts (already live)
- ❌ Cannot drag to past dates
- ✅ Can drag draft posts (sets scheduledFor field)
- ✅ Can drag scheduled posts (updates scheduledFor)

---

### Week 4: Calendar Enhancements + Polish

**Deliverables:**
- ✅ Quick actions: Right-click context menu (Edit/Delete/Duplicate/Publish Now)
- ✅ Filter bar: Filter by channel, status, project
- ✅ Empty states: "No posts scheduled for October 2025"
- ✅ Loading states: Skeleton calendar while fetching
- ✅ Keyboard shortcuts: Arrow keys = navigate dates, N = new post
- ✅ Month navigation: Previous/Next month buttons + date picker
- ✅ Mobile responsive: Week view on tablets, day view on mobile

**Filter Bar:**
```tsx
<CalendarFilters>
  <ChannelFilter options={['all', 'blog', 'linkedin', 'facebook']} />
  <StatusFilter options={['all', 'draft', 'scheduled', 'published']} />
  <ProjectFilter options={userProjects} />
  <ClearFiltersButton />
</CalendarFilters>
```

**Context Menu:**
```tsx
<ContextMenu>
  <MenuItem icon={Edit}>Edit Post</MenuItem>
  <MenuItem icon={Copy}>Duplicate</MenuItem>
  <MenuItem icon={Send}>Publish Now</MenuItem>
  <MenuItem icon={Trash} danger>Delete</MenuItem>
</ContextMenu>
```

**Keyboard Shortcuts:**
```typescript
- Arrow Left/Right: Previous/Next day
- Arrow Up/Down: Previous/Next week
- M: Switch to month view
- W: Switch to week view
- D: Switch to day view
- N: Create new post
- /: Focus filter search
```

---

### Phase 1 Acceptance Criteria

**Visual:**
- [ ] Calendar displays posts in month/week/day views
- [ ] Post cards show title, time, status badge, channel icon
- [ ] Status colors match design system (published=green, scheduled=blue, draft=gray, failed=red)
- [ ] Multi-post days show count badge

**Interaction:**
- [ ] Click post → Opens detail modal
- [ ] Hover post → Shows preview tooltip
- [ ] Drag post → Reschedules to new date/time
- [ ] Right-click post → Opens context menu
- [ ] Filter bar → Filters by channel/status/project

**Performance:**
- [ ] Calendar loads < 2 seconds for 100 posts
- [ ] Drag-drop feels instant (optimistic updates)
- [ ] No layout shift when posts load

**Mobile:**
- [ ] Week view on tablets (768px+)
- [ ] Day view on mobile (<768px)
- [ ] Touch gestures work for drag-drop

**Accessibility:**
- [ ] Keyboard navigation works
- [ ] Screen reader announces post details
- [ ] Focus management in modal

---

## Phase 2: Approval Workflows (3 Weeks)

### Overview

**Goal:** Enable team collaboration with submit → review → approve → publish workflow.

**Timeline:** 3 weeks
**Priority:** P0 (Team Blocker)
**Dependencies:** Phase 1 (users need calendar to see pending approvals)

---

### Week 1: Database Schema + Permissions System

**Deliverables:**
- ✅ `approvals` collection schema
- ✅ Role-based permissions (creator, reviewer, admin)
- ✅ Workflow state machine
- ✅ API endpoints for approval actions

**Database Schema:**

**New Collection: `approvals`**
```json
{
  "_id": "ObjectId",
  "postId": "ObjectId",                    // Reference to posts collection
  "userId": "ObjectId",                     // Creator who submitted for approval
  "projectId": "ObjectId",
  "status": "pending|approved|rejected|changes_requested",
  "submittedAt": "ISODate",
  "reviewedAt": "ISODate?",
  "reviewedBy": "ObjectId?",                // User who approved/rejected
  "reviewComments": "string?",
  "history": [
    {
      "action": "submitted|approved|rejected|changes_requested",
      "userId": "ObjectId",
      "timestamp": "ISODate",
      "comments": "string?"
    }
  ],
  "createdAt": "ISODate",
  "updatedAt": "ISODate"
}
```

**Updated: `users` collection (add roles)**
```json
{
  "role": "creator|reviewer|admin",         // Default: creator
  "permissions": {
    "canPublish": false,                    // Only reviewers/admins
    "canApprove": false,                    // Only reviewers/admins
    "canManageTeam": false                  // Only admins
  }
}
```

**Workflow State Machine:**
```
draft → pending_approval → approved → published
          ↓
      changes_requested → draft (loop)
          ↓
       rejected → draft (can resubmit)
```

---

### Week 2: Approval API + Business Logic

**Deliverables:**
- ✅ Submit for approval endpoint
- ✅ Approve/Reject/Request Changes endpoints
- ✅ Permission checks middleware
- ✅ Notification system integration
- ✅ Approval queue filtering

**API Endpoints:**

**POST `/posts/{id}/submit-for-approval`**
```typescript
Request: {
  reviewerNote?: string  // Optional note to reviewer
}

Response: {
  approval: {
    _id: "...",
    postId: "...",
    status: "pending",
    submittedAt: "2025-10-20T10:00:00Z"
  }
}

Permissions: Any user can submit their own posts
Side Effects:
  - Updates post.status = "pending_approval"
  - Sends notification to all reviewers
  - Creates approval record
```

**POST `/approvals/{id}/approve`**
```typescript
Request: {
  comments?: string  // Optional approval comments
  publishImmediately?: boolean  // Auto-publish on approval
}

Response: {
  approval: {
    status: "approved",
    reviewedAt: "2025-10-20T11:30:00Z",
    reviewedBy: "user_id"
  }
}

Permissions: Only reviewers/admins
Side Effects:
  - Updates approval.status = "approved"
  - Updates post.status = "approved" (or "published" if publishImmediately=true)
  - Sends notification to creator
  - If publishImmediately, triggers Celery publish task
```

**POST `/approvals/{id}/reject`**
```typescript
Request: {
  reason: string  // Required rejection reason
}

Permissions: Only reviewers/admins
Side Effects:
  - Updates approval.status = "rejected"
  - Updates post.status = "draft"
  - Sends notification to creator with reason
```

**POST `/approvals/{id}/request-changes`**
```typescript
Request: {
  changes: string  // Required change requests
}

Permissions: Only reviewers/admins
Side Effects:
  - Updates approval.status = "changes_requested"
  - Updates post.status = "draft"
  - Sends notification to creator with requested changes
```

**GET `/approvals?status=pending&assignedToMe=true`**
```typescript
// Approval queue for reviewers
Response: {
  approvals: [
    {
      _id: "...",
      post: { title: "...", content: "...", channel: "..." },
      creator: { name: "John Doe", email: "..." },
      submittedAt: "...",
      reviewerNote: "Please check tone"
    }
  ]
}
```

---

### Week 3: Approval UI + Notifications

**Deliverables:**
- ✅ "Submit for Approval" button on post editor
- ✅ Approval queue page (`/approvals`)
- ✅ Inline approval actions on calendar
- ✅ Email notifications for approval events
- ✅ In-app notification center

**UI Components:**

**Post Editor: Approval Section**
```tsx
<PostEditorFooter>
  {userRole === 'creator' && post.status === 'draft' && (
    <Button variant="secondary" onClick={submitForApproval}>
      Submit for Approval
    </Button>
  )}

  {userRole === 'reviewer' && post.status === 'pending_approval' && (
    <ApprovalActions>
      <Button variant="danger" onClick={reject}>
        Reject
      </Button>
      <Button variant="secondary" onClick={requestChanges}>
        Request Changes
      </Button>
      <Button variant="success" onClick={approve}>
        Approve
      </Button>
      <Checkbox label="Publish immediately" />
    </ApprovalActions>
  )}
</PostEditorFooter>
```

**Approval Queue Page:**
```tsx
<ApprovalsPage>
  <Header>
    <Title>Approval Queue</Title>
    <Filters>
      <StatusFilter options={['pending', 'approved', 'rejected']} />
      <ChannelFilter />
      <SortBy options={['newest', 'oldest', 'urgent']} />
    </Filters>
  </Header>

  <ApprovalList>
    {approvals.map(approval => (
      <ApprovalCard key={approval._id}>
        <PostPreview>
          <Title>{approval.post.title}</Title>
          <ContentSnippet>{truncate(approval.post.content, 150)}</ContentSnippet>
          <Metadata>
            <Creator>{approval.creator.name}</Creator>
            <SubmittedAt>{formatRelativeTime(approval.submittedAt)}</SubmittedAt>
            <Channel>{approval.post.channel}</Channel>
          </Metadata>
          {approval.reviewerNote && (
            <ReviewerNote>{approval.reviewerNote}</ReviewerNote>
          )}
        </PostPreview>

        <Actions>
          <Button onClick={() => openPostEditor(approval.postId)}>
            Review
          </Button>
          <QuickActions>
            <IconButton icon={Check} tooltip="Quick Approve" />
            <IconButton icon={X} tooltip="Quick Reject" />
          </QuickActions>
        </Actions>
      </ApprovalCard>
    ))}
  </ApprovalList>
</ApprovalsPage>
```

**Calendar Integration:**
```tsx
// Posts pending approval show with orange badge
<PostCard status="pending_approval">
  <StatusBadge color="orange">⏳ Pending Approval</StatusBadge>
  {userRole === 'reviewer' && (
    <QuickApprove>
      <IconButton icon={Check} size="sm" />
      <IconButton icon={X} size="sm" />
    </QuickApprove>
  )}
</PostCard>
```

**Notification System:**

**Email Templates:**
```
Subject: [Serelo] Post submitted for approval: "10 Tips for AI Content"

Hi {reviewer_name},

{creator_name} submitted a post for your review:

Title: "10 Tips for AI Content"
Channel: LinkedIn
Submitted: Oct 20, 2025 10:30 AM

Reviewer Note: "Please check tone for professional audience"

[Review Post] [View in Serelo]
```

**In-App Notifications:**
```tsx
<NotificationCenter>
  <Notification type="approval_request">
    <Avatar user={creator} />
    <Message>
      <strong>{creator.name}</strong> submitted a post for approval
    </Message>
    <Time>5 minutes ago</Time>
    <Actions>
      <Button size="sm">Review</Button>
    </Actions>
  </Notification>
</NotificationCenter>
```

---

### Phase 2 Acceptance Criteria

**Workflow:**
- [ ] Creators can submit posts for approval
- [ ] Reviewers receive email + in-app notifications
- [ ] Reviewers can approve/reject/request changes
- [ ] Approved posts can auto-publish or stay scheduled
- [ ] Rejected posts return to draft status
- [ ] Change requests return post to draft with feedback

**UI:**
- [ ] Approval queue page shows all pending approvals
- [ ] Calendar shows approval status with orange badge
- [ ] Post editor shows approval actions based on role
- [ ] Notification center shows approval events

**Permissions:**
- [ ] Only reviewers/admins can approve/reject
- [ ] Creators can only submit their own posts
- [ ] Admins can manage team roles

**Notifications:**
- [ ] Email sent on submission (to reviewers)
- [ ] Email sent on approval (to creator)
- [ ] Email sent on rejection (to creator with reason)
- [ ] In-app notification badge updates in real-time

**Performance:**
- [ ] Approval queue loads < 1 second
- [ ] Approval actions respond < 500ms

---

## Phase 3: Platform-Specific Variants (2 Weeks)

### Overview

**Goal:** Generate multiple platform-optimized versions in one click, allow independent editing.

**Timeline:** 2 weeks
**Priority:** P1 (Efficiency Gap)
**Dependencies:** None (can run parallel to Phase 1/2)

---

### Week 1: Multi-Variant Generation

**Deliverables:**
- ✅ Update generation task to create all variants simultaneously
- ✅ Store variants in `post.variants[]` array
- ✅ Variant-specific formatting (tone, length, emojis)
- ✅ API support for fetching/updating variants

**Database Schema Update:**

**Updated: `posts` collection**
```json
{
  // Existing fields...
  "content": "string",                      // Primary/blog content
  "channel": "blog",                        // Primary channel

  // NEW: Platform variants
  "variants": [
    {
      "channel": "linkedin",
      "content": "Professional version of content...",
      "customized": false,                  // True if user edited
      "scheduledFor": "ISODate?",
      "publishedAt": "ISODate?",
      "status": "draft|scheduled|published",
      "socialMetadata": {
        "linkedinPostId": "string?"
      }
    },
    {
      "channel": "facebook",
      "content": "Casual version of content...",
      "customized": false,
      "scheduledFor": "ISODate?",
      "publishedAt": "ISODate?",
      "status": "draft|scheduled|published",
      "socialMetadata": {
        "facebookPostId": "string?"
      }
    }
  ]
}
```

**Generation Task Update:**

**Before (Single Channel):**
```python
@celery_app.task
def generate_blog_post_task(job_id, post_id, user_id, topic, ...):
    # Generate outline
    # Generate sections
    # Format for selected channel
    return formatted_content
```

**After (Multi-Variant):**
```python
@celery_app.task
def generate_blog_post_task(job_id, post_id, user_id, topic, channels=['blog', 'linkedin', 'facebook'], ...):
    # Generate base outline
    # Generate base sections

    variants = []
    for channel in channels:
        formatted = _format_for_social_media(
            content=base_content,
            channel=channel,
            include_image_placeholder=include_image_placeholder
        )

        variants.append({
            "channel": channel,
            "content": formatted,
            "customized": False,
            "status": "draft"
        })

    # Save all variants to post.variants[]
    db.posts.update_one(
        {"_id": post_id},
        {"$set": {"variants": variants}}
    )
```

**Platform-Specific Formatting:**

**LinkedIn (Professional):**
- ✅ 3000 char limit
- ✅ Formal tone, industry terminology
- ✅ More hashtags (3-5 relevant)
- ✅ Professional emojis (📊 💼 🎯)
- ✅ Call-to-action: "What's your experience?"

**Facebook (Casual):**
- ✅ 2000 char recommended (shorter = more engagement)
- ✅ Conversational tone, everyday language
- ✅ Fewer hashtags (1-2 max)
- ✅ Friendly emojis (😊 🎉 ❤️)
- ✅ Call-to-action: "Tag a friend!"

**Blog (Comprehensive):**
- ✅ No length limit
- ✅ Full markdown support
- ✅ Detailed explanations
- ✅ Code examples, lists, headings

---

### Week 2: Variant Editor UI

**Deliverables:**
- ✅ Multi-tab editor (LinkedIn | Facebook | Blog)
- ✅ Independent editing per variant
- ✅ Visual diff indicator (shows what user changed)
- ✅ "Reset to AI version" button
- ✅ Individual publish/schedule per variant

**UI Design:**

**Post Editor with Variants:**
```tsx
<PostEditor>
  <Tabs>
    <Tab icon={LinkedIn} active={activeTab === 'linkedin'}>
      LinkedIn
      {variants.linkedin.customized && <CustomBadge>✏️ Edited</CustomBadge>}
    </Tab>
    <Tab icon={Facebook} active={activeTab === 'facebook'}>
      Facebook
      {variants.facebook.customized && <CustomBadge>✏️ Edited</CustomBadge>}
    </Tab>
    <Tab icon={Blog} active={activeTab === 'blog'}>
      Blog
    </Tab>
  </Tabs>

  <EditorPane>
    <Toolbar>
      <CharCounter>
        {variants[activeTab].content.length} / {limits[activeTab]} chars
      </CharCounter>
      {variants[activeTab].customized && (
        <Button variant="ghost" onClick={resetToAI}>
          ↺ Reset to AI version
        </Button>
      )}
    </Toolbar>

    <ContentEditor
      value={variants[activeTab].content}
      onChange={(newContent) => updateVariant(activeTab, newContent)}
      placeholder={`Enter ${activeTab} content...`}
    />

    <VariantActions>
      <SchedulePicker
        value={variants[activeTab].scheduledFor}
        onChange={(date) => scheduleVariant(activeTab, date)}
      />
      <Button onClick={() => publishVariant(activeTab)}>
        Publish to {activeTab}
      </Button>
    </VariantActions>
  </EditorPane>

  <PreviewPane>
    <PlatformPreview channel={activeTab}>
      {renderPlatformMock(variants[activeTab])}
    </PlatformPreview>
  </PreviewPane>
</PostEditor>
```

**Side-by-Side Comparison View:**
```tsx
<ComparisonView>
  <Column>
    <Header>LinkedIn (Professional)</Header>
    <ContentPreview>{variants.linkedin.content}</ContentPreview>
    <CharCount>{variants.linkedin.content.length} chars</CharCount>
  </Column>

  <Column>
    <Header>Facebook (Casual)</Header>
    <ContentPreview>{variants.facebook.content}</ContentPreview>
    <CharCount>{variants.facebook.content.length} chars</CharCount>
  </Column>

  <Column>
    <Header>Blog (Full)</Header>
    <ContentPreview>{variants.blog.content}</ContentPreview>
    <WordCount>{countWords(variants.blog.content)} words</WordCount>
  </Column>
</ComparisonView>
```

**Bulk Actions:**
```tsx
<BulkPublishModal>
  <Title>Publish to Multiple Platforms</Title>

  <VariantList>
    <Checkbox checked={publishTo.includes('linkedin')}>
      <Icon name={LinkedIn} /> LinkedIn
      <Time>Schedule: Oct 25, 2:00 PM</Time>
    </Checkbox>
    <Checkbox checked={publishTo.includes('facebook')}>
      <Icon name={Facebook} /> Facebook
      <Time>Schedule: Oct 25, 2:30 PM</Time>
    </Checkbox>
    <Checkbox checked={publishTo.includes('blog')}>
      <Icon name={Blog} /> Blog
      <Time>Publish immediately</Time>
    </Checkbox>
  </VariantList>

  <Actions>
    <Button onClick={publishSelected}>
      Publish {publishTo.length} Platforms
    </Button>
  </Actions>
</BulkPublishModal>
```

---

### API Endpoints for Variants

**PATCH `/posts/{id}/variants/{channel}`**
```typescript
Request: {
  content: string,
  scheduledFor?: string,
  customized?: boolean
}

Response: {
  variant: {
    channel: "linkedin",
    content: "...",
    customized: true,
    status: "draft"
  }
}
```

**POST `/posts/{id}/variants/{channel}/publish`**
```typescript
Request: {
  publishImmediately?: boolean,
  scheduledFor?: string
}

Response: {
  variant: {
    status: "published",
    publishedAt: "2025-10-20T15:00:00Z",
    socialMetadata: {
      linkedinPostId: "urn:li:share:123456"
    }
  }
}

Side Effects:
  - Triggers LinkedIn/Facebook API publish
  - Updates variant.status = "published"
  - Saves socialMetadata (post ID from platform)
```

**POST `/posts/{id}/variants/{channel}/reset`**
```typescript
// Reset variant to AI-generated version
Response: {
  variant: {
    content: "...",  // Original AI content
    customized: false
  }
}
```

---

### Phase 3 Acceptance Criteria

**Generation:**
- [ ] Generating a post creates variants for all 3 platforms
- [ ] LinkedIn variant uses professional tone + hashtags
- [ ] Facebook variant is shorter + casual tone
- [ ] Blog variant is comprehensive with full markdown

**Editing:**
- [ ] Users can edit each variant independently
- [ ] Edited variants show "✏️ Edited" badge
- [ ] "Reset to AI version" button restores original
- [ ] Character counter shows limit per platform

**Publishing:**
- [ ] Can publish individual variants
- [ ] Can bulk publish to multiple platforms
- [ ] Each variant has independent schedule time
- [ ] Each variant tracks its own publish status

**UI:**
- [ ] Tab interface switches between variants
- [ ] Side-by-side comparison view available
- [ ] Platform preview shows how it will look
- [ ] Visual diff highlights user changes

**Performance:**
- [ ] Multi-variant generation adds < 3 seconds vs. single variant
- [ ] Switching tabs feels instant (< 100ms)

---

## Technical Specifications

### Frontend Dependencies

**New Libraries:**
```json
{
  "react-big-calendar": "^1.8.5",           // Calendar UI
  "date-fns": "^2.30.0",                    // Date manipulation
  "react-beautiful-dnd": "^13.1.1",         // Drag-drop (alternative to built-in)
  "@radix-ui/react-context-menu": "^2.1.5", // Right-click menus
  "@radix-ui/react-tabs": "^1.0.4",         // Variant tabs
  "react-hotkeys-hook": "^4.4.1"            // Keyboard shortcuts
}
```

**Bundle Size Impact:**
- `react-big-calendar`: ~150KB (gzipped: ~45KB)
- Other dependencies: ~80KB total
- **Total Added:** ~230KB (~60KB gzipped)

**Mitigation:**
- Lazy load calendar page (not on homepage)
- Code split by route
- Tree-shake unused calendar features

---

### Backend Dependencies

**New Libraries:**
```python
# requirements.txt
python-dateutil==2.8.2     # Date range calculations (already installed)
# No new dependencies needed!
```

**Database Indexes:**
```javascript
// MongoDB indexes for performance
db.posts.createIndex({ "userId": 1, "scheduledFor": 1 })
db.posts.createIndex({ "scheduledFor": 1, "status": 1 })
db.approvals.createIndex({ "status": 1, "submittedAt": -1 })
db.approvals.createIndex({ "reviewedBy": 1, "status": 1 })
```

---

### API Performance Requirements

**Calendar Endpoint Optimization:**
```python
# Current: GET /posts (no pagination)
# Problem: Fetches ALL user posts (slow with 1000+ posts)

# Solution: Date range filtering
GET /posts?startDate=2025-10-01&endDate=2025-10-31&limit=100

# MongoDB Query:
db.posts.find({
    "userId": user_id,
    "scheduledFor": {
        "$gte": ISODate("2025-10-01T00:00:00Z"),
        "$lte": ISODate("2025-10-31T23:59:59Z")
    },
    "deletedAt": None
}).limit(100)

# Expected Performance:
# - 100 posts: < 100ms
# - 500 posts: < 200ms
# - 1000+ posts: < 300ms (with proper indexing)
```

**Approval Queue Optimization:**
```python
# Only fetch pending approvals assigned to reviewer
GET /approvals?status=pending&assignedToMe=true

# Use aggregation to join post data
db.approvals.aggregate([
    { "$match": { "status": "pending" } },
    { "$lookup": {
        "from": "posts",
        "localField": "postId",
        "foreignField": "_id",
        "as": "post"
    }},
    { "$unwind": "$post" },
    { "$sort": { "submittedAt": -1 } },
    { "$limit": 50 }
])
```

---

### State Management Architecture

**Frontend State:**
```typescript
// Calendar state (React Query)
const { data: posts, isLoading } = useQuery({
  queryKey: ['calendar-posts', startDate, endDate, filters],
  queryFn: () => fetchCalendarPosts(startDate, endDate, filters),
  staleTime: 60000,  // 1 minute
  refetchOnWindowFocus: false
});

// Optimistic updates on drag-drop
const mutation = useMutation({
  mutationFn: (update) => api.patch(`/posts/${update.id}`, update),
  onMutate: async (update) => {
    // Optimistic update
    queryClient.setQueryData(['calendar-posts'], (old) =>
      updatePostInCache(old, update)
    );
  },
  onError: (err, update, context) => {
    // Rollback
    queryClient.setQueryData(['calendar-posts'], context.previousData);
    toast.error("Failed to reschedule post");
  }
});
```

**Variant State:**
```typescript
// Each variant has independent state
const [variants, setVariants] = useState({
  blog: { content: "...", customized: false },
  linkedin: { content: "...", customized: false },
  facebook: { content: "...", customized: false }
});

// Track which variant is active
const [activeVariant, setActiveVariant] = useState('blog');

// Auto-save on edit
useDebounce(() => {
  if (variants[activeVariant].customized) {
    saveVariant(activeVariant, variants[activeVariant]);
  }
}, 1000);
```

---

### Security Considerations

**Permissions Middleware:**
```python
# backend/app/api/middleware/permissions.py

def require_role(allowed_roles: List[str]):
    """Decorator to enforce role-based access."""
    def decorator(func):
        async def wrapper(request, *args, **kwargs):
            user = request.state.user
            if user.role not in allowed_roles:
                raise HTTPException(403, "Insufficient permissions")
            return await func(request, *args, **kwargs)
        return wrapper
    return decorator

# Usage:
@router.post("/approvals/{id}/approve")
@require_role(["reviewer", "admin"])
async def approve_post(id: str, ...):
    ...
```

**Data Isolation:**
```python
# CRITICAL: Always filter by userId
# ❌ BAD: Can access other users' posts
db.posts.find_one({"_id": post_id})

# ✅ GOOD: Enforces ownership
db.posts.find_one({
    "_id": post_id,
    "userId": current_user_id
})
```

**Input Validation:**
```python
# Validate date ranges (prevent past scheduling attacks)
if scheduled_for < datetime.utcnow():
    raise HTTPException(400, "Cannot schedule posts in the past")

# Validate variant channel
ALLOWED_CHANNELS = ["blog", "linkedin", "facebook"]
if channel not in ALLOWED_CHANNELS:
    raise HTTPException(400, f"Invalid channel: {channel}")
```

---

## Implementation Strategy

### Development Workflow

**Week-by-Week Breakdown:**

**Weeks 1-4: Phase 1 (Calendar)**
- Week 1: Calendar foundation (Dev 1)
- Week 2: Interactive features (Dev 1)
- Week 3: Drag-drop (Dev 1)
- Week 4: Polish + testing (Dev 1)

**Weeks 5-7: Phase 2 (Approvals)**
- Week 5: Database + API (Dev 2, parallel to Phase 1 Week 4)
- Week 6: Business logic + permissions (Dev 2)
- Week 7: UI + notifications (Dev 1 joins after Phase 1)

**Weeks 8-9: Phase 3 (Variants)**
- Week 8: Multi-variant generation (Dev 2)
- Week 9: Variant editor UI (Dev 1)

**Total Timeline:** 9 weeks with 2 developers (some parallelization)

---

### Testing Strategy

**Unit Tests:**
```python
# backend/tests/test_approvals.py
def test_submit_for_approval():
    """Test creator can submit post for approval."""

def test_approve_requires_reviewer_role():
    """Test non-reviewers cannot approve."""

def test_rejection_returns_to_draft():
    """Test rejected posts return to draft status."""
```

**Integration Tests:**
```typescript
// frontend/tests/calendar.test.tsx
test('drag post to new date reschedules', async () => {
  // Render calendar
  // Drag post
  // Assert API called with new date
  // Assert UI updated
});

test('filter by channel shows only matching posts', async () => {
  // Apply filter
  // Assert correct posts visible
});
```

**E2E Tests (Playwright):**
```typescript
// tests/e2e/approval-workflow.spec.ts
test('full approval workflow', async ({ page }) => {
  // Login as creator
  // Create post
  // Submit for approval
  // Logout

  // Login as reviewer
  // Go to approval queue
  // Approve post

  // Login as creator
  // Verify post approved
  // Publish post
});
```

---

### Rollout Plan

**Phase 1 Rollout (Calendar):**
```
Week 4:
  - Day 1-2: Internal testing
  - Day 3: Beta release to 10 power users
  - Day 4-5: Collect feedback, fix bugs
  - Day 6-7: Full release to all users

Monitoring:
  - Track calendar page views
  - Measure time-to-find-post
  - Monitor drag-drop error rate
```

**Phase 2 Rollout (Approvals):**
```
Week 7:
  - Day 1-3: Internal testing with team
  - Day 4: Beta to 5 agency customers
  - Day 5-7: Fix bugs, refine permissions

Week 8:
  - Full release with documentation
  - Host webinar: "Managing Team Workflows in Serelo"

Monitoring:
  - Track approval queue usage
  - Measure average approval time
  - Monitor permission denial errors
```

**Phase 3 Rollout (Variants):**
```
Week 9:
  - Day 1-2: Internal testing
  - Day 3-4: Beta to 10 multi-platform users
  - Day 5: Full release

Feature Flag:
  - Enable "Multi-Variant Generation" in settings
  - Default: ON for new users, OFF for existing (opt-in)

Monitoring:
  - Track variant customization rate
  - Measure generation time increase
  - Monitor cross-platform publish adoption
```

---

### Migration Plan

**No Breaking Changes!**

All phases are **additive** (backwards compatible):

**Phase 1 (Calendar):**
- ✅ New page, doesn't affect existing flows
- ✅ Uses existing `/posts` API
- ✅ No schema changes

**Phase 2 (Approvals):**
- ✅ New `approvals` collection (doesn't touch posts schema)
- ✅ Adds `role` field to users (default: "creator")
- ✅ Optional workflow (users can still publish directly)

**Phase 3 (Variants):**
- ✅ Adds `variants[]` array to posts (optional field)
- ✅ Backwards compatible: Old posts without variants still work
- ✅ Feature flag controlled

**Data Migration Script (if needed):**
```python
# backend/scripts/migrate_to_variants.py
# Only needed if we want to backfill variants for existing posts

def migrate_existing_posts():
    """Convert single-channel posts to variant format."""
    posts = db.posts.find({"variants": {"$exists": False}})

    for post in posts:
        variant = {
            "channel": post["channel"],
            "content": post["content"],
            "customized": False,
            "status": post["status"],
            "scheduledFor": post.get("scheduledFor"),
            "publishedAt": post.get("publishedAt")
        }

        db.posts.update_one(
            {"_id": post["_id"]},
                        {"$set": {"variants": [variant]}}
        )
```

---

## Risk Analysis & Mitigation

### Technical Risks

**Risk 1: Calendar Performance with 1000+ Posts**
- **Probability:** Medium
- **Impact:** High (calendar becomes unusable)
- **Mitigation:**
  - Date range filtering (only fetch visible month)
  - Virtual scrolling for week/day views
  - Post card pagination ("Show 50 more...")
  - Index on `(userId, scheduledFor)` compound

**Risk 2: Drag-Drop Conflicts (Concurrent Edits)**
- **Probability:** Low
- **Impact:** Medium (posts jump around)
- **Mitigation:**
  - Optimistic UI with rollback
  - WebSocket updates for real-time sync
  - Last-write-wins conflict resolution
  - Visual indicator: "Another user just rescheduled this post"

**Risk 3: Multi-Variant Generation Cost**
- **Probability:** High
- **Impact:** Medium (3x OpenAI costs)
- **Mitigation:**
  - Reuse base outline/sections (1 LLM call)
  - Only format differently per platform (local processing)
  - Feature flag to disable variants for free tier
  - Monitor avg cost per generation

**Risk 4: Approval Notification Spam**
- **Probability:** Medium
- **Impact:** Low (users disable notifications)
- **Mitigation:**
  - Digest mode: "5 posts awaiting approval" (1 email/day)
  - Smart batching: Group approvals by project
  - User preferences: Email/in-app/Slack webhook
  - Snooze feature: "Don't notify me until tomorrow"

---

### Product Risks

**Risk 1: Calendar Adoption (Users Don't Switch from Dashboard)**
- **Probability:** Medium
- **Impact:** High (feature doesn't get used)
- **Mitigation:**
  - Make calendar the default landing page (A/B test)
  - Add "View in Calendar" CTA on dashboard
  - Onboarding tour: "Meet your new calendar"
  - Track usage: If < 50% adoption in 2 weeks, investigate

**Risk 2: Approval Workflow Too Complex**
- **Probability:** Medium
- **Impact:** Medium (users bypass workflow, publish directly)
- **Mitigation:**
  - Optional workflow (not enforced by default)
  - Admin toggle: "Require approval for all posts"
  - One-click approval for trusted creators
  - Approval templates: "Quick approve if meets brand guidelines"

**Risk 3: Variant Confusion (Which Version Did I Edit?)**
- **Probability:** High
- **Impact:** Medium (users publish wrong variant)
- **Mitigation:**
  - Visual diff indicators (✏️ badge)
  - Comparison view side-by-side
  - Publish confirmation: "You're about to publish 3 variants to..."
  - Undo within 30 seconds of publish

---

### Resource Risks

**Risk 1: 9 Weeks is Aggressive**
- **Probability:** High
- **Impact:** Medium (delays release)
- **Mitigation:**
  - Phase 1 is P0, can ship without Phase 2/3
  - Phase 2 & 3 can be delayed if needed
  - Cut scope: Defer keyboard shortcuts, mobile polish
  - Add 1 buffer week per phase (12 weeks realistic)

**Risk 2: Only 2 Developers Available**
- **Probability:** Low
- **Impact:** High (if someone sick/leaves)
- **Mitigation:**
  - Document architecture decisions (this roadmap!)
  - Code reviews to share knowledge
  - Pair programming on complex features (approvals)
  - Have QA help with testing

---

## Success Criteria & Metrics

### Phase 1: Visual Content Calendar

**Adoption Metrics:**
- 📊 **Calendar page becomes #1 visited page** within 2 weeks of launch
- 📊 **80% of users visit calendar at least 2x per week**
- 📊 **50% of users use drag-drop to reschedule** within first month

**Performance Metrics:**
- ⚡ **Calendar loads in < 2 seconds** for 100 posts
- ⚡ **Drag-drop feels instant** (< 100ms UI update)
- ⚡ **Zero layout shift** when posts load

**User Satisfaction:**
- ⭐ **CSAT > 4.5/5** on "Calendar makes it easier to manage posts"
- ⭐ **NPS increase of +10 points** after calendar launch
- ⭐ **< 5% complaint rate** about calendar bugs

**Business Impact:**
- 💼 **Unlock 3 agency deals** that were blocked by "no calendar" objection
- 💼 **Increase trial-to-paid by 15%** (agencies convert faster)
- 💼 **Reduce churn by 10%** (users stick around for calendar)

---

### Phase 2: Approval Workflows

**Adoption Metrics:**
- 📊 **75% of team accounts enable approval workflow** within 30 days
- 📊 **Average 20 approvals per week** across all teams
- 📊 **50% of approvals happen within 4 hours** of submission

**Workflow Efficiency:**
- ⚡ **Approval queue loads in < 1 second**
- ⚡ **Approve action responds in < 500ms**
- ⚡ **Email notifications sent within 30 seconds** of submission

**Quality Impact:**
- ✅ **50% reduction in "oops, wrong post published" support tickets**
- ✅ **30% increase in post quality scores** (content that passes approval is better)
- ✅ **Zero permission bypass exploits** (security testing)

**Business Impact:**
- 💼 **Unlock 5 team/enterprise deals** that require approval workflows
- 💼 **Increase ACV by 25%** (teams pay more than individuals)
- 💼 **Expand to 3+ user teams** (currently mostly solo users)

---

### Phase 3: Platform-Specific Variants

**Adoption Metrics:**
- 📊 **50% of cross-posted content uses variant customization** within 2 months
- 📊 **70% of variants are edited** (users don't just auto-publish)
- 📊 **Average 2.5 platforms per post** (up from 1.2 currently)

**Content Quality:**
- ✅ **LinkedIn posts use 20% more professional language** (tone analysis)
- ✅ **Facebook posts are 15% shorter** (better engagement)
- ✅ **Blog posts are 30% longer** (more comprehensive)

**Performance:**
- ⚡ **Multi-variant generation adds < 3 seconds** vs. single variant
- ⚡ **Tab switching feels instant** (< 100ms)
- ⚡ **Variant editor auto-saves in < 500ms**

**Business Impact:**
- 💼 **Cross-platform publish rate increases to 60%** (from 30%)
- 💼 **Increase perceived value** ("One click, 3 optimized posts!")
- 💼 **Competitive advantage** over tools with basic cross-posting

---

### Overall Roadmap Success (End of 9 Weeks)

**Feature Parity with Competitors:**
- ✅ **Visual calendar** (matching Buffer, Hootsuite)
- ✅ **Approval workflows** (matching Sprout Social, Agorapulse)
- ✅ **Platform variants** (matching Loomly, Later)

**Business Goals:**
- 💰 **Unlock $50K+ in agency ARR** (10 agencies @ $5K/year)
- 💰 **Increase MRR by 30%** from team accounts
- 💰 **Reduce feature-gap churn to < 5%** (from 15%)

**User Satisfaction:**
- ⭐ **NPS increases by +20 points** (from competitive feature gap closure)
- ⭐ **CSAT > 4.5/5** on all 3 new features
- ⭐ **"Missing features" complaint rate drops to < 10%** (from 40%)

**Technical Health:**
- 🔧 **Zero P0 bugs** in production
- 🔧 **Test coverage > 80%** for new features
- 🔧 **API p95 latency < 500ms** for all new endpoints

---

## Next Steps

### Immediate Actions (This Week)

1. **Get Stakeholder Approval**
   - Review this roadmap with product/engineering leads
   - Confirm 9-week timeline is acceptable (or adjust to 12 weeks)
   - Allocate 2 developers for duration

2. **Technical Preparation**
   - Spike: Evaluate `react-big-calendar` vs. `FullCalendar` (1 day)
   - Design database indexes for calendar queries
   - Set up feature flags for phased rollout

3. **Design Assets**
   - Create calendar UI mockups (month/week/day views)
   - Design post card components
   - Create approval queue wireframes

4. **Documentation**
   - Write API specs for new endpoints
   - Create approval workflow state diagram
   - Document variant generation algorithm

---

### Week 1 Kickoff (Phase 1 Start)

**Day 1:**
- [ ] Create feature branch: `feature/visual-calendar`
- [ ] Install `react-big-calendar` + dependencies
- [ ] Set up CalendarPage component structure
- [ ] Add calendar route to frontend router

**Day 2:**
- [ ] Implement date range fetching from API
- [ ] Create PostCard component
- [ ] Add month/week/day view toggle
- [ ] Initial calendar rendering

**Day 3:**
- [ ] Status badge color coding
- [ ] Channel icon rendering
- [ ] Multi-post day count badge
- [ ] Calendar toolbar (navigation)

**Day 4:**
- [ ] Click post → Open detail modal
- [ ] Modal component structure
- [ ] Post editing in modal
- [ ] Delete/schedule actions

**Day 5:**
- [ ] Code review
- [ ] Fix bugs from testing
- [ ] Update tests
- [ ] Weekly progress review with team

---

### Decision Points

**After Phase 1 (Week 4):**
- **GO/NO-GO Decision:** Is calendar adoption > 50%?
  - ✅ GO → Proceed to Phase 2
  - ❌ NO-GO → Investigate adoption blockers, fix, re-measure

**After Phase 2 (Week 7):**
- **GO/NO-GO Decision:** Are teams using approval workflow?
  - ✅ GO → Proceed to Phase 3
  - ❌ NO-GO → Simplify approval UX, add training materials

**After Phase 3 (Week 9):**
- **Retrospective:** What worked? What didn't?
- **Roadmap v2:** What's next? (Analytics? Drag-drop rescheduling? Mobile app?)

---

## Appendix

### Competitor Feature Comparison

| Feature | Serelo (Now) | Serelo (After Roadmap) | Buffer | Hootsuite | Sprout Social |
|---------|--------------|------------------------|--------|-----------|---------------|
| Visual Calendar | ❌ | ✅ | ✅ | ✅ | ✅ |
| Approval Workflows | ❌ | ✅ | ⚠️ (paid only) | ✅ | ✅ |
| Platform Variants | ⚠️ (basic) | ✅ | ✅ | ✅ | ✅ |
| AI Generation | ✅ (best-in-class) | ✅ | ⚠️ (basic) | ❌ | ⚠️ (basic) |
| Drag-Drop Reschedule | ❌ | ✅ | ✅ | ✅ | ✅ |
| Multi-Platform Publish | ✅ | ✅ | ✅ | ✅ | ✅ |

**Legend:**
- ✅ = Full feature
- ⚠️ = Partial/Limited
- ❌ = Missing

---

### References

- [Buffer Calendar Documentation](https://buffer.com/calendar)
- [Hootsuite Approval Workflows](https://help.hootsuite.com/hc/en-us/articles/204585640)
- [Sprout Social Publishing](https://sproutsocial.com/features/social-media-publishing/)
- [React Big Calendar Docs](https://jquense.github.io/react-big-calendar/)
- [MongoDB Index Best Practices](https://www.mongodb.com/docs/manual/indexes/)

---

**End of Roadmap**

*Last Updated: October 20, 2025*
*Version: 1.0*
*Status: Ready for Approval*
        )
```

---


```

---

