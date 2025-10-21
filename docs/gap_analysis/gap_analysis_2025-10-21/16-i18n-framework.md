# Implementation Plan: i18n Framework Implementation

**Gap ID:** GAP-I01
**Priority:** HIGH (Compliance + i18n)
**Category:** Internationalization & Compliance
**Estimated Effort:** 6-8 weeks
**Dependencies:** None

---

## Overview

**Problem:** Application has no internationalization (i18n) framework. All 200+ frontend components have hardcoded English strings, violating GDPR Art. 12 requirement that information must be provided in the user's language.

**Risk Level:** HIGH
- **GDPR Violation:** GDPR Art. 12(1) requires information in "clear and plain language" accessible to users in their language
- **Market Limitation:** Cannot expand to non-English markets (South Africa Afrikaans, German EU market)
- **User Experience:** Non-English speakers cannot use application
- **Legal Risk:** €10M or 2% revenue fine for GDPR violations

**Current State:**
- ❌ No i18n library installed
- ❌ All UI text hardcoded in English
- ❌ No language selection
- ❌ Backend messages in English only

**Target Languages (Priority Order):**
1. **English (en-US)** - Default, current language
2. **Afrikaans (af-ZA)** - South African market
3. **German (de-DE)** - EU compliance, large market
4. **French (fr-FR)** - EU compliance

---

## GDPR Compliance Requirements

### Article 12(1): Transparent Information

> "The controller shall take appropriate measures to provide any information... in a concise, transparent, intelligible and easily accessible form, using clear and plain language..."

**Interpretation:** Privacy policy, cookie consent, data processing notices must be available in user's language.

**Critical for Translation:**
- Cookie consent banner
- Privacy policy
- Terms of service
- GDPR rights (access, deletion, portability)
- Email notifications (password reset, export ready, etc.)

---

## Implementation Roadmap

### Phase 1: Frontend i18n Setup (Week 1, 5 days)

**Step 1.1: Install react-i18next**

```powershell
cd frontend
npm install react-i18next i18next i18next-http-backend i18next-browser-languagedetector
```

**Step 1.2: Create i18n Configuration**

Create: `frontend/src/i18n/config.ts`

```typescript
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import LanguageDetector from 'i18next-browser-languagedetector';
import Backend from 'i18next-http-backend';

i18n
  // Load translations from public/locales
  .use(Backend)
  // Detect user language from browser/localStorage
  .use(LanguageDetector)
  // Pass i18n instance to react-i18next
  .use(initReactI18next)
  // Initialize
  .init({
    fallbackLng: 'en-US',
    debug: process.env.NODE_ENV === 'development',

    // Supported languages
    supportedLngs: ['en-US', 'af-ZA', 'de-DE', 'fr-FR'],

    // Language detection order
    detection: {
      order: ['localStorage', 'navigator', 'htmlTag'],
      caches: ['localStorage'],
    },

    // Backend configuration (load from public/locales)
    backend: {
      loadPath: '/locales/{{lng}}/{{ns}}.json',
    },

    // Namespaces (organize translations by feature)
    ns: ['common', 'auth', 'posts', 'settings', 'legal', 'errors'],
    defaultNS: 'common',

    // Interpolation
    interpolation: {
      escapeValue: false, // React already escapes
    },

    // React-specific options
    react: {
      useSuspense: true, // Show loading until translations loaded
    },
  });

export default i18n;
```

**Step 1.3: Initialize i18n in App**

Update: `frontend/src/main.tsx`

```typescript
import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import './i18n/config'; // Initialize i18n

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
```

**Step 1.4: Create Translation Namespaces Structure**

Create directory structure:
```
frontend/public/locales/
  en-US/
    common.json
    auth.json
    posts.json
    settings.json
    legal.json
    errors.json
  af-ZA/
    (same files)
  de-DE/
    (same files)
  fr-FR/
    (same files)
```

Create: `frontend/public/locales/en-US/common.json`

```json
{
  "app": {
    "name": "Serelo",
    "tagline": "AI-Powered Content Generator"
  },
  "nav": {
    "dashboard": "Dashboard",
    "projects": "Projects",
    "posts": "Posts",
    "settings": "Settings",
    "logout": "Logout"
  },
  "actions": {
    "save": "Save",
    "cancel": "Cancel",
    "delete": "Delete",
    "edit": "Edit",
    "create": "Create",
    "confirm": "Confirm",
    "close": "Close",
    "back": "Back",
    "next": "Next",
    "submit": "Submit",
    "loading": "Loading...",
    "search": "Search"
  },
  "validation": {
    "required": "This field is required",
    "email": "Please enter a valid email address",
    "minLength": "Must be at least {{min}} characters",
    "maxLength": "Must be at most {{max}} characters"
  },
  "time": {
    "justNow": "Just now",
    "minutesAgo": "{{count}} minute ago",
    "minutesAgo_other": "{{count}} minutes ago",
    "hoursAgo": "{{count}} hour ago",
    "hoursAgo_other": "{{count}} hours ago",
    "daysAgo": "{{count}} day ago",
    "daysAgo_other": "{{count}} days ago"
  }
}
```

Create: `frontend/public/locales/en-US/auth.json`

```json
{
  "login": {
    "title": "Sign In to Serelo",
    "email": "Email Address",
    "password": "Password",
    "forgotPassword": "Forgot password?",
    "submit": "Sign In",
    "noAccount": "Don't have an account?",
    "signUp": "Sign up",
    "errors": {
      "invalidCredentials": "Invalid email or password",
      "accountLocked": "Account temporarily locked. Try again in {{minutes}} minutes."
    }
  },
  "register": {
    "title": "Create Your Account",
    "fullName": "Full Name",
    "email": "Email Address",
    "password": "Password",
    "confirmPassword": "Confirm Password",
    "agreeToTerms": "I agree to the <1>Terms of Service</1> and <3>Privacy Policy</3>",
    "submit": "Create Account",
    "hasAccount": "Already have an account?",
    "signIn": "Sign in",
    "errors": {
      "emailTaken": "This email is already registered",
      "passwordMismatch": "Passwords do not match",
      "weakPassword": "Password does not meet security requirements"
    }
  },
  "passwordReset": {
    "title": "Reset Password",
    "description": "Enter your email and we'll send you a reset link",
    "email": "Email Address",
    "submit": "Send Reset Link",
    "success": "Password reset link sent to {{email}}",
    "backToLogin": "Back to login"
  }
}
```

Create: `frontend/public/locales/en-US/legal.json`

```json
{
  "cookieConsent": {
    "title": "Cookie Preferences",
    "description": "We use cookies to enhance your experience. Choose which cookies to accept:",
    "essential": {
      "label": "Essential Cookies",
      "description": "Required for the website to function. Cannot be disabled."
    },
    "analytics": {
      "label": "Analytics Cookies",
      "description": "Help us understand how you use our website."
    },
    "marketing": {
      "label": "Marketing Cookies",
      "description": "Used for targeted advertising and social media."
    },
    "acceptAll": "Accept All",
    "rejectAll": "Reject All",
    "savePreferences": "Save Preferences",
    "learnMore": "Learn more in our <1>Cookie Policy</1>"
  },
  "gdprRights": {
    "title": "Your Data Rights",
    "description": "Under GDPR, you have the following rights:",
    "rights": {
      "access": {
        "title": "Right to Access",
        "description": "Request a copy of your personal data"
      },
      "rectification": {
        "title": "Right to Rectification",
        "description": "Correct inaccurate personal data"
      },
      "erasure": {
        "title": "Right to Erasure",
        "description": "Request deletion of your personal data"
      },
      "portability": {
        "title": "Right to Data Portability",
        "description": "Receive your data in a structured format"
      },
      "restriction": {
        "title": "Right to Restriction",
        "description": "Limit how we use your data"
      },
      "object": {
        "title": "Right to Object",
        "description": "Object to processing of your data"
      }
    },
    "exerciseRights": "Exercise Your Rights"
  }
}
```

---

### Phase 2: String Extraction from Components (Weeks 2-3, 10 days)

**Step 2.1: Create String Extraction Script**

Create: `frontend/scripts/extract-strings.ts`

```typescript
/**
 * Extract hardcoded strings from React components.
 * Identifies strings that need translation.
 */
import * as ts from 'typescript';
import * as fs from 'fs';
import * as path from 'path';

interface ExtractedString {
  file: string;
  line: number;
  column: number;
  text: string;
  context: string;
}

const extractedStrings: ExtractedString[] = [];

function extractStringsFromFile(filePath: string) {
  const sourceCode = fs.readFileSync(filePath, 'utf-8');
  const sourceFile = ts.createSourceFile(
    filePath,
    sourceCode,
    ts.ScriptTarget.Latest,
    true
  );

  function visit(node: ts.Node) {
    // Extract string literals in JSX
    if (ts.isJsxElement(node) || ts.isJsxSelfClosingElement(node)) {
      node.forEachChild((child) => {
        if (ts.isJsxText(child) && child.text.trim()) {
          const { line, character } = sourceFile.getLineAndCharacterOfPosition(child.pos);
          extractedStrings.push({
            file: filePath,
            line: line + 1,
            column: character + 1,
            text: child.text.trim(),
            context: 'jsx-text'
          });
        }
      });
    }

    // Extract string literals in attributes
    if (ts.isJsxAttribute(node) && node.initializer) {
      if (ts.isStringLiteral(node.initializer)) {
        const { line, character } = sourceFile.getLineAndCharacterOfPosition(node.pos);
        extractedStrings.push({
          file: filePath,
          line: line + 1,
          column: character + 1,
          text: node.initializer.text,
          context: `jsx-attr:${node.name.text}`
        });
      }
    }

    ts.forEachChild(node, visit);
  }

  visit(sourceFile);
}

// Scan all .tsx files
function scanDirectory(dir: string) {
  const files = fs.readdirSync(dir);

  for (const file of files) {
    const filePath = path.join(dir, file);
    const stat = fs.statSync(filePath);

    if (stat.isDirectory() && !file.startsWith('.') && file !== 'node_modules') {
      scanDirectory(filePath);
    } else if (file.endsWith('.tsx') || file.endsWith('.ts')) {
      extractStringsFromFile(filePath);
    }
  }
}

// Run extraction
scanDirectory('src');

// Output results
console.log(`Extracted ${extractedStrings.length} strings`);

// Write to CSV for review
const csv = extractedStrings.map(s =>
  `"${s.file}",${s.line},${s.column},"${s.text.replace(/"/g, '""')}","${s.context}"`
).join('\n');

fs.writeFileSync('extracted-strings.csv', `File,Line,Column,Text,Context\n${csv}`);
console.log('Saved to extracted-strings.csv');
```

Run:
```powershell
cd frontend
npx ts-node scripts/extract-strings.ts
```

**Step 2.2: Convert Component to Use Translations (Example)**

Before: `frontend/src/components/auth/LoginForm.tsx`

```typescript
export const LoginForm: React.FC = () => {
  return (
    <Box>
      <Typography variant="h4">Sign In to Serelo</Typography>
      <TextField label="Email Address" type="email" />
      <TextField label="Password" type="password" />
      <Button>Sign In</Button>
      <Link href="/forgot-password">Forgot password?</Link>
    </Box>
  );
};
```

After:

```typescript
import { useTranslation } from 'react-i18next';

export const LoginForm: React.FC = () => {
  const { t } = useTranslation('auth');

  return (
    <Box>
      <Typography variant="h4">{t('login.title')}</Typography>
      <TextField label={t('login.email')} type="email" />
      <TextField label={t('login.password')} type="password" />
      <Button>{t('login.submit')}</Button>
      <Link href="/forgot-password">{t('login.forgotPassword')}</Link>
    </Box>
  );
};
```

**Step 2.3: Convert All Components (Bulk Effort)**

Priority order for component conversion:
1. **Week 2:** Auth components, legal pages (cookie consent, privacy policy, GDPR rights)
2. **Week 3:** Dashboard, navigation, common components
3. **Week 4:** Post generation, project management
4. **Week 5:** Settings, admin pages

**Estimated:** 200+ components × 15 minutes average = 50 hours = 2 engineers × 2.5 weeks

---

### Phase 3: Backend i18n (Week 4, 5 days)

**Step 3.1: Install Python i18n Library**

```powershell
cd backend
pip install babel
```

**Step 3.2: Configure Backend i18n**

Create: `backend/app/core/i18n.py`

```python
"""
Backend i18n configuration.
Translates error messages, email templates, notifications.
"""
from babel import Locale
from babel.support import Translations
import json
import pathlib
from typing import Dict


class I18n:
    """Internationalization service."""

    def __init__(self):
        self.translations: Dict[str, dict] = {}
        self._load_translations()

    def _load_translations(self):
        """Load translations from JSON files."""
        locales_dir = pathlib.Path(__file__).parent.parent / 'locales'

        for locale_file in locales_dir.glob('*/messages.json'):
            locale = locale_file.parent.name
            with open(locale_file, 'r', encoding='utf-8') as f:
                self.translations[locale] = json.load(f)

    def t(self, key: str, locale: str = 'en-US', **kwargs) -> str:
        """
        Translate a key.

        Args:
            key: Translation key (e.g., "errors.validation.required")
            locale: Locale code (e.g., "en-US")
            **kwargs: Variables for string interpolation

        Returns:
            Translated string
        """
        # Get translation for locale (fallback to en-US)
        trans = self.translations.get(locale, self.translations.get('en-US', {}))

        # Navigate nested keys
        keys = key.split('.')
        value = trans
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k, key)
            else:
                return key

        # Interpolate variables
        if isinstance(value, str) and kwargs:
            try:
                return value.format(**kwargs)
            except KeyError:
                return value

        return value if isinstance(value, str) else key


# Global i18n instance
i18n = I18n()
```

**Step 3.3: Create Backend Translation Files**

Create: `backend/app/locales/en-US/messages.json`

```json
{
  "errors": {
    "validation": {
      "required": "This field is required",
      "email": "Invalid email address",
      "password": {
        "tooShort": "Password must be at least {min_length} characters",
        "noUppercase": "Password must contain an uppercase letter",
        "noLowercase": "Password must contain a lowercase letter",
        "noDigit": "Password must contain a digit",
        "noSpecial": "Password must contain a special character"
      }
    },
    "auth": {
      "invalidCredentials": "Invalid email or password",
      "accountLocked": "Account temporarily locked. Try again in {minutes} minutes.",
      "emailNotVerified": "Please verify your email address before logging in"
    },
    "generation": {
      "quotaExceeded": "You have exceeded your monthly generation quota",
      "invalidTopic": "Topic must be between {min_words} and {max_words} words",
      "sourcesRequired": "At least {min_sources} sources are required"
    }
  },
  "emails": {
    "passwordReset": {
      "subject": "Reset Your Password",
      "greeting": "Hello {name},",
      "body": "You requested a password reset. Click the link below to reset your password:",
      "linkText": "Reset Password",
      "expiry": "This link expires in {hours} hours.",
      "ignore": "If you didn't request this, you can safely ignore this email."
    },
    "exportReady": {
      "subject": "Your Data Export is Ready",
      "greeting": "Hello {name},",
      "body": "Your data export is ready for download.",
      "linkText": "Download Now",
      "expiry": "This link expires in {hours} hours."
    }
  }
}
```

**Step 3.4: Use Translations in API Responses**

Update: `backend/app/api/v1/auth.py`

```python
from app.core.i18n import i18n
from app.core.locale import get_user_locale


@router.post("/login")
async def login(
    credentials: LoginRequest,
    request: Request,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Login with localized error messages."""
    # Detect user locale from Accept-Language header
    locale = get_user_locale(request)

    # Authenticate user
    user = await authenticate_user(credentials.email, credentials.password, db)

    if not user:
        raise HTTPException(
            status_code=401,
            detail=i18n.t('errors.auth.invalidCredentials', locale=locale)
        )

    # Check if account is locked
    lockout_service = AccountLockoutService(db)
    is_locked, locked_until = await lockout_service.is_locked(credentials.email)

    if is_locked:
        minutes_remaining = int((locked_until - datetime.utcnow()).total_seconds() / 60) + 1
        raise HTTPException(
            status_code=429,
            detail=i18n.t(
                'errors.auth.accountLocked',
                locale=locale,
                minutes=minutes_remaining
            )
        )

    # ... rest of login logic
```

---

### Phase 4: Language Selector UI (Week 5, 2 days)

**Step 4.1: Create Language Selector Component**

Create: `frontend/src/components/common/LanguageSelector.tsx`

```typescript
import React from 'react';
import { useTranslation } from 'react-i18next';
import { Menu, MenuItem, Button, ListItemIcon, ListItemText } from '@mui/material';
import LanguageIcon from '@mui/icons-material/Language';

const languages = [
  { code: 'en-US', name: 'English', flag: '🇺🇸' },
  { code: 'af-ZA', name: 'Afrikaans', flag: '🇿🇦' },
  { code: 'de-DE', name: 'Deutsch', flag: '🇩🇪' },
  { code: 'fr-FR', name: 'Français', flag: '🇫🇷' },
];

export const LanguageSelector: React.FC = () => {
  const { i18n } = useTranslation();
  const [anchorEl, setAnchorEl] = React.useState<null | HTMLElement>(null);

  const currentLanguage = languages.find(lang => lang.code === i18n.language) || languages[0];

  const handleClick = (event: React.MouseEvent<HTMLElement>) => {
    setAnchorEl(event.currentTarget);
  };

  const handleClose = () => {
    setAnchorEl(null);
  };

  const handleLanguageChange = async (languageCode: string) => {
    await i18n.changeLanguage(languageCode);
    handleClose();

    // Persist to user settings (optional)
    // await api.patch('/users/me', { language: languageCode });
  };

  return (
    <>
      <Button
        onClick={handleClick}
        startIcon={<LanguageIcon />}
        sx={{ textTransform: 'none' }}
      >
        {currentLanguage.flag} {currentLanguage.name}
      </Button>

      <Menu
        anchorEl={anchorEl}
        open={Boolean(anchorEl)}
        onClose={handleClose}
      >
        {languages.map((language) => (
          <MenuItem
            key={language.code}
            selected={language.code === i18n.language}
            onClick={() => handleLanguageChange(language.code)}
          >
            <ListItemIcon sx={{ fontSize: 24 }}>
              {language.flag}
            </ListItemIcon>
            <ListItemText>{language.name}</ListItemText>
          </MenuItem>
        ))}
      </Menu>
    </>
  );
};
```

**Step 4.2: Add to Navigation**

Update: `frontend/src/components/layout/Header.tsx`

```typescript
import { LanguageSelector } from '../common/LanguageSelector';

export const Header: React.FC = () => {
  return (
    <AppBar>
      <Toolbar>
        {/* ... other header items ... */}
        <LanguageSelector />
      </Toolbar>
    </AppBar>
  );
};
```

---

### Phase 5: Professional Translation (Weeks 6-8, 15 days)

**Step 5.1: Export Strings for Translation**

```powershell
# Export all translation keys to spreadsheet
cd frontend
node scripts/export-for-translation.js

# Output: translation-keys.xlsx with columns:
# - Namespace
# - Key
# - English Text
# - Afrikaans (empty)
# - German (empty)
# - French (empty)
```

**Step 5.2: Professional Translation Services**

Options:
1. **Gengo** - $0.06-0.10/word, 1-2 days turnaround
2. **One Hour Translation** - $0.09/word, same day
3. **Freelance (Upwork/Fiverr)** - $0.03-0.05/word, varies

**Estimated Volume:**
- Common: ~500 strings
- Auth: ~200 strings
- Posts: ~300 strings
- Settings: ~200 strings
- Legal: ~400 strings (critical for GDPR)
- Errors: ~150 strings
- **Total:** ~1,750 strings × 50 words avg = 87,500 words

**Cost Estimate:**
- Afrikaans: 87,500 words × $0.06 = $5,250
- German: 87,500 words × $0.08 = $7,000
- French: 87,500 words × $0.08 = $7,000
- **Total:** $19,250 for all 3 languages

**Budget Optimization:**
- **Phase 1 (Critical):** Legal, auth, errors only = ~750 strings = $3,600
- **Phase 2 (Full):** All strings = $19,250

**Step 5.3: Import Translations**

```powershell
# Import translated spreadsheet back to JSON files
node scripts/import-translations.js translation-keys-translated.xlsx

# Updates:
# public/locales/af-ZA/*.json
# public/locales/de-DE/*.json
# public/locales/fr-FR/*.json
```

---

## Testing & Verification

### Test Language Switching

```typescript
// Test in browser console
// Change language dynamically
i18n.changeLanguage('de-DE');

// Verify translations loaded
i18n.t('auth:login.title'); // Should return German translation
```

### Test with Pseudo-Localization

```json
// Test file: public/locales/pseudo/common.json
// Helps identify untranslated strings
{
  "app.name": "[Šęřęļō]",
  "actions.save": "[Šåvę]"
}
```

---

## Verification Checklist

- [ ] react-i18next installed and configured
- [ ] Translation namespaces created
- [ ] All 200+ components converted to use `t()` function
- [ ] Backend i18n library configured
- [ ] Backend API responses localized
- [ ] Language selector in UI
- [ ] User language preference persisted
- [ ] Legal pages (cookie consent, privacy policy) translated
- [ ] Email templates translated
- [ ] Professional translations completed for priority languages
- [ ] Tested language switching in production
- [ ] GDPR compliance verified (information available in user's language)

---

## Success Criteria

This task is complete when:

1. ✅ i18n framework implemented (react-i18next + backend)
2. ✅ All UI components use translations (no hardcoded strings)
3. ✅ Language selector in header
4. ✅ Legal pages translated (GDPR compliance)
5. ✅ Backend error messages localized
6. ✅ Email templates support multiple languages
7. ✅ Professional translations completed for Afrikaans, German, French
8. ✅ User language preference persists across sessions
9. ✅ Tested with non-English users
10. ✅ GDPR Art. 12 compliance verified

**Estimated Total Time:** 6-8 weeks (2 frontend engineers + 1 backend engineer)
**Translation Cost:** $3,600 (critical) to $19,250 (full)

---

## Related Gaps

- **GAP-I02:** Locale-aware date/time (requires i18n framework)
- **GAP-I05:** Pluralization rules (ICU message format in i18next)
- **GAP-C08:** AI transparency (requires translation)
- **GAP-C05:** Cookie consent (granular categories need translation)

---

**Status:** � In Progress
**Assigned To:** Frontend Team, Backend Team
**Started:** 2025-10-21
**Completed:** [DATE]
**Verified By:** [TBD]
