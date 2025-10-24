# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Test script for currency detection and conversion.

Tests IP-based currency detection for South African IPs and real-time conversion.
"""
import asyncio
from decimal import Decimal
from app.services.currency_service import currency_service


async def test_currency_detection():
    """Test IP-based currency detection."""
    print("\n" + "="*80)
    print("TESTING CURRENCY DETECTION")
    print("="*80)

    test_ips = [
        ("102.165.40.123", "ZAR", "Cape Town, South Africa"),
        ("105.0.2.1", "ZAR", "South Africa (generic)"),
        ("8.8.8.8", "USD", "USA (Google DNS)"),
        ("127.0.0.1", "USD", "Localhost (fallback)"),
    ]

    for ip, expected, description in test_ips:
        detected = await currency_service.detect_currency_from_ip(ip)
        status = "✅ PASS" if detected == expected else "❌ FAIL"
        print(f"\n{status} {description}")
        print(f"   IP: {ip}")
        print(f"   Expected: {expected}")
        print(f"   Detected: {detected}")


async def test_exchange_rates():
    """Test exchange rate fetching and caching."""
    print("\n" + "="*80)
    print("TESTING EXCHANGE RATES")
    print("="*80)

    pairs = [
        ("ZAR", "USD", "South African Rand to US Dollar"),
        ("USD", "ZAR", "US Dollar to South African Rand"),
        ("ZAR", "EUR", "South African Rand to Euro"),
        ("ZAR", "GBP", "South African Rand to British Pound"),
    ]

    for from_curr, to_curr, description in pairs:
        try:
            rate = await currency_service.get_exchange_rate(from_curr, to_curr)
            print(f"\n✅ {description}")
            print(f"   {from_curr} → {to_curr}: {rate}")
        except Exception as e:
            print(f"\n❌ {description}")
            print(f"   Error: {e}")


async def test_price_conversion():
    """Test price conversion for actual plan prices."""
    print("\n" + "="*80)
    print("TESTING PRICE CONVERSION")
    print("="*80)

    # Actual plan prices in ZAR (from Paystack)
    zar_prices = {
        "Starter": Decimal("399.00"),
        "Pro": Decimal("999.00"),
        "Business": Decimal("1999.00"),
        "Enterprise": Decimal("3999.00"),
    }

    target_currencies = ["USD", "EUR", "GBP"]

    for plan_name, zar_price in zar_prices.items():
        print(f"\n{plan_name} Plan:")
        print(f"   ZAR: R {zar_price}")

        for target in target_currencies:
            try:
                converted = await currency_service.convert_price(zar_price, "ZAR", target)
                symbol = currency_service.get_currency_symbol(target)
                print(f"   {target}: {symbol}{converted}")
            except Exception as e:
                print(f"   {target}: ❌ Error - {e}")


async def test_user_scenario():
    """Test end-to-end user scenario."""
    print("\n" + "="*80)
    print("USER SCENARIO: Cape Town User Browsing Pricing")
    print("="*80)

    # Simulate user from Cape Town
    user_ip = "102.165.40.123"

    print(f"\n1. User connects from IP: {user_ip}")

    # Detect currency
    currency = await currency_service.detect_currency_from_ip(user_ip)
    symbol = currency_service.get_currency_symbol(currency)
    print(f"2. Detected currency: {currency} ({symbol})")

    # Get pricing for Starter plan
    starter_zar = Decimal("399.00")
    print(f"\n3. Starter Plan Base Price (ZAR): R {starter_zar}")

    if currency == "ZAR":
        display_price = starter_zar
        print(f"4. User sees: {symbol} {display_price} (no conversion needed)")
    else:
        display_price = await currency_service.convert_price(starter_zar, "ZAR", currency)
        print(f"4. User sees: {symbol}{display_price} (converted from ZAR)")

    print(f"\n✅ User experience: Shows pricing in {currency} as expected!")


async def main():
    """Run all tests."""
    print("\n" + "="*80)
    print("SERELO CURRENCY SYSTEM TEST")
    print("="*80)

    await test_currency_detection()
    await test_exchange_rates()
    await test_price_conversion()
    await test_user_scenario()

    print("\n" + "="*80)
    print("TESTS COMPLETED")
    print("="*80 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
