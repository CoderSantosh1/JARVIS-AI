# JARVIS AI — Local Voice-Controlled Desktop & Browser Automation Agent

A complete local-first AI assistant for Windows featuring an Electron Desktop App, a Next.js Web Dashboard, a Python FastAPI backend, SQLite persistence, local Ollama LLM planning (`qwen3:4b`), faster-whisper speech recognition, openWakeWord (`Hey Jarvis`), Piper local TTS, Playwright browser automation, and Windows desktop control.

## Project Structure

- `apps/desktop/` — Electron + React + TypeScript + Vite + Tailwind + Framer Motion desktop app
- `apps/dashboard/` — Next.js + React + TypeScript + Tailwind + Framer Motion web dashboard
- `backend/` — FastAPI + SQLAlchemy (SQLite) + WebSockets + Agent Engine + Voice + Automation tools
- `models/` — Local STT, TTS, and wake-word model storage (explicit consent before downloading)
- `scripts/` — `setup.ps1`, `start.ps1`, `stop.ps1`

## Prerequisites

- Windows 10 / 11 (64-bit)
- Python 3.11+
- Node.js 20+
- [Ollama for Windows](https://ollama.com/download/windows) (optional for rule-based commands, required for full local LLM reasoning)

## Installation

1. Run setup from PowerShell inside `D:\home\JARVIS-AI`:
   ```powershell
   .\scripts\setup.ps1
   ```
2. Install Ollama and pull the default model (`qwen3:4b`):
   ```powershell
   winget install Ollama.Ollama
   ollama serve
   ollama pull qwen3:4b
   ```
   *(For lower-RAM CPU machines, you can also use `ollama pull qwen3:1.7b` and switch the model in Settings.)*

## Running JARVIS AI

Start Backend + Next.js Dashboard + Electron Desktop App:
```powershell
.\scripts\start.ps1
```

Safely stop only JARVIS-owned processes:
```powershell
.\scripts\stop.ps1
```

## Global Emergency Stop

- Keyboard shortcut in Desktop app: `Ctrl + Shift + X`
- UI button in Sidebar / Header: **Emergency Stop**
- Voice / Chat command: `"Stop"` or `"Current task stop karo"`

## Running Automated Tests

```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```
