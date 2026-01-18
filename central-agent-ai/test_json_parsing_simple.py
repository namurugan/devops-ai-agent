"""
Simple test for JSON parsing methods - tests methods directly without full service
"""

import json
import re
from typing import Dict, Any, List

def _parse_json_response(response: str) -> Dict[str, Any]:
    """
    Parse JSON response from LLM, handling cases where JSON might be embedded in text
    Returns parsed JSON or None if parsing fails
    """
    if not response or not isinstance(response, str):
        return None
    
    try:
        # First, try to parse the response directly as JSON
        parsed = json.loads(response)
        print("[OK] Successfully parsed JSON directly")
        return parsed
    except json.JSONDecodeError as e:
        print(f"Direct JSON parse failed: {e}")
        
        # Try to extract JSON from the response if it's embedded in text
        # Look for JSON object boundaries (find first { and last })
        json_start = response.find('{')
        json_end = response.rfind('}') + 1
        
        if json_start != -1 and json_end > json_start:
            json_str = response[json_start:json_end]
            try:
                parsed = json.loads(json_str)
                print("[OK] Successfully parsed JSON from extracted text")
                return parsed
            except json.JSONDecodeError as e2:
                print(f"Extracted JSON parse failed: {e2}")
                # Try to fix common JSON issues
                # Remove trailing commas
                json_str_fixed = re.sub(r',\s*}', '}', json_str)
                json_str_fixed = re.sub(r',\s*]', ']', json_str_fixed)
                try:
                    parsed = json.loads(json_str_fixed)
                    print("[OK] Successfully parsed JSON after fixing trailing commas")
                    return parsed
                except json.JSONDecodeError:
                    pass
        
        # Try to find JSON array
        array_start = response.find('[')
        array_end = response.rfind(']') + 1
        
        if array_start != -1 and array_end > array_start:
            json_str = response[array_start:array_end]
            try:
                # Wrap in object if it's just an array
                parsed = json.loads(json_str)
                if isinstance(parsed, list):
                    print("[OK] Successfully parsed JSON array, wrapped in object")
                    return {"suggestions": parsed}
            except json.JSONDecodeError:
                pass
        
        print(f"[ERROR] Failed to parse JSON response. Response preview: {response[:200]}...")
        return None

def _extract_suggestions_from_text(text: str) -> List[Dict[str, Any]]:
    """
    Fallback: Extract suggestions from text response when JSON parsing fails.
    """
    suggestions = []
    
    # Pattern to match numbered items: 1., 2., etc. followed by content
    numbered_pattern = r'(?:^|\n)\s*(\d+)[\.\)]\s+(.+?)(?=(?:^|\n)\s*\d+[\.\)]\s+|$)'
    matches = re.findall(numbered_pattern, text, re.MULTILINE | re.DOTALL)
    
    if not matches:
        # Try alternative patterns
        numbered_pattern = r'(?:^|\n)\s*(\d+)[\.\)]\s+(.+?)(?=\n\n|\n\s*\d+[\.\)]|$)'
        matches = re.findall(numbered_pattern, text, re.MULTILINE | re.DOTALL)
    
    if matches:
        for idx, (number, content) in enumerate(matches):
            content = content.strip()
            if not content or len(content) < 10:
                continue
            
            # Calculate confidence score: first suggestion gets highest, decreasing
            confidence = max(0.5, 0.95 - (idx * 0.1))
            
            # Try to extract file path from content
            file_path = None
            file_patterns = [
                r'file[:\s]+([^\s\n]+\.(?:py|jsx|js))',
                r'([^\s\n]+\.(?:py|jsx|js))',
                r'path[:\s]+([^\s\n]+)',
            ]
            for pattern in file_patterns:
                match = re.search(pattern, content, re.IGNORECASE)
                if match:
                    file_path = match.group(1)
                    break
            
            # Try to extract line number
            line_number = None
            line_patterns = [
                r'line\s+(\d+)',
                r'line\s+number\s+(\d+)',
                r'at\s+line\s+(\d+)',
            ]
            for pattern in line_patterns:
                match = re.search(pattern, content, re.IGNORECASE)
                if match:
                    line_number = int(match.group(1))
                    break
            
            suggestion = {
                "suggestion": content,
                "confidence_score": round(confidence, 2),
                "file_path": file_path,
                "change_type": "modify",
                "line_number": line_number,
                "old_code": None,
                "new_code": None
            }
            suggestions.append(suggestion)
    
    return suggestions

def test_all():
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
    }
  ]
}'''
    
    parsed = _parse_json_response(valid_json)
    if parsed and "suggestions" in parsed:
        print("[OK] JSON parsing successful!")
        print(f"Found {len(parsed['suggestions'])} suggestions")
        for idx, sug in enumerate(parsed['suggestions'], 1):
            print(f"  {idx}. Confidence: {sug.get('confidence_score', 0):.2f} | {sug.get('suggestion', '')[:50]}")
    else:
        print("[ERROR] JSON parsing failed!")
    
    print("\n" + "=" * 80)
    print("TEST 2: Text Response (Fallback)")
    print("=" * 80)
    text_response = """Here are the solutions:

1. Add missing import statement in frontend/src/App.jsx at line 1
   Add: import React from 'react'

2. Fix syntax error in frontend/src/App.jsx at line 11
   Change: const [showForm, setShowForm] = useState(false
   To: const [showForm, setShowForm] = useState(false)"""
    
    suggestions = _extract_suggestions_from_text(text_response)
    if suggestions:
        print(f"[OK] Text extraction successful! Found {len(suggestions)} suggestions")
        for idx, sug in enumerate(suggestions, 1):
            conf = sug.get('confidence_score', 0)
            file_path = sug.get('file_path', 'N/A')
            print(f"  {idx}. Confidence: {conf:.2f} | File: {file_path}")
    else:
        print("[ERROR] Text extraction failed!")

if __name__ == "__main__":
    test_all()

