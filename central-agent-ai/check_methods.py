import sys
import importlib

# Clear cache
if 'build_ai_service' in sys.modules:
    del sys.modules['build_ai_service']

# Reload
import build_ai_service
importlib.reload(build_ai_service)

# Check methods
s = build_ai_service.BuildAIService()
methods = [m for m in dir(s) if not m.startswith('__')]
print('Available methods:', methods)
print('Has _parse_json_response:', hasattr(s, '_parse_json_response'))
print('Has _extract_suggestions_from_text:', hasattr(s, '_extract_suggestions_from_text'))

