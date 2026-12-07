import os
import threading
from pathlib import Path
from typing import Any, Optional

from app.config import get_settings

WHISPER_CATALOG = [
    {
        "name": "tiny",
        "disk_mb": 75,
        "ram_mb": 390,
        "languages": ["en", "hi", "auto"],
        "recommended_for": "Low-RAM / older CPU (fastest)",
    },
    {
        "name": "base",
        "disk_mb": 145,
        "ram_mb": 500,
        "languages": ["en", "hi", "auto"],
        "recommended_for": "Balanced CPU speed and accuracy",
    },
    {
        "name": "small",
        "disk_mb": 465,
        "ram_mb": 1000,
        "languages": ["en", "hi", "auto"],
        "recommended_for": "Best Hindi + English accuracy on CPU",
    },
    {
        "name": "medium",
        "disk_mb": 1500,
        "ram_mb": 2600,
        "languages": ["en", "hi", "auto"],
        "recommended_for": "High accuracy (requires >4 GB free RAM or GPU)",
    },
]


class SpeechToTextService:
    def __init__(self) -> None:
        self._model = None
        self._loaded_key: Optional[tuple[str, str]] = None
        self._lock = threading.Lock()
        self.download_state: dict[str, Any] = {
            "downloading": False,
            "model": None,
            "progress_percent": 0,
            "error": None,
        }

    @property
    def models_dir(self) -> Path:
        p = get_settings().models_dir / "whisper"
        p.mkdir(parents=True, exist_ok=True)
        return p

    def is_model_downloaded(self, model_name: str) -> bool:
        local_dir = self.models_dir / model_name
        if local_dir.exists() and any(local_dir.iterdir()):
            return True
        # Also check HuggingFace default cache for faster-whisper / Systran
        hf_cache = Path.home() / ".cache" / "huggingface" / "hub"
        if hf_cache.exists():
            pattern = f"models--Systran--faster-whisper-{model_name}"
            if (hf_cache / pattern).exists():
                return True
        return False

    def get_catalog(self) -> list[dict[str, Any]]:
        out = []
        for item in WHISPER_CATALOG:
            entry = dict(item)
            entry["downloaded"] = self.is_model_downloaded(item["name"])
            out.append(entry)
        return out

    def download_model(self, model_name: str, consent: bool = False) -> dict[str, Any]:
        if not consent:
            return {
                "ok": False,
                "error": "Explicit user consent is required before downloading Whisper models.",
            }
        valid_names = {m["name"] for m in WHISPER_CATALOG}
        if model_name not in valid_names:
            return {"ok": False, "error": f"Unknown Whisper model '{model_name}'."}

        with self._lock:
            self.download_state = {
                "downloading": True,
                "model": model_name,
                "progress_percent": 15,
                "error": None,
            }
            try:
                from faster_whisper import WhisperModel

                target_dir = self.models_dir / model_name
                target_dir.mkdir(parents=True, exist_ok=True)
                self._model = WhisperModel(
                    model_name,
                    device="cpu",
                    compute_type="int8",
                    download_root=str(self.models_dir),
                )
                self._loaded_key = (model_name, "cpu")
                self.download_state = {
                    "downloading": False,
                    "model": model_name,
                    "progress_percent": 100,
                    "error": None,
                }
                return {
                    "ok": True,
                    "model": model_name,
                    "path": str(self.models_dir),
                    "message": f"Whisper model '{model_name}' downloaded and ready.",
                }
            except Exception as exc:
                self.download_state = {
                    "downloading": False,
                    "model": model_name,
                    "progress_percent": 0,
                    "error": str(exc),
                }
                return {"ok": False, "error": str(exc)}

    def _ensure_loaded(self, model_name: str, device: str) -> Any:
        if not self.is_model_downloaded(model_name):
            raise FileNotFoundError(
                f"Whisper model '{model_name}' is not downloaded locally. "
                "Download it from Settings -> Voice with your consent."
            )
        with self._lock:
            if self._model is not None and self._loaded_key == (model_name, device):
                return self._model
            from faster_whisper import WhisperModel

            compute_type = "float16" if device == "cuda" else "int8"
            self._model = WhisperModel(
                model_name,
                device=device,
                compute_type=compute_type,
                download_root=str(self.models_dir),
            )
            self._loaded_key = (model_name, device)
            return self._model

    def transcribe_file(
        self,
        audio_path: str,
        model_name: str = "small",
        device: str = "cpu",
        language: str = "auto",
    ) -> dict[str, Any]:
        if not os.path.exists(audio_path):
            return {"ok": False, "error": f"Audio file not found: {audio_path}"}
        try:
            model = self._ensure_loaded(model_name, device)
            lang_arg = None if language in ("auto", "", None) else language
            segments, info = model.transcribe(
                audio_path,
                language=lang_arg,
                vad_filter=True,
                beam_size=3,
            )
            text = " ".join(seg.text.strip() for seg in segments).strip()
            return {
                "ok": True,
                "text": text,
                "language": getattr(info, "language", language),
                "language_probability": round(float(getattr(info, "language_probability", 0.0)), 3),
            }
        except FileNotFoundError as exc:
            return {"ok": False, "needs_download": True, "error": str(exc)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}


stt_service = SpeechToTextService()
