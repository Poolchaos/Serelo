# Implementation Plan 49: Cost Monitoring Dashboard

**Target Gap:** GAP-O07
**Priority:** MEDIUM - Operations
**Estimated Effort:** 2 days (Backend engineer)
**Owner:** Backend team

## Overview

Implement comprehensive OpenAI API cost tracking and alerting to prevent budget overruns and optimize spending.

## Objectives

1. Track AI generation costs per user/project
2. Display cost metrics in admin dashboard
3. Set budget alerts (daily/monthly thresholds)
4. Analyze cost trends and optimization opportunities
5. Forecast monthly spending based on usage
6. Identify cost outliers (inefficient prompts)

## Current State

**Problems:**
- ❌ No visibility into API costs until monthly bill arrives
- ❌ Cannot attribute costs to specific users/projects
- ❌ No budget alerts or cost controls
- ❌ Cannot identify inefficient prompt patterns

**Cost Risks:**
- Unexpected bill shock (runaway generation loops)
- Inefficient prompts wasting tokens
- Abuse by bad actors (no per-user limits)

## Implementation

### Phase 1: Cost Tracking Model (0.5 days)

**File:** `backend/app/models/api_cost.py`

```python
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class APICostRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(ObjectId()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    # Context
    user_id: str
    project_id: Optional[str] = None
    post_id: Optional[str] = None
    job_id: Optional[str] = None

    # Provider details
    provider: str  # "openai", "anthropic", etc.
    model: str  # "gpt-4o", "claude-3-5-sonnet"
    endpoint: str  # "chat.completions", "embeddings"

    # Usage metrics
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

    # Cost calculation
    prompt_token_cost_usd: float  # Cost per 1M tokens
    completion_token_cost_usd: float
    total_cost_usd: float

    # Performance
    latency_ms: int
    success: bool
    error_code: Optional[str] = None

    class Config:
        collection = "api_costs"
```

### Phase 2: Cost Tracking Service (0.5 days)

**File:** `backend/app/services/cost_tracking_service.py`

```python
from app.models.api_cost import APICostRecord
from app.core.database import get_database
from datetime import datetime, timedelta
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)

class CostTrackingService:
    # OpenAI GPT-4o pricing (as of Oct 2025)
    PRICING = {
        'openai': {
            'gpt-4o': {
                'prompt': 2.50,  # Per 1M tokens
                'completion': 10.00
            },
            'gpt-4o-mini': {
                'prompt': 0.15,
                'completion': 0.60
            }
        },
        'anthropic': {
            'claude-3-5-sonnet': {
                'prompt': 3.00,
                'completion': 15.00
            }
        }
    }

    def __init__(self):
        self.db = get_database()

    async def track_api_call(
        self,
        user_id: str,
        provider: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        latency_ms: int,
        success: bool,
        project_id: str = None,
        post_id: str = None,
        job_id: str = None,
        error_code: str = None
    ):
        """
        Record API call cost.
        Called after every LLM API request.
        """
        # Calculate cost
        pricing = self.PRICING.get(provider, {}).get(model, {})
        if not pricing:
            logger.warning(f"No pricing data for {provider}/{model}")
            pricing = {'prompt': 0.0, 'completion': 0.0}

        prompt_cost = (prompt_tokens / 1_000_000) * pricing['prompt']
        completion_cost = (completion_tokens / 1_000_000) * pricing['completion']
        total_cost = prompt_cost + completion_cost

        # Create cost record
        record = APICostRecord(
            user_id=user_id,
            project_id=project_id,
            post_id=post_id,
            job_id=job_id,
            provider=provider,
            model=model,
            endpoint="chat.completions",
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            prompt_token_cost_usd=pricing['prompt'],
            completion_token_cost_usd=pricing['completion'],
            total_cost_usd=total_cost,
            latency_ms=latency_ms,
            success=success,
            error_code=error_code
        )

        # Insert into database
        await self.db.api_costs.insert_one(record.dict())

        logger.info(f"Tracked API cost: ${total_cost:.4f} (user={user_id}, model={model})")

        # Check budget alerts
        await self._check_budget_alerts(user_id, total_cost)

        return record

    async def _check_budget_alerts(self, user_id: str, cost: float):
        """Check if budget thresholds exceeded"""
        # Daily budget
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        daily_spend = await self.get_user_costs(user_id, today_start)

        if daily_spend['total_cost_usd'] > 100:  # $100 daily limit
            logger.warning(f"❌ User {user_id} exceeded daily budget: ${daily_spend['total_cost_usd']:.2f}")
            # Send alert email
            # TODO: Implement email notification

        # Monthly budget
        month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        monthly_spend = await self.get_user_costs(user_id, month_start)

        if monthly_spend['total_cost_usd'] > 1000:  # $1000 monthly limit
            logger.error(f"❌ User {user_id} exceeded monthly budget: ${monthly_spend['total_cost_usd']:.2f}")
            # Disable generation for this user
            # TODO: Implement quota enforcement

    async def get_user_costs(
        self,
        user_id: str,
        start_date: datetime,
        end_date: datetime = None
    ) -> Dict:
        """Get cost summary for user"""
        if end_date is None:
            end_date = datetime.utcnow()

        pipeline = [
            {
                "$match": {
                    "user_id": user_id,
                    "timestamp": {"$gte": start_date, "$lte": end_date}
                }
            },
            {
                "$group": {
                    "_id": None,
                    "total_cost_usd": {"$sum": "$total_cost_usd"},
                    "total_tokens": {"$sum": "$total_tokens"},
                    "total_calls": {"$sum": 1},
                    "success_count": {
                        "$sum": {"$cond": ["$success", 1, 0]}
                    },
                    "avg_latency_ms": {"$avg": "$latency_ms"}
                }
            }
        ]

        result = await self.db.api_costs.aggregate(pipeline).to_list(length=1)

        if not result:
            return {
                "total_cost_usd": 0.0,
                "total_tokens": 0,
                "total_calls": 0,
                "success_rate": 1.0,
                "avg_latency_ms": 0
            }

        data = result[0]
        data['success_rate'] = data['success_count'] / data['total_calls'] if data['total_calls'] > 0 else 1.0
        return data

    async def get_project_costs(
        self,
        project_id: str,
        start_date: datetime = None
    ) -> Dict:
        """Get cost summary for project"""
        if start_date is None:
            # Default to last 30 days
            start_date = datetime.utcnow() - timedelta(days=30)

        pipeline = [
            {
                "$match": {
                    "project_id": project_id,
                    "timestamp": {"$gte": start_date}
                }
            },
            {
                "$group": {
                    "_id": "$post_id",
                    "total_cost_usd": {"$sum": "$total_cost_usd"},
                    "total_tokens": {"$sum": "$total_tokens"}
                }
            },
            {
                "$group": {
                    "_id": None,
                    "posts_generated": {"$sum": 1},
                    "total_cost_usd": {"$sum": "$total_cost_usd"},
                    "avg_cost_per_post": {"$avg": "$total_cost_usd"}
                }
            }
        ]

        result = await self.db.api_costs.aggregate(pipeline).to_list(length=1)
        return result[0] if result else {}

    async def get_cost_trends(
        self,
        days: int = 30,
        user_id: str = None
    ) -> List[Dict]:
        """Get daily cost trends"""
        start_date = datetime.utcnow() - timedelta(days=days)

        match_stage = {"timestamp": {"$gte": start_date}}
        if user_id:
            match_stage["user_id"] = user_id

        pipeline = [
            {"$match": match_stage},
            {
                "$group": {
                    "_id": {
                        "$dateToString": {
                            "format": "%Y-%m-%d",
                            "date": "$timestamp"
                        }
                    },
                    "total_cost_usd": {"$sum": "$total_cost_usd"},
                    "total_calls": {"$sum": 1}
                }
            },
            {"$sort": {"_id": 1}}
        ]

        results = await self.db.api_costs.aggregate(pipeline).to_list(length=None)

        return [
            {
                "date": r["_id"],
                "cost": r["total_cost_usd"],
                "calls": r["total_calls"]
            }
            for r in results
        ]

    async def get_top_spenders(self, limit: int = 10) -> List[Dict]:
        """Get users with highest costs"""
        month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        pipeline = [
            {"$match": {"timestamp": {"$gte": month_start}}},
            {
                "$group": {
                    "_id": "$user_id",
                    "total_cost_usd": {"$sum": "$total_cost_usd"},
                    "total_calls": {"$sum": 1}
                }
            },
            {"$sort": {"total_cost_usd": -1}},
            {"$limit": limit}
        ]

        results = await self.db.api_costs.aggregate(pipeline).to_list(length=None)

        return [
            {
                "user_id": r["_id"],
                "cost": r["total_cost_usd"],
                "calls": r["total_calls"]
            }
            for r in results
        ]
```

### Phase 3: Integrate with LLM Provider (0.5 days)

**File:** `backend/app/core/llm.py` (modify existing)

```python
from app.services.cost_tracking_service import CostTrackingService
import time

class OpenAIProvider:
    def __init__(self):
        self.cost_tracker = CostTrackingService()
        # ... existing init

    async def generate(self, messages: List[Dict], user_id: str, **kwargs) -> Dict:
        """Generate completion (with cost tracking)"""
        start_time = time.time()
        success = False
        error_code = None

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                **kwargs
            )

            success = True
            latency_ms = int((time.time() - start_time) * 1000)

            # Track cost
            await self.cost_tracker.track_api_call(
                user_id=user_id,
                provider="openai",
                model=self.model,
                prompt_tokens=response.usage.prompt_tokens,
                completion_tokens=response.usage.completion_tokens,
                latency_ms=latency_ms,
                success=success,
                project_id=kwargs.get('project_id'),
                post_id=kwargs.get('post_id'),
                job_id=kwargs.get('job_id')
            )

            return {
                'content': response.choices[0].message.content,
                'usage': response.usage,
                'cost_usd': self._calculate_cost(response.usage)
            }

        except Exception as e:
            error_code = type(e).__name__
            latency_ms = int((time.time() - start_time) * 1000)

            # Track failed call
            await self.cost_tracker.track_api_call(
                user_id=user_id,
                provider="openai",
                model=self.model,
                prompt_tokens=0,
                completion_tokens=0,
                latency_ms=latency_ms,
                success=False,
                error_code=error_code
            )

            raise
```

### Phase 4: Admin Dashboard (0.5 days)

**File:** `backend/app/api/v1/admin.py`

```python
from fastapi import APIRouter, Depends, Query
from app.services.cost_tracking_service import CostTrackingService
from app.services.auth_service import require_admin
from datetime import datetime, timedelta

router = APIRouter(prefix="/admin/costs", tags=["Admin - Costs"])

@router.get("/summary")
async def get_cost_summary(
    days: int = Query(30, ge=1, le=365),
    current_user = Depends(require_admin),
    cost_tracker: CostTrackingService = Depends()
):
    """
    Get overall cost summary.

    **Returns:**
    - Total spend (last N days)
    - Daily average
    - Top spenders
    - Cost trends
    - Projected monthly cost
    """
    start_date = datetime.utcnow() - timedelta(days=days)

    # Overall stats
    pipeline = [
        {"$match": {"timestamp": {"$gte": start_date}}},
        {
            "$group": {
                "_id": None,
                "total_cost_usd": {"$sum": "$total_cost_usd"},
                "total_calls": {"$sum": 1},
                "total_tokens": {"$sum": "$total_tokens"}
            }
        }
    ]

    db = cost_tracker.db
    overall = await db.api_costs.aggregate(pipeline).to_list(length=1)
    overall_data = overall[0] if overall else {}

    # Trends
    trends = await cost_tracker.get_cost_trends(days=days)

    # Top spenders
    top_spenders = await cost_tracker.get_top_spenders(limit=10)

    # Project monthly cost
    daily_avg = overall_data.get('total_cost_usd', 0) / days
    projected_monthly = daily_avg * 30

    return {
        "period_days": days,
        "total_cost_usd": overall_data.get('total_cost_usd', 0),
        "total_calls": overall_data.get('total_calls', 0),
        "total_tokens": overall_data.get('total_tokens', 0),
        "daily_average_usd": daily_avg,
        "projected_monthly_usd": projected_monthly,
        "trends": trends,
        "top_spenders": top_spenders
    }

@router.get("/by-user/{user_id}")
async def get_user_cost_breakdown(
    user_id: str,
    days: int = Query(30),
    current_user = Depends(require_admin),
    cost_tracker: CostTrackingService = Depends()
):
    """Get detailed cost breakdown for specific user"""
    start_date = datetime.utcnow() - timedelta(days=days)

    # User totals
    user_costs = await cost_tracker.get_user_costs(user_id, start_date)

    # By project
    pipeline = [
        {
            "$match": {
                "user_id": user_id,
                "timestamp": {"$gte": start_date}
            }
        },
        {
            "$group": {
                "_id": "$project_id",
                "total_cost_usd": {"$sum": "$total_cost_usd"},
                "calls": {"$sum": 1}
            }
        },
        {"$sort": {"total_cost_usd": -1}}
    ]

    db = cost_tracker.db
    by_project = await db.api_costs.aggregate(pipeline).to_list(length=None)

    return {
        "user_id": user_id,
        "period_days": days,
        "totals": user_costs,
        "by_project": by_project
    }
```

**File:** `frontend/src/pages/admin/CostDashboard.tsx`

```tsx
import React, { useState } from 'react';
import { Container, Grid, Card, CardContent, Box, Select, MenuItem } from '@mui/material';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, BarChart, Bar } from 'recharts';
import { useQuery } from '@tanstack/react-query';
import { adminService } from '@/services/api';

export function CostDashboard() {
  const [timeRange, setTimeRange] = useState(30);

  const { data: summary } = useQuery(
    ['cost-summary', timeRange],
    () => adminService.getCostSummary(timeRange)
  );

  if (!summary) return <div>Loading...</div>;

  return (
    <Container maxWidth="xl">
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 3 }}>
        <h1>API Cost Monitoring</h1>
        <Select
          value={timeRange}
          onChange={(e) => setTimeRange(e.target.value as number)}
        >
          <MenuItem value={7}>Last 7 days</MenuItem>
          <MenuItem value={30}>Last 30 days</MenuItem>
          <MenuItem value={90}>Last 90 days</MenuItem>
        </Select>
      </Box>

      {/* Summary Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <div style={{ fontSize: '0.875rem', color: '#666' }}>Total Spend</div>
              <div style={{ fontSize: '2rem', fontWeight: 'bold' }}>
                ${summary.total_cost_usd.toFixed(2)}
              </div>
              <div style={{ fontSize: '0.75rem', color: '#999' }}>
                Last {timeRange} days
              </div>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <div style={{ fontSize: '0.875rem', color: '#666' }}>Daily Average</div>
              <div style={{ fontSize: '2rem', fontWeight: 'bold' }}>
                ${summary.daily_average_usd.toFixed(2)}
              </div>
              <div style={{ fontSize: '0.75rem', color: '#999' }}>
                Per day
              </div>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <div style={{ fontSize: '0.875rem', color: '#666' }}>Projected Monthly</div>
              <div style={{ fontSize: '2rem', fontWeight: 'bold', color: '#f57c00' }}>
                ${summary.projected_monthly_usd.toFixed(2)}
              </div>
              <div style={{ fontSize: '0.75rem', color: '#999' }}>
                Next 30 days
              </div>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <div style={{ fontSize: '0.875rem', color: '#666' }}>API Calls</div>
              <div style={{ fontSize: '2rem', fontWeight: 'bold' }}>
                {summary.total_calls.toLocaleString()}
              </div>
              <div style={{ fontSize: '0.75rem', color: '#999' }}>
                Total requests
              </div>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Cost Trend Chart */}
      <Card sx={{ mb: 4 }}>
        <CardContent>
          <h3>Cost Trends</h3>
          <LineChart width={1000} height={300} data={summary.trends}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="date" />
            <YAxis />
            <Tooltip formatter={(value) => `$${value.toFixed(2)}`} />
            <Legend />
            <Line type="monotone" dataKey="cost" stroke="#8884d8" name="Daily Cost (USD)" />
          </LineChart>
        </CardContent>
      </Card>

      {/* Top Spenders */}
      <Card>
        <CardContent>
          <h3>Top Spenders (This Month)</h3>
          <BarChart width={1000} height={300} data={summary.top_spenders}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="user_id" />
            <YAxis />
            <Tooltip formatter={(value) => `$${value.toFixed(2)}`} />
            <Bar dataKey="cost" fill="#82ca9d" name="Cost (USD)" />
          </BarChart>
        </CardContent>
      </Card>
    </Container>
  );
}
```

## Testing

### Manual Testing

1. **Generate posts and check cost tracking:**
   ```bash
   curl -X POST http://localhost:8000/api/v1/posts/generate \
     -H "Authorization: Bearer $TOKEN" \
     -d '{"topic": "AI trends 2025"}'

   # Check cost record created
   mongosh
   > use serelo
   > db.api_costs.find().limit(1).pretty()
   ```

2. **View admin dashboard:**
   - Navigate to `/admin/costs`
   - Verify metrics displayed correctly

3. **Test budget alerts:**
   - Generate many posts to exceed daily threshold ($100)
   - Check logs for warning messages

### Validation Checklist

- [ ] Cost tracked for every API call
- [ ] User costs queryable
- [ ] Project costs queryable
- [ ] Admin dashboard displays metrics
- [ ] Budget alerts trigger correctly
- [ ] Cost trends chart accurate
- [ ] Top spenders list correct

## Rollout

1. **Phase 1:** Cost tracking model + service (0.5 days)
2. **Phase 2:** Integrate with LLM provider (0.5 days)
3. **Phase 3:** Admin API endpoints (0.5 days)
4. **Phase 4:** Frontend dashboard (0.5 days)

## Success Criteria

- ✅ All API calls tracked with cost
- ✅ Admin dashboard shows real-time costs
- ✅ Budget alerts functional ($100 daily, $1000 monthly)
- ✅ Cost trends visible (daily/monthly)
- ✅ Top spenders identifiable
- ✅ Projected monthly cost calculated

## Estimated Time

- **Total:** 2 days (Backend engineer)
  - Model + service: 0.5 days
  - LLM integration: 0.5 days
  - API endpoints: 0.5 days
  - Frontend dashboard: 0.5 days

## Dependencies

- MongoDB for cost storage
- Admin authentication middleware
- Recharts library (frontend)

## Future Enhancements

1. **Per-User Quotas:** Enforce monthly spending limits per user
2. **Cost Optimization Alerts:** Suggest using GPT-4o-mini for simple tasks
3. **Budget Forecasting:** ML model to predict monthly costs
4. **Cost Attribution:** Tag costs by feature (generation, SEO analysis, etc.)
5. **Multi-Provider Comparison:** Compare costs across OpenAI, Anthropic, Google
