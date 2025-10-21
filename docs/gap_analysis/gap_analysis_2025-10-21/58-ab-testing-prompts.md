# Implementation Plan 58: A/B Testing for Prompts

**Target Gap:** GAP-PG03
**Priority:** HIGH - Post Generator
**Estimated Effort:** 2 weeks
**Owner:** Backend + Data team

## Overview

Implement A/B testing framework to compare prompt versions, measure quality metrics, and systematically improve generation quality.

## Objectives

1. Create experiment configuration system
2. Randomly assign users to prompt variants
3. Track quality metrics per variant
4. Statistical significance testing
5. Auto-promote winning variants
6. Dashboard for experiment results

## Current State

**Problems:**
- ❌ Prompt versions exist (`v1_0`), but no testing framework
- ❌ No way to compare v1_0 vs v1_1 quality
- ❌ Prompt changes deployed without validation
- ❌ No data-driven optimization

**Existing Setup:**
- ✅ Prompt versioning structure: `backend/app/prompts/v1_0/`
- ✅ Job tracking in database
- ⚠️ No experiment tracking

## Implementation

### Phase 1: Experiment Configuration

**File:** `backend/app/models/experiment.py`

```python
from pydantic import BaseModel
from typing import Dict, Optional
from datetime import datetime

class PromptVariant(BaseModel):
    version: str  # "v1_0", "v1_1"
    traffic_percentage: float  # 0.0 to 1.0
    prompt_template: str
    description: str

class Experiment(BaseModel):
    id: str
    name: str  # "outline_prompt_improvement"
    prompt_type: str  # "outline", "draft", "seo"
    status: str  # "running", "paused", "completed"
    variants: List[PromptVariant]
    start_date: datetime
    end_date: Optional[datetime]
    sample_size: int  # Target jobs per variant
    metrics: Dict[str, float]  # "success_rate", "avg_user_rating", etc.

# Example experiment
OUTLINE_EXPERIMENT = Experiment(
    id="exp_001",
    name="Outline Length Optimization",
    prompt_type="outline",
    status="running",
    variants=[
        PromptVariant(
            version="v1_0",
            traffic_percentage=0.5,
            prompt_template="prompts/v1_0/outline.txt",
            description="Control: Original prompt"
        ),
        PromptVariant(
            version="v1_1",
            traffic_percentage=0.5,
            prompt_template="prompts/v1_1/outline.txt",
            description="Test: Emphasize brevity"
        )
    ],
    start_date=datetime.utcnow(),
    sample_size=100
)
```

**File:** `backend/app/core/experiments.py`

```python
import random
from typing import Dict, Optional

# Active experiments (later move to database)
ACTIVE_EXPERIMENTS: Dict[str, Experiment] = {
    "outline": OUTLINE_EXPERIMENT,
}

def assign_variant(user_id: str, experiment_name: str) -> str:
    """Assign user to a variant (consistent assignment)."""
    experiment = ACTIVE_EXPERIMENTS.get(experiment_name)

    if not experiment or experiment.status != "running":
        return "v1_0"  # Default to control

    # Deterministic assignment based on user_id
    # Same user always gets same variant
    hash_value = int(hashlib.md5(f"{user_id}:{experiment_name}".encode()).hexdigest(), 16)
    random.seed(hash_value)

    variants = experiment.variants
    weights = [v.traffic_percentage for v in variants]
    chosen = random.choices(variants, weights=weights)[0]

    return chosen.version

def record_experiment_assignment(
    job_id: str,
    user_id: str,
    experiment_name: str,
    variant: str
):
    """Record which variant a job used."""
    await db.experiment_assignments.insert_one({
        "job_id": job_id,
        "user_id": user_id,
        "experiment_name": experiment_name,
        "variant": variant,
        "assigned_at": datetime.utcnow()
    })
```

### Phase 2: Integrate with Content Generation

**File:** `backend/app/services/content_generator.py`

```python
async def generate_outline(
    project: Project,
    sources: List[Source],
    config: GenerationConfig,
    user_id: str
) -> str:
    # Determine variant for this user
    variant = assign_variant(user_id, "outline")

    # Load prompt template for variant
    prompt_template = load_prompt(f"prompts/{variant}/outline.txt")

    # Generate content
    result = await llm_provider.generate(prompt_template, sources, config)

    # Record assignment
    await record_experiment_assignment(
        job_id=job.id,
        user_id=user_id,
        experiment_name="outline",
        variant=variant
    )

    return result
```

### Phase 3: Track Quality Metrics

**File:** `backend/app/models/job.py`

```python
class Job(BaseModel):
    # ... existing fields

    # Experiment tracking
    experiment_name: Optional[str] = None
    experiment_variant: Optional[str] = None

    # Quality metrics
    user_rating: Optional[int] = None  # 1-5 stars
    user_feedback: Optional[str] = None
    regeneration_count: int = 0  # How many times user regenerated
    edit_distance: Optional[int] = None  # How much user edited output
    used_in_final_post: bool = False  # Did user publish with this?
```

**Endpoint:** `POST /jobs/{id}/rate`

```python
@router.post("/{job_id}/rate")
async def rate_job_output(
    job_id: str,
    rating: int,  # 1-5
    feedback: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    """User rates generated content quality."""
    job = await get_job(job_id)

    job.user_rating = rating
    job.user_feedback = feedback

    await db.jobs.update_one(
        {"_id": job_id},
        {"$set": {"user_rating": rating, "user_feedback": feedback}}
    )

    # Update experiment metrics
    if job.experiment_name and job.experiment_variant:
        await update_experiment_metrics(
            job.experiment_name,
            job.experiment_variant,
            rating
        )

    return {"status": "success"}
```

### Phase 4: Calculate Experiment Results

**File:** `backend/app/services/experiment_analyzer.py`

```python
from scipy import stats
import numpy as np

async def calculate_experiment_results(experiment_name: str) -> Dict:
    """Calculate metrics for all variants in experiment."""
    experiment = ACTIVE_EXPERIMENTS[experiment_name]
    results = {}

    for variant in experiment.variants:
        # Get all jobs for this variant
        jobs = await db.jobs.find({
            "experiment_name": experiment_name,
            "experiment_variant": variant.version,
            "status": "completed"
        }).to_list(10000)

        if len(jobs) < 10:
            continue  # Not enough data

        # Calculate metrics
        ratings = [j.user_rating for j in jobs if j.user_rating]
        regenerations = [j.regeneration_count for j in jobs]

        results[variant.version] = {
            "sample_size": len(jobs),
            "avg_rating": np.mean(ratings) if ratings else None,
            "rating_stdev": np.std(ratings) if ratings else None,
            "avg_regenerations": np.mean(regenerations),
            "success_rate": len([j for j in jobs if j.status == "completed"]) / len(jobs),
            "publish_rate": len([j for j in jobs if j.used_in_final_post]) / len(jobs)
        }

    # Statistical significance test
    if len(results) == 2:
        control = results.get("v1_0", {})
        treatment = results.get("v1_1", {})

        if control and treatment:
            # T-test on ratings
            control_jobs = await db.jobs.find({
                "experiment_name": experiment_name,
                "experiment_variant": "v1_0",
                "user_rating": {"$exists": True}
            }).to_list(10000)

            treatment_jobs = await db.jobs.find({
                "experiment_name": experiment_name,
                "experiment_variant": "v1_1",
                "user_rating": {"$exists": True}
            }).to_list(10000)

            control_ratings = [j["user_rating"] for j in control_jobs]
            treatment_ratings = [j["user_rating"] for j in treatment_jobs]

            t_stat, p_value = stats.ttest_ind(control_ratings, treatment_ratings)

            results["statistical_test"] = {
                "test": "t-test",
                "t_statistic": t_stat,
                "p_value": p_value,
                "significant": p_value < 0.05,
                "winner": "v1_1" if treatment["avg_rating"] > control["avg_rating"] and p_value < 0.05 else "v1_0"
            }

    return results
```

### Phase 5: Admin Dashboard

**Endpoint:** `GET /admin/experiments`

```python
@router.get("/admin/experiments")
async def list_experiments(current_user: User = Depends(require_admin)):
    """List all experiments with current results."""
    experiments = []

    for name, exp in ACTIVE_EXPERIMENTS.items():
        results = await calculate_experiment_results(name)

        experiments.append({
            "name": exp.name,
            "status": exp.status,
            "start_date": exp.start_date,
            "variants": exp.variants,
            "results": results
        })

    return experiments
```

**Frontend Component:**

```tsx
function ExperimentDashboard() {
  const { data: experiments } = useQuery({
    queryKey: ['experiments'],
    queryFn: () => api.get('/admin/experiments'),
  });

  return (
    <Box>
      <Typography variant="h4">A/B Test Experiments</Typography>

      {experiments?.map((exp) => (
        <Card key={exp.name}>
          <CardContent>
            <Typography variant="h6">{exp.name}</Typography>
            <Chip label={exp.status} color={exp.status === 'running' ? 'success' : 'default'} />

            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Variant</TableCell>
                  <TableCell>Sample Size</TableCell>
                  <TableCell>Avg Rating</TableCell>
                  <TableCell>Success Rate</TableCell>
                  <TableCell>Publish Rate</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {Object.entries(exp.results).map(([variant, metrics]) => (
                  <TableRow key={variant}>
                    <TableCell>{variant}</TableCell>
                    <TableCell>{metrics.sample_size}</TableCell>
                    <TableCell>{metrics.avg_rating?.toFixed(2)}</TableCell>
                    <TableCell>{(metrics.success_rate * 100).toFixed(1)}%</TableCell>
                    <TableCell>{(metrics.publish_rate * 100).toFixed(1)}%</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>

            {exp.results.statistical_test && (
              <Alert severity={exp.results.statistical_test.significant ? 'success' : 'info'}>
                {exp.results.statistical_test.significant
                  ? `✅ Significant result: ${exp.results.statistical_test.winner} wins (p=${exp.results.statistical_test.p_value.toFixed(4)})`
                  : `⏳ No significant difference yet (p=${exp.results.statistical_test.p_value.toFixed(4)})`}
              </Alert>
            )}
          </CardContent>
        </Card>
      ))}
    </Box>
  );
}
```

### Phase 6: Auto-Promote Winner

```python
@celery_app.task
def check_experiment_completion():
    """Daily task to check if experiments should conclude."""
    for name, exp in ACTIVE_EXPERIMENTS.items():
        if exp.status != "running":
            continue

        results = await calculate_experiment_results(name)

        # Check if we have enough samples
        total_samples = sum(r.get("sample_size", 0) for r in results.values())
        if total_samples < exp.sample_size:
            continue

        # Check for statistical significance
        if "statistical_test" in results and results["statistical_test"]["significant"]:
            winner = results["statistical_test"]["winner"]

            # Promote winner to 100% traffic
            exp.status = "completed"
            exp.end_date = datetime.utcnow()

            logger.info(f"Experiment {name} complete. Winner: {winner}")

            # Notify team
            await send_slack_notification(
                f"🎉 Experiment '{exp.name}' complete!\n"
                f"Winner: {winner}\n"
                f"Results: {results}"
            )
```

## Testing

### Manual Tests

1. **Create experiment:** Add v1_1 variant with different prompt
2. **Generate content:** Half of users see v1_0, half see v1_1
3. **Rate content:** Users rate outputs 1-5 stars
4. **View dashboard:** See metrics per variant
5. **Wait for significance:** Once p < 0.05, winner declared

### Validation Checklist

- [ ] Variant assignment is deterministic (same user → same variant)
- [ ] Traffic split matches configuration (50/50)
- [ ] Metrics tracked per variant
- [ ] Statistical test works correctly
- [ ] Dashboard displays results
- [ ] Winner auto-promoted at threshold

## Rollout

**Phase 1:** Infrastructure (1 week)
- Experiment models and assignment logic
- Database schema for tracking
- Integration with content generation

**Phase 2:** Metrics & Analysis (3 days)
- Quality metric tracking
- Statistical significance testing
- Admin dashboard

**Phase 3:** First Experiment (2 days)
- Create outline v1_1 variant
- Run A/B test with 100 samples
- Validate results

## Success Criteria

- ✅ A/B testing framework operational
- ✅ First experiment runs successfully
- ✅ Statistical significance calculated correctly
- ✅ Winner auto-promoted
- ✅ Team can launch experiments independently

## Dependencies

- scipy (statistical tests): `pip install scipy`
- Experiment database schema

## Future Enhancements

1. Multi-armed bandit (dynamic traffic allocation)
2. Bayesian A/B testing
3. Multi-variant testing (A/B/C/D)
4. Segment-based experiments (Pro users vs Free)
5. Cost optimization experiments
