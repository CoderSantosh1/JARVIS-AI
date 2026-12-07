param(
    [string]$WakePhrase = "hey raj",
    [switch]$LaunchDesktop
)

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $RootDir "backend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
$VenvPythonW = Join-Path $BackendDir ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $VenvPythonW)) {
    $VenvPythonW = $VenvPython
}

# Persist wake-word standby preference in SQLite so it starts listening immediately at Windows logon
Push-Location $BackendDir
$pyCode = @"
from app.database.database import init_db, SessionLocal
from app.database.models import VoiceSetting, AppSetting
init_db()
db = SessionLocal()
try:
    vs = db.query(VoiceSetting).first()
    if vs:
        vs.wake_word_enabled = True
        vs.wake_word_phrase = '$($WakePhrase.Replace("'", ""))'
    row = db.query(AppSetting).filter(AppSetting.key == 'startup_auto_launch').first()
    if row:
        row.value = 'true'
    db.commit()
    print('Saved auto-wake startup settings:', vs.wake_word_phrase)
finally:
    db.close()
"@
& $VenvPython -c $pyCode
Pop-Location

$StartupDir = [Environment]::GetFolderPath("Startup")
$ShortcutPath = Join-Path $StartupDir "JARVIS-AI-Standby.bat"

$DesktopLine = ""
if ($LaunchDesktop) {
    $DesktopLine = "`r`ncd /d `"$RootDir`"`r`nstart `"`" /min cmd /c `"npm --workspace=apps/desktop run dev`""
}

$Content = @"
@echo off
set JARVIS_AUTO_WAKE_WORD=true
set JARVIS_WAKE_WORD=$WakePhrase
cd /d "$BackendDir"
start "" /min "$VenvPythonW" -m uvicorn app.main:app --host 127.0.0.1 --port 8000$DesktopLine
"@

Set-Content -Path $ShortcutPath -Value $Content -Encoding ASCII
Write-Host "Registered JARVIS AI instruction-standby at Windows startup:" -ForegroundColor Green
Write-Host "  Startup File : $ShortcutPath"
Write-Host "  Wake Phrase  : $WakePhrase"
Write-Host "When Windows starts, JARVIS will boot automatically and listen for '$WakePhrase' + your instructions." -ForegroundColor Cyan
