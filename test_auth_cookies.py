#!/usr/bin/env python3
"""Test authentication and cookie behavior."""

import requests
import json
from datetime import datetime

API_BASE = "http://localhost:8000/api/v1"

def log_step(message):
    """Print timestamped log message."""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] {message}")

def test_auth_flow():
    """Test complete auth flow: login -> check cookies -> refresh -> verify."""

    session = requests.Session()

    # Step 1: Login
    log_step("=" * 60)
    log_step("STEP 1: Login")
    log_step("=" * 60)

    login_data = {
        "email": "test@example.com",
        "password": "password123"
    }

    try:
        login_response = session.post(
            f"{API_BASE}/auth/login",
            json=login_data,
            headers={"Content-Type": "application/json"}
        )

        log_step(f"Login Status: {login_response.status_code}")

        if login_response.status_code == 200:
            data = login_response.json()
            access_token = data.get("access_token")
            log_step(f"✓ Access token received (length: {len(access_token)})")
            log_step(f"  Expires in: {data.get('expires_in')} seconds")

            # Check cookies
            cookies = session.cookies.get_dict()
            log_step(f"\nCookies received: {list(cookies.keys())}")

            if "refresh_token" in cookies:
                log_step("✓ Refresh token cookie found")
                refresh_cookie = session.cookies.get("refresh_token")
                log_step(f"  Cookie attributes:")
                for attr in ["secure", "httponly", "samesite", "path", "domain"]:
                    log_step(f"    - {attr}: {getattr(refresh_cookie, attr, 'N/A')}")
            else:
                log_step("✗ NO refresh_token cookie found!")
                log_step("  Available cookies:")
                for name, value in cookies.items():
                    log_step(f"    - {name}: {value[:20]}...")
        else:
            error = login_response.json()
            log_step(f"✗ Login failed: {error}")
            return

    except Exception as e:
        log_step(f"✗ Login error: {e}")
        return

    # Step 2: Test refresh endpoint
    log_step("\n" + "=" * 60)
    log_step("STEP 2: Test Token Refresh")
    log_step("=" * 60)

    try:
        refresh_response = session.post(f"{API_BASE}/auth/refresh")
        log_step(f"Refresh Status: {refresh_response.status_code}")

        if refresh_response.status_code == 200:
            data = refresh_response.json()
            new_access_token = data.get("access_token")
            log_step(f"✓ New access token received (length: {len(new_access_token)})")
            log_step(f"  Expires in: {data.get('expires_in')} seconds")

            # Check if cookie was updated
            cookies = session.cookies.get_dict()
            if "refresh_token" in cookies:
                log_step("✓ Refresh token cookie still present")
        else:
            error_text = refresh_response.text
            try:
                error_json = refresh_response.json()
                log_step(f"✗ Refresh failed: {error_json}")
            except:
                log_step(f"✗ Refresh failed (status {refresh_response.status_code}): {error_text[:200]}")

    except Exception as e:
        log_step(f"✗ Refresh error: {e}")

    # Step 3: Test /users/me with access token
    log_step("\n" + "=" * 60)
    log_step("STEP 3: Test Authenticated Request")
    log_step("=" * 60)

    try:
        me_response = session.get(
            f"{API_BASE}/users/me",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        log_step(f"GET /users/me Status: {me_response.status_code}")

        if me_response.status_code == 200:
            user = me_response.json()
            log_step(f"✓ User data retrieved: {user.get('email')}")
        else:
            log_step(f"✗ Failed to get user data")

    except Exception as e:
        log_step(f"✗ User request error: {e}")

    # Summary
    log_step("\n" + "=" * 60)
    log_step("SUMMARY")
    log_step("=" * 60)
    log_step(f"Session cookies: {list(session.cookies.keys())}")

if __name__ == "__main__":
    test_auth_flow()
