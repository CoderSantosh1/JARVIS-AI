$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot
Set-Location $RootDir

Write-Host "=== JARVIS AI Windows Setup ===" -ForegroundColor Cyan

# 1. Check Windows version
$os = Get-CimInstance Win32_OperatingSystem
Write-Host "OS: $($os.Caption) ($($os.Version), $($os.OSArchitecture))"

# 2. Check Python
try {
    $pyVer = python --version 2>&1
    Write-Host "Python: $pyVer" -ForegroundColor Green
} catch {
    Write-Error "Python is required. Install Python 3.11+ from https://www.python.org/downloads/"
}

# 3. Check Node.js
try {
    $nodeVer = node --version 2>&1
    Write-Host "Node.js: $nodeVer" -ForegroundColor Green
} catch {
    Write-Error "Node.js 20+ is required. Install from https://nodejs.org/"
}

# 4. Copy .env if missing
if (-not (Test-Path "$RootDir\.env")) {
    Copy-Item "$RootDir\.env.example" "$RootDir\.env"
    Write-Host "Created .env from .env.example" -ForegroundColor Green
}

# 5. Create virtual environment & install backend dependencies
$BackendDir = Join-Path $RootDir "backend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "Creating Python virtual environment..." -ForegroundColor Yellow
    python -m venv (Join-Path $BackendDir ".venv")
}
Write-Host "Installing backend Python dependencies..." -ForegroundColor Yellow
& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -r (Join-Path $BackendDir "requirements.txt")

# 6. Install Playwright Chromium
Write-Host "Installing Playwright Chromium browser..." -ForegroundColor Yellow
$PlaywrightExe = Join-Path $BackendDir ".venv\Scripts\playwright.exe"
& $PlaywrightExe install chromium

# 7. Install frontend dependencies
Write-Host "Installing Node.js workspace dependencies..." -ForegroundColor Yellow
npm install

# 8. Prepare local SQLite database
Write-Host "Initializing SQLite database..." -ForegroundColor Yellow
Push-Location $BackendDir
& $VenvPython -c "from app.database.database import init_db; init_db(); print('Database initialized.')"
Pop-Location

# 9. Check Ollama & model availability
Write-Host "Checking Ollama local AI..." -ForegroundColor Yellow
$ollamaCmd = Get-Command ollama -ErrorAction SilentlyContinue
if (-not $ollamaCmd) {
    Write-Warning "Ollama is not installed. Install it via: winget install Ollama.Ollama  (or https://ollama.com/download/windows)"
} else {
    Write-Host "Ollama found: $($ollamaCmd.Source)" -ForegroundColor Green
    try {
        $tags = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 3
        $models = $tags.models | ForEach-Object { $_.name }
        if ($models -contains "qwen3:4b") {
            Write-Host "Default model qwen3:4b is ready." -ForegroundColor Green
        } else {
            Write-Warning "Ollama is running, but 'qwen3:4b' is not pulled yet. Run: ollama pull qwen3:4b"
        }
    } catch {
        Write-Warning "Ollama daemon is not running. Start it with: ollama serve  then run: ollama pull qwen3:4b"
    }
}

Write-Host "=== Setup complete. Run .\scripts\start.ps1 to launch JARVIS AI ===" -ForegroundColor Cyan
