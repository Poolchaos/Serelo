# Implementation Plan: A/B Testing for AI Prompts

**Gap ID:** GAP-PG03
**Priority:** HIGH (Quality & Continuous Improvement)
**Category:** Post Generator & AI
**Estimated Effort:** 2 days
**Dependencies:** None

---

## Overview

**Problem:** Prompt versions exist (`v1_0` directory structure), but no A/B testing framework to:
- Compare prompt variants scientifically
- Measure quality improvements
- Roll out changes confidently
- Optimize generation costs
- Improve user satisfaction

**Risk Level:** HIGH
- **Quality Stagnation:** No data-driven prompt improvement
- **Cost Inefficiency:** Can't test cheaper prompts for same quality
- **User Experience:** Can't validate if changes actually help users
- **Technical Debt:** Prompt changes made blindly without validation

**Current State:**
```
/backend/app/prompts/v1_0/
  - outline.jinja2
  - expand_section.jinja2
  - ...

# No testing framework, no metrics, no rollout strategy
```

**Target State:**
```
/backend/app/prompts/
  - v1_0/  (90% traffic, baseline)
  - v1_1/  (10% traffic, test variant)

Metrics Dashboard:
  v1_0: 85% success, $0.05/post, 4.2★ rating
  v1_1: 92% success, $0.04/post, 4.5★ rating

Decision: Promote v1_1 to 100% (statistically significant improvement)
```

---

## A/B Testing Strategy

### Experiment Types

| Experiment Type | Goal | Example | Success Metric |
|----------------|------|---------|----------------|
| **Quality** | Improve output quality | Better structure, clarity | User satisfaction ↑ |
| **Cost** | Reduce API costs | Shorter prompts, cheaper model | Cost per post ↓ |
| **Speed** | Reduce latency | Parallel generation | Time to generate ↓ |
| **Reliability** | Reduce errors | Better error handling | Success rate ↑ |
| **Creativity** | More engaging content | Higher temperature | Engagement ↑ |

### Traffic Allocation

```
Default: 90% control (v1_0) / 10% variant (v1_1)
Confidence threshold: 95% statistical significance
Minimum sample size: 100 posts per variant
Rollout stages: 10% → 50% → 100%
```

---

## Implementation Plan

### Phase 1: Create Experiment Framework (Day 1, 6 hours)

**Step 1.1: Define Experiment Configuration**

Create: `backend/app/experiments/config.py`

```python
"""
A/B testing configuration for AI prompts.
"""
from dataclasses import dataclass
from typing import Dict, Optional
from enum import Enum
import random


class ExperimentStatus(str, Enum):
    """Experiment status."""
    DRAFT = "draft"           # Not yet running
    RUNNING = "running"       # Actively testing
    PAUSED = "paused"        # Temporarily stopped
    COMPLETED = "completed"   # Winner promoted
    ABANDONED = "abandoned"   # Cancelled without winner


@dataclass
class Variant:
    """Experiment variant configuration."""
    name: str
    prompt_version: str       # e.g., "v1_0", "v1_1"
    traffic_percent: float    # 0.0 to 1.0
    description: str


@dataclass
class Experiment:
    """A/B test experiment."""
    id: str
    name: str
    description: str
    variants: Dict[str, Variant]
    status: ExperimentStatus
    min_sample_size: int = 100
    confidence_threshold: float = 0.95


# Active experiments
ACTIVE_EXPERIMENTS = {
    "outline_prompt": Experiment(
        id="exp-001",
        name="Outline Prompt Optimization",
        description="Test improved outline structure with more explicit instructions",
        variants={
            "control": Variant(
                name="control",
                prompt_version="v1_0",
                traffic_percent=0.9,
                description="Baseline prompt (current production)"
            ),
            "variant_a": Variant(
                name="variant_a",
                prompt_version="v1_1",
                traffic_percent=0.1,
                description="Improved structure with explicit numbering"
            )
        },
        status=ExperimentStatus.RUNNING,
        min_sample_size=100
    ),

    "expansion_prompt": Experiment(
        id="exp-002",
        name="Section Expansion Prompt",
        description="Test shorter prompt with same quality (cost reduction)",
        variants={
            "control": Variant(
                name="control",
                prompt_version="v1_0",
                traffic_percent=0.8,
                description="Baseline expansion prompt"
            ),
            "variant_b": Variant(
                name="variant_b",
                prompt_version="v1_1",
                traffic_percent=0.2,
                description="Shorter prompt, 30% token reduction"
            )
        },
        status=ExperimentStatus.RUNNING,
        min_sample_size=150
    )
}


def get_experiment(experiment_name: str) -> Optional[Experiment]:
    """Get experiment configuration."""
    return ACTIVE_EXPERIMENTS.get(experiment_name)


def assign_variant(experiment_name: str, user_id: str) -> Variant:
    """
    Assign user to experiment variant.

    Uses consistent hashing to ensure same user always gets same variant.
    """
    experiment = get_experiment(experiment_name)

    if not experiment or experiment.status != ExperimentStatus.RUNNING:
        # Return control variant if experiment not active
        return list(experiment.variants.values())[0] if experiment else None

    # Consistent hashing: Same user always gets same variant
    import hashlib
    hash_input = f"{experiment_name}:{user_id}"
    hash_value = int(hashlib.md5(hash_input.encode()).hexdigest(), 16)

    # Convert hash to 0-1 range
    normalized = (hash_value % 10000) / 10000.0

    # Assign based on traffic allocation
    cumulative = 0.0
    for variant in experiment.variants.values():
        cumulative += variant.traffic_percent
        if normalized < cumulative:
            return variant

    # Fallback to first variant
    return list(experiment.variants.values())[0]
```

**Step 1.2: Create Metrics Tracking**

Create: `backend/app/experiments/metrics.py`

```python
"""
Experiment metrics tracking and analysis.
"""
from datetime import datetime
from typing import Dict, List, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel
import scipy.stats as stats


class ExperimentMetrics(BaseModel):
    """Metrics for a specific variant."""
    variant_name: str
    sample_size: int
    success_rate: float          # Posts that don't need NEEDS_INPUT
    avg_generation_cost: float   # USD per post
    avg_generation_time: float   # Seconds
    avg_user_rating: float       # 1-5 stars (if user rates)
    avg_tokens_used: int


class ExperimentResult(BaseModel):
    """Results of experiment analysis."""
    experiment_id: str
    control_metrics: ExperimentMetrics
    variant_metrics: ExperimentMetrics
    is_significant: bool
    p_value: float
    winner: Optional[str]  # "control" or variant name
    recommendation: str


class ExperimentTracker:
    """Track and analyze experiment metrics."""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.events = db.experiment_events

    async def track_generation(
        self,
        experiment_name: str,
        variant_name: str,
        user_id: str,
        post_id: str,
        success: bool,
        cost: float,
        duration: float,
        tokens: int,
        user_rating: Optional[float] = None
    ):
        """Track a generation event."""
        event = {
            "experiment_name": experiment_name,
            "variant_name": variant_name,
            "user_id": user_id,
            "post_id": post_id,
            "timestamp": datetime.utcnow(),
            "success": success,
            "cost": cost,
            "duration_seconds": duration,
            "tokens_used": tokens,
            "user_rating": user_rating
        }

        await self.events.insert_one(event)

    async def get_variant_metrics(
        self,
        experiment_name: str,
        variant_name: str
    ) -> ExperimentMetrics:
        """Calculate metrics for a variant."""

        pipeline = [
            {
                "$match": {
                    "experiment_name": experiment_name,
                    "variant_name": variant_name
                }
            },
            {
                "$group": {
                    "_id": None,
                    "sample_size": {"$sum": 1},
                    "success_count": {
                        "$sum": {"$cond": ["$success", 1, 0]}
                    },
                    "total_cost": {"$sum": "$cost"},
                    "total_duration": {"$sum": "$duration_seconds"},
                    "total_tokens": {"$sum": "$tokens_used"},
                    "avg_rating": {"$avg": "$user_rating"}
                }
            }
        ]

        results = await self.events.aggregate(pipeline).to_list(1)

        if not results:
            return ExperimentMetrics(
                variant_name=variant_name,
                sample_size=0,
                success_rate=0.0,
                avg_generation_cost=0.0,
                avg_generation_time=0.0,
                avg_user_rating=0.0,
                avg_tokens_used=0
            )

        data = results[0]
        sample_size = data["sample_size"]

        return ExperimentMetrics(
            variant_name=variant_name,
            sample_size=sample_size,
            success_rate=data["success_count"] / sample_size if sample_size > 0 else 0.0,
            avg_generation_cost=data["total_cost"] / sample_size if sample_size > 0 else 0.0,
            avg_generation_time=data["total_duration"] / sample_size if sample_size > 0 else 0.0,
            avg_user_rating=data["avg_rating"] or 0.0,
            avg_tokens_used=int(data["total_tokens"] / sample_size) if sample_size > 0 else 0
        )

    async def analyze_experiment(
        self,
        experiment_name: str
    ) -> ExperimentResult:
        """
        Analyze experiment results with statistical significance testing.

        Uses two-proportion z-test for success rates.
        """
        from app.experiments.config import get_experiment

        experiment = get_experiment(experiment_name)
        if not experiment:
            raise ValueError(f"Experiment not found: {experiment_name}")

        # Get metrics for all variants
        variants = list(experiment.variants.keys())
        control_name = variants[0]  # First variant is control

        control_metrics = await self.get_variant_metrics(experiment_name, control_name)

        # Analyze each variant against control
        best_variant = None
        best_p_value = 1.0

        for variant_name in variants[1:]:
            variant_metrics = await self.get_variant_metrics(experiment_name, variant_name)

            # Check minimum sample size
            if (control_metrics.sample_size < experiment.min_sample_size or
                variant_metrics.sample_size < experiment.min_sample_size):
                continue

            # Two-proportion z-test
            p_value = self._calculate_significance(
                control_metrics.sample_size,
                control_metrics.success_rate,
                variant_metrics.sample_size,
                variant_metrics.success_rate
            )

            if p_value < best_p_value:
                best_p_value = p_value
                best_variant = (variant_name, variant_metrics)

        is_significant = best_p_value < (1 - experiment.confidence_threshold)

        # Determine winner
        winner = None
        recommendation = ""

        if not best_variant:
            recommendation = f"Insufficient data. Need {experiment.min_sample_size} samples per variant."
        elif not is_significant:
            recommendation = f"No significant difference (p={best_p_value:.4f}). Continue test or abort."
        else:
            variant_name, variant_metrics = best_variant

            # Check if variant is better
            if variant_metrics.success_rate > control_metrics.success_rate:
                winner = variant_name
                improvement = (
                    (variant_metrics.success_rate - control_metrics.success_rate) /
                    control_metrics.success_rate * 100
                )
                recommendation = (
                    f"Winner: {variant_name} "
                    f"({improvement:.1f}% improvement, p={best_p_value:.4f}). "
                    f"Promote to 100% traffic."
                )
            else:
                winner = control_name
                recommendation = f"Control is better. Abandon variant."

        return ExperimentResult(
            experiment_id=experiment.id,
            control_metrics=control_metrics,
            variant_metrics=best_variant[1] if best_variant else None,
            is_significant=is_significant,
            p_value=best_p_value,
            winner=winner,
            recommendation=recommendation
        )

    def _calculate_significance(
        self,
        n1: int,
        p1: float,
        n2: int,
        p2: float
    ) -> float:
        """
        Calculate p-value using two-proportion z-test.

        Tests if p2 (variant) is significantly different from p1 (control).
        """
        if n1 == 0 or n2 == 0:
            return 1.0

        # Pooled proportion
        p_pool = (n1 * p1 + n2 * p2) / (n1 + n2)

        # Standard error
        se = (p_pool * (1 - p_pool) * (1/n1 + 1/n2)) ** 0.5

        # Z-score
        z = (p2 - p1) / se if se > 0 else 0

        # Two-tailed p-value
        p_value = 2 * (1 - stats.norm.cdf(abs(z)))

        return p_value


# Global instance
experiment_tracker = None  # Initialized with DB in startup
```

---

### Phase 2: Integration with Post Generation (Day 1, 6 hours)

**Step 2.1: Update Post Generation to Use Experiments**

Update: `backend/app/tasks/generation.py`

```python
from app.experiments.config import assign_variant, get_experiment
from app.experiments.metrics import experiment_tracker
import time


async def generate_post_outline(
    topic: str,
    user_id: str,
    config: GenerationConfig
) -> OutlineResult:
    """Generate post outline with A/B testing."""

    # Assign variant
    experiment_name = "outline_prompt"
    variant = assign_variant(experiment_name, user_id)

    # Load prompt from variant's version directory
    prompt_path = f"app/prompts/{variant.prompt_version}/outline.jinja2"
    template = env.get_template(prompt_path)

    # Track generation start
    start_time = time.time()

    # Generate outline
    try:
        response = await llm.generate(
            messages=[{
                "role": "user",
                "content": template.render(topic=topic, config=config)
            }],
            temperature=config.temperature
        )

        duration = time.time() - start_time

        # Parse result
        outline = parse_outline(response.content)

        # Track success
        await experiment_tracker.track_generation(
            experiment_name=experiment_name,
            variant_name=variant.name,
            user_id=user_id,
            post_id=outline.id,
            success=True,
            cost=calculate_cost(response.usage),
            duration=duration,
            tokens=response.usage.total_tokens
        )

        return outline

    except Exception as e:
        duration = time.time() - start_time

        # Track failure
        await experiment_tracker.track_generation(
            experiment_name=experiment_name,
            variant_name=variant.name,
            user_id=user_id,
            post_id="",
            success=False,
            cost=0.0,
            duration=duration,
            tokens=0
        )

        raise e
```

---

### Phase 3: Create Experiment Dashboard (Day 2, 8 hours)

**Step 3.1: Create Experiments API**

Create: `backend/app/api/v1/admin/experiments.py`

```python
"""
Admin API for experiment management and analysis.
"""
from fastapi import APIRouter, Depends
from typing import List

from app.experiments.config import ACTIVE_EXPERIMENTS, Experiment
from app.experiments.metrics import experiment_tracker, ExperimentResult
from app.api.deps import get_current_admin_user

router = APIRouter()


@router.get("/", response_model=List[Experiment])
async def list_experiments(
    current_admin = Depends(get_current_admin_user)
):
    """List all experiments."""
    return list(ACTIVE_EXPERIMENTS.values())


@router.get("/{experiment_name}/results", response_model=ExperimentResult)
async def get_experiment_results(
    experiment_name: str,
    current_admin = Depends(get_current_admin_user)
):
    """Get experiment analysis results."""
    result = await experiment_tracker.analyze_experiment(experiment_name)
    return result


@router.post("/{experiment_name}/promote")
async def promote_variant(
    experiment_name: str,
    variant_name: str,
    current_admin = Depends(get_current_admin_user)
):
    """
    Promote winning variant to 100% traffic.

    This updates the experiment config and marks experiment as completed.
    """
    experiment = ACTIVE_EXPERIMENTS.get(experiment_name)
    if not experiment:
        raise HTTPException(404, "Experiment not found")

    # Update traffic allocation
    for variant in experiment.variants.values():
        variant.traffic_percent = 1.0 if variant.name == variant_name else 0.0

    experiment.status = ExperimentStatus.COMPLETED

    return {"status": "success", "winner": variant_name}
```

**Step 3.2: Create Experiment Dashboard UI**

Create: `frontend/src/pages/admin/Experiments.tsx`

```tsx
/**
 * Experiment Dashboard for A/B testing AI prompts.
 */
import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';

export function Experiments() {
  const { data: experiments } = useQuery({
    queryKey: ['experiments'],
    queryFn: async () => {
      const response = await api.get('/admin/experiments');
      return response.data;
    }
  });

  return (
    <div className="container mx-auto p-6">
      <h1 className="text-3xl font-bold mb-6">A/B Experiments</h1>

      <div className="grid gap-6">
        {experiments?.map((exp) => (
          <ExperimentCard key={exp.id} experiment={exp} />
        ))}
      </div>
    </div>
  );
}

function ExperimentCard({ experiment }) {
  const { data: results } = useQuery({
    queryKey: ['experiment-results', experiment.name],
    queryFn: async () => {
      const response = await api.get(
        `/admin/experiments/${experiment.name}/results`
      );
      return response.data;
    },
    refetchInterval: 60000 // Refresh every minute
  });

  const getComparisonIcon = (control, variant, metric) => {
    const improvement = ((variant - control) / control) * 100;

    if (Math.abs(improvement) < 2) return <Minus className="w-4 h-4" />;
    return improvement > 0 ?
      <TrendingUp className="w-4 h-4 text-green-600" /> :
      <TrendingDown className="w-4 h-4 text-red-600" />;
  };

  return (
    <Card>
      <CardHeader>
        <div className="flex justify-between items-start">
          <div>
            <CardTitle>{experiment.name}</CardTitle>
            <p className="text-sm text-muted-foreground">
              {experiment.description}
            </p>
          </div>
          <Badge>{experiment.status}</Badge>
        </div>
      </CardHeader>

      <CardContent>
        {results && (
          <div className="space-y-6">
            {/* Metrics Comparison */}
            <div className="grid grid-cols-3 gap-4">
              <MetricCard
                label="Success Rate"
                control={results.control_metrics.success_rate}
                variant={results.variant_metrics?.success_rate}
                format={(v) => `${(v * 100).toFixed(1)}%`}
              />
              <MetricCard
                label="Avg Cost"
                control={results.control_metrics.avg_generation_cost}
                variant={results.variant_metrics?.avg_generation_cost}
                format={(v) => `$${v.toFixed(4)}`}
              />
              <MetricCard
                label="Sample Size"
                control={results.control_metrics.sample_size}
                variant={results.variant_metrics?.sample_size}
                format={(v) => v.toString()}
              />
            </div>

            {/* Statistical Significance */}
            <div className="p-4 bg-muted rounded-lg">
              <div className="flex justify-between items-center mb-2">
                <span className="font-semibold">Statistical Significance:</span>
                <Badge variant={results.is_significant ? "success" : "warning"}>
                  p = {results.p_value.toFixed(4)}
                </Badge>
              </div>
              <Progress value={results.is_significant ? 100 : 50} />
              <p className="text-sm mt-2">{results.recommendation}</p>
            </div>

            {/* Action Buttons */}
            {results.is_significant && results.winner && (
              <Button onClick={() => promoteVariant(experiment.name, results.winner)}>
                Promote {results.winner} to 100%
              </Button>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
```

---

## Verification Checklist

- [ ] Experiment configuration system created
- [ ] Variant assignment with consistent hashing
- [ ] Metrics tracking implemented
- [ ] Statistical significance testing (z-test)
- [ ] Integration with post generation
- [ ] Experiments API created
- [ ] Dashboard UI created
- [ ] Tested with sample experiment
- [ ] Verified traffic allocation works
- [ ] Verified metrics are tracked correctly
- [ ] Tested promotion of winning variant
- [ ] Documentation updated

---

## Success Criteria

1. ✅ Multiple experiments can run simultaneously
2. ✅ Traffic allocation works as configured
3. ✅ Same user always gets same variant (consistent hashing)
4. ✅ Metrics tracked for all generations
5. ✅ Statistical significance calculated correctly
6. ✅ Dashboard shows real-time experiment status
7. ✅ Winners can be promoted to 100%
8. ✅ Minimum 100 samples per variant before analysis
9. ✅ 95% confidence threshold enforced
10. ✅ Experiment results reproducible

**Estimated Total Time:** 2 days (1 backend engineer + 0.5 frontend engineer)

---

## Related Gaps

- **GAP-PG01:** Prompt injection security (test security improvements)
- **GAP-PG02:** Human review workflow (test review impact on quality)
- **GAP-O01:** Monitoring (track experiment metrics)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
