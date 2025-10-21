# Implementation Plan 52: Multi-Model Support (Provider Diversity)

**Target Gap:** GAP-PG05
**Priority:** MEDIUM - Post Generator
**Estimated Effort:** 1 week per model (Backend engineer)
**Owner:** Backend team

## Overview

Add support for multiple LLM providers (Anthropic Claude, Google Gemini) to reduce vendor lock-in, enable failover, and optimize costs.

## Objectives

1. Implement Anthropic Claude 3.5 Sonnet provider
2. Implement Google Gemini Pro provider (optional)
3. Add fallback logic (OpenAI → Anthropic if rate limited)
4. Per-project provider selection
5. Cost comparison dashboard
6. Model-specific prompt optimization

## Current State

**Problems:**
- ❌ Only OpenAI GPT-4o supported
- ❌ Single point of failure (OpenAI outage = system down)
- ❌ No cost optimization opportunities
- ❌ Vendor lock-in risk

**Existing Architecture:**
- Provider pattern exists (`backend/app/core/llm.py`)
- Only `OpenAIProvider` implemented
- Easy to extend with new providers

## Implementation

### Phase 1: Anthropic Claude Provider (3 days)

**Install Anthropic SDK:**

```bash
cd backend
pip install anthropic
```

**File:** `backend/app/core/llm_providers/anthropic_provider.py`

```python
from anthropic import AsyncAnthropic, RateLimitError, APITimeoutError
from typing import List, Dict, Optional
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class AnthropicProvider:
    def __init__(self):
        self.client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.model = "claude-3-5-sonnet-20241022"  # Latest as of Oct 2024
        self.max_tokens = 8192  # Claude's max output tokens

    async def generate(
        self,
        messages: List[Dict],
        system_prompt: str = None,
        temperature: float = 0.7,
        max_tokens: int = None,
        **kwargs
    ) -> Dict:
        """
        Generate completion using Claude.

        Args:
            messages: List of {role, content} dicts (OpenAI format)
            system_prompt: System instruction (Claude handles separately)
            temperature: 0.0-1.0
            max_tokens: Max output tokens

        Returns:
            {
                'content': str,
                'usage': {prompt_tokens, completion_tokens, total_tokens},
                'cost_usd': float,
                'model': str
            }
        """
        # Convert OpenAI message format to Claude format
        claude_messages = self._convert_messages(messages)

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens or self.max_tokens,
                temperature=temperature,
                system=system_prompt or "",
                messages=claude_messages
            )

            # Extract text from response
            content = response.content[0].text if response.content else ""

            # Calculate cost (Claude pricing: $3/M input, $15/M output)
            input_cost = (response.usage.input_tokens / 1_000_000) * 3.00
            output_cost = (response.usage.output_tokens / 1_000_000) * 15.00
            total_cost = input_cost + output_cost

            return {
                'content': content,
                'usage': {
                    'prompt_tokens': response.usage.input_tokens,
                    'completion_tokens': response.usage.output_tokens,
                    'total_tokens': response.usage.input_tokens + response.usage.output_tokens
                },
                'cost_usd': total_cost,
                'model': self.model,
                'provider': 'anthropic'
            }

        except (RateLimitError, APITimeoutError) as e:
            logger.error(f"Anthropic API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error calling Anthropic: {e}")
            raise

    def _convert_messages(self, openai_messages: List[Dict]) -> List[Dict]:
        """
        Convert OpenAI message format to Claude format.

        OpenAI: [{'role': 'user', 'content': '...'}]
        Claude: [{'role': 'user', 'content': '...'}] (same, but no 'system' role)
        """
        claude_messages = []
        for msg in openai_messages:
            if msg['role'] == 'system':
                # Claude handles system prompt separately
                continue
            claude_messages.append({
                'role': msg['role'],
                'content': msg['content']
            })
        return claude_messages

    async def count_tokens(self, text: str) -> int:
        """Estimate token count (Claude uses similar tokenization to GPT)"""
        # Rough estimate: 1 token ≈ 4 characters
        return len(text) // 4
```

### Phase 2: Google Gemini Provider (Optional, 3 days)

**File:** `backend/app/core/llm_providers/gemini_provider.py`

```python
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

class GeminiProvider:
    def __init__(self):
        genai.configure(api_key=settings.GOOGLE_API_KEY)
        self.model = genai.GenerativeModel('gemini-1.5-pro')

    async def generate(
        self,
        messages: List[Dict],
        system_prompt: str = None,
        temperature: float = 0.7,
        **kwargs
    ) -> Dict:
        """Generate using Google Gemini"""

        # Combine system prompt and messages
        full_prompt = ""
        if system_prompt:
            full_prompt += f"{system_prompt}\n\n"

        for msg in messages:
            role_label = "User" if msg['role'] == 'user' else "Assistant"
            full_prompt += f"{role_label}: {msg['content']}\n\n"

        try:
            response = await self.model.generate_content_async(
                full_prompt,
                generation_config={
                    'temperature': temperature,
                    'max_output_tokens': 8192,
                },
                safety_settings={
                    HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
                    HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
                }
            )

            content = response.text

            # Gemini pricing: $1.25/M input, $5/M output (cheaper than GPT-4o)
            # Note: Gemini doesn't return token counts, estimate
            input_tokens = len(full_prompt) // 4
            output_tokens = len(content) // 4

            input_cost = (input_tokens / 1_000_000) * 1.25
            output_cost = (output_tokens / 1_000_000) * 5.00
            total_cost = input_cost + output_cost

            return {
                'content': content,
                'usage': {
                    'prompt_tokens': input_tokens,
                    'completion_tokens': output_tokens,
                    'total_tokens': input_tokens + output_tokens
                },
                'cost_usd': total_cost,
                'model': 'gemini-1.5-pro',
                'provider': 'google'
            }

        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            raise
```

### Phase 3: Provider Factory with Failover (1 day)

**File:** `backend/app/core/llm.py` (refactor existing)

```python
from typing import Literal, Optional
from app.core.llm_providers.openai_provider import OpenAIProvider
from app.core.llm_providers.anthropic_provider import AnthropicProvider
from app.core.llm_providers.gemini_provider import GeminiProvider
from openai import RateLimitError, APITimeoutError
import logging

logger = logging.getLogger(__name__)

ProviderType = Literal['openai', 'anthropic', 'google']

class LLMProviderFactory:
    """Factory for creating LLM providers with failover support"""

    _providers = {
        'openai': OpenAIProvider,
        'anthropic': AnthropicProvider,
        'google': GeminiProvider
    }

    @classmethod
    def get_provider(cls, provider_name: ProviderType):
        """Get provider instance by name"""
        provider_class = cls._providers.get(provider_name)
        if not provider_class:
            raise ValueError(f"Unknown provider: {provider_name}")
        return provider_class()

    @classmethod
    async def generate_with_fallback(
        cls,
        messages: List[Dict],
        primary_provider: ProviderType = 'openai',
        fallback_providers: List[ProviderType] = ['anthropic'],
        **kwargs
    ) -> Dict:
        """
        Attempt generation with primary provider, fallback on failure.

        Use cases:
        - OpenAI rate limit → Try Anthropic
        - OpenAI timeout → Try Gemini
        - All providers fail → Raise exception
        """
        providers_to_try = [primary_provider] + fallback_providers
        last_error = None

        for provider_name in providers_to_try:
            try:
                logger.info(f"Attempting generation with {provider_name}")
                provider = cls.get_provider(provider_name)
                result = await provider.generate(messages, **kwargs)

                logger.info(f"✅ Generation succeeded with {provider_name}")
                return result

            except (RateLimitError, APITimeoutError) as e:
                logger.warning(f"⚠️ {provider_name} failed ({type(e).__name__}), trying next provider...")
                last_error = e
                continue

            except Exception as e:
                logger.error(f"❌ {provider_name} failed with unexpected error: {e}")
                last_error = e
                continue

        # All providers failed
        logger.error(f"❌ All providers failed. Last error: {last_error}")
        raise Exception(f"All LLM providers failed. Last error: {last_error}")


# Global instance (backward compatibility)
def get_llm_provider(provider_name: str = 'openai'):
    """Get provider instance (legacy function)"""
    return LLMProviderFactory.get_provider(provider_name)
```

### Phase 4: Per-Project Provider Selection (1 day)

**File:** `backend/app/models/project.py` (add field)

```python
class Project(BaseModel):
    # ... existing fields

    # NEW: LLM provider preference
    llm_provider: Literal['openai', 'anthropic', 'google', 'auto'] = Field(
        'auto',
        description="Preferred LLM provider. 'auto' = use default with failover"
    )

    # NEW: Provider-specific settings
    provider_settings: Optional[Dict] = Field(
        default_factory=dict,
        description="Provider-specific configuration (temperature, model version, etc.)"
    )
```

**Update Generation Task:**

```python
# backend/app/tasks/generation.py
async def generate_post_stages(
    job_id: str,
    project: Project,
    topic: str,
    sources: List,
    config: GenerationConfig
):
    """Generate post using project's preferred provider"""

    # Determine provider
    if project.llm_provider == 'auto':
        # Use default with failover
        result = await LLMProviderFactory.generate_with_fallback(
            messages=[{'role': 'user', 'content': prompt}],
            primary_provider='openai',
            fallback_providers=['anthropic']
        )
    else:
        # Use specific provider
        provider = LLMProviderFactory.get_provider(project.llm_provider)
        result = await provider.generate(
            messages=[{'role': 'user', 'content': prompt}]
        )

    # ... rest of generation logic
```

### Phase 5: Provider Settings UI (1 day)

**File:** `frontend/src/components/projects/ProviderSettings.tsx`

```tsx
import React from 'react';
import {
  FormControl, FormLabel, Select, MenuItem, Box, Alert, Chip
} from '@mui/material';

export function ProviderSettings({ value, onChange }) {
  const providers = [
    {
      id: 'auto',
      name: 'Auto (with Failover)',
      description: 'OpenAI → Anthropic fallback if rate limited',
      cost: 'Optimized',
      badge: 'Recommended'
    },
    {
      id: 'openai',
      name: 'OpenAI GPT-4o',
      description: 'Industry standard, best overall quality',
      cost: '$2.50 / $10.00 per 1M tokens',
      badge: null
    },
    {
      id: 'anthropic',
      name: 'Anthropic Claude 3.5 Sonnet',
      description: 'Excellent for analysis and coding',
      cost: '$3.00 / $15.00 per 1M tokens',
      badge: null
    },
    {
      id: 'google',
      name: 'Google Gemini 1.5 Pro',
      description: 'Cost-effective, good performance',
      cost: '$1.25 / $5.00 per 1M tokens',
      badge: 'Cheapest'
    }
  ];

  return (
    <Box>
      <FormControl fullWidth>
        <FormLabel>LLM Provider</FormLabel>
        <Select
          value={value || 'auto'}
          onChange={(e) => onChange(e.target.value)}
        >
          {providers.map((provider) => (
            <MenuItem key={provider.id} value={provider.id}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, width: '100%' }}>
                <Box sx={{ flex: 1 }}>
                  <div style={{ fontWeight: 'bold' }}>
                    {provider.name}
                    {provider.badge && (
                      <Chip
                        label={provider.badge}
                        size="small"
                        color="primary"
                        sx={{ ml: 1, height: 20 }}
                      />
                    )}
                  </div>
                  <div style={{ fontSize: '0.875rem', color: '#666' }}>
                    {provider.description}
                  </div>
                  <div style={{ fontSize: '0.75rem', color: '#999' }}>
                    Cost: {provider.cost}
                  </div>
                </Box>
              </Box>
            </MenuItem>
          ))}
        </Select>
      </FormControl>

      {value === 'auto' && (
        <Alert severity="info" sx={{ mt: 2 }}>
          <strong>Auto mode:</strong> Starts with OpenAI GPT-4o. If rate limited or timeout occurs,
          automatically falls back to Anthropic Claude. Best reliability and uptime.
        </Alert>
      )}
    </Box>
  );
}
```

### Phase 6: Cost Comparison Dashboard (1 day)

**File:** `backend/app/api/v1/admin.py` (add endpoint)

```python
@router.get("/admin/provider-comparison")
async def get_provider_comparison(
    days: int = Query(30),
    current_user = Depends(require_admin)
):
    """
    Compare costs and performance across providers.

    Returns:
    - Cost per provider
    - Average latency
    - Success rate
    - Token usage
    """
    start_date = datetime.utcnow() - timedelta(days=days)

    pipeline = [
        {"$match": {"timestamp": {"$gte": start_date}}},
        {
            "$group": {
                "_id": "$provider",
                "total_cost_usd": {"$sum": "$total_cost_usd"},
                "total_calls": {"$sum": 1},
                "total_tokens": {"$sum": "$total_tokens"},
                "avg_latency_ms": {"$avg": "$latency_ms"},
                "success_count": {"$sum": {"$cond": ["$success", 1, 0]}}
            }
        }
    ]

    db = get_database()
    results = await db.api_costs.aggregate(pipeline).to_list(length=None)

    # Calculate success rate and format
    comparison = []
    for r in results:
        comparison.append({
            'provider': r['_id'],
            'total_cost_usd': r['total_cost_usd'],
            'total_calls': r['total_calls'],
            'avg_cost_per_call': r['total_cost_usd'] / r['total_calls'],
            'avg_latency_ms': r['avg_latency_ms'],
            'success_rate': r['success_count'] / r['total_calls'],
            'total_tokens': r['total_tokens']
        })

    return comparison
```

## Testing

### Unit Tests

```python
# tests/unit/test_multi_provider.py
import pytest
from app.core.llm import LLMProviderFactory

@pytest.mark.asyncio
async def test_openai_provider():
    provider = LLMProviderFactory.get_provider('openai')
    result = await provider.generate([
        {'role': 'user', 'content': 'Say hello'}
    ])
    assert 'content' in result
    assert result['provider'] == 'openai'

@pytest.mark.asyncio
async def test_anthropic_provider():
    provider = LLMProviderFactory.get_provider('anthropic')
    result = await provider.generate([
        {'role': 'user', 'content': 'Say hello'}
    ])
    assert 'content' in result
    assert result['provider'] == 'anthropic'

@pytest.mark.asyncio
async def test_failover_logic():
    # Mock OpenAI rate limit
    with mock.patch('app.core.llm_providers.openai_provider.OpenAIProvider.generate',
                    side_effect=RateLimitError("Rate limit")):
        # Should fallback to Anthropic
        result = await LLMProviderFactory.generate_with_fallback(
            messages=[{'role': 'user', 'content': 'Test'}],
            primary_provider='openai',
            fallback_providers=['anthropic']
        )
        assert result['provider'] == 'anthropic'
```

### Manual Testing

1. **Test each provider:**
   ```bash
   # Set API keys in .env
   OPENAI_API_KEY=sk-...
   ANTHROPIC_API_KEY=sk-...
   GOOGLE_API_KEY=...

   # Generate with each provider
   curl -X POST /api/v1/posts/generate \
     -d '{"topic": "Test", "llm_provider": "openai"}'
   ```

2. **Test failover:**
   - Temporarily disable OpenAI API key
   - Generate post with "auto" mode
   - Verify fallback to Anthropic

## Rollout

1. **Phase 1:** Anthropic provider (3 days)
2. **Phase 2:** Gemini provider (3 days, optional)
3. **Phase 3:** Failover logic (1 day)
4. **Phase 4:** Per-project settings (1 day)
5. **Phase 5:** Frontend UI (1 day)
6. **Phase 6:** Cost comparison dashboard (1 day)

## Success Criteria

- ✅ Anthropic Claude provider functional
- ✅ Failover logic works (OpenAI → Anthropic)
- ✅ Per-project provider selection
- ✅ Cost tracking per provider
- ✅ Provider comparison dashboard
- ✅ No breaking changes to existing API

## Estimated Time

- **Total:** 1 week per provider (Backend engineer)
  - Anthropic: 3 days
  - Gemini (optional): 3 days
  - Failover + UI: 3 days

## Dependencies

- anthropic Python SDK
- google-generativeai SDK (for Gemini)
- API keys for each provider

## Future Enhancements

1. **Automatic Provider Selection:** Choose cheapest provider for simple tasks
2. **Streaming Support:** Real-time token streaming from all providers
3. **Fine-Tuned Models:** Support custom fine-tuned models per provider
4. **Provider Health Monitoring:** Track uptime and automatically disable unhealthy providers
5. **Cost-Based Routing:** Route to Gemini for drafts, GPT-4o for finals
