# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Quick API endpoint test for Content Templates
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_list_templates():
    """Test GET /api/v1/templates"""
    print("\n" + "="*60)
    print("TEST: List Templates (GET /api/v1/templates)")
    print("="*60)
    
    response = requests.get(f"{BASE_URL}/api/v1/templates")
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Success!")
        print(f"Total templates: {data.get('total', 0)}")
        print(f"Templates returned: {len(data.get('templates', []))}")
        print(f"\nTemplates:")
        for template in data.get('templates', []):
            print(f"  - {template['name']}")
            print(f"    Category: {template['category']}")
            print(f"    Type: {template['type']}")
            print(f"    Variables: {len(template['structure']['variables'])}")
            print()
    else:
        print(f"❌ Error: {response.text}")

def test_get_template_by_id():
    """Test GET /api/v1/templates/{id}"""
    print("\n" + "="*60)
    print("TEST: Get Template by ID")
    print("="*60)
    
    # First get a template ID
    list_response = requests.get(f"{BASE_URL}/api/v1/templates")
    if list_response.status_code == 200:
        templates = list_response.json().get('templates', [])
        if templates:
            template_id = templates[0]['_id']
            print(f"Testing with template ID: {template_id}")
            
            response = requests.get(f"{BASE_URL}/api/v1/templates/{template_id}")
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                template = response.json()
                print(f"✅ Success!")
                print(f"Template: {template['name']}")
                print(f"Description: {template['description']}")
                print(f"Prompt Template: {template['structure']['promptTemplate'][:100]}...")
            else:
                print(f"❌ Error: {response.text}")
        else:
            print("❌ No templates found to test with")
    else:
        print("❌ Could not get template list")

def test_filter_by_category():
    """Test GET /api/v1/templates?category=blog"""
    print("\n" + "="*60)
    print("TEST: Filter by Category (category=blog)")
    print("="*60)
    
    response = requests.get(f"{BASE_URL}/api/v1/templates?category=blog")
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Success!")
        print(f"Blog templates found: {data.get('total', 0)}")
        for template in data.get('templates', []):
            print(f"  - {template['name']} (category: {template['category']})")
    else:
        print(f"❌ Error: {response.text}")

if __name__ == "__main__":
    print("\n🚀 Content Templates API Test")
    print("="*60)
    print("Testing API endpoints at:", BASE_URL)
    
    try:
        test_list_templates()
        test_get_template_by_id()
        test_filter_by_category()
        
        print("\n" + "="*60)
        print("✅ All tests completed!")
        print("="*60 + "\n")
    except Exception as e:
        print(f"\n❌ Error: {e}")
