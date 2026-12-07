from typing import Optional
from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session
import tempfile
from pathlib import Path

from app.api.websocket import ws_manager
from app.database.database import get_db
from app.database.models import VoiceSetting
from app.voice.listener import voice_listener
from app.voice.speech_to_text import stt_service
from app.voice.text_to_speech import tts_service
from app.voice.wake_word import wake_word_engine

router = APIRouter(prefix="/api/voice", tags=["voice"])


class VoiceSettingsUpdate(BaseModel):
    microphone_device: Optional[str] = None
    wake_word_enabled: Optional[bool] = None
    wake_word_phrase: Optional[str] = None
    stt_model: Optional[str] = None
    stt_device: Optional[str] = None
    stt_language: Optional[str] = None
    tts_voice: Optional[str] = None
    tts_speed: Optional[float] = None
    tts_volume: Optional[float] = None
    muted: Optional[bool] = None


class SpeakRequest(BaseModel):
    text: str
    language: str = "en"


class ModelDownloadRequest(BaseModel):
    kind: str  # "whisper" | "piper" | "wakeword"
    model_id: str
    consent: bool = False


@router.get("/status")
def get_voice_status(db: Session = Depends(get_db)):
    vs = db.query(VoiceSetting).first()
    return {
        "settings": {
            "microphone_device": vs.microphone_device if vs else "default",
            "wake_word_enabled": vs.wake_word_enabled if vs else False,
            "wake_word_phrase": vs.wake_word_phrase if vs else "hey jarvis",
            "stt_model": vs.stt_model if vs else "small",
            "stt_device": vs.stt_device if vs else "cpu",
            "stt_language": vs.stt_language if vs else "auto",
            "tts_voice": vs.tts_voice if vs else "en_US-lessac-medium",
            "tts_speed": vs.tts_speed if vs else 1.0,
            "tts_volume": vs.tts_volume if vs else 0.9,
            "muted": vs.muted if vs else False,
        },
        "listener": voice_listener.status(),
        "tts": tts_service.status(),
        "whisper_models": stt_service.get_catalog(),
        "whisper_download_state": stt_service.download_state,
    }


@router.put("/settings")
def update_voice_settings(req: VoiceSettingsUpdate, db: Session = Depends(get_db)):
    vs = db.query(VoiceSetting).first()
    if not vs:
        vs = VoiceSetting()
        db.add(vs)
    for field, val in req.model_dump(exclude_none=True).items():
        setattr(vs, field, val)
    if req.muted is not None:
        voice_listener.set_mute(req.muted)
    db.commit()
    db.refresh(vs)
    return {"ok": True, "muted": vs.muted, "stt_model": vs.stt_model, "tts_voice": vs.tts_voice}


@router.post("/ptt/start")
async def start_ptt(device_index: Optional[int] = None):
    res = voice_listener.start_push_to_talk(device_index=device_index)
    if res.get("ok"):
        await ws_manager.broadcast("voice_listening", {"mode": "push_to_talk"})
    return res


@router.post("/ptt/stop")
async def stop_ptt(db: Session = Depends(get_db)):
    vs = db.query(VoiceSetting).first()
    res = voice_listener.stop_push_to_talk_and_transcribe(
        model_name=vs.stt_model if vs else "small",
        device=vs.stt_device if vs else "cpu",
        language=vs.stt_language if vs else "auto",
    )
    if res.get("ok") and res.get("text"):
        await ws_manager.broadcast(
            "voice_transcribed",
            {"text": res["text"], "language": res.get("language")},
        )
    return res


@router.post("/wake-word/start")
def start_wake_word(wake_phrase: Optional[str] = None, db: Session = Depends(get_db)):
    vs = db.query(VoiceSetting).first()
    phrase = (wake_phrase or (vs.wake_word_phrase if vs else "hey jarvis")).strip()
    if vs and wake_phrase:
        vs.wake_word_phrase = phrase
    res = voice_listener.start_wake_word(
        model_name=vs.stt_model if vs else "small",
        device=vs.stt_device if vs else "cpu",
        language=vs.stt_language if vs else "auto",
        wake_phrase=phrase,
        tts_voice=vs.tts_voice if vs else "en_US-lessac-medium",
        tts_speed=vs.tts_speed if vs else 1.0,
        tts_volume=vs.tts_volume if vs else 0.9,
    )
    if res.get("ok") and vs:
        vs.wake_word_enabled = True
        db.commit()
    elif vs and wake_phrase:
        db.commit()
    return res


@router.post("/wake-word/stop")
def stop_wake_word(db: Session = Depends(get_db)):
    res = voice_listener.stop_wake_word()
    vs = db.query(VoiceSetting).first()
    if vs:
        vs.wake_word_enabled = False
        db.commit()
    return res


@router.post("/mute")
def toggle_mute(muted: bool, db: Session = Depends(get_db)):
    voice_listener.set_mute(muted)
    vs = db.query(VoiceSetting).first()
    if vs:
        vs.muted = muted
        db.commit()
    return {"ok": True, "muted": muted}


@router.post("/speak")
async def speak_text(req: SpeakRequest, db: Session = Depends(get_db)):
    vs = db.query(VoiceSetting).first()
    res = tts_service.speak(
        text=req.text,
        voice_id=vs.tts_voice if vs else "en_US-lessac-medium",
        speed=vs.tts_speed if vs else 1.0,
        volume=vs.tts_volume if vs else 0.9,
        language=req.language,
    )
    if res.get("ok"):
        await ws_manager.broadcast("agent_speaking", {"text": req.text})
    return res


@router.post("/stop-speaking")
def stop_speaking():
    return tts_service.stop()


@router.post("/models/download")
def download_voice_model(req: ModelDownloadRequest):
    if req.kind == "whisper":
        return stt_service.download_model(req.model_id, consent=req.consent)
    if req.kind == "piper":
        return tts_service.download_voice(req.model_id, consent=req.consent)
    if req.kind == "wakeword":
        return wake_word_engine.download_models(consent=req.consent)
    return {"ok": False, "error": f"Unknown model kind: {req.kind}"}


@router.post("/transcribe")
async def transcribe_uploaded_audio(
    file: UploadFile = File(...), db: Session = Depends(get_db)
):
    vs = db.query(VoiceSetting).first()
    suffix = Path(file.filename or "audio.wav").suffix or ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        res = stt_service.transcribe_file(
            tmp_path,
            model_name=vs.stt_model if vs else "small",
            device=vs.stt_device if vs else "cpu",
            language=vs.stt_language if vs else "auto",
        )
        if res.get("ok") and res.get("text"):
            await ws_manager.broadcast(
                "voice_transcribed", {"text": res["text"], "language": res.get("language")}
            )
        return res
    finally:
        Path(tmp_path).unlink(missing_ok=True)
