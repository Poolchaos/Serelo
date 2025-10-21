# Implementation Plan 53: Translation Workflow & Management

**Target Gap:** GAP-I06
**Priority:** LOW - Internationalization
**Estimated Effort:** 2 weeks (Product Manager + Engineer)
**Owner:** Product team

## Overview

Establish a systematic workflow for managing UI translations across multiple languages, from extraction to review to deployment.

## Objectives

1. Extract translatable strings from codebase
2. Set up translation management system (Crowdin/Lokalise)
3. Define translation workflow (source → translate → review → deploy)
4. Integrate with CI/CD for automated sync
5. Create translator guidelines and glossary
6. Implement translation quality checks

## Current State

**Problems:**
- ❌ No translation workflow
- ❌ Manual translation process (error-prone)
- ❌ No translator onboarding documentation
- ❌ No quality assurance for translations
- ❌ Translations not version-controlled properly

**Existing i18n Setup:**
- ✅ react-i18next configured
- ✅ `en.json` (English source)
- ⚠️ `de.json`, `fr.json` partially translated
- ❌ No workflow for adding new languages

## Implementation

### Phase 1: Translation Management Platform (2 days)

**Choose Platform:**
- **Crowdin** (Recommended): Free for open source, good GitHub integration
- **Lokalise**: Better for commercial projects, more features
- **Weblate**: Free, self-hosted option

**Setup Crowdin Project:**

1. Create project at crowdin.com
2. Configure source language: English
3. Add target languages: German, French, Spanish, Portuguese, Arabic, Chinese
4. Upload `frontend/src/locales/en.json` as source

**File:** `.crowdin.yml` (root of repo)

```yaml
project_id: "serelo"
api_token_env: CROWDIN_API_TOKEN
preserve_hierarchy: true

files:
  - source: /frontend/src/locales/en.json
    translation: /frontend/src/locales/%two_letters_code%.json
    update_option: update_as_unapproved
```

### Phase 2: Automated String Extraction (1 day)

**File:** `scripts/extract_i18n_strings.js`

```javascript
const fs = require('fs');
const path = require('path');
const { glob } = require('glob');

/**
 * Extract all i18n keys from source code.
 * Finds: t('key'), t("key"), useTranslation('namespace')
 */
async function extractKeys() {
  const sourceFiles = await glob('frontend/src/**/*.{ts,tsx}');
  const keys = new Set();

  const keyPattern = /t\(['"]([^'"]+)['"]\)/g;

  for (const file of sourceFiles) {
    const content = fs.readFileSync(file, 'utf-8');
    let match;

    while ((match = keyPattern.exec(content)) !== null) {
      keys.add(match[1]);
    }
  }

  return Array.from(keys).sort();
}

/**
 * Compare extracted keys with en.json to find missing translations.
 */
async function findMissingKeys() {
  const extractedKeys = await extractKeys();
  const enJson = JSON.parse(
    fs.readFileSync('frontend/src/locales/en.json', 'utf-8')
  );

  const existingKeys = getAllKeys(enJson);
  const missingInSource = extractedKeys.filter(
    (key) => !existingKeys.includes(key)
  );
  const unusedInCode = existingKeys.filter(
    (key) => !extractedKeys.includes(key)
  );

  console.log(`✅ Extracted ${extractedKeys.length} keys from source`);
  console.log(`✅ Found ${existingKeys.length} keys in en.json`);

  if (missingInSource.length > 0) {
    console.log(`\n⚠️  Missing in en.json (${missingInSource.length}):`);
    missingInSource.forEach((key) => console.log(`  - ${key}`));
  }

  if (unusedInCode.length > 0) {
    console.log(`\n🗑️  Unused in code (${unusedInCode.length}):`);
    unusedInCode.forEach((key) => console.log(`  - ${key}`));
  }

  return { missingInSource, unusedInCode };
}

function getAllKeys(obj, prefix = '') {
  let keys = [];
  for (const [key, value] of Object.entries(obj)) {
    const fullKey = prefix ? `${prefix}.${key}` : key;
    if (typeof value === 'object' && value !== null) {
      keys = keys.concat(getAllKeys(value, fullKey));
    } else {
      keys.push(fullKey);
    }
  }
  return keys;
}

// Run extraction
findMissingKeys().then(({ missingInSource, unusedInCode }) => {
  if (missingInSource.length > 0 || unusedInCode.length > 0) {
    process.exit(1); // Fail CI if mismatches found
  }
});
```

**Add to package.json:**

```json
{
  "scripts": {
    "i18n:extract": "node scripts/extract_i18n_strings.js",
    "i18n:check": "node scripts/extract_i18n_strings.js"
  }
}
```

### Phase 3: Translation Workflow Documentation (2 days)

**File:** `docs/i18n/TRANSLATION_WORKFLOW.md`

```markdown
# Translation Workflow

## Overview

This document describes how to manage translations for Serelo's UI.

## Roles

- **Developer:** Adds new features, marks strings for translation
- **Translator:** Translates strings to target language
- **Reviewer:** Reviews translations for accuracy and context
- **Release Manager:** Deploys translations to production

## Workflow Steps

### 1. Developer: Add New Feature with Translatable Strings

**Do:**
```tsx
import { useTranslation } from 'react-i18next';

function MyComponent() {
  const { t } = useTranslation();
  return <button>{t('dashboard.createPost')}</button>;
}
```

**Don't:**
```tsx
// ❌ Hardcoded string
<button>Create Post</button>
```

**Key Naming Convention:**
- Use dot notation: `namespace.key`
- Be descriptive: `errors.emailInvalid` (not `errors.err1`)
- Group by feature: `dashboard.*, settings.*, auth.*`

### 2. Developer: Add to en.json (Source)

```json
{
  "dashboard": {
    "createPost": "Create Post",
    "createPostDescription": "Start generating AI-powered content"
  }
}
```

**Best Practices:**
- Add context comments for ambiguous strings
- Use ICU MessageFormat for plurals and variables
- Keep keys alphabetically sorted within namespace

### 3. Developer: Commit & Push

```bash
git add frontend/src/locales/en.json
git commit -m "feat(i18n): Add create post button strings"
git push
```

**Automated CI Check:**
- GitHub Actions runs `npm run i18n:extract`
- Fails if keys in code don't match en.json
- Prevents missing translations

### 4. Crowdin: Auto-Sync (GitHub Integration)

- Crowdin detects new strings in `en.json`
- Automatically creates translation tasks
- Sends notification to translators

### 5. Translator: Translate Strings

**Platform:** https://crowdin.com/project/serelo

**Steps:**
1. Log in to Crowdin
2. Select target language (e.g., German)
3. Find untranslated strings
4. Translate with context (see screenshots if available)
5. Submit translation

**Translation Guidelines:**
- Maintain tone (professional but friendly)
- Preserve placeholders: `{name}`, `{count}`
- Test in context (use Crowdin in-context editor)
- Ask questions if unclear

### 6. Reviewer: Review Translations

- Check for accuracy
- Verify placeholders preserved
- Ensure consistent terminology (use glossary)
- Approve or request changes

### 7. Crowdin: Generate Pull Request

- Once translations reach 100% for a language
- Crowdin creates PR with updated `de.json`, `fr.json`, etc.
- PR includes translation stats and contributors

### 8. Release Manager: Merge & Deploy

```bash
git checkout main
git merge crowdin-translation-update
npm run build
# Deploy to production
```

## Adding a New Language

1. **Request on Crowdin:** Add language (e.g., Spanish)
2. **Configure:** Update `.crowdin.yml` if needed
3. **Recruit Translators:** Find native speakers
4. **Translate:** Complete at least 80% before deploying
5. **Test:** QA check on staging
6. **Deploy:** Add to language selector

## Translation Quality Checks

### Automated (CI)

```bash
npm run i18n:check
```

**Checks:**
- All keys in code exist in en.json
- No unused keys in en.json
- All target languages have same keys as en.json
- Placeholders match across languages

### Manual (Before Release)

- [ ] Spot-check 20 random strings per language
- [ ] Test common user flows (signup, post generation)
- [ ] Verify RTL languages display correctly (Arabic, Hebrew)
- [ ] Check special characters render properly

## Troubleshooting

**Missing Translation:**
```
Warning: Missing translation for key "dashboard.newFeature"
```

**Solution:**
1. Add to `en.json`
2. Wait for Crowdin sync
3. Translate
4. Merge PR

**Placeholder Mismatch:**
```
Error: Placeholder {name} missing in German translation
```

**Solution:**
1. Go to Crowdin
2. Edit German translation
3. Add `{name}` in correct position
```

### Phase 4: Translator Guidelines & Glossary (2 days)

**File:** `docs/i18n/TRANSLATION_GUIDELINES.md`

```markdown
# Translation Guidelines for Serelo

## Brand Voice

**Tone:** Professional yet approachable, like a knowledgeable colleague
**Avoid:** Overly formal, robotic, marketing jargon

**Example:**
- ✅ "Let's create your first post!"
- ❌ "Please proceed to initiate content generation."

## Terminology Glossary

| English Term | German | French | Spanish | Portuguese | Notes |
|--------------|--------|--------|---------|------------|-------|
| Post | Beitrag | Article | Publicación | Publicação | Not "Post" (loan word acceptable in German) |
| Generate | Generieren | Générer | Generar | Gerar | AI context: creating content |
| Project | Projekt | Projet | Proyecto | Projeto | Workspace for content |
| Source | Quelle | Source | Fuente | Fonte | Reference material |
| Outline | Gliederung | Plan | Esquema | Esboço | Content structure |
| Publish | Veröffentlichen | Publier | Publicar | Publicar | Send to social media |
| Schedule | Planen | Planifier | Programar | Agendar | Schedule for later |
| Draft | Entwurf | Brouillon | Borrador | Rascunho | Unfinished content |

## Placeholder Variables

**Always preserve:**
- `{name}` - User's name
- `{count}` - Number (for plurals)
- `{date}` - Formatted date
- `{projectName}` - Project name

**Example:**
- EN: "Welcome back, {name}!"
- DE: "Willkommen zurück, {name}!"
- FR: "Bon retour, {name} !"

## Pluralization

Use ICU MessageFormat:

```json
{
  "postsCount": "{count, plural, =0 {No posts} one {1 post} other {# posts}}"
}
```

**Translation:**
```json
{
  "postsCount": "{count, plural, =0 {Keine Beiträge} one {1 Beitrag} other {# Beiträge}}"
}
```

## Context-Specific Guidelines

### Buttons & Actions
- Keep short (1-3 words)
- Use imperative mood: "Create", "Save", "Cancel"
- Translate consistently across app

### Error Messages
- Be specific and actionable
- Friendly tone, not alarming
- Provide next steps

**Example:**
- ✅ "Email not found. Double-check spelling or sign up."
- ❌ "Error 404: User does not exist."

### Feature Names
- Some terms can remain in English (industry standard):
  - "SEO"
  - "API"
  - "OAuth"
- Translate if common translated term exists

## Quality Checklist

Before submitting translation:
- [ ] Read in context (not just string-by-string)
- [ ] Check placeholders preserved
- [ ] Verify tone matches English
- [ ] Test with long/short text (UI fit)
- [ ] Use glossary terms consistently
```

### Phase 5: CI/CD Integration (3 days)

**GitHub Actions Workflow:**

```yaml
# .github/workflows/i18n-check.yml
name: i18n Check

on:
  pull_request:
    paths:
      - 'frontend/src/**/*.tsx'
      - 'frontend/src/locales/*.json'

jobs:
  check-translations:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v3

      - name: Setup Node.js
        uses: actions/setup-node@v3
        with:
          node-version: 18

      - name: Install dependencies
        run: cd frontend && npm ci

      - name: Extract keys and check
        run: cd frontend && npm run i18n:check

      - name: Check translation completeness
        run: |
          cd frontend/src/locales
          EN_KEYS=$(jq -r 'paths(scalars) | join(".")' en.json | wc -l)

          for file in *.json; do
            if [ "$file" != "en.json" ]; then
              LANG_KEYS=$(jq -r 'paths(scalars) | join(".")' $file | wc -l)
              COMPLETENESS=$(awk "BEGIN {printf \"%.1f\", ($LANG_KEYS/$EN_KEYS)*100}")
              echo "$file: $COMPLETENESS% complete ($LANG_KEYS/$EN_KEYS keys)"

              if [ $(echo "$COMPLETENESS < 80" | bc) -eq 1 ]; then
                echo "❌ $file is less than 80% complete"
                exit 1
              fi
            fi
          done

      - name: Crowdin sync check
        run: |
          # Check if Crowdin is in sync
          echo "Checking Crowdin sync status..."
          # TODO: Use Crowdin API to verify
```

**Crowdin GitHub Integration:**

1. Install Crowdin GitHub App
2. Configure auto-PR creation:
   - When language reaches 100%
   - PR title: `chore(i18n): Update translations (automated)`
   - Auto-merge if checks pass

## Testing

### Manual Testing

1. **Test translation extraction:**
   ```bash
   cd frontend
   npm run i18n:extract
   ```

2. **Add new translatable string:**
   ```tsx
   <button>{t('test.newButton')}</button>
   ```

3. **Run check (should fail):**
   ```bash
   npm run i18n:check
   # Error: Missing in en.json: test.newButton
   ```

4. **Add to en.json and rerun (should pass):**
   ```json
   {"test": {"newButton": "New Button"}}
   ```

5. **Test Crowdin sync:**
   - Push to GitHub
   - Check Crowdin dashboard
   - Verify new string appears

### Validation Checklist

- [ ] String extraction script works
- [ ] CI check fails on missing translations
- [ ] Crowdin auto-syncs from GitHub
- [ ] Translation workflow documented
- [ ] Glossary created for key terms
- [ ] Guidelines provided to translators
- [ ] Automated PR created by Crowdin

## Rollout

1. **Phase 1:** Setup Crowdin (2 days)
2. **Phase 2:** Extraction script (1 day)
3. **Phase 3:** Workflow docs (2 days)
4. **Phase 4:** Guidelines & glossary (2 days)
5. **Phase 5:** CI/CD integration (3 days)

## Success Criteria

- ✅ Crowdin project configured
- ✅ Automated string extraction
- ✅ Translation workflow documented
- ✅ Translator guidelines written
- ✅ Glossary created for key terms
- ✅ CI/CD checks enforce completeness
- ✅ First language (German) reaches 100%

## Estimated Time

- **Total:** 2 weeks (Product Manager + Engineer)
  - Crowdin setup: 2 days
  - Extraction automation: 1 day
  - Workflow documentation: 2 days
  - Guidelines & glossary: 2 days
  - CI/CD integration: 3 days
  - Translation coordination: 4 days

## Dependencies

- Crowdin account
- GitHub Actions
- Translator volunteers or budget for professional translators

## Future Enhancements

1. **Machine Translation Pre-fill:** Use DeepL API to pre-fill translations (human review required)
2. **In-Context Editor:** Crowdin Chrome extension for translating in live app
3. **Translation Memory:** Reuse translations across similar strings
4. **Continuous Localization:** Deploy translations as soon as approved (not batched)
5. **User-Contributed Translations:** Allow community to suggest translations
