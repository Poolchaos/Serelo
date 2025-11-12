# Paystack Integration Setup

This guide explains how to configure Paystack for billing in Serelo.

## Prerequisites

1. Paystack account (South African account for ZAR billing)
2. Test API keys from [Paystack Dashboard](https://dashboard.paystack.com/#/settings/developer)

## Configuration Steps

### 1. Backend Configuration

Add these environment variables to your `.env` file (or set them in your deployment environment):

```bash
# Get these from https://dashboard.paystack.com/#/settings/developer
PAYSTACK_SECRET_KEY=sk_test_your_secret_key_here
PAYSTACK_PUBLIC_KEY=pk_test_your_public_key_here
```

**Note:** The webhook signature verification uses your `PAYSTACK_SECRET_KEY` (not a separate webhook secret).

### 2. Frontend Configuration

Add to `frontend/.env.development`:

```bash
# For checkout and client-side Paystack integration
VITE_PAYSTACK_PUBLIC_KEY=pk_test_your_public_key_here
```

### 3. Webhook Configuration

1. Go to [Paystack Settings > Webhooks](https://dashboard.paystack.com/#/settings/webhook)
2. Add your webhook URL:
   - **Local Development (with ngrok):** `https://your-ngrok-url.ngrok-free.app/api/v1/billing/webhook`
   - **Production:** `https://yourdomain.com/api/v1/billing/webhook`
3. The webhook endpoint will automatically verify signatures using your secret key

## Database Seeding

The seed script automatically creates FREE subscriptions for test users:

```bash
# Seed test data including subscriptions
docker-compose exec api python seed_test_data.py

# Or if running locally
cd backend
python seed_test_data.py
```

This creates:
- `test@example.com` - FREE plan (10 posts/month)
- `admin@example.com` - PRO plan (250 posts/month) for testing premium features

## Plan Definitions

Plans are defined in `backend/app/models/billing.py`:

| Plan | Price (ZAR) | Posts/Month | Features |
|------|-------------|-------------|----------|
| **Free** | R0 | 10 | Basic templates, Community support |
| **Starter** | R450 | 100 | Premium templates, Email support, SEO optimization |
| **Professional** | R1,200 | 250 | All features, Priority support, API access, Team collaboration |

## Endpoints

All billing endpoints are under `/api/v1/billing`:

- `GET /billing/plans` - List all available plans
- `GET /billing/subscription` - Get current user's subscription
- `GET /billing/usage` - Get current usage statistics
- `POST /billing/checkout` - Create checkout session
- `POST /billing/webhook` - Paystack webhook handler (called by Paystack)

## Testing

### Without Paystack Keys

The billing system will work without Paystack keys configured:
- Users will see FREE plan by default
- Upgrade buttons will be visible but non-functional
- No errors will be thrown

### With Paystack Test Keys

1. Set test keys in `.env`
2. Restart Docker containers: `docker-compose restart api`
3. Re-seed database: `docker-compose exec api python seed_test_data.py`
4. Login and navigate to `/billing` to test checkout flow

### Webhook Testing with ngrok

```bash
# Start ngrok
ngrok http 8000

# Copy the HTTPS URL and add it to Paystack webhooks
# Example: https://abc123.ngrok-free.app/api/v1/billing/webhook

# Test webhook locally
curl -X POST http://localhost:8000/api/v1/billing/webhook \
  -H "Content-Type: application/json" \
  -H "x-paystack-signature: test" \
  -d '{"event":"charge.success","data":{}}'
```

## Production Deployment

1. **Generate secure keys:** Use production keys from Paystack (starts with `sk_live_` and `pk_live_`)
2. **Set environment variables** in your deployment platform (Heroku, AWS, etc.)
3. **Configure webhook URL** in Paystack dashboard with your production domain
4. **Enable HTTPS** - Paystack webhooks require HTTPS
5. **Test webhook delivery** using Paystack dashboard's webhook testing tool

## Troubleshooting

### Issue: "Cannot read properties of undefined (reading 'charAt')"

**Cause:** User object missing `first_name` or `last_name`, or subscription data is null

**Fix:** Already handled in `Header.tsx` with optional chaining and fallbacks:
```typescript
{user.first_name?.charAt(0) || 'U'}{user.last_name?.charAt(0) || ''}
```

### Issue: Billing endpoints return 500 errors

**Cause:** Missing subscription in database

**Solution:** Run seed script to create default subscriptions:
```bash
docker-compose exec api python seed_test_data.py
```

### Issue: Webhook signature verification fails

**Cause:** Paystack uses your `PAYSTACK_SECRET_KEY` to sign webhooks

**Solution:** Ensure `PAYSTACK_SECRET_KEY` is correctly set in backend environment

## Security Notes

1. **Never commit `.env` files** - They're in `.gitignore` for a reason
2. **Use test keys in development** - Starts with `sk_test_` and `pk_test_`
3. **Rotate keys if exposed** - Generate new keys in Paystack dashboard
4. **Verify webhook signatures** - Already implemented in `paystack_service.py`
5. **Use HTTPS in production** - Required by Paystack for webhooks

## Next Steps

- [ ] Implement checkout flow in frontend
- [ ] Add subscription upgrade/downgrade UI
- [ ] Implement usage tracking for post generation
- [ ] Add billing history page
- [ ] Configure production webhook URL
- [ ] Test full payment flow with test cards
