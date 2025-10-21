# Implementation Plan 55: Multilingual Content Generation

**Target Gap:** GAP-I08
**Priority:** LOW - Internationalization
**Estimated Effort:** 2 weeks per language
**Owner:** Backend team

## Overview

Generate AI content in multiple languages (not just English) with native-speaker quality.

## Objectives

1. Add language selection to post generation flow
2. Prompt GPT-4o to write in target language
3. Validate output language matches request
4. Handle language-specific content nuances
5. Support translation of existing posts

## Current State

**Problems:**
- ❌ Content only generated in English
- ❌ No language selection in UI
- ❌ No validation that output matches requested language

**Existing Setup:**
- ✅ GPT-4o supports 50+ languages natively
- ✅ Backend already uses OpenAI SDK
- ⚠️ No language parameter in GenerationConfig

## Implementation

### Backend Changes

**File:** `backend/app/models/post.py`

```python
class GenerationConfig(BaseModel):
    target_length: TargetLength = TargetLength.FEATURE
    tone: Tone = Tone.PROFESSIONAL
    language: str = "en"  # NEW: ISO 639-1 code (en, de, fr, es, pt, ar, zh, ja)
    target_audience: Optional[str] = None
    # ... existing fields
```

**File:** `backend/app/services/content_generator.py`

```python
async def generate_post(
    project: Project,
    sources: List[Source],
    config: GenerationConfig
) -> str:
    # Language-specific instructions
    language_instructions = {
        "en": "Write in clear, professional English.",
        "de": "Schreiben Sie in klarem, professionellem Deutsch. Verwenden Sie formelle Anrede (Sie).",
        "fr": "Écrivez en français clair et professionnel. Utilisez le vouvoiement.",
        "es": "Escribe en español claro y profesional. Usa el usted formal.",
        "pt": "Escreva em português claro e profissional (português brasileiro).",
        "ar": "اكتب بالعربية الفصحى الواضحة والمهنية.",
        "zh": "用清晰、专业的中文书写（简体中文）。",
        "ja": "明確でプロフェッショナルな日本語で書いてください。",
    }

    instruction = language_instructions.get(config.language, language_instructions["en"])

    system_prompt = f"""You are a professional content writer.

LANGUAGE REQUIREMENT: {instruction}

Generate a {config.target_length.value} blog post in {LANGUAGE_NAMES[config.language]}.
The ENTIRE output must be in {LANGUAGE_NAMES[config.language]} - do not mix languages.

Tone: {config.tone.value}
Target Audience: {config.target_audience or 'general'}

Research materials provided below. Synthesize into original content."""

    # ... rest of generation logic

    # Validate output language
    detected_lang = detect_language(generated_content)
    if detected_lang != config.language:
        logger.warning(
            f"Language mismatch: requested {config.language}, detected {detected_lang}"
        )
        # Retry with stronger emphasis
        retry_prompt = f"CRITICAL: You must write ONLY in {LANGUAGE_NAMES[config.language]}. "
        retry_prompt += f"Previous output was in {detected_lang}. Rewrite entirely in {LANGUAGE_NAMES[config.language]}."

        generated_content = await retry_generation(retry_prompt, sources, config)

    return generated_content

def detect_language(text: str) -> str:
    """Detect language of generated text."""
    from langdetect import detect
    try:
        return detect(text)
    except Exception as e:
        logger.error(f"Language detection failed: {e}")
        return "unknown"
```

**Install language detection:**
```bash
pip install langdetect
```

### Frontend Changes

**File:** `frontend/src/components/GenerationSettings.tsx`

```tsx
import { Select, MenuItem, FormControl, InputLabel } from '@mui/material';

const SUPPORTED_LANGUAGES = [
  { code: 'en', name: 'English', flag: '🇬🇧' },
  { code: 'de', name: 'Deutsch', flag: '🇩🇪' },
  { code: 'fr', name: 'Français', flag: '🇫🇷' },
  { code: 'es', name: 'Español', flag: '🇪🇸' },
  { code: 'pt', name: 'Português', flag: '🇧🇷' },
  { code: 'ar', name: 'العربية', flag: '🇸🇦' },
  { code: 'zh', name: '中文', flag: '🇨🇳' },
  { code: 'ja', name: '日本語', flag: '🇯🇵' },
];

function GenerationSettings() {
  const [language, setLanguage] = useState('en');

  return (
    <FormControl fullWidth>
      <InputLabel>Content Language</InputLabel>
      <Select
        value={language}
        onChange={(e) => setLanguage(e.target.value)}
      >
        {SUPPORTED_LANGUAGES.map((lang) => (
          <MenuItem key={lang.code} value={lang.code}>
            {lang.flag} {lang.name}
          </MenuItem>
        ))}
      </Select>
    </FormControl>
  );
}
```

## Language-Specific Considerations

### 1. RTL Languages (Arabic, Hebrew)

**File:** `frontend/src/App.tsx`

```tsx
import { useEffect } from 'react';

function App() {
  const { i18n } = useTranslation();

  useEffect(() => {
    const isRTL = ['ar', 'he'].includes(i18n.language);
    document.dir = isRTL ? 'rtl' : 'ltr';
  }, [i18n.language]);

  return <RouterProvider router={router} />;
}
```

### 2. CJK Languages (Chinese, Japanese, Korean)

- No spaces between words - adjust word count logic
- Use character count instead: `len(text)` vs `len(text.split())`

**Backend adjustment:**

```python
def count_units(text: str, language: str) -> int:
    """Count words or characters depending on language."""
    if language in ['zh', 'ja', 'ko']:
        # Character-based counting
        return len(text.replace(' ', ''))
    else:
        # Word-based counting
        return len(text.split())
```

### 3. Formal vs Informal (German, French, Spanish)

Add tone option:

```python
class Tone(str, Enum):
    PROFESSIONAL = "professional"
    CASUAL = "casual"
    FORMAL = "formal"  # NEW: Use Sie/vous/usted
    INFORMAL = "informal"  # NEW: Use du/tu/tú
```

## Translation Feature

**Endpoint:** `POST /posts/{id}/translate`

```python
@router.post("/{post_id}/translate")
async def translate_post(
    post_id: str,
    target_language: str,
    current_user: User = Depends(get_current_user)
):
    """Translate existing post to another language."""
    post = await get_post(post_id)

    if not post:
        raise HTTPException(404, "Post not found")

    prompt = f"""Translate the following blog post to {LANGUAGE_NAMES[target_language]}.

IMPORTANT:
- Maintain the same tone and style
- Preserve markdown formatting
- Adapt idioms and cultural references appropriately
- Keep technical terms consistent

Original post:
{post.body_md}

Translated post in {LANGUAGE_NAMES[target_language]}:"""

    translated = await llm_provider.generate([
        {"role": "system", "content": "You are a professional translator."},
        {"role": "user", "content": prompt}
    ])

    # Create new post record
    new_post = Post(
        project_id=post.project_id,
        title_translated=translated.title,
        body_md=translated.body,
        language=target_language,
        original_post_id=post_id,
        status=PostStatus.DRAFT
    )

    await db.posts.insert_one(new_post.dict())
    return new_post
```

**UI Button:**

```tsx
function PostActions({ post }: PostActionsProps) {
  const translateMutation = useMutation({
    mutationFn: (targetLang: string) =>
      api.post(`/posts/${post.id}/translate`, { target_language: targetLang }),
  });

  return (
    <Menu>
      <MenuItem onClick={() => translateMutation.mutate('de')}>
        🇩🇪 Translate to German
      </MenuItem>
      <MenuItem onClick={() => translateMutation.mutate('fr')}>
        🇫🇷 Translate to French
      </MenuItem>
    </Menu>
  );
}
```

## Quality Validation

### Automated Checks

1. **Language Detection:** Verify output matches requested language
2. **Grammar Check:** Use LanguageTool API for basic validation
3. **Length Validation:** Ensure output meets target length

### Human Review (Optional)

For critical content, allow native speaker review:

```python
class PostReviewRequest(BaseModel):
    post_id: str
    language: str
    reviewer_email: str

@router.post("/posts/{post_id}/request-review")
async def request_language_review(request: PostReviewRequest):
    """Send post to native speaker for review."""
    # Send email to reviewer with post content
    # Include feedback form link
    pass
```

## Testing

### Manual Tests

1. Generate post in German: Verify no English mixed in
2. Generate post in Arabic: Verify RTL display
3. Generate post in Chinese: Verify character count logic
4. Translate existing English post to French: Verify formatting preserved
5. Test all 8 supported languages

### Validation Checklist

- [ ] Language parameter added to GenerationConfig
- [ ] Language selection UI works
- [ ] GPT-4o generates in correct language
- [ ] Language detection validates output
- [ ] RTL languages display correctly
- [ ] CJK character counting works
- [ ] Translation endpoint functional

## Rollout

**Phase 1:** Backend changes (1 week)
- Add language parameter
- Update prompts with language instructions
- Add language detection validation

**Phase 2:** Frontend changes (3 days)
- Add language selector
- RTL support
- Translation UI

**Phase 3:** Quality assurance (2 days)
- Test all languages
- Native speaker review
- Fix issues

## Success Criteria

- ✅ Users can select content language
- ✅ Generated content is in requested language (95%+ accuracy)
- ✅ RTL languages display correctly
- ✅ Translation feature works
- ✅ All 8 languages supported

## Dependencies

- `langdetect` library (Python)
- GPT-4o API (already available)
- Native speaker reviewers (optional)

## Future Enhancements

1. Add more languages (Korean, Italian, Dutch, Swedish)
2. Language-specific SEO optimization
3. Dialect support (US English vs UK English, Brazilian Portuguese vs European)
4. Multilingual keyword research
5. Auto-detect user's preferred language from browser
