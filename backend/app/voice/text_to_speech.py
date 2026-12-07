import os
import queue
import subprocess
import threading
import wave
from pathlib import Path
from typing import Any, Optional

import numpy as np

from app.config import get_settings

PIPER_VOICE_CATALOG = [
    {
        "id": "en_US-lessac-medium",
        "language": "en",
        "name": "English (US) - Lessac Medium",
        "disk_mb": 63,
        "onnx_url": "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/lessac/medium/en_US-lessac-medium.onnx",
        "json_url": "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json",
    },
    {
        "id": "hi_IN-rohan-medium",
        "language": "hi",
        "name": "Hindi (India) - Rohan Medium",
        "disk_mb": 63,
        "onnx_url": "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/hi/hi_IN/rohan/medium/hi_IN-rohan-medium.onnx",
        "json_url": "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/hi/hi_IN/rohan/medium/hi_IN-rohan-medium.onnx.json",
    },
]


class TextToSpeechService:
    def __init__(self) -> None:
        self._queue: queue.Queue[dict[str, Any]] = queue.Queue()
        self._stop_flag = threading.Event()
        self._speaking = False
        self._loaded_voice_id: Optional[str] = None
        self._piper_voice = None
        self._worker_started = False
        self._lock = threading.Lock()

    @property
    def piper_dir(self) -> Path:
        p = get_settings().models_dir / "piper"
        p.mkdir(parents=True, exist_ok=True)
        return p

    def _voice_files(self, voice_id: str) -> tuple[Path, Path]:
        return (
            self.piper_dir / f"{voice_id}.onnx",
            self.piper_dir / f"{voice_id}.onnx.json",
        )

    def is_voice_downloaded(self, voice_id: str) -> bool:
        onnx, cfg = self._voice_files(voice_id)
        return onnx.exists() and cfg.exists() and onnx.stat().st_size > 0

    def list_voices(self) -> list[dict[str, Any]]:
        out = []
        for v in PIPER_VOICE_CATALOG:
            item = dict(v)
            item["downloaded"] = self.is_voice_downloaded(v["id"])
            out.append(item)
        return out

    def download_voice(self, voice_id: str, consent: bool = False) -> dict[str, Any]:
        if not consent:
            return {"ok": False, "error": "Explicit user consent is required to download voice models."}
        entry = next((v for v in PIPER_VOICE_CATALOG if v["id"] == voice_id), None)
        if not entry:
            return {"ok": False, "error": f"Unknown Piper voice '{voice_id}'."}

        import httpx

        onnx_path, json_path = self._voice_files(voice_id)
        try:
            with httpx.Client(timeout=120.0, follow_redirects=True) as client:
                r1 = client.get(entry["json_url"])
                r1.raise_for_status()
                json_path.write_bytes(r1.content)

                r2 = client.get(entry["onnx_url"])
                r2.raise_for_status()
                onnx_path.write_bytes(r2.content)
            return {
                "ok": True,
                "voice_id": voice_id,
                "path": str(onnx_path),
                "message": f"Piper voice '{voice_id}' downloaded.",
            }
        except Exception as exc:
            return {"ok": False, "error": f"Failed to download Piper voice: {exc}"}

    def _ensure_worker(self) -> None:
        with self._lock:
            if not self._worker_started:
                t = threading.Thread(target=self._worker_loop, daemon=True)
                t.start()
                self._worker_started = True

    def _worker_loop(self) -> None:
        while True:
            item = self._queue.get()
            try:
                if self._stop_flag.is_set():
                    continue
                self._speaking = True
                self._play_item(item)
            except Exception:
                pass
            finally:
                self._speaking = False
                self._queue.task_done()

    def _play_windows_sapi(self, text: str, speed: float = 1.0, volume: float = 0.9) -> None:
        if os.name != "nt":
            return
        rate = max(-10, min(10, int(round((speed - 1.0) * 10))))
        vol = max(0, min(100, int(round(volume * 100))))
        safe_text = text.replace("'", "''")
        ps_cmd = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$s.Rate = {rate}; $s.Volume = {vol}; "
            f"$s.Speak('{safe_text}')"
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=20,
        )

    def _play_item(self, item: dict[str, Any]) -> None:
        text: str = item["text"]
        voice_id: str = item["voice_id"]
        speed: float = float(item.get("speed", 1.0))
        volume: float = float(item.get("volume", 0.9))

        if item.get("engine") == "windows_sapi":
            self._play_windows_sapi(text, speed=speed, volume=volume)
            return

        selected_voice = voice_id
        if not self.is_voice_downloaded(selected_voice):
            # Fallback to English Piper voice if downloaded
            if self.is_voice_downloaded("en_US-lessac-medium"):
                selected_voice = "en_US-lessac-medium"
            else:
                return

        from piper.voice import PiperVoice
        import sounddevice as sd

        onnx_path, cfg_path = self._voice_files(selected_voice)
        if self._loaded_voice_id != selected_voice or self._piper_voice is None:
            self._piper_voice = PiperVoice.load(str(onnx_path), config_path=str(cfg_path))
            self._loaded_voice_id = selected_voice

        chunks: list[np.ndarray] = []
        sample_rate = 22050
        for audio_chunk in self._piper_voice.synthesize(text):
            if self._stop_flag.is_set():
                return
            sample_rate = audio_chunk.sample_rate
            arr = np.frombuffer(audio_chunk.audio_int16_bytes, dtype=np.int16).astype(np.float32) / 32768.0
            chunks.append(arr)

        if not chunks or self._stop_flag.is_set():
            return

        audio = np.concatenate(chunks) * max(0.0, min(volume, 1.0))
        effective_sr = max(8000, int(sample_rate * max(0.6, min(speed, 1.6))))
        sd.play(audio, samplerate=effective_sr, blocking=True)

    def speak(
        self,
        text: str,
        voice_id: str = "en_US-lessac-medium",
        speed: float = 1.0,
        volume: float = 0.9,
        language: str = "en",
    ) -> dict[str, Any]:
        self._ensure_worker()
        self._stop_flag.clear()

        note: Optional[str] = None
        engine = "piper"
        chosen = voice_id
        if language == "hi" and not self.is_voice_downloaded("hi_IN-rohan-medium"):
            if self.is_voice_downloaded("en_US-lessac-medium"):
                chosen = "en_US-lessac-medium"
                note = "Hindi Piper voice model is not downloaded; using English voice fallback."
            elif os.name == "nt":
                engine = "windows_sapi"
                note = "Piper voice models not downloaded; using Windows built-in speech fallback."
            else:
                return {
                    "ok": False,
                    "queued": False,
                    "needs_download": True,
                    "error": "Neither Hindi nor English Piper voice model is downloaded yet. Download from Settings -> Voice.",
                }

        if engine == "piper" and not self.is_voice_downloaded(chosen):
            if self.is_voice_downloaded("en_US-lessac-medium"):
                chosen = "en_US-lessac-medium"
                note = f"Selected voice '{voice_id}' unavailable; using English fallback."
            elif os.name == "nt":
                engine = "windows_sapi"
                note = "Piper voice model not downloaded; using Windows built-in speech fallback."
            else:
                return {
                    "ok": False,
                    "queued": False,
                    "needs_download": True,
                    "error": f"Piper voice model '{chosen}' is not downloaded under models/piper/. Download from Settings -> Voice.",
                }

        self._queue.put(
            {
                "text": text,
                "voice_id": chosen,
                "speed": speed,
                "volume": volume,
                "engine": engine,
            }
        )
        return {
            "ok": True,
            "queued": True,
            "engine": engine,
            "voice_id": chosen,
            "queue_size": self._queue.qsize(),
            "note": note,
        }

    def stop(self) -> dict[str, Any]:
        self._stop_flag.set()
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
                self._queue.task_done()
            except queue.Empty:
                break
        try:
            import sounddevice as sd

            sd.stop()
        except Exception:
            pass
        self._speaking = False
        return {"ok": True, "stopped": True}

    def status(self) -> dict[str, Any]:
        return {
            "speaking": self._speaking,
            "queue_size": self._queue.qsize(),
            "voices": self.list_voices(),
        }


tts_service = TextToSpeechService()
