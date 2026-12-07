from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agent.executor import task_executor
from app.api.websocket import ws_manager
from app.config import get_settings
from app.database.database import get_db
from app.tools import applications, desktop
from app.tools.terminal import terminal_manager
from app.voice.listener import voice_listener
from app.voice.text_to_speech import tts_service

router = APIRouter(prefix="/api/desktop", tags=["desktop"])


class AppNameRequest(BaseModel):
    name: str


@router.get("/state")
def get_desktop_state():
    return {
        "screen": desktop.get_screen_info(),
        "running_applications": applications.list_running_applications(limit=25)["applications"],
    }


@router.post("/screenshot")
def capture_desktop_screenshot():
    return desktop.desktop_screenshot()


@router.get("/screenshots")
def list_screenshots():
    cfg = get_settings()
    files = sorted(
        cfg.screenshot_dir_path.glob("*.png"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )[:20]
    return [
        {
            "filename": f.name,
            "url": f"/api/desktop/screenshots/{f.name}",
            "size_bytes": f.stat().st_size,
        }
        for f in files
    ]


@router.get("/screenshots/{filename}")
def serve_screenshot(filename: str):
    safe_name = filename.replace("/", "").replace("\\", "")
    target = (get_settings().screenshot_dir_path / safe_name).resolve()
    if not target.exists() or target.parent != get_settings().screenshot_dir_path.resolve():
        raise HTTPException(status_code=404, detail="Screenshot not found")
    return FileResponse(str(target), media_type="image/png")


@router.post("/open-app")
def api_open_app(req: AppNameRequest, db: Session = Depends(get_db)):
    return applications.open_application(db, req.name)


@router.post("/close-app")
def api_close_app(req: AppNameRequest, db: Session = Depends(get_db)):
    return applications.close_application(db, req.name)


@router.post("/emergency-stop")
async def emergency_stop(db: Session = Depends(get_db)):
    cancelled_ids = task_executor.emergency_stop_all(db)
    voice_listener.stop_wake_word()
    voice_listener.stop_push_to_talk_raw()
    tts_service.stop()
    terminal_manager.stop_all()
    await ws_manager.broadcast(
        "emergency_stop", {"cancelled_tasks": cancelled_ids, "message": "Global emergency stop activated."}
    )
    return {"ok": True, "cancelled_tasks": cancelled_ids}


@router.post("/clear-stop")
def clear_stop():
    desktop.clear_emergency_stop()
    return {"ok": True, "emergency_stopped": False}
