import asyncio
import ctypes
import os
import re
import tempfile
import threading
import time
import wave
from pathlib import Path
from typing import Any, Callable, Coroutine, Optional

import numpy as np

from app.voice.speech_to_text import stt_service
from app.voice.text_to_speech import tts_service
from app.voice.wake_word import wake_word_engine


def wake_display() -> bool:
    """Wake an idle/dimmed Windows display without bypassing lock screens or BIOS power-off."""
    if os.name != "nt":
        return False
    try:
        # ES_DISPLAY_REQUIRED | ES_SYSTEM_REQUIRED
        ctypes.windll.kernel32.SetThreadExecutionState(0x00000002 | 0x00000001)
        import pyautogui

        pyautogui.press("shift")
        return True
    except Exception:
        return False


def format_wake_greeting(wake_phrase: str, user_name: str = "Santosh") -> str:
    cleaned = re.sub(r"\s+", " ", wake_phrase.strip()).lower()
    if "raj" in cleaned:
        return f"Hey {user_name}"
    if not cleaned:
        return f"Hey {user_name}, I am listening"
    return f"Hey {user_name}"


def matches_wake_phrase(transcript: str, wake_phrase: str) -> tuple[bool, str]:
    """Return (matched, trailing_command) if transcript contains the wake phrase."""
    norm_text = re.sub(r"[^\w\s]", " ", transcript.lower()).strip()
    norm_text = re.sub(r"\s+", " ", norm_text)
    norm_phrase = re.sub(r"[^\w\s]", " ", wake_phrase.lower()).strip()
    norm_phrase = re.sub(r"\s+", " ", norm_phrase)
    if not norm_text or not norm_phrase:
        return False, ""

    if norm_phrase in norm_text:
        after = norm_text.split(norm_phrase, 1)[1].strip()
        return True, after

    # Also match key name token (e.g. 'santosh') if user says 'santosh' or 'hey santosh'
    tokens = [t for t in norm_phrase.split(" ") if t not in ("hey", "hi", "ok", "okay")]
    if tokens and all(tok in norm_text for tok in tokens):
        last_tok = tokens[-1]
        after = norm_text.split(last_tok, 1)[1].strip()
        return True, after

    return False, ""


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
        self._wake_mode = "idle"
        self._wake_phrase = "hey jarvis"
        self._wake_thread: Optional[threading.Thread] = None
        self._wake_stop_event = threading.Event()
        self._muted = False
        self._device_index: Optional[int] = None
        self.current_input_level: float = 0.0
        self.last_transcript: Optional[str] = None
        self.last_error: Optional[str] = None
        self._command_callback: Optional[Callable[[str], Coroutine[Any, Any, Any]]] = None
        self._wake_detected_callback: Optional[Callable[[str, str], Coroutine[Any, Any, Any]]] = None
        self._event_loop: Optional[asyncio.AbstractEventLoop] = None
        self._cached_mics: list[dict[str, Any]] = []
        self._mics_cached_at: float = 0.0

    def set_command_callback(
        self,
        loop: asyncio.AbstractEventLoop,
        callback: Callable[[str], Coroutine[Any, Any, Any]],
        wake_detected_callback: Optional[Callable[[str, str], Coroutine[Any, Any, Any]]] = None,
    ) -> None:
        self._event_loop = loop
        self._command_callback = callback
        self._wake_detected_callback = wake_detected_callback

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
        self,
        model_name: str = "small",
        device: str = "cpu",
        language: str = "auto",
        wake_phrase: str = "hey jarvis",
        tts_voice: str = "en_US-lessac-medium",
        tts_speed: float = 1.0,
        tts_volume: float = 0.9,
    ) -> dict[str, Any]:
        if self._wake_active:
            return {
                "ok": True,
                "wake_word_active": True,
                "mode": self._wake_mode,
                "wake_phrase": self._wake_phrase,
            }

        self._wake_phrase = (wake_phrase or "hey jarvis").strip().lower()
        use_openwakeword = self._wake_phrase in ("hey jarvis", "jarvis") and wake_word_engine.are_models_downloaded()

        if use_openwakeword:
            ok, err = wake_word_engine.load()
            if not ok:
                self.last_error = err
                return {"ok": False, "needs_download": True, "error": err}
            self._wake_mode = "openwakeword"
        else:
            if not stt_service.is_model_downloaded(model_name):
                msg = (
                    f"Whisper model '{model_name}' is required for custom wake phrase '{self._wake_phrase}'. "
                    "Download a Whisper model (e.g. 'tiny' or 'base') in Voice Control first."
                )
                self.last_error = msg
                return {"ok": False, "needs_download": True, "error": msg}
            self._wake_mode = "whisper_phrase_spotter"

        self._wake_stop_event.clear()
        self._wake_active = True
        greeting = format_wake_greeting(self._wake_phrase)

        def _on_wake_triggered(trailing_command: str = "") -> bool:
            wake_display()
            self.play_activation_chime()
            tts_service.speak(
                greeting,
                voice_id=tts_voice,
                speed=tts_speed,
                volume=tts_volume,
                language=language,
            )
            if self._wake_detected_callback and self._event_loop:
                asyncio.run_coroutine_threadsafe(
                    self._wake_detected_callback(self._wake_phrase, greeting),
                    self._event_loop,
                )
            if trailing_command and self._command_callback and self._event_loop:
                self.last_transcript = trailing_command
                asyncio.run_coroutine_threadsafe(
                    self._command_callback(trailing_command), self._event_loop
                )
                return False
            return True

        def _loop():
            import sounddevice as sd

            chunk_samples = 1280  # 80ms @ 16kHz
            recording_command = False
            cmd_frames: list[np.ndarray] = []
            phrase_frames: list[np.ndarray] = []
            phrase_started: Optional[float] = None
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
                            if self._wake_mode == "openwakeword":
                                detected, _score = wake_word_engine.detect_chunk(pcm)
                                if detected:
                                    recording_command = _on_wake_triggered()
                                    cmd_frames = []
                                    silence_start = None
                                    rec_start = time.time()
                            else:
                                # Energy-gated speech spotter for custom wake names like "Hey Santosh"
                                if rms >= self.silence_threshold:
                                    if phrase_started is None:
                                        phrase_started = time.time()
                                    phrase_frames.append(float_chunk)
                                elif phrase_frames:
                                    phrase_frames.append(float_chunk)

                                if phrase_frames and (
                                    (rms < self.silence_threshold and len(phrase_frames) >= 8 and (time.time() - (phrase_started or time.time())) >= 0.8)
                                    or (time.time() - (phrase_started or time.time())) >= 2.6
                                ):
                                    wav_path = self._save_wav(phrase_frames, self.sample_rate)
                                    phrase_frames = []
                                    phrase_started = None
                                    try:
                                        res = stt_service.transcribe_file(
                                            wav_path,
                                            model_name=model_name,
                                            device=device,
                                            language=language,
                                        )
                                        heard = (res.get("text") or "").strip()
                                        if heard:
                                            matched, trailing = matches_wake_phrase(heard, self._wake_phrase)
                                            if matched:
                                                recording_command = _on_wake_triggered(trailing)
                                                cmd_frames = []
                                                silence_start = None
                                                rec_start = time.time()
                                    finally:
                                        Path(wav_path).unlink(missing_ok=True)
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
        return {
            "ok": True,
            "wake_word_active": True,
            "mode": self._wake_mode,
            "wake_phrase": self._wake_phrase,
            "greeting": greeting,
        }

    def stop_wake_word(self) -> dict[str, Any]:
        self._wake_stop_event.set()
        self._wake_active = False
        self._wake_mode = "idle"
        self.current_input_level = 0.0
        return {"ok": True, "wake_word_active": False}

    def status(self) -> dict[str, Any]:
        return {
            "listening_ptt": self._ptt_active,
            "wake_word_active": self._wake_active,
            "wake_word_mode": self._wake_mode,
            "wake_phrase": self._wake_phrase,
            "wake_word_models_downloaded": wake_word_engine.are_models_downloaded(),
            "muted": self._muted,
            "input_level": round(self.current_input_level, 4),
            "last_transcript": self.last_transcript,
            "last_error": self.last_error,
            "microphones": self.list_microphones(),
        }


voice_listener = VoiceListener()
