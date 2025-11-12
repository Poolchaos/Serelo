# E2E Testing with Playwright + axe-core

## Overview

This document outlines the comprehensive End-to-End (E2E) testing implementation for Serelo's authentication flows using Playwright and axe-core for accessibility compliance.

## 🎯 **Objectives**

- **Quality Gate**: Ensure authentication flows work correctly across browsers
- **Accessibility Compliance**: Verify WCAG 2.1 AA compliance with automated testing
- **Regression Prevention**: Catch UI/UX regressions before they reach production
- **Cross-browser Compatibility**: Test across Chromium, Firefox, and WebKit
- **Mobile Responsiveness**: Validate mobile and tablet experiences

## 🛠️ **Technology Stack**

- **[Playwright](https://playwright.dev/)**: Modern E2E testing framework
- **[axe-core](https://github.com/dequelabs/axe-core)**: Accessibility testing engine
- **[@axe-core/playwright](https://github.com/dequelabs/axe-core/tree/develop/packages/playwright)**: Playwright integration for axe-core
- **TypeScript**: Type-safe test development
- **GitHub Actions**: Automated CI/CD testing

## 📁 **Project Structure**

```
frontend/
├── e2e/                          # E2E tests directory
│   ├── fixtures/                 # Shared test fixtures
│   │   └── index.ts              # Custom Playwright fixtures
│   ├── utils/                    # Test utilities
│   │   ├── accessibility.ts      # Accessibility testing helpers
│   │   ├── auth.ts               # Authentication helpers
│   │   └── api-mock.ts           # API mocking utilities
│   ├── auth.spec.ts              # Authentication flow tests
│   ├── accessibility.spec.ts     # Accessibility compliance tests
│   ├── global-setup.ts           # Global test setup
│   └── global-teardown.ts        # Global test cleanup
├── playwright.config.ts          # Playwright configuration
└── package.json                  # Updated with test scripts
```

## 🧪 **Test Categories**

### 1. Authentication Flow Tests (`auth.spec.ts`)

#### **Login Flow**
- ✅ Display login page correctly
- ✅ Handle successful login
- ✅ Handle failed login with invalid credentials
- ✅ Handle network errors during login
- ✅ Validate form fields
- ✅ Support keyboard navigation

#### **Registration Flow**
- ✅ Display registration page correctly
- ✅ Handle successful registration
- ✅ Handle registration with existing email
- ✅ Validate password confirmation

#### **Password Reset Flow**
- ✅ Handle password reset request
- ✅ Handle password reset confirmation

#### **Session Management**
- ✅ Handle automatic logout on token expiry
- ✅ Handle successful logout

### 2. Accessibility Tests (`accessibility.spec.ts`)

#### **WCAG 2.1 AA Compliance**
- ✅ Login page accessibility scan
- ✅ Registration page accessibility scan
- ✅ Screen reader support verification
- ✅ Focus management testing
- ✅ Skip links functionality

#### **Error Handling Accessibility**
- ✅ Form validation error announcements
- ✅ Clear error descriptions
- ✅ ARIA live regions for dynamic content

#### **Color and Contrast**
- ✅ Color contrast ratio compliance
- ✅ Information not conveyed by color alone

#### **Mobile and Touch**
- ✅ Mobile device accessibility
- ✅ Touch target size validation
- ✅ Orientation change handling

## 🔧 **Setup and Installation**

### 1. Install Dependencies

```bash
cd frontend
npm install --save-dev @playwright/test @axe-core/playwright axe-core
```

### 2. Install Playwright Browsers

```bash
npx playwright install
```

### 3. Run Tests

```bash
# Run all E2E tests
npm run test:e2e

# Run with visible browser
npm run test:e2e:headed

# Run with Playwright UI
npm run test:e2e:ui

# Debug tests
npm run test:e2e:debug

# View test report
npm run test:e2e:report
```

## 🎭 **Available Test Scripts**

| Script | Description |
|--------|-------------|
| `test:e2e` | Run all E2E tests headlessly |
| `test:e2e:headed` | Run tests with visible browser |
| `test:e2e:ui` | Run tests with Playwright UI mode |
| `test:e2e:debug` | Debug tests step-by-step |
| `test:e2e:report` | Open HTML test report |

## 🔧 **Test Utilities**

### AuthUtils Class

Provides reusable authentication functions:

```typescript
const authUtils = new AuthUtils(page);

// Navigate to login page
await authUtils.navigateToLogin();

// Perform login
await authUtils.login('user@example.com', 'password');

// Check authentication state
const isAuth = await authUtils.isAuthenticated();

// Logout user
await authUtils.logout();

// Clear auth data
await authUtils.clearAuthData();
```

### AccessibilityUtils Class

Comprehensive accessibility testing:

```typescript
const accessibilityUtils = new AccessibilityUtils(page);

// Run full accessibility scan
const results = await accessibilityUtils.scanForAccessibilityViolations();

// Check specific features
const features = await accessibilityUtils.checkAccessibilityFeatures();

// Test keyboard navigation
const keyboardWorks = await accessibilityUtils.testKeyboardNavigation();
```

### ApiMockUtils Class

API response mocking for testing:

```typescript
const apiMockUtils = new ApiMockUtils(page);

// Mock successful login
await apiMockUtils.mockSuccessfulLogin();

// Mock failed login
await apiMockUtils.mockFailedLogin('Invalid credentials');

// Mock network errors
await apiMockUtils.mockNetworkError('**/api/v1/auth/login', 'server_error');
```

## 🚀 **CI/CD Integration**

### GitHub Actions Workflow

The `.github/workflows/frontend-e2e.yml` workflow runs:

1. **Multi-browser Testing**: Chrome, Firefox, Safari
2. **Accessibility Audit**: Dedicated axe-core testing
3. **Mobile Testing**: Mobile Chrome and Safari viewports
4. **Test Reports**: HTML reports with screenshots and videos

### Workflow Triggers

- Push to `main` or `develop` branches
- Pull requests targeting `main` or `develop`
- Changes to frontend code or workflow files

## 📊 **Test Reports**

### HTML Reports

Playwright generates comprehensive HTML reports including:

- ✅ Test execution timeline
- 📸 Screenshots on failure
- 🎥 Video recordings
- 📋 Detailed error logs
- 🔍 Network activity traces

### Accessibility Reports

axe-core integration provides:

- 🎯 WCAG violation details
- 💡 Remediation suggestions
- 📈 Compliance scoring
- 🔗 WCAG guideline references

## 🛡️ **Best Practices**

### 1. Test Data Management
- Use unique test data for each test run
- Clear test data in global teardown
- Mock external API dependencies

### 2. Page Object Model
- Encapsulate page interactions in utility classes
- Maintain reusable component selectors
- Abstract common workflows

### 3. Accessibility Testing
- Run accessibility scans on every page
- Test keyboard navigation flows
- Verify screen reader compatibility
- Check color contrast compliance

### 4. Error Handling
- Test both success and failure scenarios
- Verify error message clarity
- Test network failure recovery

### 5. Cross-browser Compatibility
- Test critical flows on all browsers
- Handle browser-specific behaviors
- Verify mobile responsiveness

## 🔍 **Debugging Tests**

### Local Development

```bash
# Run specific test file
npx playwright test auth.spec.ts

# Run specific test
npx playwright test -g "should handle successful login"

# Debug mode with browser
npx playwright test --debug

# Run with trace
npx playwright test --trace on
```

### CI/CD Debugging

- Check workflow artifacts for screenshots
- Review HTML test reports
- Examine network traces
- Analyze accessibility scan results

## 📈 **Metrics and Monitoring**

### Key Metrics Tracked

- ✅ Test pass/fail rates
- ⏱️ Test execution times
- 🎯 Accessibility compliance scores
- 🌐 Cross-browser compatibility
- 📱 Mobile responsiveness

### Success Criteria

- **100% accessibility compliance** (WCAG 2.1 AA)
- **Cross-browser compatibility** (Chrome, Firefox, Safari)
- **Mobile responsiveness** (iOS and Android viewports)
- **Fast execution** (< 5 minutes total runtime)

## 🔮 **Future Enhancements**

### Planned Improvements

1. **Visual Regression Testing**: Screenshot comparison
2. **Performance Testing**: Core Web Vitals monitoring
3. **Internationalization Testing**: Multi-language support
4. **Advanced User Flows**: Complete user journeys
5. **Integration Testing**: End-to-end API testing

### Expansion Areas

- **Dashboard functionality testing**
- **Project management workflows**
- **Billing and subscription flows**
- **Content generation testing**
- **Export functionality validation**

---

## 📚 **Resources**

- [Playwright Documentation](https://playwright.dev/docs/intro)
- [axe-core Documentation](https://github.com/dequelabs/axe-core)
- [WCAG 2.1 Guidelines](https://www.w3.org/WAI/WCAG21/quickref/)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)

This comprehensive E2E testing setup provides a solid foundation for maintaining high-quality, accessible frontend code throughout the development lifecycle.