# Implementation Plan: i18n Hardcoded String Extraction

**Gap ID:** GAP-I02
**Priority:** MEDIUM
**Category:** Internationalization
**Estimated Effort:** 3 weeks
**Dependencies:** GAP-I01 (i18n Framework)

---

## Overview

**Problem:** With the i18n framework in place, the next major task is to find and replace all hardcoded strings throughout the frontend application. There are an estimated 200+ components with thousands of hardcoded English strings in JSX, attributes, and plain TypeScript files.

**Risk Level:** MEDIUM
- **Incomplete Translation:** If strings are missed, the application will show a mix of languages, creating a confusing user experience.
- **Maintenance Overhead:** New hardcoded strings will inevitably be added by developers, leading to technical debt.
- **GDPR Compliance:** Failing to translate critical information (e.g., error messages, labels) could still violate GDPR's transparency principle.

**Current State:**
- `react-i18next` is set up.
- Translation files (`.json`) exist but are mostly empty.
- The vast majority of the UI still uses hardcoded English text.

**Target State:**
- 0 hardcoded user-facing strings in the `frontend/src/` directory.
- All strings are sourced from the i18n JSON files using the `useTranslation` hook.
- A linting rule is in place to prevent new hardcoded strings from being added.

---

## Implementation Plan

### Phase 1: Automated String Detection (Day 1)

**Goal:** Generate a comprehensive report of all hardcoded strings to guide the refactoring process.

**Step 1.1: Create a String Extraction Script**

Create `frontend/scripts/find-hardcoded-strings.js`. This script will parse the AST (Abstract Syntax Tree) of the source files to find strings that should be translated.

```javascript
const fs = require('fs');
const path = require('path');
const { parse } = require('@babel/parser');
const traverse = require('@babel/traverse').default;

const SRC_PATH = path.resolve(__dirname, '../src');
const results = [];

function isLikelyUserFacing(text) {
  if (!text || !text.trim()) return false;
  // Ignore short, non-alphabetical strings
  if (text.length < 2 && !/[a-zA-Z]/.test(text)) return false;
  // Ignore things that look like code
  if (['*', ':', '-', 'div', 'span'].includes(text)) return false;
  if (text.includes('=>')) return false;
  return true;
}

function traverseFile(filePath) {
  const code = fs.readFileSync(filePath, 'utf-8');
  if (filePath.endsWith('.css') || filePath.endsWith('.test.tsx')) return;

  const ast = parse(code, {
    sourceType: 'module',
    plugins: ['jsx', 'typescript'],
  });

  traverse(ast, {
    // Find strings inside JSX: <div>Hello World</div>
    JSXText(path) {
      const { value } = path.node;
      if (isLikelyUserFacing(value)) {
        results.push({
          file: path.relative(SRC_PATH, filePath),
          line: path.node.loc.start.line,
          text: value.trim(),
          type: 'JSXText',
        });
      }
    },
    // Find string literals in attributes: <input placeholder="Search..." />
    StringLiteral(path) {
      if (
        path.parent.type === 'JSXAttribute' &&
        isLikelyUserFacing(path.node.value)
      ) {
        results.push({
          file: path.relative(SRC_PATH, filePath),
          line: path.node.loc.start.line,
          text: path.node.value,
          type: `JSXAttribute (${path.parent.name.name})`,
        });
      }
    },
  });
}

function walkDir(dir) {
  fs.readdirSync(dir).forEach(file => {
    const fullPath = path.join(dir, file);
    if (fs.statSync(fullPath).isDirectory()) {
      walkDir(fullPath);
    } else if (fullPath.endsWith('.tsx')) {
      traverseFile(fullPath);
    }
  });
}

walkDir(SRC_PATH);

// Write to a CSV file
const csvContent = 'File,Line,Type,Text\n' +
  results.map(r => `"${r.file}",${r.line},"${r.type}","${r.text.replace(/"/g, '""')}"`).join('\n');

fs.writeFileSync('hardcoded-strings.csv', csvContent);

console.log(`Found ${results.length} potential hardcoded strings. Report saved to hardcoded-strings.csv`);
```

**Step 1.2: Run the Script**

```powershell
cd d:\Workspace\Artemis-Innovations\serelo\frontend
node scripts/find-hardcoded-strings.js
```
This will produce `hardcoded-strings.csv`, which will be the checklist for the manual refactoring work.

---

### Phase 2: Manual Refactoring (Weeks 1-3)

**Goal:** Systematically replace all hardcoded strings with `t()` function calls. This is the most time-consuming part of the process.

**Workflow:**
1.  Assign components/pages from `hardcoded-strings.csv` to team members.
2.  For each string:
    a.  Determine the correct namespace (`common`, `auth`, `posts`, etc.).
    b.  Create a sensible translation key (e.g., `login.title`).
    c.  Add the key and the English text to the appropriate `en-US/*.json` file.
    d.  Replace the hardcoded string in the component with the `t()` function.

**Example Refactoring:**

**File:** `frontend/src/pages/auth/LoginPage.tsx`

**Before:**
```tsx
// ...
return (
  <div>
    <h1>Sign In</h1>
    <input placeholder="Enter your email" />
    <button>Login</button>
  </div>
);
```

**After:**
```tsx
import { useTranslation } from 'react-i18next';

// ...
const { t } = useTranslation('auth');

return (
  <div>
    <h1>{t('login.title')}</h1>
    <input placeholder={t('login.emailPlaceholder')} />
    <button>{t('login.submitButton')}</button>
  </div>
);
```

**File:** `frontend/public/locales/en-US/auth.json` (Updated)
```json
{
  "login": {
    "title": "Sign In",
    "emailPlaceholder": "Enter your email",
    "submitButton": "Login"
  }
}
```

**Refactoring Priority:**
1.  **Week 1:** Login, Registration, and other auth pages. All UI related to legal/compliance (cookie banner, settings).
2.  **Week 2:** Main navigation, dashboard, and shared components (`components/ui`).
3.  **Week 3:** All remaining feature pages (Projects, Posts, Calendar, Settings).

---

### Phase 3: ESLint Rule for Prevention (Day 15)

**Goal:** Prevent developers from adding new hardcoded strings.

**Step 3.1: Install ESLint Plugin**

We'll use `eslint-plugin-i18next` to enforce best practices.

```powershell
cd d:\Workspace\Artemis-Innovations\serelo\frontend
npm install --save-dev eslint-plugin-i18next
```

**Step 3.2: Configure `.eslintrc.cjs`**

```javascript
module.exports = {
  // ... existing config
  extends: [
    'eslint:recommended',
    'plugin:@typescript-eslint/recommended',
    'plugin:react-hooks/recommended',
    'plugin:i18next/recommended', // Add this
  ],
  plugins: ['react-refresh', 'i18next'], // Add i18next
  rules: {
    // ... existing rules
    'i18next/no-literal-string': ['warn', { markupOnly: true }], // Warn on hardcoded strings in JSX
  },
};
```
- `markupOnly: true`: This rule will only flag strings that are direct children of JSX elements, which is the most common source of user-facing text.
- We set it to `warn` initially to avoid blocking development completely. It can be changed to `error` later.

**Step 3.3: Test the Lint Rule**
- Add a new hardcoded string to a component, like `<p>Hello World</p>`.
- Run `npm run lint`.
- Verify that ESLint shows a warning for the hardcoded string.

---

## Verification Checklist

- [ ] String extraction script (`find-hardcoded-strings.js`) is created and run.
- [ ] `hardcoded-strings.csv` is generated and used as a work checklist.
- [ ] All components in `src/pages/auth` are refactored.
- [ ] All components in `src/pages/legal` (or equivalent) are refactored.
- [ ] All shared UI components in `src/components/ui` are refactored.
- [ ] All major feature pages are refactored.
- [ ] `eslint-plugin-i18next` is installed.
- [ ] The `i18next/no-literal-string` ESLint rule is enabled and working.
- [ ] The `hardcoded-strings.csv` report is empty or contains only false positives.

---

## Success Criteria

1. ✅ Running the string extraction script yields 0 results (or only ignored false positives).
2. ✅ The ESLint rule correctly flags new hardcoded strings added to JSX.
3. ✅ A developer can switch the application to a different language (e.g., German) and see no English text in the UI (assuming translations are present).
4. ✅ The application is fully prepared for professional translation.

---

**Status:** � In Progress
**Assigned To:** Frontend Team
**Started:** 2025-10-21
**Completed:** [DATE]
**Verified By:** [TBD]
