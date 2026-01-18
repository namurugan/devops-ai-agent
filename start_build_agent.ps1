# Quick Start Script for Build Agent
# This script starts both services needed for the build agent

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Build Agent Quick Start" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if Python is available
try {
    $pythonVersion = python --version 2>&1
    Write-Host "Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "Python not found! Please install Python 3.11+" -ForegroundColor Red
    exit 1
}

# Check if services are already running
$buildPhaseRunning = Test-NetConnection -ComputerName localhost -Port 8001 -InformationLevel Quiet -WarningAction SilentlyContinue
$agentRunning = Test-NetConnection -ComputerName localhost -Port 8002 -InformationLevel Quiet -WarningAction SilentlyContinue

if ($buildPhaseRunning) {
    Write-Host "Build Phase Service (port 8001) is already running" -ForegroundColor Yellow
} else {
    Write-Host "Starting Build Phase Service (port 8001)..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot\build-phase'; python main.py"
    Start-Sleep -Seconds 2
}

if ($agentRunning) {
    Write-Host "Central Agent AI Service (port 8002) is already running" -ForegroundColor Yellow
} else {
    Write-Host "Starting Central Agent AI Service (port 8002)..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot\central-agent-ai'; python main.py"
    Start-Sleep -Seconds 2
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Services Started!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Build Phase Service:    http://localhost:8001" -ForegroundColor White
Write-Host "Central Agent AI:       http://localhost:8002" -ForegroundColor White
Write-Host ""
Write-Host "API Documentation:" -ForegroundColor Yellow
Write-Host "  Build Phase:          http://localhost:8001/docs" -ForegroundColor White
Write-Host "  Central Agent AI:     http://localhost:8002/docs" -ForegroundColor White
Write-Host ""
Write-Host "To test the system:" -ForegroundColor Yellow
Write-Host "  1. Create an error in frontend/src/App.jsx" -ForegroundColor White
Write-Host "  2. Build: POST http://localhost:8001/api/build/build" -ForegroundColor White
Write-Host "  3. Watch the console - fixes are applied automatically!" -ForegroundColor White
Write-Host ""
Write-Host "Press any key to exit..." -ForegroundColor Gray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

