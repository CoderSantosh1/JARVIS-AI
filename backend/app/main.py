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
from app.schemas.chat import ChatRequest
from app.tools.browser import browser_manager
from app.tools.terminal import terminal_manager
from app.voice.listener import voice_listener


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
    voice_listener.set_command_callback(loop, _handle_wake_word_command)
    # Warm microphone enumeration in background thread so /api/system/health stays instant
    asyncio.create_task(asyncio.to_thread(voice_listener.list_microphones, True))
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
