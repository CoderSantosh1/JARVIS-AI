from pathlib import Path
from typing import Any, Optional

import numpy as np

from app.config import get_settings


class WakeWordEngine:
    def __init__(self) -> None:
        self._model = None
        self._phrase = "hey_jarvis"

    @property
    def models_dir(self) -> Path:
        p = get_settings().models_dir / "wakeword"
        p.mkdir(parents=True, exist_ok=True)
        return p

    def are_models_downloaded(self) -> bool:
        try:
            import openwakeword

            pkg_dir = Path(openwakeword.__file__).resolve().parent / "resources" / "models"
            if pkg_dir.exists() and any(pkg_dir.glob("*.onnx")):
                return True
        except Exception:
            pass
        return any(self.models_dir.glob("*.onnx"))

    def download_models(self, consent: bool = False) -> dict[str, Any]:
        if not consent:
            return {
                "ok": False,
                "error": "Explicit user consent is required before downloading openWakeWord models.",
            }
        try:
            from openwakeword.utils import download_models

            download_models(model_names=["hey_jarvis"])
            return {
                "ok": True,
                "message": "openWakeWord 'hey_jarvis' model downloaded.",
            }
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def load(self) -> tuple[bool, Optional[str]]:
        if self._model is not None:
            return True, None
        if not self.are_models_downloaded():
            return (
                False,
                "Wake-word ONNX models are not downloaded yet. Download them from Settings -> Voice.",
            )
        try:
            from openwakeword.model import Model

            self._model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
            return True, None
        except Exception as exc:
            return False, str(exc)

    def detect_chunk(self, pcm_int16: np.ndarray, threshold: float = 0.5) -> tuple[bool, float]:
        if self._model is None:
            ok, _ = self.load()
            if not ok or self._model is None:
                return False, 0.0
        scores = self._model.predict(pcm_int16)
        max_score = 0.0
        for key, val in scores.items():
            if "jarvis" in key.lower():
                max_score = max(max_score, float(val))
        return max_score >= threshold, max_score


wake_word_engine = WakeWordEngine()
