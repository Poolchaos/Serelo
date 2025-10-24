-- Quick Fix: Update Pricing to Proper USD Amounts
-- Run this to fix the converted ZAR prices showing in USD

-- This assumes you have a subscription_plans table with price columns
-- Adjust table/column names based on your actual schema

-- Update Starter Plan (was R399 = $23.02, should be $19)
UPDATE subscription_plans
SET price = 19.00,
    currency = 'USD'
WHERE plan_type = 'starter';

-- Update Pro Plan (was R999 = $57.64, should be $49)
UPDATE subscription_plans
SET price = 49.00,
    currency = 'USD'
WHERE plan_type = 'pro';

-- Update Business Plan (was R1999 = $115.34, should be $99)
UPDATE subscription_plans
SET price = 99.00,
    currency = 'USD'
WHERE plan_type = 'business';

-- Update Enterprise Plan (was R3999 = $230.74, should be $199)
UPDATE subscription_plans
SET price = 199.00,
    currency = 'USD'
WHERE plan_type = 'enterprise';

-- Free plan should already be 0
UPDATE subscription_plans
SET price = 0.00,
    currency = 'USD'
WHERE plan_type = 'free';

-- Verify the updates
SELECT plan_type, name, price, currency FROM subscription_plans ORDER BY price;
