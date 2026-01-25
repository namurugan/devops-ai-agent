# Verification: /api/automation/trigger Endpoint

## Endpoint Details
- **URL**: `http://localhost:8002/api/automation/trigger`
- **Method**: POST
- **Content-Type**: application/json
- **Body**: `{}` (optional, can be empty)

## Expected Response Structure

The endpoint **always returns a response** with the following structure:

### Success Response (Tests Passed)
```json
{
  "status": "success",
  "message": "All tests passed",
  "return_code": 0,
  "stdout": "...",
  "stderr": "...",
  "command": "python -m pytest ...",
  "working_directory": "...",
  "timestamp": "2024-01-01T12:00:00"
}
```

### Failure Response (Tests Failed)
```json
{
  "status": "failed",
  "message": "Some tests failed",
  "return_code": 1,
  "stdout": "...",
  "stderr": "...",
  "command": "python -m pytest ...",
  "working_directory": "...",
  "timestamp": "2024-01-01T12:00:00",
  "ai_suggestion": {
    "build_type": "automation",
    "error_message": "...",
    "suggestion": "...",
    "model_used": "...",
    "prompt_sent": "...",
    "raw_response": "...",
    "source": "ai",
    "timestamp": "2024-01-01T12:00:00"
  }
}
```

## Testing Instructions

### Using PowerShell (Windows)
```powershell
# Run the test script
.\test_trigger_api.ps1

# Or manually:
$body = @{} | ConvertTo-Json
$response = Invoke-RestMethod -Uri "http://localhost:8002/api/automation/trigger" -Method POST -ContentType "application/json" -Body $body
$response | ConvertTo-Json -Depth 10
```

### Using curl (Windows/Linux)
```bash
curl -X POST http://localhost:8002/api/automation/trigger \
  -H "Content-Type: application/json" \
  -d "{}" \
  -o response.json

# View response
cat response.json  # Linux
type response.json # Windows
```

### Using Python
```python
import requests
import json

response = requests.post(
    "http://localhost:8002/api/automation/trigger",
    json={},
    timeout=600  # 10 minutes timeout
)

print(json.dumps(response.json(), indent=2))
```

## Response Guarantees

✅ **The endpoint ALWAYS returns a response** - no matter what happens:
- If tests pass → Returns success response
- If tests fail → Returns failure response with AI suggestion
- If error occurs → Returns HTTP error with detail message
- If timeout → Returns HTTP 504 error

## Notes

- Tests may take several minutes to complete (timeout is 10 minutes)
- The response includes full pytest output in `stdout` and `stderr` fields
- If tests fail, `ai_suggestion` field is automatically included
- The endpoint runs pytest synchronously, so it will wait for completion
