"""
Check if backend is running the updated code
"""
import requests
import sys

BACKEND_URL = "http://localhost:8000"

print("=" * 70)
print("Backend Version Check")
print("=" * 70)

try:
    # Check if backend is running
    print(f"Checking backend at: {BACKEND_URL}")
    health = requests.get(f"{BACKEND_URL}/api/health", timeout=2)
    print(f"Health check: {health.status_code}")
    
    # Try to get version info
    version = requests.get(f"{BACKEND_URL}/api/test-version", timeout=2)
    if version.status_code == 200:
        info = version.json()
        print("\n[OK] Backend is running UPDATED code:")
        print(f"  Version: {info.get('version', 'unknown')}")
        print(f"  Has enum conversion: {info.get('has_enum_conversion', False)}")
    elif version.status_code == 404:
        print("\n[WARNING] Backend is running OLD code!")
        print("  The /api/test-version endpoint doesn't exist in old code")
        print("  You need to RESTART your backend server!")
    else:
        print(f"\n[UNKNOWN] Got status {version.status_code}")
        print(f"  Response: {version.text}")
        
except requests.exceptions.ConnectionError:
    print("\n[ERROR] Cannot connect to backend!")
    print("  Make sure your backend is running:")
    print("    cd backend")
    print("    uvicorn main:app --reload")
    sys.exit(1)
except Exception as e:
    print(f"\n[ERROR] {type(e).__name__}: {e}")
    sys.exit(1)

print("\n" + "=" * 70)
