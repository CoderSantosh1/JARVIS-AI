$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot
$DataDir = Join-Path $RootDir "data"
$PidFile = Join-Path $DataDir "jarvis_pids.json"
New-Item -ItemType Directory -Force -Path $DataDir | Out-Null

Write-Host "=== Starting JARVIS AI ===" -ForegroundColor Cyan

$BackendDir = Join-Path $RootDir "backend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Error "Backend virtual environment not found. Run .\scripts\setup.ps1 first."
}

$pids = @{}

# 1. Start FastAPI backend
Write-Host "Starting FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Yellow
$backendProc = Start-Process -FilePath $VenvPython `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory $BackendDir `
    -PassThru
$pids["backend"] = $backendProc.Id

# Wait for backend health
$backendReady = $false
for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep -Milliseconds 500
    try {
        $resp = Invoke-RestMethod -Uri "http://127.0.0.1:8000/" -TimeoutSec 2
        if ($resp.status -eq "online") {
            $backendReady = $true
            break
        }
    } catch {}
}
if (-not $backendReady) {
    Write-Error "FastAPI backend failed to respond on http://127.0.0.1:8000"
}
Write-Host "Backend online (PID $($backendProc.Id))." -ForegroundColor Green

# 2. Start Next.js Dashboard
Write-Host "Starting Next.js web dashboard on http://127.0.0.1:3000 ..." -ForegroundColor Yellow
$dashProc = Start-Process -FilePath "cmd.exe" `
    -ArgumentList "/c", "npm --workspace=apps/dashboard run dev" `
    -WorkingDirectory $RootDir `
    -PassThru
$pids["dashboard"] = $dashProc.Id

# 3. Start Electron Desktop App
Write-Host "Starting Electron desktop application ..." -ForegroundColor Yellow
$deskProc = Start-Process -FilePath "cmd.exe" `
    -ArgumentList "/c", "npm --workspace=apps/desktop run dev" `
    -WorkingDirectory $RootDir `
    -PassThru
$pids["desktop"] = $deskProc.Id

$pids | ConvertTo-Json | Set-Content -Path $PidFile -Encoding UTF8

Write-Host "JARVIS AI started:" -ForegroundColor Green
Write-Host "  Backend API : http://127.0.0.1:8000 (docs: /docs)"
Write-Host "  Web Dashboard: http://127.0.0.1:3000"
Write-Host "  Desktop App  : Electron launching..."
Write-Host "Run .\scripts\stop.ps1 to safely stop JARVIS processes."
