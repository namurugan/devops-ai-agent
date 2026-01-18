"""
Quick test script to verify automation endpoint is working
Run this while the service is running on port 8002
"""
import requests
import json

API_URL = "http://localhost:8002"

def test_automation_endpoint():
    print("\n" + "=" * 80)
    print("🧪 TESTING AUTOMATION ENDPOINT")
    print("=" * 80)
    
    # Test 1: Health check
    print("\n1. Testing health endpoint...")
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        print(f"    Health check: {response.status_code}")
        print(f"   Response: {response.json()}")
    except Exception as e:
        print(f"    Health check failed: {e}")
        return
    
    # Test 2: Test endpoint
    print("\n2. Testing automation test endpoint...")
    try:
        response = requests.get(f"{API_URL}/api/automation/suggestions/test", timeout=5)
        print(f"    Test endpoint: {response.status_code}")
        print(f"   Response: {response.json()}")
    except Exception as e:
        print(f"    Test endpoint failed: {e}")
        return
    
    # Test 3: Latest endpoint (should return empty initially)
    print("\n3. Testing /latest endpoint...")
    try:
        response = requests.get(f"{API_URL}/api/automation/suggestions/latest", timeout=5)
        print(f"    Latest endpoint: {response.status_code}")
        data = response.json()
        print(f"   Response: {json.dumps(data, indent=2)}")
    except Exception as e:
        print(f"    Latest endpoint failed: {e}")
        return
    
    # Test 4: Send a test error
    print("\n4. Testing /get endpoint with sample error...")
    test_data = {
        "error_message": "Test error: Element not found",
        "test_name": "test_sample",
        "error_type": "NoSuchElementException"
    }
    try:
        print(f"   Sending: {json.dumps(test_data, indent=2)}")
        response = requests.post(
            f"{API_URL}/api/automation/suggestions/get",
            json=test_data,
            timeout=120  # AI call might take time
        )
        print(f"    Get endpoint: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"   Suggestion received: {len(result.get('suggestion', ''))} characters")
            print(f"   Model used: {result.get('model_used', 'N/A')}")
        else:
            print(f"   Response: {response.text[:200]}")
    except Exception as e:
        print(f"    Get endpoint failed: {e}")
        return
    
    # Test 5: Check latest again (should have suggestion now)
    print("\n5. Testing /latest endpoint again (should have suggestion)...")
    try:
        response = requests.get(f"{API_URL}/api/automation/suggestions/latest", timeout=5)
        print(f"    Latest endpoint: {response.status_code}")
        data = response.json()
        print(f"   Has suggestion: {data.get('has_suggestion', False)}")
        print(f"   Request in progress: {data.get('request_in_progress', False)}")
        if data.get('suggestion'):
            print(f"   Suggestion length: {len(data.get('suggestion', {}).get('suggestion', ''))} characters")
    except Exception as e:
        print(f"    Latest endpoint failed: {e}")
        return
    
    print("\n" + "=" * 80)
    print(" ALL TESTS COMPLETED")
    print("=" * 80 + "\n")

if __name__ == "__main__":
    test_automation_endpoint()

