"""
Test script to verify hardcoded executor integration with build_routes
"""
import sys
from pathlib import Path

# Add paths
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / "central-agent-ai"))

from central_agent_ai.common_models import ConfirmSuggestionRequest

# Test 1: Import check
print("=" * 60)
print("Test 1: Import check")
print("=" * 60)
try:
    from codeExecutor import execute_hardcoded_logic
    print(" codeExecutor imported successfully")
except Exception as e:
    print(f" Failed to import: {e}")
    sys.exit(1)

# Test 2: Check if build_routes can import
print("\n" + "=" * 60)
print("Test 2: build_routes import check")
print("=" * 60)
try:
    # Temporarily change to central-agent-ai directory
    import os
    old_cwd = os.getcwd()
    os.chdir("central-agent-ai")
    
    from build_routes import HARDCODED_EXECUTOR_AVAILABLE, execute_hardcoded_logic as executor_func
    print(f" build_routes imported successfully")
    print(f"   HARDCODED_EXECUTOR_AVAILABLE: {HARDCODED_EXECUTOR_AVAILABLE}")
    
    os.chdir(old_cwd)
except Exception as e:
    print(f" Failed to import build_routes: {e}")
    import traceback
    traceback.print_exc()

# Test 3: Test condition matching
print("\n" + "=" * 60)
print("Test 3: Condition matching")
print("=" * 60)
test_suggestions = [
    "You need to enable the task form component",
    "The task list needs to be imported",
    "Modify D:\\AgenticAI\\frontend\\src\\App.jsx to enable components",
    "1. [Confidence: 85%]\n   File: D:\\AgenticAI\\frontend\\src\\App.jsx\n   Uncomment task form imports",
    "This is about something else",
]

for suggestion in test_suggestions:
    result = execute_hardcoded_logic(suggestion)
    status = "" if result["executed"] else "ℹ "
    print(f"{status} '{suggestion[:50]}...' -> {result['message'][:60]}...")

print("\n" + "=" * 60)
print("All tests completed!")
print("=" * 60)

