# Local AI & Voice Models Directory

JARVIS AI stores local speech-to-text, wake-word, and text-to-speech models in this directory (`models/`).
Large models are **never downloaded automatically without user consent**.

## 1. Local LLM (Ollama)
- Default model: `qwen3:4b` (~2.6 GB)
- Install Ollama for Windows: https://ollama.com/download/windows
- Pull model manually:
  ```powershell
  ollama pull qwen3:4b
  ```
- Optional lighter alternative for CPU-only systems:
  ```powershell
  ollama pull qwen3:1.7b
  ```

## 2. Speech-to-Text (`faster-whisper`)
- Recommended CPU models:
  - `tiny` (~75 MB disk, ~390 MB RAM, fast on CPU)
  - `base` (~145 MB disk, ~500 MB RAM)
  - `small` (~465 MB disk, ~1.0 GB RAM, better Hindi + English accuracy)
- Downloaded on demand from the **Settings -> Voice** screen or via API with explicit confirmation.

## 3. Text-to-Speech (`piper-tts`)
- Store `.onnx` and `.onnx.json` voice models under `models/piper/`:
  - English default: `en_US-lessac-medium.onnx` + `en_US-lessac-medium.onnx.json`
  - Hindi (if available in Piper voices): `hi_IN-rohan-medium.onnx` + `.onnx.json` (fallback to English voice when Hindi model is absent).

## 4. Wake Word (`openWakeWord`)
- Default phrase: `"Hey Jarvis"` (`hey_jarvis` pre-trained model via openWakeWord).
- Models downloaded on explicit user consent under `models/wakeword/`.
