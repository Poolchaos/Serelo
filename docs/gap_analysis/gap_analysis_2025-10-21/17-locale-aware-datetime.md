# Implementation Plan: Locale-Aware Date/Time Formatting

**Gap ID:** GAP-I02
**Priority:** HIGH (i18n + User Experience)
**Category:** Internationalization
**Estimated Effort:** 1 week
**Dependencies:** GAP-I01 (i18n Framework)

---

## Overview

**Problem:** All dates and times are formatted with US conventions (MM/DD/YYYY, 12-hour time) and displayed in UTC without timezone conversion. Users in different regions see dates in unfamiliar formats and cannot see scheduled posts in their local timezone.

**Risk Level:** HIGH
- **User Confusion:** European users expect DD/MM/YYYY format
- **Scheduling Errors:** Users schedule posts thinking they're in local time, but it's UTC
- **Accessibility:** WCAG recommends locale-appropriate date formats
- **Professional Image:** Incorrect date formats appear unprofessional

**Current State:**
```typescript
// Hardcoded US format
const formattedDate = `${month}/${day}/${year}`;
const formattedTime = `${hour}:${minute} ${ampm}`;
```

**Expected State:**
```typescript
// Locale-aware formatting
const formattedDate = format(date, 'P', { locale: userLocale }); // Adapts to user's region
const formattedTime = formatInTimeZone(date, userTimezone, 'p', { locale: userLocale });
```

---

## Date Format Variations by Locale

| Locale | Date Format | Time Format | Example |
|--------|-------------|-------------|---------|
| en-US | MM/DD/YYYY | 12-hour (AM/PM) | 10/21/2025 3:45 PM |
| en-GB | DD/MM/YYYY | 24-hour | 21/10/2025 15:45 |
| de-DE | DD.MM.YYYY | 24-hour | 21.10.2025 15:45 |
| fr-FR | DD/MM/YYYY | 24-hour | 21/10/2025 15:45 |
| af-ZA | YYYY/MM/DD | 24-hour | 2025/10/21 15:45 |

---

## Implementation Plan

### Phase 1: Install Date Formatting Library (Day 1, 1 hour)

**Step 1.1: Install date-fns with Timezone Support**

```powershell
cd frontend
npm install date-fns date-fns-tz
```

**Step 1.2: Create Date Formatting Utility**

Create: `frontend/src/utils/dateFormat.ts`

```typescript
/**
 * Locale-aware date and time formatting utilities.
 */
import { format, formatDistance, formatRelative } from 'date-fns';
import { formatInTimeZone, utcToZonedTime, zonedTimeToUtc } from 'date-fns-tz';
import { enUS, af, de, fr } from 'date-fns/locale';

// Map locale codes to date-fns locales
const localeMap: Record<string, Locale> = {
  'en-US': enUS,
  'af-ZA': af,
  'de-DE': de,
  'fr-FR': fr,
};

/**
 * Get date-fns locale for current user locale.
 */
export function getDateLocale(localeCode: string): Locale {
  return localeMap[localeCode] || enUS;
}

/**
 * Format date in user's locale and timezone.
 *
 * @param date - Date to format
 * @param formatStr - Format string (P = locale date, p = locale time, Pp = both)
 * @param locale - User locale code
 * @param timezone - User timezone (e.g., 'America/New_York')
 * @returns Formatted date string
 */
export function formatDateLocale(
  date: Date | string,
  formatStr: string = 'Pp',
  locale: string = 'en-US',
  timezone?: string
): string {
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  const dateFnsLocale = getDateLocale(locale);

  if (timezone) {
    // Format in specific timezone
    return formatInTimeZone(dateObj, timezone, formatStr, { locale: dateFnsLocale });
  }

  // Format in local browser timezone
  return format(dateObj, formatStr, { locale: dateFnsLocale });
}

/**
 * Format date as relative time ("2 hours ago").
 *
 * @param date - Date to format
 * @param locale - User locale code
 * @returns Relative time string
 */
export function formatRelativeTime(
  date: Date | string,
  locale: string = 'en-US'
): string {
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  const dateFnsLocale = getDateLocale(locale);

  return formatDistance(dateObj, new Date(), {
    addSuffix: true,
    locale: dateFnsLocale,
  });
}

/**
 * Format date with context ("today at 3:45 PM", "yesterday at 10:00 AM").
 *
 * @param date - Date to format
 * @param locale - User locale code
 * @param timezone - User timezone
 * @returns Contextual date string
 */
export function formatRelativeDate(
  date: Date | string,
  locale: string = 'en-US',
  timezone?: string
): string {
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  const dateFnsLocale = getDateLocale(locale);

  if (timezone) {
    const zonedDate = utcToZonedTime(dateObj, timezone);
    return formatRelative(zonedDate, new Date(), { locale: dateFnsLocale });
  }

  return formatRelative(dateObj, new Date(), { locale: dateFnsLocale });
}

/**
 * Convert local time to UTC for API submission.
 *
 * @param date - Local date
 * @param timezone - User timezone
 * @returns UTC date
 */
export function localToUtc(date: Date, timezone: string): Date {
  return zonedTimeToUtc(date, timezone);
}

/**
 * Convert UTC to local time for display.
 *
 * @param date - UTC date
 * @param timezone - User timezone
 * @returns Local date
 */
export function utcToLocal(date: Date | string, timezone: string): Date {
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  return utcToZonedTime(dateObj, timezone);
}
```

---

### Phase 2: Timezone Detection and Selection (Day 2, 4 hours)

**Step 2.1: Create Timezone Detector**

Create: `frontend/src/hooks/useTimezone.ts`

```typescript
/**
 * Timezone detection and management hook.
 */
import { useEffect, useState } from 'react';
import { useAuth } from './useAuth';
import { api } from '../services/api';

export function useTimezone() {
  const { user } = useAuth();
  const [timezone, setTimezone] = useState<string>(() => {
    // Default to user setting, fallback to browser timezone
    return user?.timezone || Intl.DateTimeFormat().resolvedOptions().timeZone;
  });

  useEffect(() => {
    // Update timezone if user changes it in settings
    if (user?.timezone && user.timezone !== timezone) {
      setTimezone(user.timezone);
    }
  }, [user?.timezone]);

  const updateTimezone = async (newTimezone: string) => {
    try {
      await api.patch('/users/me', { timezone: newTimezone });
      setTimezone(newTimezone);
    } catch (error) {
      console.error('Failed to update timezone:', error);
    }
  };

  return { timezone, setTimezone: updateTimezone };
}
```

**Step 2.2: Create Timezone Selector Component**

Create: `frontend/src/components/settings/TimezoneSelector.tsx`

```typescript
import React, { useMemo } from 'react';
import { Autocomplete, TextField, Box, Typography } from '@mui/material';
import { useTranslation } from 'react-i18next';
import { useTimezone } from '../../hooks/useTimezone';

// Common timezones (full list: https://en.wikipedia.org/wiki/List_of_tz_database_time_zones)
const TIMEZONES = [
  { value: 'UTC', label: 'UTC (Coordinated Universal Time)', offset: '+00:00' },
  { value: 'America/New_York', label: 'New York (Eastern Time)', offset: '-05:00' },
  { value: 'America/Chicago', label: 'Chicago (Central Time)', offset: '-06:00' },
  { value: 'America/Denver', label: 'Denver (Mountain Time)', offset: '-07:00' },
  { value: 'America/Los_Angeles', label: 'Los Angeles (Pacific Time)', offset: '-08:00' },
  { value: 'Europe/London', label: 'London (GMT/BST)', offset: '+00:00' },
  { value: 'Europe/Paris', label: 'Paris (CET/CEST)', offset: '+01:00' },
  { value: 'Europe/Berlin', label: 'Berlin (CET/CEST)', offset: '+01:00' },
  { value: 'Africa/Johannesburg', label: 'Johannesburg (SAST)', offset: '+02:00' },
  { value: 'Asia/Dubai', label: 'Dubai (GST)', offset: '+04:00' },
  { value: 'Asia/Kolkata', label: 'Kolkata (IST)', offset: '+05:30' },
  { value: 'Asia/Shanghai', label: 'Shanghai (CST)', offset: '+08:00' },
  { value: 'Asia/Tokyo', label: 'Tokyo (JST)', offset: '+09:00' },
  { value: 'Australia/Sydney', label: 'Sydney (AEDT/AEST)', offset: '+11:00' },
];

export const TimezoneSelector: React.FC = () => {
  const { t } = useTranslation('settings');
  const { timezone, setTimezone } = useTimezone();

  const currentTimezone = useMemo(() => {
    return TIMEZONES.find(tz => tz.value === timezone) || {
      value: timezone,
      label: timezone,
      offset: new Date().toLocaleTimeString('en-US', { timeZoneName: 'short' }).split(' ')[2],
    };
  }, [timezone]);

  return (
    <Box>
      <Typography variant="h6" gutterBottom>
        {t('timezone.title')}
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        {t('timezone.description')}
      </Typography>

      <Autocomplete
        value={currentTimezone}
        onChange={(_, newValue) => {
          if (newValue) {
            setTimezone(newValue.value);
          }
        }}
        options={TIMEZONES}
        getOptionLabel={(option) => option.label}
        renderInput={(params) => (
          <TextField
            {...params}
            label={t('timezone.label')}
            helperText={t('timezone.currentTime', {
              time: new Date().toLocaleTimeString('en-US', { timeZone: timezone })
            })}
          />
        )}
        renderOption={(props, option) => (
          <li {...props}>
            <Box>
              <Typography variant="body1">{option.label}</Typography>
              <Typography variant="caption" color="text.secondary">
                {option.offset}
              </Typography>
            </Box>
          </li>
        )}
      />
    </Box>
  );
};
```

---

### Phase 3: Update Components to Use Locale-Aware Formatting (Days 3-4, 2 days)

**Step 3.1: Create Date Display Components**

Create: `frontend/src/components/common/DateDisplay.tsx`

```typescript
import React from 'react';
import { Tooltip, Typography, TypographyProps } from '@mui/material';
import { useTranslation } from 'react-i18next';
import { useTimezone } from '../../hooks/useTimezone';
import { formatDateLocale, formatRelativeTime } from '../../utils/dateFormat';

interface DateDisplayProps extends TypographyProps {
  date: Date | string;
  format?: string; // 'P' = date, 'p' = time, 'Pp' = both, 'PPpp' = long
  showRelative?: boolean; // Show "2 hours ago" with tooltip
  showTimezone?: boolean; // Show timezone indicator
}

export const DateDisplay: React.FC<DateDisplayProps> = ({
  date,
  format = 'Pp',
  showRelative = false,
  showTimezone = false,
  ...typographyProps
}) => {
  const { i18n } = useTranslation();
  const { timezone } = useTimezone();

  const formattedDate = formatDateLocale(date, format, i18n.language, timezone);
  const relativeTime = showRelative ? formatRelativeTime(date, i18n.language) : null;

  const display = showRelative ? relativeTime : formattedDate;
  const tooltip = showRelative ? formattedDate : null;

  const content = (
    <Typography component="span" {...typographyProps}>
      {display}
      {showTimezone && (
        <Typography component="span" variant="caption" color="text.secondary" sx={{ ml: 0.5 }}>
          ({timezone.split('/')[1]?.replace('_', ' ')})
        </Typography>
      )}
    </Typography>
  );

  if (tooltip) {
    return <Tooltip title={tooltip}>{content}</Tooltip>;
  }

  return content;
};
```

**Step 3.2: Update Post List to Show Locale Dates**

Update: `frontend/src/components/posts/PostCard.tsx`

```typescript
import { DateDisplay } from '../common/DateDisplay';

export const PostCard: React.FC<PostCardProps> = ({ post }) => {
  return (
    <Card>
      <CardContent>
        <Typography variant="h6">{post.title}</Typography>

        {/* Locale-aware date display */}
        <Box sx={{ display: 'flex', gap: 2, mt: 1 }}>
          <Typography variant="caption" color="text.secondary">
            Created: <DateDisplay date={post.createdAt} showRelative />
          </Typography>

          {post.scheduledFor && (
            <Typography variant="caption" color="primary">
              Scheduled: <DateDisplay date={post.scheduledFor} format="Pp" showTimezone />
            </Typography>
          )}
        </Box>
      </CardContent>
    </Card>
  );
};
```

**Step 3.3: Update Scheduled Post Form**

Update: `frontend/src/components/posts/SchedulePostForm.tsx`

```typescript
import { DateTimePicker } from '@mui/x-date-pickers/DateTimePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { useTranslation } from 'react-i18next';
import { useTimezone } from '../../hooks/useTimezone';
import { getDateLocale, localToUtc } from '../../utils/dateFormat';

export const SchedulePostForm: React.FC = () => {
  const { t, i18n } = useTranslation('posts');
  const { timezone } = useTimezone();
  const [scheduledTime, setScheduledTime] = useState<Date | null>(null);

  const handleSchedule = async () => {
    if (!scheduledTime) return;

    // Convert local time to UTC for API
    const utcTime = localToUtc(scheduledTime, timezone);

    await api.post('/posts/schedule', {
      scheduledFor: utcTime.toISOString(),
    });
  };

  return (
    <LocalizationProvider
      dateAdapter={AdapterDateFns}
      adapterLocale={getDateLocale(i18n.language)}
    >
      <DateTimePicker
        label={t('schedule.selectTime')}
        value={scheduledTime}
        onChange={setScheduledTime}
        minDateTime={new Date()}
        slotProps={{
          textField: {
            helperText: timezone && (
              <>
                {t('schedule.timezone')}: {timezone}
                <br />
                {scheduledTime && (
                  <>
                    {t('schedule.utcTime')}: {localToUtc(scheduledTime, timezone).toISOString()}
                  </>
                )}
              </>
            ),
          },
        }}
      />

      <Button onClick={handleSchedule}>
        {t('schedule.confirm')}
      </Button>
    </LocalizationProvider>
  );
};
```

---

### Phase 4: Backend Timezone Support (Day 5, 4 hours)

**Step 4.1: Add Timezone to User Model**

Update: `backend/app/models/user.py`

```python
from typing import Optional

class User(BaseModel):
    """User model."""
    id: str
    email: str
    full_name: str
    timezone: Optional[str] = "UTC"  # IANA timezone (e.g., "America/New_York")
    language: Optional[str] = "en-US"  # Locale code
    created_at: datetime
    # ... other fields
```

**Step 4.2: Add Timezone Update Endpoint**

Update: `backend/app/api/v1/users.py`

```python
from pydantic import BaseModel, validator
import pytz


class UserUpdateRequest(BaseModel):
    """User update request."""
    full_name: Optional[str]
    timezone: Optional[str]
    language: Optional[str]

    @validator('timezone')
    def validate_timezone(cls, v):
        """Validate timezone is valid IANA timezone."""
        if v and v not in pytz.all_timezones:
            raise ValueError(f"Invalid timezone: {v}")
        return v


@router.patch("/me")
async def update_user(
    updates: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Update user profile."""
    update_data = updates.dict(exclude_unset=True)

    if update_data:
        await db.users.update_one(
            {"_id": ObjectId(current_user.id)},
            {"$set": {**update_data, "updated_at": datetime.utcnow()}}
        )

    # Return updated user
    updated_user = await db.users.find_one({"_id": ObjectId(current_user.id)})
    return UserResponse(**updated_user)
```

**Step 4.3: Convert Scheduled Times to User Timezone in API Responses**

Update: `backend/app/api/v1/posts.py`

```python
from zoneinfo import ZoneInfo


@router.get("/posts", response_model=List[PostResponse])
async def get_posts(
    current_user: User = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get user's posts with timezone-aware scheduled times."""
    posts = await db.posts.find({"user_id": current_user.id}).to_list(length=100)

    # Convert scheduled times to user's timezone for display
    user_timezone = ZoneInfo(current_user.timezone or "UTC")

    for post in posts:
        if post.get("scheduled_for"):
            # Store in UTC, convert to user timezone for response
            utc_time = post["scheduled_for"]
            if utc_time.tzinfo is None:
                utc_time = utc_time.replace(tzinfo=ZoneInfo("UTC"))

            # Note: Frontend will display in user's timezone using date-fns-tz
            # Backend just ensures datetime is timezone-aware
            post["scheduled_for"] = utc_time

    return [PostResponse(**post) for post in posts]
```

---

### Phase 5: Testing & Verification (Day 6-7, 2 days)

**Step 5.1: Create Date Formatting Tests**

Create: `frontend/src/utils/__tests__/dateFormat.test.ts`

```typescript
import { formatDateLocale, formatRelativeTime, localToUtc, utcToLocal } from '../dateFormat';

describe('Date Formatting', () => {
  const testDate = new Date('2025-10-21T15:45:00Z'); // 3:45 PM UTC

  test('formats date in US locale', () => {
    const formatted = formatDateLocale(testDate, 'P', 'en-US');
    expect(formatted).toBe('10/21/2025');
  });

  test('formats date in German locale', () => {
    const formatted = formatDateLocale(testDate, 'P', 'de-DE');
    expect(formatted).toBe('21.10.2025');
  });

  test('formats date in French locale', () => {
    const formatted = formatDateLocale(testDate, 'P', 'fr-FR');
    expect(formatted).toBe('21/10/2025');
  });

  test('formats time with timezone', () => {
    const formatted = formatDateLocale(testDate, 'p', 'en-US', 'America/New_York');
    expect(formatted).toContain('11:45 AM'); // EST is UTC-4
  });

  test('converts local to UTC', () => {
    const localDate = new Date('2025-10-21T15:45:00'); // Local time
    const utcDate = localToUtc(localDate, 'America/New_York');
    expect(utcDate.toISOString()).toContain('19:45:00'); // +4 hours
  });

  test('converts UTC to local', () => {
    const utcDate = new Date('2025-10-21T15:45:00Z');
    const localDate = utcToLocal(utcDate, 'America/New_York');
    expect(localDate.getHours()).toBe(11); // 11 AM EST
  });
});
```

**Step 5.2: Manual Testing Checklist**

```markdown
## Manual Testing

1. **Timezone Selection**
   - [ ] Change timezone in settings
   - [ ] Verify current time updates
   - [ ] Verify timezone persists after logout/login

2. **Date Display**
   - [ ] Post creation date shows in correct format
   - [ ] Scheduled post time shows in user's timezone
   - [ ] Relative time ("2 hours ago") works in all locales

3. **Scheduled Posts**
   - [ ] Schedule post for future time in local timezone
   - [ ] Verify database stores UTC time
   - [ ] Verify post publishes at correct local time

4. **Locale Switching**
   - [ ] Switch from en-US to de-DE
   - [ ] Verify date format changes to DD.MM.YYYY
   - [ ] Verify time format changes to 24-hour

5. **Cross-Timezone Collaboration**
   - [ ] User A (NYC) schedules post for 3 PM EST
   - [ ] User B (London) sees 8 PM GMT
   - [ ] Post publishes at correct time for both users
```

---

## Documentation

Update: `docs/features/DATE_TIME_FORMATTING.md`

```markdown
# Date and Time Formatting

## Overview

Serelo displays dates and times in the user's locale and timezone.

## Supported Formats

| Locale | Date Format | Time Format |
|--------|-------------|-------------|
| en-US  | MM/DD/YYYY  | 12-hour (AM/PM) |
| en-GB  | DD/MM/YYYY  | 24-hour |
| de-DE  | DD.MM.YYYY  | 24-hour |
| fr-FR  | DD/MM/YYYY  | 24-hour |
| af-ZA  | YYYY/MM/DD  | 24-hour |

## Timezone Handling

### Storage
All timestamps are stored in **UTC** in the database.

### Display
Timestamps are converted to the user's timezone for display.

### Scheduling
When users schedule posts, they select a time in their local timezone, which is converted to UTC for storage.

## User Settings

Users can change their timezone in **Settings > Preferences > Timezone**.

## For Developers

### Formatting Dates
```typescript
import { formatDateLocale } from '@/utils/dateFormat';

// Format in user's locale and timezone
const formatted = formatDateLocale(date, 'Pp', userLocale, userTimezone);
```

### Converting Timezones
```typescript
import { localToUtc, utcToLocal } from '@/utils/dateFormat';

// User selects local time → convert to UTC for API
const utcTime = localToUtc(localDate, userTimezone);

// API returns UTC → convert to local for display
const localTime = utcToLocal(utcDate, userTimezone);
```
```

---

## Verification Checklist

- [ ] date-fns and date-fns-tz installed
- [ ] Date formatting utility created
- [ ] Timezone detection hook implemented
- [ ] Timezone selector component created
- [ ] All date displays use DateDisplay component
- [ ] Scheduled post form uses timezone-aware picker
- [ ] Backend stores timezone in user model
- [ ] Backend accepts timezone in user update endpoint
- [ ] All timestamps stored in UTC
- [ ] Tests pass for all locales
- [ ] Manual testing completed
- [ ] Documentation updated

---

## Success Criteria

This task is complete when:

1. ✅ Dates display in user's locale format (US vs. EU vs. South African)
2. ✅ Times display in 12-hour or 24-hour based on locale
3. ✅ User can select timezone in settings
4. ✅ Timezone persists across sessions
5. ✅ Scheduled posts display in user's timezone
6. ✅ Scheduled posts publish at correct time regardless of user's timezone
7. ✅ All timestamps stored in UTC in database
8. ✅ Tested with users in different timezones
9. ✅ No timezone-related bugs in scheduled post publishing
10. ✅ Documentation complete

**Estimated Total Time:** 1 week (1 frontend engineer + 1 backend engineer)

---

## Related Gaps

- **GAP-I01:** i18n Framework (required dependency)
- **GAP-I05:** Pluralization rules (date-fns handles plural dates)
- **GAP-PG04:** Output length control (scheduled time affects generation timing)

---

**Status:** 🔴 Not Started
**Assigned To:** [TBD]
**Started:** [DATE]
**Completed:** [DATE]
**Verified By:** [TBD]
