"""
Test script for build suggestions with confidence scores
Tests the JSON parsing and text extraction fallback
"""

import json
import importlib
import sys

# Force reload the module to get latest changes
if 'build_ai_service' in sys.modules:
    importlib.reload(sys.modules['build_ai_service'])

from build_ai_service import get_build_ai_service

def test_json_parsing():
    """Test JSON parsing with sample responses"""
    try:
        service = get_build_ai_service()
        print(f"Service type: {type(service)}")
        print(f"Has _parse_json_response: {hasattr(service, '_parse_json_response')}")
    except Exception as e:
        print(f"[ERROR] Error getting service: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Test 1: Valid JSON response
    print("=" * 80)
    print("TEST 1: Valid JSON Response")
    print("=" * 80)
    valid_json = '''{
  "suggestions": [
    {
      "suggestion": "Add missing import statement",
      "confidence_score": 0.95,
      "file_path": "frontend/src/App.jsx",
      "change_type": "add",
      "line_number": 1,
      "old_code": null,
      "new_code": "import React from 'react'"
    },
    {
      "suggestion": "Fix syntax error",
      "confidence_score": 0.85,
      "file_path": "frontend/src/App.jsx",
      "change_type": "modify",
      "line_number": 11,
      "old_code": "const [showForm, setShowForm] = useState(false",
      "new_code": "const [showForm, setShowForm] = useState(false)"
    }
  ]
}'''
    
    try:
        parsed = service._parse_json_response(valid_json)
    except AttributeError as e:
        print(f"[ERROR] AttributeError: {e}")
        print(f"Available methods: {[m for m in dir(service) if not m.startswith('__')]}")
        return
    except Exception as e:
        print(f"[ERROR] Error calling _parse_json_response: {e}")
        import traceback
        traceback.print_exc()
        return
    if parsed and "suggestions" in parsed:
        print("[OK] JSON parsing successful!")
        print(f"Found {len(parsed['suggestions'])} suggestions")
        for idx, sug in enumerate(parsed['suggestions'], 1):
            print(f"  {idx}. Confidence: {sug.get('confidence_score', 0):.2f} | {sug.get('suggestion', '')[:50]}")
    else:
        print("[ERROR] JSON parsing failed!")
    
    # Test 2: JSON wrapped in markdown
    print("\n" + "=" * 80)
    print("TEST 2: JSON in Markdown Code Block")
    print("=" * 80)
    markdown_json = '''Here's the solution:

```json
{
  "suggestions": [
    {
      "suggestion": "Fix import",
      "confidence_score": 0.9,
      "file_path": "App.jsx",
      "change_type": "modify"
    }
  ]
}
```'''
    
    try:
        parsed = service._parse_json_response(markdown_json)
    except Exception as e:
        print(f"[ERROR] Error: {e}")
        parsed = None
    if parsed and "suggestions" in parsed:
        print("[OK] JSON extraction from markdown successful!")
    else:
        print("[ERROR] JSON extraction from markdown failed!")
    
    # Test 3: Text response (fallback)
    print("\n" + "=" * 80)
    print("TEST 3: Text Response (Fallback)")
    print("=" * 80)
    text_response = """Here are the solutions:

1. Add missing import statement in frontend/src/App.jsx at line 1
   Add: import React from 'react'

2. Fix syntax error in frontend/src/App.jsx at line 11
   Change: const [showForm, setShowForm] = useState(false
   To: const [showForm, setShowForm] = useState(false)

3. Update component structure"""
    
    try:
        suggestions = service._extract_suggestions_from_text(text_response)
    except Exception as e:
        print(f"[ERROR] Error: {e}")
        import traceback
        traceback.print_exc()
        suggestions = None
    if suggestions:
        print(f"[OK] Text extraction successful! Found {len(suggestions)} suggestions")
        for idx, sug in enumerate(suggestions, 1):
            conf = sug.get('confidence_score', 0)
            file_path = sug.get('file_path', 'N/A')
            print(f"  {idx}. Confidence: {conf:.2f} | File: {file_path}")
    else:
        print("[ERROR] Text extraction failed!")
    
    # Test 4: Real build log (simulated)
    print("\n" + "=" * 80)
    print("TEST 4: Simulated Build Error")
    print("=" * 80)
    build_log = """=== Building Project: npm run build ===
Error: 'useState' is not defined
  at App.jsx:11:15
ModuleNotFoundError: Cannot find module 'react'"""
    
    error_messages = ["'useState' is not defined", "Cannot find module 'react'"]
    
    print("Sending to AI service...")
    print("(Note: This will make an actual API call to Hugging Face)")
    print("(Skipping to avoid API costs - uncomment below to test)")
    # Uncomment below to test actual API call:
    # result = service.get_suggestion(
    #     build_log=build_log,
    #     build_type="frontend",
    #     error_messages=error_messages
    # )
    result = {"suggestions_data": None, "suggestion": "Test skipped"}
    
    print("\n" + "=" * 80)
    print("RESULT:")
    print("=" * 80)
    print(f"Has suggestions_data: {result.get('suggestions_data') is not None}")
    if result.get('suggestions_data'):
        print(f"Number of suggestions: {len(result['suggestions_data'])}")
        for idx, sug in enumerate(result['suggestions_data'], 1):
            conf = sug.get('confidence_score', 0)
            file_path = sug.get('file_path', 'N/A')
            change_type = sug.get('change_type', 'N/A')
            print(f"  {idx}. Confidence: {conf:.2f} | File: {file_path} | Type: {change_type}")
    print(f"\nSuggestion text: {result.get('suggestion', '')[:200]}...")

if __name__ == "__main__":
    test_json_parsing()

