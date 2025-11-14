#!/usr/bin/env python3
"""Quick test script for link validation endpoint."""
import asyncio
import httpx
import os

API_BASE = os.getenv("API_BASE", "http://localhost:8000")

async def test_validation_endpoint():
    """Test the link validation endpoint."""
    async with httpx.AsyncClient() as client:
        # Test data
        test_url = "https://www.google.com"
        
        # This would require authentication in production
        # For now, just test that the endpoint exists and returns expected structure
        print(f"Testing validation endpoint with URL: {test_url}")
        print("Note: This test requires authentication to work fully")
        print("Checking if endpoint is registered...")
        
        # Check OpenAPI spec
        response = await client.get(f"{API_BASE}/openapi.json")
        if response.status_code == 200:
            spec = response.json()
            paths = spec.get("paths", {})
            
            # Look for validation endpoint
            validation_path = None
            for path in paths:
                if "validate" in path and "/links/" in path:
                    validation_path = path
                    break
            
            if validation_path:
                print(f"✅ Found validation endpoint: {validation_path}")
                print(f"   Methods: {list(paths[validation_path].keys())}")
                
                # Show expected request/response
                if "post" in paths[validation_path]:
                    post_spec = paths[validation_path]["post"]
                    print(f"   Summary: {post_spec.get('summary', 'N/A')}")
                    print(f"   Description: {post_spec.get('description', 'N/A')[:100]}...")
                return True
            else:
                print("❌ Validation endpoint not found in API spec")
                return False
        else:
            print(f"❌ Failed to fetch OpenAPI spec: {response.status_code}")
            return False

if __name__ == "__main__":
    result = asyncio.run(test_validation_endpoint())
    exit(0 if result else 1)
