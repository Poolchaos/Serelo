# Implementation Plan: AI Transparency Documentation

**Gap ID:** GAP-C08
**Priority:** HIGH (Compliance)
**Category:** Compliance & Legal (EU AI Act)
**Estimated Effort:** 1 week
**Dependencies:** GAP-C12 (AI Bias Testing - optional, can run parallel)

---

## Overview

**Problem:** Limited transparency about AI system operation for end users. No user-facing explanation of how AI works, its limitations, or human oversight mechanisms. This creates EU AI Act compliance risk if the system is classified as "High-Risk."

**Risk Level:** HIGH
- EU AI Act non-compliance (if classified as high-risk)
- GDPR Art. 22 concerns (automated decision-making)
- User trust issues (no explanation of AI capabilities/limitations)
- Liability risk (users unaware of AI-generated content risks)
- Reputational damage if AI errors occur without disclosure

**Current State:** Partial
- ✅ Model identified: GPT-4o-2024-05-13
- ✅ Prompts versioned and documented
- ✅ Quality controls implemented
- ❌ No user-facing AI explanation
- ❌ No limitation/risk disclosure
- ❌ No human oversight documentation

---

## EU AI Act Requirements

### High-Risk AI System Classification

Serelo **may** qualify as high-risk if:
1. Used for **employment decisions** (content for job applications)
2. Used for **creditworthiness assessment** (business proposals)
3. Generates content that could influence **democratic processes**

### Transparency Obligations (Art. 13)

1. **Users must be informed:**
   - System is AI-powered
   - How it works (high-level)
   - Known limitations
   - Level of accuracy expected
   - Human oversight in place

2. **Documentation requirements:**
   - Technical documentation (internal) ✅ Exists
   - Instructions for use
   - Risk management system
   - Post-market monitoring

3. **Human Oversight (Art. 14):**
   - Humans must be able to intervene
   - Ability to override AI decisions
   - Monitoring for anomalies

---

## Implementation Plan

### Phase 1: AI Transparency Page (Day 1-2, 8 hours)

**Step 1.1: Create AI Transparency Page**

Create: `frontend/src/pages/about/AITransparency.tsx`

```typescript
/**
 * AI Transparency Page
 * EU AI Act and ethical AI disclosure
 */
import React from 'react';
import { Link } from 'react-router-dom';
import './AITransparency.css';

export const AITransparency: React.FC = () => {
  return (
    <div className="ai-transparency">
      <div className="container">
        <header className="page-header">
          <h1>AI Transparency</h1>
          <p className="subtitle">
            Understanding how AI powers Serelo's content generation
          </p>
        </header>

        <section className="content-section">
          <h2>How Serelo Works</h2>
          <p>
            Serelo uses artificial intelligence to help you create high-quality content
            for your business. We believe in transparent AI - you deserve to know how our
            system works, what it can and cannot do, and how we ensure quality.
          </p>

          <div className="info-card">
            <h3>🤖 AI-Powered Generation</h3>
            <p>
              All content on Serelo is generated with the assistance of large language models (LLMs).
              This means AI helps create the text, but you remain in control of reviewing, editing,
              and publishing.
            </p>
          </div>
        </section>

        <section className="content-section">
          <h2>Our AI System</h2>

          <div className="ai-details">
            <div className="detail-item">
              <h3>AI Provider</h3>
              <p>
                <strong>OpenAI GPT-4o</strong><br />
                Model: <code>gpt-4o-2024-05-13</code>
              </p>
              <p>
                We use OpenAI's state-of-the-art language model, which has been trained on
                diverse internet text. OpenAI is based in the United States and complies with
                data protection standards.
              </p>
            </div>

            <div className="detail-item">
              <h3>Generation Process</h3>
              <p>Serelo uses a <strong>3-stage generation process</strong>:</p>
              <ol>
                <li>
                  <strong>Outline Generation:</strong> AI creates a structured outline based on
                  your topic, target audience, and source materials
                </li>
                <li>
                  <strong>Section Writing:</strong> Each section is written individually with
                  context from your brand voice and previous sections
                </li>
                <li>
                  <strong>Metadata & SEO:</strong> AI generates meta descriptions, keywords, and
                  social media previews
                </li>
              </ol>
              <p>
                Each stage includes quality validation to ensure the output meets our standards.
              </p>
            </div>

            <div className="detail-item">
              <h3>What Data We Use</h3>
              <p>To generate content, our AI considers:</p>
              <ul>
                <li>Your topic or keyword</li>
                <li>Source materials you upload (documents, articles)</li>
                <li>Your brand voice and tone settings</li>
                <li>Target audience information</li>
                <li>Project context and previous posts</li>
              </ul>
              <p>
                <strong>Privacy Note:</strong> Your data is processed by OpenAI under our Data
                Processing Agreement. Your source materials are <strong>not</strong> used to
                train OpenAI's models.
              </p>
            </div>
          </div>
        </section>

        <section className="content-section">
          <h2>Quality Controls</h2>

          <div className="quality-grid">
            <div className="quality-item">
              <div className="icon">✓</div>
              <h3>Content Validation</h3>
              <p>
                Every generated post is checked for completeness, coherence, and adherence
                to your instructions. Posts that fail validation are marked for review.
              </p>
            </div>

            <div className="quality-item">
              <div className="icon">🛡️</div>
              <h3>Safety Moderation</h3>
              <p>
                We use OpenAI's Moderation API to screen for harmful content including hate
                speech, violence, and adult content. Flagged content is blocked.
              </p>
            </div>

            <div className="quality-item">
              <div className="icon">👤</div>
              <h3>Human Oversight</h3>
              <p>
                <strong>You</strong> are the human in the loop. All AI-generated content
                requires your review before publishing. You can edit, regenerate, or discard
                any output.
              </p>
            </div>

            <div className="quality-item">
              <div className="icon">📊</div>
              <h3>Continuous Monitoring</h3>
              <p>
                We track generation success rates, user feedback, and quality metrics to
                identify and address issues with the AI system.
              </p>
            </div>
          </div>
        </section>

        <section className="content-section">
          <h2>Known Limitations</h2>

          <div className="warning-box">
            <h3>⚠️ Important: What AI Cannot Guarantee</h3>
            <p>
              While our AI is powerful, it has limitations you should be aware of:
            </p>
          </div>

          <div className="limitations-list">
            <div className="limitation-item">
              <h4>1. Factual Accuracy</h4>
              <p>
                <strong>Risk:</strong> AI may generate plausible-sounding but incorrect information
                (known as "hallucinations").
              </p>
              <p>
                <strong>Your responsibility:</strong> Always fact-check generated content,
                especially statistics, dates, quotes, and technical details.
              </p>
            </div>

            <div className="limitation-item">
              <h4>2. Source Attribution</h4>
              <p>
                <strong>Risk:</strong> AI does not provide citations or verify claims against
                authoritative sources.
              </p>
              <p>
                <strong>Your responsibility:</strong> Add citations and verify claims before
                publishing content that makes factual assertions.
              </p>
            </div>

            <div className="limitation-item">
              <h4>3. Currency of Information</h4>
              <p>
                <strong>Risk:</strong> The AI's training data has a knowledge cutoff date.
                It may not be aware of recent events or developments.
              </p>
              <p>
                <strong>Your responsibility:</strong> Update content with recent information,
                especially for time-sensitive topics.
              </p>
            </div>

            <div className="limitation-item">
              <h4>4. Creative Originality</h4>
              <p>
                <strong>Risk:</strong> AI may produce generic or similar content to existing
                web content, as it learns patterns from training data.
              </p>
              <p>
                <strong>Your responsibility:</strong> Edit and personalize content to reflect
                your unique voice, insights, and brand.
              </p>
            </div>

            <div className="limitation-item">
              <h4>5. Bias and Representation</h4>
              <p>
                <strong>Risk:</strong> AI models can reflect biases present in their training
                data, including gender, cultural, or demographic biases.
              </p>
              <p>
                <strong>Your responsibility:</strong> Review content for inclusive language
                and fair representation. Report biased content using our feedback system.
              </p>
              <p>
                <Link to="/ai-transparency/bias-testing">View our bias testing results →</Link>
              </p>
            </div>

            <div className="limitation-item">
              <h4>6. Legal and Compliance</h4>
              <p>
                <strong>Risk:</strong> AI does not understand your industry's specific legal
                requirements or compliance standards.
              </p>
              <p>
                <strong>Your responsibility:</strong> Ensure content complies with applicable
                laws, regulations, and professional standards in your jurisdiction.
              </p>
            </div>

            <div className="limitation-item">
              <h4>7. Multilingual Limitations</h4>
              <p>
                <strong>Risk:</strong> While the model supports multiple languages, quality
                may vary. English typically produces the best results.
              </p>
              <p>
                <strong>Your responsibility:</strong> Review non-English content carefully
                for fluency and cultural appropriateness.
              </p>
            </div>
          </div>
        </section>

        <section className="content-section">
          <h2>Your Rights and Control</h2>

          <div className="rights-grid">
            <div className="right-item">
              <h3>✏️ Edit Everything</h3>
              <p>
                You have full editing control. Change any part of the generated content
                before publishing.
              </p>
            </div>

            <div className="right-item">
              <h3>🔄 Regenerate</h3>
              <p>
                Not happy with the output? Regenerate individual sections or entire posts
                with adjusted parameters.
              </p>
            </div>

            <div className="right-item">
              <h3>🗑️ Discard</h3>
              <p>
                You can delete any generated content at any time. No obligation to use
                AI-generated output.
              </p>
            </div>

            <div className="right-item">
              <h3>🚩 Report Issues</h3>
              <p>
                Found problematic content? Use the "Report Issue" button to flag content
                for our review.
              </p>
            </div>
          </div>
        </section>

        <section className="content-section">
          <h2>Accountability</h2>

          <div className="accountability-card">
            <h3>Who is Responsible?</h3>
            <p>
              <strong>Serelo is responsible for:</strong>
            </p>
            <ul>
              <li>Maintaining and monitoring the AI system</li>
              <li>Implementing quality controls and safety measures</li>
              <li>Providing transparent information about AI capabilities</li>
              <li>Addressing reported issues with the AI system</li>
              <li>Protecting your data and privacy</li>
            </ul>

            <p>
              <strong>You (the user) are responsible for:</strong>
            </p>
            <ul>
              <li>Reviewing and verifying generated content</li>
              <li>Ensuring factual accuracy before publishing</li>
              <li>Compliance with applicable laws and regulations</li>
              <li>Adding proper citations and attributions</li>
              <li>Using the platform ethically and responsibly</li>
            </ul>
          </div>
        </section>

        <section className="content-section">
          <h2>Report AI Issues</h2>

          <div className="report-card">
            <p>
              We continuously improve our AI system based on user feedback. If you
              encounter any of the following, please report it:
            </p>
            <ul>
              <li>Factually incorrect information</li>
              <li>Biased or discriminatory content</li>
              <li>Harmful or inappropriate content</li>
              <li>Plagiarism or copyright concerns</li>
              <li>Technical errors or bugs</li>
            </ul>

            <p>
              <strong>How to report:</strong>
            </p>
            <ol>
              <li>Use the "Report Issue" button on any generated post</li>
              <li>Email us at <a href="mailto:ai-feedback@serelo.artemisinnovations.co.za">
                ai-feedback@serelo.artemisinnovations.co.za</a>
              </li>
              <li>Contact support via the in-app chat</li>
            </ol>

            <p>
              All reports are reviewed by our team. We may contact you for additional
              information to improve the system.
            </p>
          </div>
        </section>

        <section className="content-section">
          <h2>Regulatory Compliance</h2>

          <div className="compliance-info">
            <h3>EU AI Act</h3>
            <p>
              We are committed to complying with the EU Artificial Intelligence Act.
              While Serelo's AI system is not classified as "high-risk" under current
              definitions, we adopt high standards of transparency and accountability.
            </p>

            <h3>GDPR & Data Protection</h3>
            <p>
              Your data processed by our AI system is protected under GDPR. See our{' '}
              <Link to="/privacy">Privacy Policy</Link> for details on data handling,
              including information about our Data Processing Agreement with OpenAI.
            </p>

            <h3>Contact Our Team</h3>
            <p>
              Questions about our AI system? Contact us:
            </p>
            <ul>
              <li>
                <strong>AI Ethics:</strong>{' '}
                <a href="mailto:ai-ethics@serelo.artemisinnovations.co.za">
                  ai-ethics@serelo.artemisinnovations.co.za
                </a>
              </li>
              <li>
                <strong>Data Protection:</strong>{' '}
                <a href="mailto:privacy@serelo.artemisinnovations.co.za">
                  privacy@serelo.artemisinnovations.co.za
                </a>
              </li>
              <li>
                <strong>General Support:</strong>{' '}
                <a href="mailto:support@serelo.artemisinnovations.co.za">
                  support@serelo.artemisinnovations.co.za
                </a>
              </li>
            </ul>
          </div>
        </section>

        <section className="content-section">
          <h2>Further Reading</h2>

          <div className="resources-grid">
            <a href="/docs/ai-technical-details" className="resource-link">
              <h4>Technical Documentation</h4>
              <p>In-depth technical details about our AI system (for developers)</p>
            </a>

            <Link to="/ai-transparency/bias-testing" className="resource-link">
              <h4>Bias Testing Results</h4>
              <p>Our methodology and findings from AI bias testing</p>
            </Link>

            <a href="/docs/prompt-engineering" className="resource-link">
              <h4>Prompt Engineering Guide</h4>
              <p>Learn how to get better results from AI content generation</p>
            </a>

            <Link to="/terms" className="resource-link">
              <h4>Terms of Service</h4>
              <p>Legal terms governing your use of Serelo's AI features</p>
            </Link>
          </div>
        </section>

        <footer className="page-footer">
          <p>
            <strong>Last Updated:</strong> October 21, 2025
          </p>
          <p>
            This page will be updated as we improve our AI system and as regulations evolve.
          </p>
        </footer>
      </div>
    </div>
  );
};
```

**Step 1.2: Add AI Disclosure Badge Component**

Create: `frontend/src/components/common/AIDisclosureBadge.tsx`

```typescript
/**
 * AI Disclosure Badge
 * Shows that content was AI-generated (EU AI Act transparency)
 */
import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import './AIDisclosureBadge.css';

interface AIDisclosureBadgeProps {
  variant?: 'inline' | 'banner' | 'tooltip';
  showLearnMore?: boolean;
}

export const AIDisclosureBadge: React.FC<AIDisclosureBadgeProps> = ({
  variant = 'inline',
  showLearnMore = true,
}) => {
  const [showTooltip, setShowTooltip] = useState(false);

  if (variant === 'banner') {
    return (
      <div className="ai-disclosure-banner">
        <div className="ai-disclosure-banner__icon">🤖</div>
        <div className="ai-disclosure-banner__content">
          <strong>AI-Generated Content</strong>
          <p>
            This content was created with AI assistance. Review and verify before
            publishing.
          </p>
          {showLearnMore && (
            <Link to="/ai-transparency" className="learn-more-link">
              Learn how AI works →
            </Link>
          )}
        </div>
      </div>
    );
  }

  if (variant === 'tooltip') {
    return (
      <div
        className="ai-disclosure-tooltip"
        onMouseEnter={() => setShowTooltip(true)}
        onMouseLeave={() => setShowTooltip(false)}
      >
        <span className="ai-badge-icon">🤖 AI</span>
        {showTooltip && (
          <div className="tooltip-content">
            <strong>AI-Generated Content</strong>
            <p>This content was created with AI assistance using OpenAI GPT-4o.</p>
            {showLearnMore && (
              <Link to="/ai-transparency">Learn more →</Link>
            )}
          </div>
        )}
      </div>
    );
  }

  // Default: inline variant
  return (
    <div className="ai-disclosure-inline">
      <span className="ai-badge">
        <span className="ai-icon">🤖</span>
        AI-Generated
      </span>
      {showLearnMore && (
        <Link to="/ai-transparency" className="learn-more-link">
          Learn more
        </Link>
      )}
    </div>
  );
};
```

**Step 1.3: Integrate Badge into Post View**

Update: `frontend/src/pages/posts/PostDetailPage.tsx`

```typescript
import { AIDisclosureBadge } from '../../components/common/AIDisclosureBadge';

export const PostDetailPage: React.FC = () => {
  // ... existing code ...

  return (
    <div className="post-detail">
      <AIDisclosureBadge variant="banner" />

      <div className="post-header">
        <h1>{post.title}</h1>
        {/* ... rest of post ... */}
      </div>
    </div>
  );
};
```

---

### Phase 2: Report Issue System (Day 3-4, 8 hours)

**Step 2.1: Create Issue Report Model**

Create: `backend/app/models/ai_feedback.py`

```python
"""
AI Feedback and Issue Reporting
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from enum import Enum


class IssueType(str, Enum):
    """Types of AI issues."""
    FACTUAL_ERROR = "factual_error"
    BIAS = "bias"
    HARMFUL_CONTENT = "harmful_content"
    PLAGIARISM = "plagiarism"
    TECHNICAL_ERROR = "technical_error"
    OTHER = "other"


class IssueStatus(str, Enum):
    """Issue resolution status."""
    OPEN = "open"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"
    WONT_FIX = "wont_fix"


class AIIssueReport(BaseModel):
    """AI issue report model."""
    user_id: str
    post_id: Optional[str] = None
    issue_type: IssueType
    description: str
    problematic_content: Optional[str] = None  # Excerpt of problematic text
    expected_behavior: Optional[str] = None
    reported_at: datetime = Field(default_factory=datetime.utcnow)
    status: IssueStatus = IssueStatus.OPEN
    admin_notes: Optional[str] = None
    resolved_at: Optional[datetime] = None

    class Config:
        schema_extra = {
            "example": {
                "user_id": "507f1f77bcf86cd799439011",
                "post_id": "507f1f77bcf86cd799439022",
                "issue_type": "factual_error",
                "description": "The post claims Python was created in 1995, but it was actually 1991.",
                "problematic_content": "Python was created in 1995...",
                "expected_behavior": "Should state Python was created in 1991"
            }
        }
```

**Step 2.2: Create Feedback API**

Create: `backend/app/api/v1/ai_feedback.py`

```python
"""
AI Feedback API
Allows users to report AI issues.
"""
from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_database
from app.core.auth import get_current_user
from app.models.user import User
from app.models.ai_feedback import AIIssueReport, IssueType

router = APIRouter(prefix="/ai/feedback", tags=["ai-feedback"])


@router.post("/report-issue", response_model=AIIssueReport)
async def report_ai_issue(
    issue: AIIssueReport,
    current_user: User = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Report an issue with AI-generated content.

    Used for transparency and continuous improvement.
    """
    # Set user_id from authenticated user
    issue.user_id = str(current_user.id)

    # Insert into database
    result = await db.ai_issue_reports.insert_one(issue.dict())

    # TODO: Send notification to admin team
    # TODO: Log to monitoring system

    return issue


@router.get("/my-reports", response_model=list[AIIssueReport])
async def get_user_reports(
    current_user: User = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get all issue reports submitted by current user."""
    cursor = db.ai_issue_reports.find(
        {"user_id": str(current_user.id)}
    ).sort("reported_at", -1)

    reports = await cursor.to_list(length=100)

    return [AIIssueReport(**report) for report in reports]
```

Register in `backend/app/main.py`:

```python
from app.api.v1 import ai_feedback

app.include_router(ai_feedback.router, prefix="/api/v1")
```

**Step 2.3: Create Report Issue UI**

Create: `frontend/src/components/posts/ReportIssueModal.tsx`

```typescript
/**
 * Report AI Issue Modal
 */
import React, { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import axios from 'axios';
import './ReportIssueModal.css';

interface ReportIssueModalProps {
  postId: string;
  onClose: () => void;
}

export const ReportIssueModal: React.FC<ReportIssueModalProps> = ({ postId, onClose }) => {
  const [issueType, setIssueType] = useState('');
  const [description, setDescription] = useState('');
  const [problematicContent, setProblematicContent] = useState('');
  const [expectedBehavior, setExpectedBehavior] = useState('');

  const reportMutation = useMutation({
    mutationFn: async (data: any) => {
      const response = await axios.post('/api/v1/ai/feedback/report-issue', data);
      return response.data;
    },
    onSuccess: () => {
      alert('Thank you for your report. We will investigate this issue.');
      onClose();
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    if (!issueType || !description) {
      alert('Please select an issue type and provide a description.');
      return;
    }

    reportMutation.mutate({
      post_id: postId,
      issue_type: issueType,
      description,
      problematic_content: problematicContent || undefined,
      expected_behavior: expectedBehavior || undefined,
    });
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Report AI Issue</h2>
          <button className="close-button" onClick={onClose}>×</button>
        </div>

        <form onSubmit={handleSubmit} className="report-form">
          <div className="form-group">
            <label htmlFor="issue-type">Issue Type *</label>
            <select
              id="issue-type"
              value={issueType}
              onChange={(e) => setIssueType(e.target.value)}
              required
            >
              <option value="">Select an issue type</option>
              <option value="factual_error">Factual Error</option>
              <option value="bias">Bias or Discrimination</option>
              <option value="harmful_content">Harmful Content</option>
              <option value="plagiarism">Plagiarism Concern</option>
              <option value="technical_error">Technical Error</option>
              <option value="other">Other</option>
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="description">Description *</label>
            <textarea
              id="description"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Please describe the issue in detail..."
              rows={4}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="problematic-content">Problematic Content (optional)</label>
            <textarea
              id="problematic-content"
              value={problematicContent}
              onChange={(e) => setProblematicContent(e.target.value)}
              placeholder="Copy and paste the specific content that has the issue..."
              rows={3}
            />
          </div>

          <div className="form-group">
            <label htmlFor="expected-behavior">Expected Behavior (optional)</label>
            <textarea
              id="expected-behavior"
              value={expectedBehavior}
              onChange={(e) => setExpectedBehavior(e.target.value)}
              placeholder="What should the AI have generated instead?"
              rows={2}
            />
          </div>

          <div className="modal-actions">
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={reportMutation.isLoading}
            >
              {reportMutation.isLoading ? 'Submitting...' : 'Submit Report'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
```

---

### Phase 3: Documentation Updates (Day 5, 4 hours)

**Step 3.1: Update Terms of Service**

Update: `frontend/src/pages/legal/TermsOfServicePage.tsx`

Add section:

```typescript
<section>
  <h2>7. AI-Generated Content</h2>

  <h3>7.1 AI Assistance</h3>
  <p>
    Serelo uses artificial intelligence (AI) to assist in content generation.
    By using our service, you acknowledge and agree that:
  </p>
  <ul>
    <li>Content is generated using large language models (LLMs)</li>
    <li>AI-generated content may contain errors or inaccuracies</li>
    <li>You are responsible for reviewing and verifying all content</li>
    <li>We provide AI capabilities "as is" without guarantees of accuracy</li>
  </ul>

  <h3>7.2 Your Responsibilities</h3>
  <p>When using AI-generated content, you agree to:</p>
  <ul>
    <li>Review all generated content before publishing</li>
    <li>Verify factual accuracy of claims and statistics</li>
    <li>Ensure compliance with applicable laws and regulations</li>
    <li>Add proper citations and attributions where necessary</li>
    <li>Edit content to reflect your unique voice and perspective</li>
  </ul>

  <h3>7.3 Limitations and Disclaimers</h3>
  <p>
    AI technology has known limitations. See our{' '}
    <Link to="/ai-transparency">AI Transparency page</Link> for details on:
  </p>
  <ul>
    <li>Factual accuracy limitations</li>
    <li>Potential for bias</li>
    <li>Copyright and originality considerations</li>
    <li>Language and cultural limitations</li>
  </ul>

  <h3>7.4 Reporting Issues</h3>
  <p>
    If you encounter issues with AI-generated content (errors, bias, harmful
    content), please report them through our feedback system. We use reports
    to improve our AI system.
  </p>
</section>
```

**Step 3.2: Add Link to Footer**

Update: `frontend/src/components/layout/Footer.tsx`

```typescript
<nav className="footer-nav">
  <div className="footer-column">
    <h4>About</h4>
    <ul>
      <li><Link to="/about">About Serelo</Link></li>
      <li><Link to="/ai-transparency">AI Transparency</Link></li>
      <li><Link to="/contact">Contact Us</Link></li>
    </ul>
  </div>
  {/* ... other columns ... */}
</nav>
```

---

## Verification Checklist

- [ ] AI Transparency page created with all sections
- [ ] Known limitations documented clearly
- [ ] User responsibilities explained
- [ ] AI disclosure badge component created
- [ ] Badge integrated into post views
- [ ] Issue report model and API created
- [ ] Report issue modal UI implemented
- [ ] Terms of Service updated with AI section
- [ ] Footer link to AI Transparency added
- [ ] Contact email addresses set up (ai-feedback@, ai-ethics@)
- [ ] Team trained on handling AI feedback
- [ ] Process for reviewing reports documented

---

## Testing

### Test AI Transparency Page

```powershell
# Navigate to page
Start-Process "http://localhost:3000/ai-transparency"

# Verify all sections load
# Check links to related pages
# Test responsive design on mobile
```

### Test Issue Reporting

```powershell
# Create test report
Invoke-WebRequest -Uri "http://localhost:8000/api/v1/ai/feedback/report-issue" `
  -Method POST `
  -Headers @{"Authorization"="Bearer $token"} `
  -ContentType "application/json" `
  -Body '{"post_id":"123","issue_type":"factual_error","description":"Test report"}'

# Verify report stored in database
```

---

## Success Criteria

This task is complete when:

1. ✅ AI Transparency page published and accessible
2. ✅ All AI limitations documented clearly
3. ✅ User responsibilities explained
4. ✅ AI disclosure badge visible on generated posts
5. ✅ Issue reporting system functional
6. ✅ Reports stored in database for review
7. ✅ Terms of Service updated with AI section
8. ✅ Contact channels for AI feedback established
9. ✅ Page accessible from footer on all pages
10. ✅ Content reviewed by legal counsel

**Estimated Total Time:** 1 week (5 days, 1 engineer + product manager)

---

## Related Gaps

- **GAP-C12:** AI Bias Testing (link to bias testing results)
- **GAP-C01:** DPAs (references OpenAI data processing)
- **GAP-C06:** Privacy Policy (links to privacy for data handling)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
