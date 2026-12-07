import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    browser,
    chat,
    desktop,
    permissions,
    projects,
    settings as settings_router,
    system,
    tasks,
    voice,
)
from app.api.websocket import ws_manager
from app.config import get_settings
from app.database.database import SessionLocal, init_db
from app.database.models import VoiceSetting
from app.schemas.chat import ChatRequest
from app.tools.browser import browser_manager
from app.tools.terminal import terminal_manager
from app.voice.listener import voice_listener


async def _handle_wake_detected(phrase: str, greeting: str) -> None:
    await ws_manager.broadcast("voice_listening", {"mode": "wake_word", "wake_phrase": phrase})
    await ws_manager.broadcast("agent_speaking", {"text": greeting, "source": "wake_greeting"})


async def _handle_wake_word_command(transcript: str) -> None:
    await ws_manager.broadcast("voice_transcribed", {"text": transcript, "source": "wake_word"})
    db = SessionLocal()
    try:
        await chat.send_chat_message(
            ChatRequest(message=transcript, execute_tools=True, speak_response=True),
            db=db,
        )
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    loop = asyncio.get_running_loop()
    voice_listener.set_command_callback(
        loop, _handle_wake_word_command, wake_detected_callback=_handle_wake_detected
    )
    # Warm microphone enumeration in background thread so /api/system/health stays instant
    asyncio.create_task(asyncio.to_thread(voice_listener.list_microphones, True))

    # Auto-start wake-word standby if enabled in VoiceSetting or JARVIS_AUTO_WAKE_WORD=true
    db = SessionLocal()
    try:
        vs = db.query(VoiceSetting).first()
        should_wake = (vs and vs.wake_word_enabled) or cfg.jarvis_auto_wake_word
        if vs and should_wake:
            phrase = cfg.jarvis_wake_word if (cfg.jarvis_auto_wake_word and cfg.jarvis_wake_word) else vs.wake_word_phrase
            voice_listener.start_wake_word(
                model_name=vs.stt_model,
                device=vs.stt_device,
                language=vs.stt_language,
                wake_phrase=phrase,
                tts_voice=vs.tts_voice,
                tts_speed=vs.tts_speed,
                tts_volume=vs.tts_volume,
            )
    finally:
        db.close()
    yield
    voice_listener.stop_wake_word()
    voice_listener.stop_push_to_talk_raw()
    terminal_manager.stop_all()
    await browser_manager.close()


cfg = get_settings()
app = FastAPI(
    title=cfg.jarvis_app_name,
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(voice.router)
app.include_router(tasks.router)
app.include_router(browser.router)
app.include_router(desktop.router)
app.include_router(settings_router.router)
app.include_router(projects.router)
app.include_router(permissions.router)
app.include_router(system.router)


@app.get("/")
def root():
    return {"name": cfg.jarvis_app_name, "status": "online", "docs": "/docs"}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            _ = await websocket.receive_text()
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket)
    except Exception:
        await ws_manager.disconnect(websocket)
