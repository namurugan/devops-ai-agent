# Test Automation Trigger API
Write-Host "Testing /api/automation/trigger endpoint..." -ForegroundColor Cyan
Write-Host "=" * 60

try {
    $body = @{} | ConvertTo-Json
    
    Write-Host "Sending POST request to http://localhost:8002/api/automation/trigger"
    Write-Host "Body: $body"
    Write-Host ""
    
    # Make the request with a long timeout (tests can take time)
    $response = Invoke-WebRequest `
        -Uri "http://localhost:8002/api/automation/trigger" `
        -Method POST `
        -ContentType "application/json" `
        -Body $body `
        -TimeoutSec 600 `
        -UseBasicParsing
    
    Write-Host "Status Code: $($response.StatusCode)" -ForegroundColor Green
    Write-Host "Response Length: $($response.Content.Length) characters"
    Write-Host ""
    Write-Host "Response Content:" -ForegroundColor Yellow
    Write-Host "-" * 60
    
    # Parse and display JSON response
    $jsonResponse = $response.Content | ConvertFrom-Json
    
    Write-Host "Status: $($jsonResponse.status)" -ForegroundColor $(if ($jsonResponse.status -eq 'success') { 'Green' } else { 'Yellow' })
    Write-Host "Message: $($jsonResponse.message)"
    Write-Host "Return Code: $($jsonResponse.return_code)"
    
    if ($jsonResponse.ai_suggestion) {
        Write-Host ""
        Write-Host "AI Suggestion Found:" -ForegroundColor Green
        Write-Host "  Build Type: $($jsonResponse.ai_suggestion.build_type)"
        Write-Host "  Source: $($jsonResponse.ai_suggestion.source)"
        Write-Host "  Suggestion Length: $($jsonResponse.ai_suggestion.suggestion.Length) characters"
        if ($jsonResponse.ai_suggestion.model_used) {
            Write-Host "  Model Used: $($jsonResponse.ai_suggestion.model_used)"
        }
    } else {
        Write-Host ""
        Write-Host "No AI Suggestion (tests passed or no failures)" -ForegroundColor Gray
    }
    
    Write-Host ""
    Write-Host "Full Response (JSON):" -ForegroundColor Cyan
    Write-Host "-" * 60
    $jsonResponse | ConvertTo-Json -Depth 10
    
    Write-Host ""
    Write-Host "Test completed successfully!" -ForegroundColor Green
    
} catch {
    Write-Host ""
    Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
    if ($_.Exception.Response) {
        $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
        $responseBody = $reader.ReadToEnd()
        Write-Host "Response Body: $responseBody" -ForegroundColor Red
    }
    exit 1
}
