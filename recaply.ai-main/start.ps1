# PowerShell script to start the Recaply.AI project locally

$ErrorActionPreference = "Stop"
$ProjectRoot = $PSScriptRoot
$BackendDir = Join-Path $ProjectRoot "Backend2-main"

Write-Host "Starting Recaply.AI..." -ForegroundColor Cyan

# 1. Check for .env file and prompt if missing
$EnvPath = Join-Path $BackendDir ".env"
if (-Not (Test-Path $EnvPath)) {
    Write-Host "No .env file found in Backend2-main." -ForegroundColor Yellow
    Write-Host "Creating a template .env file..." -ForegroundColor Cyan
    
    $EnvContent = @"
GROQ_API_KEY=your_groq_api_key_here
PORT=8000
LOG_LEVEL=info
ENVIRONMENT=development
"@
    Set-Content -Path $EnvPath -Value $EnvContent
    Write-Host "IMPORTANT: Please open Backend2-main/.env and add your GROQ_API_KEY for the AI to work." -ForegroundColor Red
}

# 2. Setup Python Virtual Environment
Set-Location $BackendDir
if (-Not (Test-Path "venv")) {
    Write-Host "Creating Python virtual environment..." -ForegroundColor Cyan
    python -m venv venv
}

Write-Host "Activating virtual environment and installing dependencies..." -ForegroundColor Cyan
# Run python using the venv executable directly to ensure we use the venv
$VenvPython = Join-Path $BackendDir "venv\Scripts\python.exe"
$VenvPip = Join-Path $BackendDir "venv\Scripts\pip.exe"

& $VenvPip install -r requirements.txt

# 3. Start Backend in a separate job/window
Write-Host "Starting FastAPI Backend..." -ForegroundColor Cyan
$BackendCommand = "cd '$BackendDir'; .\venv\Scripts\activate; uvicorn app:app --host 0.0.0.0 --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $BackendCommand

# 4. Start Frontend
Set-Location $ProjectRoot
Write-Host "Starting Frontend Server on port 8080..." -ForegroundColor Cyan
$FrontendCommand = "cd '$ProjectRoot'; python -m http.server 8080"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $FrontendCommand

Write-Host "Both servers are starting up!" -ForegroundColor Green
Write-Host "Backend running at: http://localhost:8000"
Write-Host "Frontend running at: http://localhost:8080/index.html" -ForegroundColor Green
Write-Host "Opening frontend in your default browser..."

# Give the servers a moment to start
Start-Sleep -Seconds 2

Start-Process "http://localhost:8080/index.html"

Write-Host "Done! Keep the two new PowerShell windows open while using the app." -ForegroundColor Cyan
