$StartupDir = [Environment]::GetFolderPath("Startup")
$ShortcutPath = Join-Path $StartupDir "JARVIS-AI-Standby.bat"

if (Test-Path $ShortcutPath) {
    Remove-Item -Path $ShortcutPath -Force
    Write-Host "Removed JARVIS AI Windows logon startup script: $ShortcutPath" -ForegroundColor Green
} else {
    Write-Host "No startup script found at $ShortcutPath" -ForegroundColor Yellow
}
