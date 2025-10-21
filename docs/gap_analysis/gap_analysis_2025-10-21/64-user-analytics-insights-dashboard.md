# Implementation Plan 64: User Analytics & Insights Dashboard

**Target Gap:** Product Analytics Enhancement
**Priority:** LOW - Analytics
**Estimated Effort:** 1 week
**Owner:** Backend + Frontend team

## Overview

Build comprehensive analytics dashboard showing user behavior, content generation patterns, quota usage, and system health metrics.

## Objectives

1. Track key user metrics (DAU, WAU, MAU)
2. Content generation analytics
3. Quota usage trends
4. Revenue metrics (subscriptions, costs)
5. System performance metrics
6. Export reports

## Implementation

### Phase 1: Event Tracking Infrastructure

**File:** `backend/app/services/analytics.py`

```python
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

class AnalyticsService:
    """Track and aggregate user analytics."""

    @staticmethod
    async def track_event(
        user_id: str,
        event_type: str,
        properties: Dict[str, Any] = None
    ):
        """Track user event."""
        event = {
            "user_id": user_id,
            "event_type": event_type,
            "properties": properties or {},
            "timestamp": datetime.utcnow(),
            "date": datetime.utcnow().date().isoformat()
        }

        await db.analytics_events.insert_one(event)

    @staticmethod
    async def get_active_users(days: int = 30) -> Dict[str, int]:
        """Get DAU, WAU, MAU."""
        now = datetime.utcnow()

        # Daily Active Users (last 24h)
        dau = await db.analytics_events.distinct("user_id", {
            "timestamp": {"$gte": now - timedelta(days=1)}
        })

        # Weekly Active Users (last 7 days)
        wau = await db.analytics_events.distinct("user_id", {
            "timestamp": {"$gte": now - timedelta(days=7)}
        })

        # Monthly Active Users (last 30 days)
        mau = await db.analytics_events.distinct("user_id", {
            "timestamp": {"$gte": now - timedelta(days=30)}
        })

        return {
            "dau": len(dau),
            "wau": len(wau),
            "mau": len(mau),
            "dau_wau_ratio": len(dau) / len(wau) if wau else 0,
            "wau_mau_ratio": len(wau) / len(mau) if mau else 0
        }

    @staticmethod
    async def get_generation_stats(days: int = 30) -> Dict[str, Any]:
        """Content generation statistics."""
        start_date = datetime.utcnow() - timedelta(days=days)

        pipeline = [
            {"$match": {"createdAt": {"$gte": start_date}}},
            {"$group": {
                "_id": "$status",
                "count": {"$sum": 1},
                "avg_tokens": {"$avg": "$aiProvider.totalTokens"},
                "total_cost": {"$sum": "$aiProvider.estimatedCostUsd"}
            }}
        ]

        results = await db.jobs.aggregate(pipeline).to_list(100)

        total_jobs = sum(r["count"] for r in results)
        successful = next((r["count"] for r in results if r["_id"] == "completed"), 0)
        failed = next((r["count"] for r in results if r["_id"] == "failed"), 0)

        return {
            "total_generations": total_jobs,
            "successful": successful,
            "failed": failed,
            "success_rate": successful / total_jobs if total_jobs > 0 else 0,
            "avg_tokens_per_generation": sum(r.get("avg_tokens", 0) for r in results) / len(results) if results else 0,
            "total_cost": sum(r.get("total_cost", 0) for r in results)
        }

    @staticmethod
    async def get_quota_usage(days: int = 30) -> Dict[str, Any]:
        """Quota usage by tier."""
        start_date = datetime.utcnow() - timedelta(days=days)

        pipeline = [
            {"$match": {"createdAt": {"$gte": start_date}}},
            {"$lookup": {
                "from": "users",
                "localField": "userId",
                "foreignField": "_id",
                "as": "user"
            }},
            {"$unwind": "$user"},
            {"$group": {
                "_id": "$user.subscription.tier",
                "total_posts": {"$sum": 1},
                "unique_users": {"$addToSet": "$userId"}
            }}
        ]

        results = await db.jobs.aggregate(pipeline).to_list(100)

        return {
            tier: {
                "total_posts": r["total_posts"],
                "unique_users": len(r["unique_users"]),
                "avg_posts_per_user": r["total_posts"] / len(r["unique_users"])
            }
            for r in results
            for tier in [r["_id"]]
        }

    @staticmethod
    async def get_revenue_metrics(days: int = 30) -> Dict[str, Any]:
        """Revenue and subscription metrics."""
        start_date = datetime.utcnow() - timedelta(days=days)

        # MRR (Monthly Recurring Revenue)
        active_subs = await db.users.count_documents({
            "subscription.status": "active",
            "subscription.tier": {"$in": ["pro", "business"]}
        })

        mrr_breakdown = await db.users.aggregate([
            {"$match": {"subscription.status": "active"}},
            {"$group": {
                "_id": "$subscription.tier",
                "count": {"$sum": 1},
                "total_revenue": {"$sum": "$subscription.amount"}
            }}
        ]).to_list(10)

        total_mrr = sum(r["total_revenue"] for r in mrr_breakdown)

        # Churn rate
        churned = await db.users.count_documents({
            "subscription.canceledAt": {"$gte": start_date}
        })

        churn_rate = churned / active_subs if active_subs > 0 else 0

        return {
            "mrr": total_mrr,
            "active_subscriptions": active_subs,
            "churn_rate": churn_rate,
            "breakdown": mrr_breakdown
        }
```

### Phase 2: Admin Dashboard Endpoints

**File:** `backend/app/routers/admin.py`

```python
@router.get("/analytics/overview")
async def get_analytics_overview(
    days: int = 30,
    current_user: User = Depends(require_admin)
):
    """Get comprehensive analytics overview."""

    active_users = await AnalyticsService.get_active_users(days)
    generation_stats = await AnalyticsService.get_generation_stats(days)
    quota_usage = await AnalyticsService.get_quota_usage(days)
    revenue = await AnalyticsService.get_revenue_metrics(days)

    return {
        "period_days": days,
        "active_users": active_users,
        "generation_stats": generation_stats,
        "quota_usage": quota_usage,
        "revenue": revenue,
        "generated_at": datetime.utcnow()
    }

@router.get("/analytics/time-series")
async def get_time_series(
    metric: str,  # "dau", "generations", "revenue"
    days: int = 30,
    current_user: User = Depends(require_admin)
):
    """Get time-series data for charting."""
    start_date = datetime.utcnow() - timedelta(days=days)

    if metric == "dau":
        pipeline = [
            {"$match": {"timestamp": {"$gte": start_date}}},
            {"$group": {
                "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$timestamp"}},
                "unique_users": {"$addToSet": "$user_id"}
            }},
            {"$project": {
                "date": "$_id",
                "count": {"$size": "$unique_users"}
            }},
            {"$sort": {"date": 1}}
        ]

        results = await db.analytics_events.aggregate(pipeline).to_list(1000)

    elif metric == "generations":
        pipeline = [
            {"$match": {"createdAt": {"$gte": start_date}}},
            {"$group": {
                "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$createdAt"}},
                "count": {"$sum": 1}
            }},
            {"$project": {
                "date": "$_id",
                "count": "$count"
            }},
            {"$sort": {"date": 1}}
        ]

        results = await db.jobs.aggregate(pipeline).to_list(1000)

    return {"metric": metric, "data": results}

@router.get("/analytics/export")
async def export_analytics(
    format: str = "csv",  # "csv" or "json"
    days: int = 30,
    current_user: User = Depends(require_admin)
):
    """Export analytics data."""
    overview = await get_analytics_overview(days, current_user)

    if format == "json":
        return JSONResponse(content=overview)

    elif format == "csv":
        import csv
        from io import StringIO

        output = StringIO()
        writer = csv.writer(output)

        # Write headers and data
        writer.writerow(["Metric", "Value"])
        writer.writerow(["DAU", overview["active_users"]["dau"]])
        writer.writerow(["WAU", overview["active_users"]["wau"]])
        writer.writerow(["MAU", overview["active_users"]["mau"]])
        writer.writerow(["MRR", overview["revenue"]["mrr"]])
        writer.writerow(["Total Generations", overview["generation_stats"]["total_generations"]])
        writer.writerow(["Success Rate", overview["generation_stats"]["success_rate"]])

        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=analytics_{datetime.now().date()}.csv"}
        )
```

### Phase 3: Frontend Dashboard

**File:** `frontend/src/pages/AdminAnalytics.tsx`

```tsx
import { Card, CardContent, Grid, Typography, Box } from '@mui/material';
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';
import { TrendingUp, People, AttachMoney, Assessment } from '@mui/icons-material';

export function AdminAnalytics() {
  const [days, setDays] = useState(30);

  const { data: overview } = useQuery({
    queryKey: ['analytics', 'overview', days],
    queryFn: () => api.get(`/admin/analytics/overview?days=${days}`),
    refetchInterval: 60000, // Refresh every minute
  });

  const { data: dauTimeSeries } = useQuery({
    queryKey: ['analytics', 'dau', days],
    queryFn: () => api.get(`/admin/analytics/time-series?metric=dau&days=${days}`),
  });

  return (
    <Box p={3}>
      <Typography variant="h4" gutterBottom>Analytics Dashboard</Typography>

      {/* Key Metrics */}
      <Grid container spacing={3}>
        <Grid item xs={12} md={3}>
          <MetricCard
            title="Daily Active Users"
            value={overview?.active_users.dau}
            icon={<People />}
            color="primary"
          />
        </Grid>

        <Grid item xs={12} md={3}>
          <MetricCard
            title="Monthly Recurring Revenue"
            value={`$${overview?.revenue.mrr.toFixed(2)}`}
            icon={<AttachMoney />}
            color="success"
          />
        </Grid>

        <Grid item xs={12} md={3}>
          <MetricCard
            title="Total Generations"
            value={overview?.generation_stats.total_generations}
            icon={<Assessment />}
            color="info"
          />
        </Grid>

        <Grid item xs={12} md={3}>
          <MetricCard
            title="Success Rate"
            value={`${(overview?.generation_stats.success_rate * 100).toFixed(1)}%`}
            icon={<TrendingUp />}
            color="warning"
          />
        </Grid>
      </Grid>

      {/* Time Series Charts */}
      <Grid container spacing={3} mt={2}>
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>Daily Active Users (Last 30 Days)</Typography>
              <LineChart width={500} height={300} data={dauTimeSeries?.data}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="count" stroke="#8884d8" />
              </LineChart>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>Quota Usage by Tier</Typography>
              <BarChart width={500} height={300} data={Object.entries(overview?.quota_usage || {}).map(([tier, data]) => ({
                tier,
                posts: data.total_posts,
              }))}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="tier" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Bar dataKey="posts" fill="#82ca9d" />
              </BarChart>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Revenue Breakdown */}
      <Card sx={{ mt: 3 }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>Revenue Breakdown</Typography>
          <Grid container spacing={2}>
            {overview?.revenue.breakdown.map((item: any) => (
              <Grid item xs={4} key={item._id}>
                <Typography variant="body2">
                  {item._id}: ${item.total_revenue} ({item.count} subs)
                </Typography>
              </Grid>
            ))}
          </Grid>
        </CardContent>
      </Card>

      {/* Export Button */}
      <Box mt={3}>
        <Button
          variant="contained"
          onClick={() => window.open(`/admin/analytics/export?format=csv&days=${days}`, '_blank')}
        >
          Export CSV
        </Button>
      </Box>
    </Box>
  );
}

function MetricCard({ title, value, icon, color }) {
  return (
    <Card>
      <CardContent>
        <Box display="flex" justifyContent="space-between" alignItems="center">
          <Box>
            <Typography variant="caption" color="text.secondary">{title}</Typography>
            <Typography variant="h4">{value || '—'}</Typography>
          </Box>
          <Box sx={{ color: `${color}.main` }}>{icon}</Box>
        </Box>
      </CardContent>
    </Card>
  );
}
```

### Phase 4: Event Tracking Integration

**Track events throughout the app:**

```python
# On user login
await AnalyticsService.track_event(
    user_id=user.id,
    event_type="user_login",
    properties={"method": "oauth"}
)

# On post generation
await AnalyticsService.track_event(
    user_id=user.id,
    event_type="post_generated",
    properties={
        "target_length": config.target_length,
        "model": "gpt-4o",
        "tokens": job.ai_provider.total_tokens
    }
)

# On subscription
await AnalyticsService.track_event(
    user_id=user.id,
    event_type="subscription_created",
    properties={"tier": "pro", "amount": 29.00}
)
```

### Phase 5: User-Facing Analytics

**Personal analytics for each user:**

```python
@router.get("/me/analytics")
async def get_user_analytics(current_user: User = Depends(get_current_user)):
    """Get personal analytics for logged-in user."""

    # Posts generated
    total_posts = await db.posts.count_documents({"userId": current_user.id})

    # Quota usage this month
    start_of_month = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0)
    posts_this_month = await db.posts.count_documents({
        "userId": current_user.id,
        "createdAt": {"$gte": start_of_month}
    })

    # Most generated categories
    categories = await db.posts.aggregate([
        {"$match": {"userId": current_user.id}},
        {"$group": {"_id": "$category", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 5}
    ]).to_list(5)

    return {
        "total_posts": total_posts,
        "posts_this_month": posts_this_month,
        "quota_remaining": current_user.quota.posts_remaining,
        "top_categories": categories
    }
```

## Testing

### Validation Checklist

- [ ] Events tracked correctly
- [ ] DAU/WAU/MAU calculated accurately
- [ ] Revenue metrics match subscriptions
- [ ] Charts render correctly
- [ ] Export functionality works

## Rollout

**Days 1-2:** Backend analytics service
**Days 3-4:** Admin endpoints + aggregations
**Day 5:** Frontend dashboard components

## Success Criteria

- ✅ Real-time analytics dashboard
- ✅ Accurate DAU/WAU/MAU metrics
- ✅ Revenue tracking operational
- ✅ User analytics available
- ✅ Export reports functional

## Dependencies

- MongoDB aggregation pipeline
- Recharts (frontend charting library)

## Future Enhancements

1. Cohort analysis
2. Funnel analytics
3. A/B test results integration
4. Predictive analytics (churn prediction)
5. Custom report builder
6. Real-time dashboard with WebSockets
