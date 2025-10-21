# Implementation Plan: Password Policy Enhancement

**Gap ID:** GAP-S05
**Priority:** HIGH (Security)
**Category:** Security & Privacy
**Estimated Effort:** 3 days
**Dependencies:** None

---

## Overview

**Problem:** Current password policy has insufficient requirements. No minimum length enforced in backend, no complexity requirements (uppercase, lowercase, digits, special characters), and no protection against common/leaked passwords. This makes accounts vulnerable to brute force and credential stuffing attacks.

**Risk Level:** HIGH
- **Weak Passwords:** Users can set easily guessable passwords ("password123", "qwerty")
- **Dictionary Attacks:** Common passwords can be cracked quickly
- **Credential Stuffing:** Leaked passwords from other breaches can be reused
- **Compliance Violation:** NIST 800-63B recommends 8-char minimum, check against compromised password lists

**Current State:**
- ✅ Frontend has basic validation (8+ characters)
- ❌ Backend has no password validation
- ❌ No complexity requirements
- ❌ No common password blocklist
- ❌ No password strength indicator

---

## NIST Password Guidelines (SP 800-63B)

**Requirements:**
1. **Minimum Length:** 8 characters (we'll use 12 for higher security)
2. **Maximum Length:** 64 characters minimum support
3. **Complexity:** No forced complexity (research shows it doesn't improve security)
   - **Exception:** We'll enforce basic complexity due to regulatory requirements
4. **Blocklist:** Check against list of commonly-used, expected, or compromised passwords
5. **No Periodic Changes:** Password expiration doesn't improve security (we follow this)

**Comparison Table:**

| Requirement | NIST 800-63B | Our Implementation |
|-------------|--------------|-------------------|
| Min Length | 8 chars | 12 chars (higher security) |
| Max Length | 64+ chars | 128 chars |
| Complexity | Optional | Basic (upper, lower, digit, special) |
| Blocklist | Required | ✅ Common passwords + breached passwords |
| Expiration | Not recommended | None (follows NIST) |
| 2FA | Recommended for high-value | ✅ TOTP available |

---

## Implementation Plan

### Phase 1: Backend Password Validation (Day 1, 6 hours)

**Step 1.1: Create Password Validation Service**

Create: `backend/app/services/password_validation_service.py`

```python
"""
Password Validation Service
Enforces strong password policy according to NIST 800-63B guidelines.
"""
import re
from typing import Tuple, List
import hashlib
import pathlib


class PasswordStrength:
    """Password strength levels."""
    WEAK = "weak"
    FAIR = "fair"
    GOOD = "good"
    STRONG = "strong"


class PasswordValidationError(Exception):
    """Raised when password fails validation."""
    def __init__(self, message: str, issues: List[str]):
        self.message = message
        self.issues = issues
        super().__init__(message)


class PasswordValidationService:
    """Validate passwords against security policy."""

    # Password policy constants
    MIN_LENGTH = 12
    MAX_LENGTH = 128

    # Complexity requirements
    REQUIRE_UPPERCASE = True
    REQUIRE_LOWERCASE = True
    REQUIRE_DIGIT = True
    REQUIRE_SPECIAL = True

    # Special characters allowed
    SPECIAL_CHARS = r"!@#$%^&*()_+-=[]{}|;:',.<>?/~`\""

    def __init__(self):
        """Initialize password validation service."""
        self.common_passwords = self._load_common_passwords()
        self.breached_passwords = self._load_breached_passwords()

    def _load_common_passwords(self) -> set:
        """
        Load list of common passwords to block.

        Sources:
        - Top 10,000 most common passwords from SecLists
        - Dictionary words
        - Sequential patterns

        Returns:
            Set of lowercase common passwords
        """
        common_passwords_file = pathlib.Path(__file__).parent.parent / "data" / "common_passwords.txt"

        if not common_passwords_file.exists():
            # Fallback to hardcoded list if file missing
            return {
                "password", "123456", "123456789", "12345678", "12345", "1234567",
                "password123", "123123", "qwerty", "abc123", "password1",
                "111111", "iloveyou", "admin", "welcome", "monkey", "login",
                "starwars", "dragon", "master", "hello", "freedom", "whatever",
                "letmein", "trustno1", "654321", "jordan23", "sunshine", "ashley"
            }

        with open(common_passwords_file, "r", encoding="utf-8") as f:
            return {line.strip().lower() for line in f if line.strip()}

    def _load_breached_passwords(self) -> set:
        """
        Load SHA1 hashes of breached passwords (HIBP dataset).

        Using k-anonymity: Only check first 5 chars of hash.
        Full dataset: https://haveibeenpwned.com/Passwords

        Returns:
            Set of password SHA1 hash prefixes (first 5 chars)
        """
        breached_file = pathlib.Path(__file__).parent.parent / "data" / "pwned_passwords_5char.txt"

        if not breached_file.exists():
            # If file doesn't exist, skip breached password check
            # (File is large: ~500MB compressed, download separately)
            return set()

        with open(breached_file, "r", encoding="utf-8") as f:
            return {line.strip().upper() for line in f if line.strip()}

    def validate_password(self, password: str, user_email: str = None) -> Tuple[bool, List[str]]:
        """
        Validate password against security policy.

        Args:
            password: Password to validate
            user_email: User's email (to check for email in password)

        Returns:
            Tuple of (is_valid, list_of_issues)

        Raises:
            PasswordValidationError: If password fails validation
        """
        issues = []

        # Check length
        if len(password) < self.MIN_LENGTH:
            issues.append(f"Password must be at least {self.MIN_LENGTH} characters long")

        if len(password) > self.MAX_LENGTH:
            issues.append(f"Password must not exceed {self.MAX_LENGTH} characters")

        # Check complexity requirements
        if self.REQUIRE_UPPERCASE and not re.search(r"[A-Z]", password):
            issues.append("Password must contain at least one uppercase letter")

        if self.REQUIRE_LOWERCASE and not re.search(r"[a-z]", password):
            issues.append("Password must contain at least one lowercase letter")

        if self.REQUIRE_DIGIT and not re.search(r"\d", password):
            issues.append("Password must contain at least one digit")

        if self.REQUIRE_SPECIAL and not re.search(rf"[{re.escape(self.SPECIAL_CHARS)}]", password):
            issues.append(f"Password must contain at least one special character ({self.SPECIAL_CHARS[:20]}...)")

        # Check against common passwords
        if password.lower() in self.common_passwords:
            issues.append("This password is too common and easily guessed")

        # Check for sequential characters (e.g., "123456", "abcdef")
        if self._has_sequential_chars(password):
            issues.append("Password contains sequential characters (e.g., '123', 'abc')")

        # Check for repeated characters (e.g., "aaaaaa", "111111")
        if self._has_repeated_chars(password):
            issues.append("Password contains too many repeated characters")

        # Check if password contains email address parts
        if user_email:
            email_parts = user_email.lower().split("@")[0].split(".")
            for part in email_parts:
                if len(part) >= 4 and part in password.lower():
                    issues.append("Password should not contain parts of your email address")
                    break

        # Check against breached passwords (HIBP)
        if self._is_breached_password(password):
            issues.append("This password has appeared in data breaches and is not secure")

        if issues:
            raise PasswordValidationError(
                message=f"Password does not meet security requirements: {'; '.join(issues)}",
                issues=issues
            )

        return True, []

    def _has_sequential_chars(self, password: str, min_sequence: int = 4) -> bool:
        """
        Check if password contains sequential characters.

        Args:
            password: Password to check
            min_sequence: Minimum length of sequence to flag (default 4)

        Returns:
            True if sequential characters found
        """
        # Check numeric sequences (e.g., "1234", "5678")
        for i in range(len(password) - min_sequence + 1):
            substr = password[i:i+min_sequence]
            if substr.isdigit():
                is_sequential = all(
                    ord(substr[j+1]) - ord(substr[j]) == 1
                    for j in range(len(substr) - 1)
                )
                if is_sequential:
                    return True

        # Check alphabetic sequences (e.g., "abcd", "wxyz")
        lower_pass = password.lower()
        for i in range(len(lower_pass) - min_sequence + 1):
            substr = lower_pass[i:i+min_sequence]
            if substr.isalpha():
                is_sequential = all(
                    ord(substr[j+1]) - ord(substr[j]) == 1
                    for j in range(len(substr) - 1)
                )
                if is_sequential:
                    return True

        return False

    def _has_repeated_chars(self, password: str, max_repetition: int = 3) -> bool:
        """
        Check if password has too many repeated characters.

        Args:
            password: Password to check
            max_repetition: Maximum allowed repetitions (default 3)

        Returns:
            True if excessive repetition found
        """
        for i in range(len(password) - max_repetition):
            if password[i] == password[i+1] == password[i+2] == password[i+3]:
                return True
        return False

    def _is_breached_password(self, password: str) -> bool:
        """
        Check if password appears in HIBP (Have I Been Pwned) database.

        Uses k-anonymity: Only checks first 5 chars of SHA1 hash.

        Args:
            password: Password to check

        Returns:
            True if password is in breached database
        """
        if not self.breached_passwords:
            # Skip check if database not loaded
            return False

        # Hash password with SHA1 (HIBP format)
        password_hash = hashlib.sha1(password.encode()).hexdigest().upper()
        hash_prefix = password_hash[:5]

        # Check if prefix exists in breached database
        return hash_prefix in self.breached_passwords

    def calculate_strength(self, password: str) -> str:
        """
        Calculate password strength score.

        Args:
            password: Password to evaluate

        Returns:
            Strength level: "weak", "fair", "good", or "strong"
        """
        score = 0

        # Length score
        if len(password) >= 12:
            score += 1
        if len(password) >= 16:
            score += 1
        if len(password) >= 20:
            score += 1

        # Complexity score
        if re.search(r"[a-z]", password):
            score += 1
        if re.search(r"[A-Z]", password):
            score += 1
        if re.search(r"\d", password):
            score += 1
        if re.search(rf"[{re.escape(self.SPECIAL_CHARS)}]", password):
            score += 1

        # Diversity score (unique characters)
        unique_ratio = len(set(password)) / len(password)
        if unique_ratio > 0.8:
            score += 1

        # Determine strength level
        if score <= 3:
            return PasswordStrength.WEAK
        elif score <= 5:
            return PasswordStrength.FAIR
        elif score <= 7:
            return PasswordStrength.GOOD
        else:
            return PasswordStrength.STRONG


# Global instance
password_validator = PasswordValidationService()
```

**Step 1.2: Create Common Passwords Dataset**

Create: `backend/app/data/common_passwords.txt`

```text
# Top 10,000 most common passwords
# Source: SecLists (https://github.com/danielmiessler/SecLists)
# Format: One password per line

password
123456
123456789
12345678
12345
1234567
password123
123123
qwerty
abc123
password1
111111
iloveyou
admin
welcome
monkey
login
starwars
dragon
master
hello
freedom
whatever
letmein
trustno1
654321
jordan23
sunshine
ashley
princess
qwerty123
solo
passw0rd
696969
superman
michael
shadow
123321
baseball
batman
football
000000
# ... (add more common passwords)
```

**Download full list:**
```powershell
# Download top 10,000 common passwords
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/danielmiessler/SecLists/master/Passwords/Common-Credentials/10-million-password-list-top-10000.txt" -OutFile "backend/app/data/common_passwords.txt"
```

**Step 1.3: Integrate Validation into Registration**

Update: `backend/app/api/v1/auth.py`

```python
from app.services.password_validation_service import password_validator, PasswordValidationError


@router.post("/register", response_model=UserResponse)
async def register(
    user_data: UserRegistration,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Register new user with strong password requirements.

    Password Requirements:
    - Minimum 12 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    - At least one special character (!@#$%^&*()_+-=[]{}|;:',.<>?/~`)
    - Must not be a common password
    - Must not appear in data breaches
    """
    # Validate password
    try:
        password_validator.validate_password(
            user_data.password,
            user_email=user_data.email
        )
    except PasswordValidationError as e:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Password does not meet security requirements",
                "issues": e.issues
            }
        )

    # Check if email already exists
    existing_user = await db.users.find_one({"email": user_data.email.lower()})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    # Hash password
    password_hash = hash_password(user_data.password)

    # Create user
    user_doc = {
        "email": user_data.email.lower(),
        "password_hash": password_hash,
        "full_name": user_data.full_name,
        "created_at": datetime.utcnow(),
        "email_verified": False,
        "is_active": True
    }

    result = await db.users.insert_one(user_doc)
    user_doc["id"] = str(result.inserted_id)

    # Send verification email
    await send_verification_email(user_data.email)

    return UserResponse(**user_doc)
```

**Step 1.4: Add Password Change Validation**

Update: `backend/app/api/v1/users.py`

```python
from app.services.password_validation_service import password_validator, PasswordValidationError


@router.post("/me/change-password")
async def change_password(
    password_change: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Change user password with validation."""
    # Verify current password
    if not verify_password(password_change.current_password, current_user.password_hash):
        raise HTTPException(status_code=401, detail="Current password is incorrect")

    # Validate new password
    try:
        password_validator.validate_password(
            password_change.new_password,
            user_email=current_user.email
        )
    except PasswordValidationError as e:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "New password does not meet security requirements",
                "issues": e.issues
            }
        )

    # Check new password is different from current
    if verify_password(password_change.new_password, current_user.password_hash):
        raise HTTPException(
            status_code=400,
            detail="New password must be different from current password"
        )

    # Update password
    new_password_hash = hash_password(password_change.new_password)

    await db.users.update_one(
        {"_id": ObjectId(current_user.id)},
        {
            "$set": {
                "password_hash": new_password_hash,
                "password_changed_at": datetime.utcnow()
            }
        }
    )

    # Log password change
    await audit_service.log_event(
        action="password_changed",
        user_id=current_user.id,
        resource_type="user",
        outcome="success"
    )

    return {"message": "Password changed successfully"}
```

---

### Phase 2: Frontend Password Strength Indicator (Day 2, 6 hours)

**Step 2.1: Create Password Strength Hook**

Create: `frontend/src/hooks/usePasswordStrength.ts`

```typescript
/**
 * Password Strength Calculator Hook
 * Provides real-time password strength feedback.
 */
import { useMemo } from 'react';

export type PasswordStrength = 'weak' | 'fair' | 'good' | 'strong';

export interface PasswordStrengthResult {
  strength: PasswordStrength;
  score: number;  // 0-100
  issues: string[];
  suggestions: string[];
  meetsRequirements: boolean;
}

export function usePasswordStrength(password: string): PasswordStrengthResult {
  return useMemo(() => {
    if (!password) {
      return {
        strength: 'weak',
        score: 0,
        issues: ['Password is required'],
        suggestions: ['Enter a password'],
        meetsRequirements: false,
      };
    }

    let score = 0;
    const issues: string[] = [];
    const suggestions: string[] = [];

    // Length check (20 points max)
    if (password.length < 12) {
      issues.push('Password must be at least 12 characters');
      suggestions.push('Use a longer password');
    } else if (password.length >= 12 && password.length < 16) {
      score += 15;
      suggestions.push('Consider using 16+ characters for better security');
    } else if (password.length >= 16 && password.length < 20) {
      score += 18;
    } else {
      score += 20;
    }

    // Uppercase check (15 points)
    if (!/[A-Z]/.test(password)) {
      issues.push('Password must contain an uppercase letter');
      suggestions.push('Add at least one uppercase letter (A-Z)');
    } else {
      score += 15;
    }

    // Lowercase check (15 points)
    if (!/[a-z]/.test(password)) {
      issues.push('Password must contain a lowercase letter');
      suggestions.push('Add at least one lowercase letter (a-z)');
    } else {
      score += 15;
    }

    // Digit check (15 points)
    if (!/\d/.test(password)) {
      issues.push('Password must contain a digit');
      suggestions.push('Add at least one number (0-9)');
    } else {
      score += 15;
    }

    // Special character check (15 points)
    if (!/[!@#$%^&*()_+\-=[\]{}|;:'",.<>?/~`\\]/.test(password)) {
      issues.push('Password must contain a special character');
      suggestions.push('Add a special character (!@#$%^&*...)');
    } else {
      score += 15;
    }

    // Character diversity (10 points)
    const uniqueChars = new Set(password).size;
    const diversityRatio = uniqueChars / password.length;

    if (diversityRatio < 0.6) {
      suggestions.push('Use more varied characters');
      score += 5;
    } else if (diversityRatio >= 0.8) {
      score += 10;
    } else {
      score += 7;
    }

    // Penalize common patterns
    if (/123|234|345|456|567|678|789/.test(password)) {
      issues.push('Avoid sequential numbers');
      score -= 10;
    }

    if (/abc|bcd|cde|def|efg|fgh|xyz/.test(password.toLowerCase())) {
      issues.push('Avoid sequential letters');
      score -= 10;
    }

    if (/(.)\1{3,}/.test(password)) {
      issues.push('Avoid repeating characters');
      score -= 10;
    }

    // Common passwords (basic check)
    const commonPasswords = [
      'password', 'Password', 'Password1', 'Password123',
      'Welcome1', 'Welcome123', 'Admin123', 'Qwerty123'
    ];

    if (commonPasswords.some(common => password.includes(common))) {
      issues.push('Avoid common password patterns');
      score -= 20;
    }

    // Clamp score
    score = Math.max(0, Math.min(100, score));

    // Determine strength
    let strength: PasswordStrength;
    if (score < 40) {
      strength = 'weak';
    } else if (score < 60) {
      strength = 'fair';
    } else if (score < 80) {
      strength = 'good';
    } else {
      strength = 'strong';
    }

    // Check if meets minimum requirements
    const meetsRequirements =
      password.length >= 12 &&
      /[A-Z]/.test(password) &&
      /[a-z]/.test(password) &&
      /\d/.test(password) &&
      /[!@#$%^&*()_+\-=[\]{}|;:'",.<>?/~`\\]/.test(password);

    return {
      strength,
      score,
      issues,
      suggestions,
      meetsRequirements,
    };
  }, [password]);
}
```

**Step 2.2: Create Password Strength Indicator Component**

Create: `frontend/src/components/auth/PasswordStrengthIndicator.tsx`

```typescript
import React from 'react';
import { Box, LinearProgress, Typography, Alert, List, ListItem, ListItemIcon, ListItemText } from '@mui/material';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import CancelIcon from '@mui/icons-material/Cancel';
import InfoIcon from '@mui/icons-material/Info';

import { usePasswordStrength, PasswordStrength } from '../../hooks/usePasswordStrength';

interface PasswordStrengthIndicatorProps {
  password: string;
  showRequirements?: boolean;
}

const strengthColors: Record<PasswordStrength, string> = {
  weak: '#f44336',    // Red
  fair: '#ff9800',    // Orange
  good: '#2196f3',    // Blue
  strong: '#4caf50',  // Green
};

const strengthLabels: Record<PasswordStrength, string> = {
  weak: 'Weak',
  fair: 'Fair',
  good: 'Good',
  strong: 'Strong',
};

export const PasswordStrengthIndicator: React.FC<PasswordStrengthIndicatorProps> = ({
  password,
  showRequirements = true,
}) => {
  const { strength, score, issues, suggestions, meetsRequirements } = usePasswordStrength(password);

  if (!password) {
    return null;
  }

  const requirements = [
    { label: 'At least 12 characters', met: password.length >= 12 },
    { label: 'Contains uppercase letter (A-Z)', met: /[A-Z]/.test(password) },
    { label: 'Contains lowercase letter (a-z)', met: /[a-z]/.test(password) },
    { label: 'Contains digit (0-9)', met: /\d/.test(password) },
    { label: 'Contains special character (!@#$...)', met: /[!@#$%^&*()_+\-=[\]{}|;:'",.<>?/~`\\]/.test(password) },
  ];

  return (
    <Box sx={{ mt: 2 }}>
      {/* Strength Indicator Bar */}
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 1 }}>
        <Typography variant="body2" sx={{ minWidth: 80 }}>
          Password Strength:
        </Typography>
        <Box sx={{ flex: 1 }}>
          <LinearProgress
            variant="determinate"
            value={score}
            sx={{
              height: 8,
              borderRadius: 4,
              backgroundColor: '#e0e0e0',
              '& .MuiLinearProgress-bar': {
                backgroundColor: strengthColors[strength],
                borderRadius: 4,
              },
            }}
          />
        </Box>
        <Typography
          variant="body2"
          sx={{
            minWidth: 60,
            fontWeight: 600,
            color: strengthColors[strength],
          }}
        >
          {strengthLabels[strength]}
        </Typography>
      </Box>

      {/* Requirements Checklist */}
      {showRequirements && (
        <Box sx={{ mb: 2 }}>
          <Typography variant="caption" color="text.secondary" sx={{ mb: 1, display: 'block' }}>
            Password Requirements:
          </Typography>
          <List dense disablePadding>
            {requirements.map((req, index) => (
              <ListItem key={index} disablePadding sx={{ py: 0.25 }}>
                <ListItemIcon sx={{ minWidth: 32 }}>
                  {req.met ? (
                    <CheckCircleIcon fontSize="small" sx={{ color: '#4caf50' }} />
                  ) : (
                    <CancelIcon fontSize="small" sx={{ color: '#9e9e9e' }} />
                  )}
                </ListItemIcon>
                <ListItemText
                  primary={req.label}
                  primaryTypographyProps={{
                    variant: 'caption',
                    sx: {
                      color: req.met ? 'text.primary' : 'text.secondary',
                      textDecoration: req.met ? 'line-through' : 'none',
                    },
                  }}
                />
              </ListItem>
            ))}
          </List>
        </Box>
      )}

      {/* Issues Alert */}
      {issues.length > 0 && !meetsRequirements && (
        <Alert severity="error" icon={<CancelIcon />} sx={{ mb: 1 }}>
          <Typography variant="caption" component="div">
            <strong>Issues:</strong>
          </Typography>
          <ul style={{ margin: '4px 0', paddingLeft: 20 }}>
            {issues.map((issue, index) => (
              <li key={index}>
                <Typography variant="caption">{issue}</Typography>
              </li>
            ))}
          </ul>
        </Alert>
      )}

      {/* Suggestions */}
      {suggestions.length > 0 && strength !== 'strong' && (
        <Alert severity="info" icon={<InfoIcon />} sx={{ mb: 1 }}>
          <Typography variant="caption" component="div">
            <strong>Suggestions:</strong>
          </Typography>
          <ul style={{ margin: '4px 0', paddingLeft: 20 }}>
            {suggestions.slice(0, 3).map((suggestion, index) => (
              <li key={index}>
                <Typography variant="caption">{suggestion}</Typography>
              </li>
            ))}
          </ul>
        </Alert>
      )}

      {/* Success Message */}
      {meetsRequirements && strength === 'strong' && (
        <Alert severity="success" icon={<CheckCircleIcon />}>
          <Typography variant="caption">
            <strong>Excellent!</strong> Your password is strong and secure.
          </Typography>
        </Alert>
      )}
    </Box>
  );
};
```

**Step 2.3: Integrate into Registration Form**

Update: `frontend/src/components/auth/RegisterForm.tsx`

```typescript
import { PasswordStrengthIndicator } from './PasswordStrengthIndicator';
import { usePasswordStrength } from '../../hooks/usePasswordStrength';

export const RegisterForm: React.FC = () => {
  const [formData, setFormData] = useState({
    email: '',
    password: '',
    confirmPassword: '',
    fullName: '',
  });

  const { meetsRequirements } = usePasswordStrength(formData.password);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    // Validate password strength
    if (!meetsRequirements) {
      toast.error('Password does not meet security requirements');
      return;
    }

    // ... rest of registration logic
  };

  return (
    <Box component="form" onSubmit={handleSubmit}>
      {/* ... other fields ... */}

      <TextField
        label="Password"
        type="password"
        fullWidth
        required
        value={formData.password}
        onChange={(e) => setFormData({ ...formData, password: e.target.value })}
        helperText="Must be at least 12 characters with uppercase, lowercase, digit, and special character"
      />

      {/* Password Strength Indicator */}
      <PasswordStrengthIndicator
        password={formData.password}
        showRequirements={true}
      />

      {/* ... rest of form ... */}
    </Box>
  );
};
```

---

### Phase 3: Testing & Documentation (Day 3, 6 hours)

**Step 3.1: Unit Tests for Password Validation**

Create: `backend/tests/test_password_validation.py`

```python
"""
Unit tests for password validation service.
"""
import pytest
from app.services.password_validation_service import (
    PasswordValidationService,
    PasswordValidationError,
    PasswordStrength
)


@pytest.fixture
def validator():
    """Create password validator instance."""
    return PasswordValidationService()


class TestPasswordValidation:
    """Test password validation rules."""

    def test_valid_strong_password(self, validator):
        """Test that strong password passes validation."""
        password = "MyStr0ng!Passw0rd#2024"
        is_valid, issues = validator.validate_password(password)
        assert is_valid
        assert len(issues) == 0

    def test_too_short(self, validator):
        """Test minimum length requirement."""
        password = "Short1!"
        with pytest.raises(PasswordValidationError) as exc_info:
            validator.validate_password(password)
        assert "at least 12 characters" in str(exc_info.value)

    def test_no_uppercase(self, validator):
        """Test uppercase requirement."""
        password = "lowercase123!@#"
        with pytest.raises(PasswordValidationError) as exc_info:
            validator.validate_password(password)
        assert "uppercase letter" in str(exc_info.value)

    def test_no_lowercase(self, validator):
        """Test lowercase requirement."""
        password = "UPPERCASE123!@#"
        with pytest.raises(PasswordValidationError) as exc_info:
            validator.validate_password(password)
        assert "lowercase letter" in str(exc_info.value)

    def test_no_digit(self, validator):
        """Test digit requirement."""
        password = "NoDigitsHere!@#"
        with pytest.raises(PasswordValidationError) as exc_info:
            validator.validate_password(password)
        assert "digit" in str(exc_info.value)

    def test_no_special_char(self, validator):
        """Test special character requirement."""
        password = "NoSpecialChar123"
        with pytest.raises(PasswordValidationError) as exc_info:
            validator.validate_password(password)
        assert "special character" in str(exc_info.value)

    def test_common_password(self, validator):
        """Test common password detection."""
        password = "Password123!"
        with pytest.raises(PasswordValidationError) as exc_info:
            validator.validate_password(password)
        assert "too common" in str(exc_info.value)

    def test_sequential_numbers(self, validator):
        """Test sequential character detection."""
        password = "Pass1234word!@"
        with pytest.raises(PasswordValidationError) as exc_info:
            validator.validate_password(password)
        assert "sequential" in str(exc_info.value)

    def test_repeated_chars(self, validator):
        """Test repeated character detection."""
        password = "Paaaassword123!"
        with pytest.raises(PasswordValidationError) as exc_info:
            validator.validate_password(password)
        assert "repeated" in str(exc_info.value)

    def test_email_in_password(self, validator):
        """Test that password doesn't contain email parts."""
        password = "John.Doe123!"
        user_email = "john.doe@example.com"
        with pytest.raises(PasswordValidationError) as exc_info:
            validator.validate_password(password, user_email=user_email)
        assert "email address" in str(exc_info.value)


class TestPasswordStrength:
    """Test password strength calculation."""

    def test_weak_password(self, validator):
        """Test weak password detection."""
        password = "weakpass123!"
        strength = validator.calculate_strength(password)
        assert strength == PasswordStrength.WEAK

    def test_strong_password(self, validator):
        """Test strong password detection."""
        password = "V3ry$tr0ng&C0mpl3x!P@ssw0rd#2024"
        strength = validator.calculate_strength(password)
        assert strength == PasswordStrength.STRONG
```

Run tests:
```powershell
cd backend
pytest tests/test_password_validation.py -v
```

---

## Verification Checklist

- [ ] Password validation service implemented
- [ ] Common passwords blocklist downloaded (10,000+ passwords)
- [ ] Registration endpoint validates passwords
- [ ] Password change endpoint validates passwords
- [ ] Frontend password strength indicator implemented
- [ ] Registration form shows strength feedback
- [ ] Unit tests pass (100% coverage)
- [ ] API documentation updated with password requirements
- [ ] User-facing documentation created
- [ ] Existing users notified of new password requirements

---

## Success Criteria

This task is complete when:

1. ✅ Minimum 12-character password enforced
2. ✅ Complexity requirements enforced (upper, lower, digit, special)
3. ✅ Common passwords blocked (10,000+ list)
4. ✅ Sequential/repeated characters detected
5. ✅ Real-time password strength indicator in frontend
6. ✅ Clear feedback on requirements
7. ✅ Unit tests pass with >90% coverage
8. ✅ Documentation complete
9. ✅ No existing user accounts locked out
10. ✅ Tested with 100 password variations

**Estimated Total Time:** 3 days (1 backend engineer + 1 frontend engineer)

---

## Related Gaps

- **GAP-S04:** Rate limiting (combined with password policy reduces brute force risk)
- **GAP-C01:** Data retention (password history for preventing reuse)
- **GAP-S02:** PII logging (ensure validation errors don't log passwords)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
