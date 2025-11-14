"""Quick test script to verify template API endpoint works"""
import requests
import json
import os

# NOTE: This is a test script for local development only
# Uses test credentials from seed_test_data.py

# Login first to get a valid token
# Using test user credentials (not production secrets)
TEST_EMAIL = os.getenv("TEST_USER_EMAIL", "starter@example.com")
TEST_PASSWORD = os.getenv("TEST_USER_PASSWORD", "password123")

login_response = requests.post(
    "http://localhost:8000/api/v1/auth/login",
    json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
)

if login_response.status_code != 200:
    print(f"❌ Login failed: {login_response.status_code}")
    print(login_response.text)
    exit(1)

token = login_response.json()["access_token"]
print(f"✅ Got token: {token[:50]}...")

# Try to create a template
headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}

template_data = {
    "name": "API Test Template",
    "description": "Testing from Python script",
    "category": "blog",
    "tags": ["test"],
    "structure": {
        "promptTemplate": "This is a test prompt",
        "variables": []
    }
}

print("\n📤 Sending POST request to create template...")
create_response = requests.post(
    "http://localhost:8000/api/v1/templates",
    headers=headers,
    json=template_data
)

print(f"Status: {create_response.status_code}")
print(f"Response Text: {create_response.text}")

try:
    print(f"Response JSON: {json.dumps(create_response.json(), indent=2)}")
except:
    pass

if create_response.status_code == 201:
    print("\n✅ SUCCESS! Template created via API")
else:
    print(f"\n❌ FAILED: {create_response.status_code}")
