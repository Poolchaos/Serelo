# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Currency conversion and localization service for multi-currency pricing.

Supports automatic currency detection via IP geolocation and real-time
exchange rate conversion with caching.
"""
import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Optional, Tuple
import httpx

from app.core.config import settings
from app.db.mongodb import get_database

logger = logging.getLogger(__name__)


class CurrencyService:
    """
    Handle currency detection, conversion, and localization.

    Features:
    - IP-based geolocation for currency detection
    - Real-time exchange rates with 1-hour caching
    - Support for ZAR, USD, EUR, GBP, NGN
    - Fallback to cached rates on API failures
    """

    # Base currency for all stored prices
    BASE_CURRENCY = "USD"

    # Supported currencies with Paystack
    SUPPORTED_CURRENCIES = ["USD", "ZAR", "EUR", "GBP", "NGN"]

    # Currency symbols for display
    CURRENCY_SYMBOLS = {
        "USD": "$",
        "ZAR": "R",
        "EUR": "€",
        "GBP": "£",
        "NGN": "₦"
    }

    # Country to currency mapping (simplified)
    COUNTRY_CURRENCY_MAP = {
        "ZA": "ZAR",  # South Africa
        "US": "USD",  # United States
        "GB": "GBP",  # United Kingdom
        "NG": "NGN",  # Nigeria
        # EU countries
        "DE": "EUR", "FR": "EUR", "IT": "EUR", "ES": "EUR",
        "NL": "EUR", "BE": "EUR", "AT": "EUR", "IE": "EUR",
        "PT": "EUR", "FI": "EUR", "GR": "EUR", "LU": "EUR",
    }

    # Free geolocation API (no auth required, 45 requests/minute)
    GEOLOCATION_API = "http://ip-api.com/json/{ip}?fields=status,country,countryCode,currency"

    # Free exchange rate API (no auth required, updates daily)
    EXCHANGE_API = "https://api.exchangerate-api.com/v4/latest/{base}"

    def __init__(self):
        """Initialize currency service."""
        pass

    def _get_db(self):
        """Get database connection."""
        from app.db.mongodb import get_database
        return get_database()

    async def detect_currency_from_ip(self, ip_address: str) -> str:
        """
        Detect currency based on user's IP address.

        Args:
            ip_address: User's IP address (e.g., "102.165.40.123")

        Returns:
            Currency code (e.g., "ZAR", "USD")
            Defaults to ZAR for localhost (development), USD for failed detection
        """
        # Handle None or empty IP
        if not ip_address:
            logger.debug("Empty IP address, defaulting to ZAR for development")
            return "ZAR"

        # For localhost/private IPs in development, default to ZAR
        # (In production with proper reverse proxy, you'll get real IPs)
        if ip_address in ["127.0.0.1", "localhost", "::1"] or ip_address.startswith("192.168.") or ip_address.startswith("172."):
            logger.debug(f"Localhost/private IP {ip_address}, defaulting to ZAR for development")
            return "ZAR"

        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                response = await client.get(
                    self.GEOLOCATION_API.format(ip=ip_address)
                )
                response.raise_for_status()
                data = response.json()

                if data.get("status") == "success":
                    country_code = data.get("countryCode")

                    # Map country to currency
                    currency = self.COUNTRY_CURRENCY_MAP.get(country_code)

                    if currency and currency in self.SUPPORTED_CURRENCIES:
                        logger.info(f"Detected currency {currency} for IP {ip_address} (country: {country_code})")
                        return currency
                    else:
                        logger.debug(f"Country {country_code} not in supported currencies, defaulting to USD")
                        return "USD"
                else:
                    logger.warning(f"Geolocation failed for IP {ip_address}: {data}")
                    return "USD"

        except Exception as e:
            logger.error(f"Currency detection failed for IP {ip_address}: {e}")
            return "USD"  # Fallback to USD for production errors

    async def get_exchange_rate(
        self,
        from_currency: str,
        to_currency: str
    ) -> Decimal:
        """
        Get exchange rate between two currencies.

        Caches rates for 1 hour to reduce API calls.

        Args:
            from_currency: Source currency code (e.g., "USD")
            to_currency: Target currency code (e.g., "ZAR")

        Returns:
            Exchange rate as Decimal

        Raises:
            Exception: If rate cannot be fetched and no cached rate exists
        """
        if from_currency == to_currency:
            return Decimal("1")

        # Validate currencies
        if from_currency not in self.SUPPORTED_CURRENCIES or to_currency not in self.SUPPORTED_CURRENCIES:
            logger.warning(f"Unsupported currency pair: {from_currency} -> {to_currency}, defaulting to 1:1")
            return Decimal("1")

        db = self._get_db()
        rates_collection = db.exchange_rates

        # Check cache
        cache_key = f"{from_currency}_{to_currency}"
        cached = await rates_collection.find_one({
            "key": cache_key,
            "expires_at": {"$gt": datetime.utcnow()}
        })

        if cached:
            logger.debug(f"Using cached rate for {cache_key}: {cached['rate']}")
            return Decimal(str(cached["rate"]))

        # Fetch from API
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(
                    self.EXCHANGE_API.format(base=from_currency)
                )
                response.raise_for_status()
                data = response.json()

                if "rates" in data and to_currency in data["rates"]:
                    rate = Decimal(str(data["rates"][to_currency]))

                    # Cache for 1 hour
                    await rates_collection.update_one(
                        {"key": cache_key},
                        {
                            "$set": {
                                "rate": float(rate),
                                "from_currency": from_currency,
                                "to_currency": to_currency,
                                "expires_at": datetime.utcnow() + timedelta(hours=1),
                                "updated_at": datetime.utcnow()
                            }
                        },
                        upsert=True
                    )

                    logger.info(f"Fetched exchange rate {cache_key}: {rate}")
                    return rate
                else:
                    raise ValueError(f"Currency {to_currency} not found in API response")

        except Exception as e:
            logger.error(f"Failed to fetch exchange rate {cache_key}: {e}")

            # Try to use expired cache as fallback
            expired_cached = await rates_collection.find_one({"key": cache_key})
            if expired_cached:
                logger.warning(f"Using expired cached rate for {cache_key}: {expired_cached['rate']}")
                return Decimal(str(expired_cached["rate"]))

            # Ultimate fallback: use approximate rates
            fallback_rates = {
                "USD_ZAR": Decimal("18.5"),
                "ZAR_USD": Decimal("0.054"),
                "USD_EUR": Decimal("0.92"),
                "EUR_USD": Decimal("1.09"),
                "USD_GBP": Decimal("0.79"),
                "GBP_USD": Decimal("1.27"),
                "USD_NGN": Decimal("775"),
                "NGN_USD": Decimal("0.0013"),
            }
            fallback_rate = fallback_rates.get(cache_key)
            if fallback_rate:
                logger.warning(f"Using hardcoded fallback rate for {cache_key}: {fallback_rate}")
                return fallback_rate

            raise Exception(f"No exchange rate available for {cache_key}")

    async def convert_price(
        self,
        amount: Decimal,
        from_currency: str,
        to_currency: str
    ) -> Decimal:
        """
        Convert price from one currency to another.

        Args:
            amount: Price in source currency
            from_currency: Source currency code
            to_currency: Target currency code

        Returns:
            Converted price, rounded to 2 decimal places
        """
        if from_currency == to_currency:
            return amount

        rate = await self.get_exchange_rate(from_currency, to_currency)
        converted = amount * rate

        # Round to 2 decimal places
        return converted.quantize(Decimal("0.01"))

    async def get_pricing_for_currency(
        self,
        currency: str,
        base_prices: Dict[str, Decimal]
    ) -> Dict[str, Decimal]:
        """
        Convert all base prices to target currency.

        Args:
            currency: Target currency code
            base_prices: Dictionary of prices in base currency
                        e.g., {"starter": Decimal("23.00"), "pro": Decimal("59.00")}

        Returns:
            Dictionary of converted prices
        """
        if currency == self.BASE_CURRENCY:
            return base_prices

        converted_prices = {}
        for key, base_price in base_prices.items():
            converted_prices[key] = await self.convert_price(
                base_price,
                self.BASE_CURRENCY,
                currency
            )

        return converted_prices

    def get_currency_symbol(self, currency: str) -> str:
        """
        Get display symbol for currency.

        Args:
            currency: Currency code (e.g., "USD")

        Returns:
            Symbol (e.g., "$") or currency code if not found
        """
        return self.CURRENCY_SYMBOLS.get(currency, currency)

    async def get_currency_info(self, ip_address: str) -> Tuple[str, str]:
        """
        Get currency code and symbol for user's IP.

        Args:
            ip_address: User's IP address

        Returns:
            Tuple of (currency_code, currency_symbol)
            e.g., ("USD", "$")
        """
        currency = await self.detect_currency_from_ip(ip_address)
        symbol = self.get_currency_symbol(currency)
        return currency, symbol


# Global service instance
currency_service = CurrencyService()
