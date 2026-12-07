import asyncio
import tempfile
import threading
import time
import wave
from pathlib import Path
from typing import Any, Callable, Coroutine, Optional

import numpy as np

from app.voice.speech_to_text import stt_service
from app.voice.wake_word import wake_word_engine


class VoiceListener:
    def __init__(self) -> None:
        self.sample_rate = 16000
        self.channels = 1
        self.max_recording_seconds = 18
        self.silence_threshold = 0.012
        self.silence_duration_seconds = 1.6

        self._ptt_active = False
        self._ptt_frames: list[np.ndarray] = []
        self._ptt_stream = None
        self._ptt_started_at = 0.0

        self._wake_active = False
        self._wake_thread: Optional[threading.Thread] = None
        self._wake_stop_event = threading.Event()
        self._muted = False
        self._device_index: Optional[int] = None
        self.current_input_level: float = 0.0
        self.last_transcript: Optional[str] = None
        self.last_error: Optional[str] = None
        self._command_callback: Optional[Callable[[str], Coroutine[Any, Any, Any]]] = None
        self._event_loop: Optional[asyncio.AbstractEventLoop] = None
        self._cached_mics: list[dict[str, Any]] = []
        self._mics_cached_at: float = 0.0

    def set_command_callback(
        self,
        loop: asyncio.AbstractEventLoop,
        callback: Callable[[str], Coroutine[Any, Any, Any]],
    ) -> None:
        self._event_loop = loop
        self._command_callback = callback

    def list_microphones(self, force_refresh: bool = False) -> list[dict[str, Any]]:
        now = time.time()
        if not force_refresh and self._mics_cached_at > 0 and (now - self._mics_cached_at) < 30.0:
            return self._cached_mics
        try:
            import sounddevice as sd

            devices = sd.query_devices()
            result = []
            for idx, d in enumerate(devices):
                if d.get("max_input_channels", 0) > 0:
                    result.append(
                        {
                            "index": idx,
                            "name": d.get("name"),
                            "channels": d.get("max_input_channels"),
                            "default_samplerate": d.get("default_samplerate"),
                        }
                    )
            self._cached_mics = result
            self._mics_cached_at = now
            return result
        except Exception:
            return self._cached_mics

    @staticmethod
    def play_activation_chime() -> None:
        try:
            import sounddevice as sd

            sr = 16000
            t1 = np.linspace(0, 0.08, int(sr * 0.08), endpoint=False)
            t2 = np.linspace(0, 0.12, int(sr * 0.12), endpoint=False)
            tone = np.concatenate([0.15 * np.sin(2 * np.pi * 587.33 * t1), 0.18 * np.sin(2 * np.pi * 880.0 * t2)])
            sd.play(tone.astype(np.float32), samplerate=sr, blocking=False)
        except Exception:
            pass

    @staticmethod
    def _save_wav(frames: list[np.ndarray], sample_rate: int) -> str:
        audio = np.concatenate(frames, axis=0)
        pcm = np.clip(audio * 32767.0, -32768, 32767).astype(np.int16)
        fd, path = tempfile.mkstemp(suffix=".wav", prefix="jarvis_voice_")
        with wave.open(path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(pcm.tobytes())
        return path

    def set_mute(self, muted: bool) -> None:
        self._muted = muted
        if muted:
            self.stop_push_to_talk_raw()

    def start_push_to_talk(self, device_index: Optional[int] = None) -> dict[str, Any]:
        if self._muted:
            return {"ok": False, "error": "Microphone is muted."}
        if self._ptt_active:
            return {"ok": True, "listening": True, "message": "Already listening."}
        try:
            import sounddevice as sd

            self._ptt_frames = []
            self._ptt_started_at = time.time()
            self._ptt_active = True
            self.last_error = None

            def _cb(indata, frames, time_info, status):
                if not self._ptt_active:
                    return
                if time.time() - self._ptt_started_at > self.max_recording_seconds:
                    self._ptt_active = False
                    return
                mono = indata[:, 0].copy()
                self.current_input_level = float(np.sqrt(np.mean(mono**2)))
                self._ptt_frames.append(mono)

            self._ptt_stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=1,
                dtype="float32",
                device=device_index if device_index is not None else self._device_index,
                callback=_cb,
            )
            self._ptt_stream.start()
            return {"ok": True, "listening": True, "max_seconds": self.max_recording_seconds}
        except Exception as exc:
            self._ptt_active = False
            self.last_error = str(exc)
            return {"ok": False, "error": f"Microphone capture failed: {exc}"}

    def stop_push_to_talk_raw(self) -> Optional[str]:
        self._ptt_active = False
        if self._ptt_stream is not None:
            try:
                self._ptt_stream.stop()
                self._ptt_stream.close()
            except Exception:
                pass
            self._ptt_stream = None
        self.current_input_level = 0.0
        if not self._ptt_frames:
            return None
        path = self._save_wav(self._ptt_frames, self.sample_rate)
        self._ptt_frames = []
        return path

    def stop_push_to_talk_and_transcribe(
        self, model_name: str = "small", device: str = "cpu", language: str = "auto"
    ) -> dict[str, Any]:
        wav_path = self.stop_push_to_talk_raw()
        if not wav_path:
            return {"ok": False, "error": "No audio recorded."}
        try:
            res = stt_service.transcribe_file(
                wav_path, model_name=model_name, device=device, language=language
            )
            if res.get("ok"):
                self.last_transcript = res.get("text", "")
            return res
        finally:
            try:
                Path(wav_path).unlink(missing_ok=True)
            except Exception:
                pass

    def start_wake_word(
        self, model_name: str = "small", device: str = "cpu", language: str = "auto"
    ) -> dict[str, Any]:
        if self._wake_active:
            return {"ok": True, "wake_word_active": True}

        ok, err = wake_word_engine.load()
        if not ok:
            self.last_error = err
            return {"ok": False, "needs_download": True, "error": err}

        self._wake_stop_event.clear()
        self._wake_active = True

        def _loop():
            import sounddevice as sd

            chunk_samples = 1280  # 80ms @ 16kHz
            recording_command = False
            cmd_frames: list[np.ndarray] = []
            silence_start: Optional[float] = None
            rec_start = 0.0

            try:
                with sd.InputStream(
                    samplerate=self.sample_rate,
                    channels=1,
                    dtype="int16",
                    blocksize=chunk_samples,
                    device=self._device_index,
                ) as stream:
                    while not self._wake_stop_event.is_set():
                        if self._muted:
                            time.sleep(0.15)
                            continue
                        data, _ = stream.read(chunk_samples)
                        pcm = data[:, 0]
                        float_chunk = pcm.astype(np.float32) / 32768.0
                        rms = float(np.sqrt(np.mean(float_chunk**2)))
                        self.current_input_level = rms

                        if not recording_command:
                            detected, _score = wake_word_engine.detect_chunk(pcm)
                            if detected:
                                self.play_activation_chime()
                                recording_command = True
                                cmd_frames = []
                                silence_start = None
                                rec_start = time.time()
                        else:
                            cmd_frames.append(float_chunk)
                            if rms < self.silence_threshold:
                                if silence_start is None:
                                    silence_start = time.time()
                                elif time.time() - silence_start >= self.silence_duration_seconds:
                                    recording_command = False
                            else:
                                silence_start = None

                            if time.time() - rec_start >= 12.0:
                                recording_command = False

                            if not recording_command and cmd_frames:
                                wav_path = self._save_wav(cmd_frames, self.sample_rate)
                                cmd_frames = []
                                try:
                                    res = stt_service.transcribe_file(
                                        wav_path,
                                        model_name=model_name,
                                        device=device,
                                        language=language,
                                    )
                                    text = (res.get("text") or "").strip()
                                    if text and self._command_callback and self._event_loop:
                                        self.last_transcript = text
                                        asyncio.run_coroutine_threadsafe(
                                            self._command_callback(text), self._event_loop
                                        )
                                finally:
                                    Path(wav_path).unlink(missing_ok=True)
            except Exception as exc:
                self.last_error = str(exc)
            finally:
                self._wake_active = False

        self._wake_thread = threading.Thread(target=_loop, daemon=True)
        self._wake_thread.start()
        return {"ok": True, "wake_word_active": True}

    def stop_wake_word(self) -> dict[str, Any]:
        self._wake_stop_event.set()
        self._wake_active = False
        self.current_input_level = 0.0
        return {"ok": True, "wake_word_active": False}

    def status(self) -> dict[str, Any]:
        return {
            "listening_ptt": self._ptt_active,
            "wake_word_active": self._wake_active,
            "wake_word_models_downloaded": wake_word_engine.are_models_downloaded(),
            "muted": self._muted,
            "input_level": round(self.current_input_level, 4),
            "last_transcript": self.last_transcript,
            "last_error": self.last_error,
            "microphones": self.list_microphones(),
        }


voice_listener = VoiceListener()
