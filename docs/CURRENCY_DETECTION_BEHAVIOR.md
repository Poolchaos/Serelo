# Currency Detection - How It Actually Works

## Current Behavior (Fixed)

### 🌍 For You (Cape Town Development)
```
Your IP: 127.0.0.1 (localhost)
→ Backend detects: ZAR (development default)
→ Shows: R 399, R 999, etc. ✅
```

### 🌍 For International Users (Production)
```
User IP: 8.8.8.8 (USA)
→ Backend detects: USD
→ Converts: R 399 → $21.55 ✅
```

### 🌍 For South African Users (Production)
```
User IP: 102.165.x.x (Cape Town)
→ Backend detects: ZAR
→ Shows: R 399 (no conversion) ✅
```

---

## How to Test Locally

### Option 1: Clear Cache & Reload (Recommended)
```javascript
// In Browser Console (F12):
localStorage.clear();
location.reload();

// Should now show ZAR (R) because:
// 1. No saved preference
// 2. Backend detects localhost → ZAR (dev default)
```

### Option 2: Force USD to Test Conversion
```javascript
// In Browser Console:
localStorage.setItem('user_currency_preference', 'USD');
location.reload();

// Should show USD ($) with converted prices
```

### Option 3: Test Other Currencies
```javascript
// EUR:
localStorage.setItem('user_currency_preference', 'EUR');
location.reload();

// GBP:
localStorage.setItem('user_currency_preference', 'GBP');
location.reload();
```

---

## API Behavior

### Without Currency Parameter (Auto-detect)
```http
GET /api/v1/billing/plans
```
**Backend behavior:**
- Checks your IP address
- Localhost/127.0.0.1 → Returns ZAR ✅
- Real IPs → Detects country and returns appropriate currency

### With Currency Parameter (Manual Override)
```http
GET /api/v1/billing/plans?currency=USD
GET /api/v1/billing/plans?currency=ZAR
GET /api/v1/billing/plans?currency=EUR
```
**Backend behavior:**
- Ignores IP detection
- Uses specified currency
- Converts prices in real-time

---

## What Changed

### Before (Wrong):
- Frontend: Always sent `?currency=USD` (from getUserCurrency default)
- You: Saw USD prices even in Cape Town ❌

### After (Correct):
- Frontend: Only sends currency if **explicitly saved** in localStorage
- Backend: Auto-detects from IP when no parameter provided
- Localhost: Defaults to ZAR (since you're in SA) ✅
- Production: Detects correctly from real IP ✅

---

## For Other Clients

### USA Client
```
Browser: Any browser in USA
IP: Detected by backend as USA
Result: Shows USD ($19, $49, $99)
No localStorage needed ✅
```

### UK Client
```
Browser: Any browser in UK
IP: Detected by backend as UK
Result: Shows GBP (£15, £39, £79)
No localStorage needed ✅
```

### European Client
```
Browser: Any browser in Germany/France/etc.
IP: Detected by backend as EU
Result: Shows EUR (€17, €44, €89)
No localStorage needed ✅
```

### Nigerian Client
```
Browser: Any browser in Nigeria
IP: Detected by backend as Nigeria
Result: Shows NGN (₦7,750, ₦19,375)
No localStorage needed ✅
```

---

## Summary

✅ **You (Cape Town):** See ZAR by default (both dev & production)
✅ **International users:** See their local currency automatically
✅ **Manual override:** Users can switch currencies via localStorage
✅ **Real-time conversion:** Prices updated hourly from live exchange rates
✅ **Paystack compatible:** All plans stored in ZAR, converted for display only

**No forced currency!** Everyone sees the right currency for their location automatically. 🎉
