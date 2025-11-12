# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Test script to verify pricing API returns correct USD/ZAR prices

Run this to verify the pricing fix is working correctly.
"""

import requests
import json

API_URL = "http://localhost:8000/api/v1/billing/plans"

def test_pricing():
    print("Testing Pricing API...")
    print("=" * 80)

    # Test without specific headers (should default to USD for most IPs)
    print("\n1. Testing default pricing (should be USD for most locations):")
    print("-" * 80)

    response = requests.get(API_URL)

    if response.status_code == 200:
        plans = response.json()
        print(f"Status: ✓ SUCCESS (200)")
        print(f"\nReceived {len(plans)} plans:\n")

        for plan in plans:
            print(f"Plan: {plan['name']}")
            print(f"  Type: {plan['plan_type']}")
            print(f"  Price: {plan['currency']} {plan['price']}")
            print(f"  Word Limit: {plan.get('word_limit_display', 'N/A')}")
            print(f"  Users: {plan['max_users_display']}")
            print(f"  Popular: {'Yes' if plan.get('is_popular') else 'No'}")
            print()

        # Validate USD pricing
        print("\n2. Validating USD prices:")
        print("-" * 80)
        expected_usd = {
            "free": 0.00,
            "starter": 19.00,
            "pro": 49.00,
            "business": 99.00,
            "enterprise": 199.00
        }

        all_correct = True
        for plan in plans:
            plan_type = plan['plan_type']
            actual_price = float(plan['price'])
            expected_price = expected_usd.get(plan_type, None)
            currency = plan['currency']

            if currency == "USD":
                if abs(actual_price - expected_price) < 0.01:
                    print(f"✓ {plan['name']}: ${actual_price:.2f} (correct)")
                else:
                    print(f"✗ {plan['name']}: ${actual_price:.2f} (expected ${expected_price:.2f})")
                    all_correct = False
            else:
                print(f"! {plan['name']}: {currency} {actual_price:.2f} (non-USD detected)")

        if all_correct:
            print("\n✓✓✓ All USD prices are correct! ✓✓✓")
        else:
            print("\n✗✗✗ Some prices are incorrect ✗✗✗")

        # Show expected ZAR pricing for reference
        print("\n3. Expected ZAR prices (for South African users):")
        print("-" * 80)
        expected_zar = {
            "Free": "R 0.00",
            "Starter": "R 399.00",
            "Pro": "R 999.00",
            "Business": "R 1,999.00",
            "Enterprise": "R 3,999.00"
        }
        for plan_name, zar_price in expected_zar.items():
            print(f"  {plan_name}: {zar_price}")

    else:
        print(f"✗ ERROR: API returned status code {response.status_code}")
        print(f"Response: {response.text}")

if __name__ == "__main__":
    try:
        test_pricing()
    except requests.exceptions.ConnectionError:
        print("✗ ERROR: Could not connect to API at http://localhost:8000")
        print("Make sure the API is running with: docker-compose up api")
    except Exception as e:
        print(f"✗ ERROR: {e}")
