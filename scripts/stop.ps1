$ErrorActionPreference = "Continue"
$RootDir = Split-Path -Parent $PSScriptRoot
$PidFile = Join-Path $RootDir "data\jarvis_pids.json"

Write-Host "=== Stopping JARVIS AI ===" -ForegroundColor Cyan

# Notify backend to cleanly shut down managed child tasks/browser
try {
    Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/desktop/emergency-stop" -Method Post -TimeoutSec 2 | Out-Null
} catch {}

if (-not (Test-Path $PidFile)) {
    Write-Host "No PID tracking file found at $PidFile. Nothing to stop." -ForegroundColor Yellow
    exit 0
}

$pids = Get-Content -Path $PidFile -Raw | ConvertFrom-Json

function Stop-ProcessTree([int]$ParentPid) {
    $children = Get-CimInstance Win32_Process -Filter "ParentProcessId=$ParentPid" -ErrorAction SilentlyContinue
    foreach ($c in $children) {
        Stop-ProcessTree -ParentPid $c.ProcessId
    }
    Stop-Process -Id $ParentPid -Force -ErrorAction SilentlyContinue
}

foreach ($prop in $pids.PSObject.Properties) {
    $name = $prop.Name
    $procId = [int]$prop.Value
    $proc = Get-Process -Id $procId -ErrorAction SilentlyContinue
    if ($proc) {
        Write-Host "Stopping JARVIS $name process tree (PID $procId)..." -ForegroundColor Yellow
        Stop-ProcessTree -ParentPid $procId
    } else {
        Write-Host "JARVIS $name (PID $procId) already exited." -ForegroundColor DarkGray
    }
}

Remove-Item -Path $PidFile -Force -ErrorAction SilentlyContinue
Write-Host "JARVIS AI processes stopped safely." -ForegroundColor Green
