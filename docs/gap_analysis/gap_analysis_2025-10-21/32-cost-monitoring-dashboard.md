# Implementation Plan: Cost Monitoring Dashboard

**Gap ID:** GAP-O07
**Priority:** MEDIUM (Operations)
**Category:** Operations - Cost Management
**Estimated Effort:** 2 days
**Dependencies:** Plan 06 (Monitoring & Alerting)

---

## Overview

**Problem:** No visibility into service costs leads to:
- **Budget Overruns:** Unexpected AWS/OpenAI bills
- **Waste:** Unused resources running 24/7
- **No Cost Attribution:** Can't track cost per user/feature
- **Reactive Response:** Only discover overspending after bill arrives

**Risk Level:** MEDIUM
- **Financial:** Uncontrolled spending ($1000s/month)
- **Business:** Budget exhausted, service shutdown
- **Operational:** No cost optimization insights

**Current State:**
- ❌ No cost tracking
- ❌ No budget alerts
- ❌ No cost per user metrics
- ❌ No OpenAI API cost visibility
- ❌ No AWS resource cost breakdown

**Desired State:**
- ✅ Real-time cost dashboard
- ✅ Cost per user/feature tracking
- ✅ Budget alerts (daily, weekly, monthly)
- ✅ Cost optimization recommendations
- ✅ Historical cost trends

---

## Cost Components to Track

| Service | Cost Driver | Typical Cost | Alert Threshold |
|---------|-------------|--------------|-----------------|
| **OpenAI API** | Tokens used | R500-2000/month | R100/day |
| **MongoDB Atlas** | Storage + ops | R300-800/month | R30/day |
| **AWS S3** | Storage + bandwidth | R50-200/month | R10/day |
| **Redis Cloud** | Memory | R200-500/month | R20/day |
| **Compute (EC2/ECS)** | Instance hours | R500-1500/month | R50/day |
| **CDN (CloudFront)** | Bandwidth | R50-300/month | R15/day |
| **Total** | - | **R1600-5300/month** | **R225/day** |

---

## Implementation Plan

### Phase 1: Cost Tracking Infrastructure (4 hours)

**Step 1.1: Create Cost Metrics Collection**

Create: `backend/app/services/cost_tracking.py`

```python
"""
Cost tracking service.

Tracks costs for OpenAI API, storage, compute, etc.
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from decimal import Decimal
from motor.motor_asyncio import AsyncIOMotorClient
from prometheus_client import Counter, Gauge
import logging

logger = logging.getLogger(__name__)


# Prometheus metrics
openai_cost_total = Counter(
    'serelo_openai_cost_zar_total',
    'Total OpenAI API cost in ZAR',
    ['model', 'user_id']
)

storage_cost_daily = Gauge(
    'serelo_storage_cost_zar_daily',
    'Daily storage cost in ZAR',
    ['service']  # s3, mongodb, redis
)

compute_cost_daily = Gauge(
    'serelo_compute_cost_zar_daily',
    'Daily compute cost in ZAR',
    ['resource']  # ec2, ecs, lambda
)

total_cost_daily = Gauge(
    'serelo_total_cost_zar_daily',
    'Total daily cost in ZAR'
)


class CostTracker:
    """
    Tracks and aggregates service costs.
    """

    # OpenAI pricing (as of 2024) in USD
    OPENAI_PRICING = {
        'gpt-4': {
            'input': 0.03 / 1000,   # $0.03 per 1K tokens
            'output': 0.06 / 1000   # $0.06 per 1K tokens
        },
        'gpt-3.5-turbo': {
            'input': 0.0015 / 1000,  # $0.0015 per 1K tokens
            'output': 0.002 / 1000   # $0.002 per 1K tokens
        }
    }

    # USD to ZAR exchange rate (update daily)
    USD_TO_ZAR = 18.5

    def __init__(self, db: AsyncIOMotorClient):
        self.db = db
        self.cost_collection = db.costs

    async def track_openai_cost(
        self,
        user_id: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        request_id: str
    ) -> Decimal:
        """
        Track OpenAI API cost for a request.

        Returns:
            Cost in ZAR
        """
        # Get pricing
        pricing = self.OPENAI_PRICING.get(model)
        if not pricing:
            logger.warning(f"Unknown model: {model}")
            return Decimal('0')

        # Calculate cost in USD
        input_cost_usd = input_tokens * pricing['input']
        output_cost_usd = output_tokens * pricing['output']
        total_cost_usd = input_cost_usd + output_cost_usd

        # Convert to ZAR
        cost_zar = Decimal(str(total_cost_usd * self.USD_TO_ZAR))

        # Store in database
        await self.cost_collection.insert_one({
            'timestamp': datetime.utcnow(),
            'service': 'openai',
            'model': model,
            'user_id': user_id,
            'request_id': request_id,
            'input_tokens': input_tokens,
            'output_tokens': output_tokens,
            'cost_usd': float(total_cost_usd),
            'cost_zar': float(cost_zar),
            'exchange_rate': self.USD_TO_ZAR
        })

        # Update Prometheus metrics
        openai_cost_total.labels(
            model=model,
            user_id=user_id
        ).inc(float(cost_zar))

        logger.info(
            f"OpenAI cost tracked: {cost_zar:.4f} ZAR "
            f"(model={model}, tokens={input_tokens}+{output_tokens})"
        )

        return cost_zar

    async def track_storage_cost(
        self,
        service: str,  # s3, mongodb, redis
        size_gb: float,
        cost_per_gb: float
    ):
        """
        Track storage cost.

        Args:
            service: Storage service name
            size_gb: Storage size in GB
            cost_per_gb: Cost per GB per month in ZAR
        """
        # Calculate daily cost
        cost_per_day = (size_gb * cost_per_gb) / 30

        await self.cost_collection.insert_one({
            'timestamp': datetime.utcnow(),
            'service': service,
            'metric': 'storage',
            'size_gb': size_gb,
            'cost_zar': cost_per_day
        })

        # Update Prometheus
        storage_cost_daily.labels(service=service).set(cost_per_day)

    async def get_daily_costs(
        self,
        date: Optional[datetime] = None
    ) -> Dict[str, float]:
        """
        Get cost breakdown for a specific day.

        Returns:
            {
                'openai': 150.25,
                's3': 12.50,
                'mongodb': 25.00,
                'total': 187.75
            }
        """
        if date is None:
            date = datetime.utcnow()

        # Start and end of day
        start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)

        # Aggregate costs by service
        pipeline = [
            {
                '$match': {
                    'timestamp': {'$gte': start, '$lt': end}
                }
            },
            {
                '$group': {
                    '_id': '$service',
                    'total_cost': {'$sum': '$cost_zar'}
                }
            }
        ]

        results = await self.cost_collection.aggregate(pipeline).to_list(100)

        # Build breakdown
        breakdown = {}
        total = 0

        for result in results:
            service = result['_id']
            cost = result['total_cost']
            breakdown[service] = round(cost, 2)
            total += cost

        breakdown['total'] = round(total, 2)

        return breakdown

    async def get_cost_per_user(
        self,
        start_date: datetime,
        end_date: datetime,
        limit: int = 10
    ) -> List[Dict]:
        """
        Get top users by cost.

        Returns:
            [
                {'user_id': 'user123', 'cost_zar': 250.50, 'requests': 1500},
                ...
            ]
        """
        pipeline = [
            {
                '$match': {
                    'timestamp': {'$gte': start_date, '$lt': end_date},
                    'user_id': {'$exists': True}
                }
            },
            {
                '$group': {
                    '_id': '$user_id',
                    'total_cost': {'$sum': '$cost_zar'},
                    'request_count': {'$sum': 1}
                }
            },
            {
                '$sort': {'total_cost': -1}
            },
            {
                '$limit': limit
            }
        ]

        results = await self.cost_collection.aggregate(pipeline).to_list(limit)

        return [
            {
                'user_id': r['_id'],
                'cost_zar': round(r['total_cost'], 2),
                'requests': r['request_count']
            }
            for r in results
        ]

    async def check_budget_alerts(self) -> List[Dict]:
        """
        Check if any budget thresholds exceeded.

        Returns:
            [
                {
                    'type': 'daily',
                    'service': 'openai',
                    'cost': 120.50,
                    'threshold': 100.00,
                    'exceeded_by': 20.50
                },
                ...
            ]
        """
        alerts = []

        # Daily budget thresholds (ZAR)
        daily_thresholds = {
            'openai': 100,
            'mongodb': 30,
            's3': 10,
            'redis': 20,
            'compute': 50,
            'total': 225
        }

        # Get today's costs
        today_costs = await self.get_daily_costs()

        # Check each threshold
        for service, threshold in daily_thresholds.items():
            actual = today_costs.get(service, 0)

            if actual > threshold:
                alerts.append({
                    'type': 'daily',
                    'service': service,
                    'cost': actual,
                    'threshold': threshold,
                    'exceeded_by': round(actual - threshold, 2)
                })

        return alerts


# Create singleton
cost_tracker: Optional[CostTracker] = None

def get_cost_tracker() -> CostTracker:
    """Get cost tracker instance."""
    global cost_tracker
    if cost_tracker is None:
        from app.core.database import db
        cost_tracker = CostTracker(db)
    return cost_tracker
```

---

### Phase 2: Integrate Cost Tracking (3 hours)

**Step 2.1: Track OpenAI Costs**

Update: `backend/app/services/ai/openai_service.py`

```python
from app.services.cost_tracking import get_cost_tracker

class OpenAIService:
    async def generate_post(self, prompt: str, user_id: str) -> str:
        """Generate post and track cost."""

        response = await self.client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}]
        )

        # Extract tokens
        usage = response.usage
        input_tokens = usage.prompt_tokens
        output_tokens = usage.completion_tokens

        # Track cost
        cost_tracker = get_cost_tracker()
        cost_zar = await cost_tracker.track_openai_cost(
            user_id=user_id,
            model="gpt-4",
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            request_id=response.id
        )

        logger.info(f"Post generated. Cost: R{cost_zar:.2f}")

        return response.choices[0].message.content
```

**Step 2.2: Background Job to Track Storage Costs**

Create: `backend/app/tasks/track_storage_costs.py`

```python
"""
Celery task to track storage costs daily.
"""
from celery import shared_task
import boto3
from motor.motor_asyncio import AsyncIOMotorClient
from app.services.cost_tracking import get_cost_tracker


@shared_task
async def track_storage_costs():
    """
    Track storage costs for S3, MongoDB, Redis.

    Runs daily at 6 AM UTC.
    """
    cost_tracker = get_cost_tracker()

    # 1. Track S3 storage
    s3 = boto3.client('s3')
    response = s3.list_objects_v2(Bucket='serelo-uploads')
    total_size_bytes = sum(obj['Size'] for obj in response.get('Contents', []))
    size_gb = total_size_bytes / (1024 ** 3)

    # S3 pricing: R0.40/GB/month
    await cost_tracker.track_storage_cost('s3', size_gb, 0.40)

    # 2. Track MongoDB storage
    # (Would need MongoDB Atlas API integration)
    # For now, estimate based on collection stats
    db = AsyncIOMotorClient(settings.MONGODB_URL).serelo
    stats = await db.command('dbStats')
    mongo_size_gb = stats['dataSize'] / (1024 ** 3)

    # MongoDB Atlas: R3.00/GB/month
    await cost_tracker.track_storage_cost('mongodb', mongo_size_gb, 3.00)

    # 3. Track Redis memory
    # (Would need Redis Cloud API integration)
    # Estimate: 2 GB reserved
    await cost_tracker.track_storage_cost('redis', 2.0, 10.00)  # R10/GB/month

    logger.info("Storage costs tracked successfully")


# Schedule in Celery beat
# In celery.py:
# app.conf.beat_schedule = {
#     'track-storage-costs': {
#         'task': 'app.tasks.track_storage_costs.track_storage_costs',
#         'schedule': crontab(hour=6, minute=0),  # Daily at 6 AM UTC
#     },
# }
```

---

### Phase 3: Cost Dashboard API (3 hours)

**Step 3.1: Create Cost Dashboard Endpoints**

Create: `backend/app/api/v1/costs/costs.py`

```python
"""
Cost monitoring API endpoints.
"""
from fastapi import APIRouter, Depends, Query
from datetime import datetime, timedelta
from typing import Optional
from app.services.cost_tracking import get_cost_tracker
from app.models.users.users import User
from app.dependencies.auth import get_current_admin_user

router = APIRouter(prefix="/costs", tags=["costs"])


@router.get("/daily")
async def get_daily_costs(
    date: Optional[str] = Query(None, description="Date (YYYY-MM-DD)"),
    current_user: User = Depends(get_current_admin_user)
):
    """
    Get cost breakdown for a specific day.

    Admin only.
    """
    cost_tracker = get_cost_tracker()

    # Parse date
    if date:
        target_date = datetime.strptime(date, "%Y-%m-%d")
    else:
        target_date = datetime.utcnow()

    breakdown = await cost_tracker.get_daily_costs(target_date)

    return {
        "date": target_date.strftime("%Y-%m-%d"),
        "costs": breakdown
    }


@router.get("/monthly")
async def get_monthly_costs(
    year: int = Query(..., ge=2020, le=2030),
    month: int = Query(..., ge=1, le=12),
    current_user: User = Depends(get_current_admin_user)
):
    """
    Get cost breakdown for a month.
    """
    cost_tracker = get_cost_tracker()

    # Calculate date range
    start_date = datetime(year, month, 1)
    if month == 12:
        end_date = datetime(year + 1, 1, 1)
    else:
        end_date = datetime(year, month + 1, 1)

    # Get daily costs for each day
    daily_costs = []
    current_date = start_date

    while current_date < end_date:
        costs = await cost_tracker.get_daily_costs(current_date)
        daily_costs.append({
            "date": current_date.strftime("%Y-%m-%d"),
            "costs": costs
        })
        current_date += timedelta(days=1)

    # Calculate totals
    monthly_total = {}
    for day in daily_costs:
        for service, cost in day['costs'].items():
            monthly_total[service] = monthly_total.get(service, 0) + cost

    return {
        "year": year,
        "month": month,
        "daily_costs": daily_costs,
        "monthly_total": {k: round(v, 2) for k, v in monthly_total.items()}
    }


@router.get("/by-user")
async def get_costs_by_user(
    days: int = Query(30, ge=1, le=365, description="Number of days"),
    limit: int = Query(10, ge=1, le=100),
    current_user: User = Depends(get_current_admin_user)
):
    """
    Get top users by cost.
    """
    cost_tracker = get_cost_tracker()

    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)

    top_users = await cost_tracker.get_cost_per_user(
        start_date=start_date,
        end_date=end_date,
        limit=limit
    )

    return {
        "period": f"last_{days}_days",
        "top_users": top_users
    }


@router.get("/alerts")
async def get_budget_alerts(
    current_user: User = Depends(get_current_admin_user)
):
    """
    Get active budget alerts.
    """
    cost_tracker = get_cost_tracker()

    alerts = await cost_tracker.check_budget_alerts()

    return {
        "alerts": alerts,
        "count": len(alerts)
    }
```

---

### Phase 4: Frontend Dashboard (6 hours)

**Step 4.1: Create Cost Dashboard Component**

Create: `frontend/src/pages/Admin/CostDashboard.tsx`

```typescript
/**
 * Cost monitoring dashboard (admin only).
 */
import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  LineChart, Line, BarChart, Bar,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer
} from 'recharts';

interface DailyCost {
  date: string;
  costs: Record<string, number>;
}

export function CostDashboard() {
  const [selectedMonth, setSelectedMonth] = useState(new Date());

  // Fetch monthly costs
  const { data: monthlyData } = useQuery({
    queryKey: ['costs', 'monthly', selectedMonth],
    queryFn: async () => {
      const year = selectedMonth.getFullYear();
      const month = selectedMonth.getMonth() + 1;

      const response = await fetch(
        `/api/v1/costs/monthly?year=${year}&month=${month}`,
        { headers: { Authorization: `Bearer ${token}` } }
      );

      return response.json();
    }
  });

  // Fetch budget alerts
  const { data: alertsData } = useQuery({
    queryKey: ['costs', 'alerts'],
    queryFn: async () => {
      const response = await fetch('/api/v1/costs/alerts', {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.json();
    },
    refetchInterval: 60000  // Refresh every minute
  });

  // Transform data for charts
  const chartData = monthlyData?.daily_costs.map((day: DailyCost) => ({
    date: day.date.substring(5),  // Show MM-DD
    OpenAI: day.costs.openai || 0,
    MongoDB: day.costs.mongodb || 0,
    S3: day.costs.s3 || 0,
    Redis: day.costs.redis || 0,
    Total: day.costs.total || 0
  })) || [];

  return (
    <div className="cost-dashboard">
      <h1>Cost Monitoring Dashboard</h1>

      {/* Budget Alerts */}
      {alertsData && alertsData.count > 0 && (
        <div className="alerts">
          <h2>⚠️ Budget Alerts ({alertsData.count})</h2>
          {alertsData.alerts.map((alert: any, i: number) => (
            <div key={i} className="alert alert-warning">
              <strong>{alert.service}</strong>:
              R{alert.cost.toFixed(2)} exceeds daily threshold
              of R{alert.threshold.toFixed(2)}
              (by R{alert.exceeded_by.toFixed(2)})
            </div>
          ))}
        </div>
      )}

      {/* Monthly Summary */}
      {monthlyData && (
        <div className="monthly-summary">
          <h2>Monthly Total: R{monthlyData.monthly_total.total.toFixed(2)}</h2>
          <div className="cost-breakdown">
            <div>OpenAI: R{monthlyData.monthly_total.openai.toFixed(2)}</div>
            <div>MongoDB: R{monthlyData.monthly_total.mongodb.toFixed(2)}</div>
            <div>S3: R{monthlyData.monthly_total.s3.toFixed(2)}</div>
            <div>Redis: R{monthlyData.monthly_total.redis.toFixed(2)}</div>
          </div>
        </div>
      )}

      {/* Daily Cost Trend */}
      <div className="chart-container">
        <h3>Daily Cost Trend</h3>
        <ResponsiveContainer width="100%" height={400}>
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="date" />
            <YAxis label={{ value: 'Cost (ZAR)', angle: -90, position: 'insideLeft' }} />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="Total" stroke="#8884d8" strokeWidth={2} />
            <Line type="monotone" dataKey="OpenAI" stroke="#82ca9d" />
            <Line type="monotone" dataKey="MongoDB" stroke="#ffc658" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Cost by Service */}
      <div className="chart-container">
        <h3>Cost by Service (Stacked)</h3>
        <ResponsiveContainer width="100%" height={400}>
          <BarChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="date" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Bar dataKey="OpenAI" stackId="a" fill="#82ca9d" />
            <Bar dataKey="MongoDB" stackId="a" fill="#ffc658" />
            <Bar dataKey="S3" stackId="a" fill="#ff8042" />
            <Bar dataKey="Redis" stackId="a" fill="#8884d8" />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
```

---

## Verification Checklist

- [ ] Cost tracking service implemented
- [ ] OpenAI API costs tracked per request
- [ ] Storage costs tracked daily (S3, MongoDB, Redis)
- [ ] Cost dashboard API endpoints created
- [ ] Frontend cost dashboard implemented
- [ ] Budget alerts configured
- [ ] Cost per user tracking working
- [ ] Monthly cost reports generated
- [ ] Prometheus metrics exported
- [ ] Historical cost data retained (90+ days)

---

## Success Criteria

1. ✅ Real-time cost tracking for all services
2. ✅ Daily budget alerts when thresholds exceeded
3. ✅ Cost per user visible (top 10 users)
4. ✅ Monthly cost reports automated
5. ✅ Dashboard accessible to admins
6. ✅ Cost data retained for 1 year
7. ✅ Accuracy within 5% of actual bills

**Estimated Total Time:** 2 days (1 backend + 1 frontend engineer)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
