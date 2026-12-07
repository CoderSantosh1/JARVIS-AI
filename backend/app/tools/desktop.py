from datetime import datetime, timezone
import threading
from typing import Any, Optional

import pyautogui

from app.config import get_settings

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.12

emergency_stop_event = threading.Event()


def trigger_emergency_stop() -> None:
    emergency_stop_event.set()


def clear_emergency_stop() -> None:
    emergency_stop_event.clear()


def _check_not_stopped() -> None:
    if emergency_stop_event.is_set():
        raise RuntimeError("Emergency stop is active. Desktop automation halted.")


def get_screen_info() -> dict[str, Any]:
    size = pyautogui.size()
    pos = pyautogui.position()
    active_title = None
    try:
        import win32gui  # type: ignore

        hwnd = win32gui.GetForegroundWindow()
        active_title = win32gui.GetWindowText(hwnd)
    except Exception:
        active_title = None
    return {
        "width": size.width,
        "height": size.height,
        "cursor_x": pos.x,
        "cursor_y": pos.y,
        "active_window": active_title,
        "failsafe_enabled": pyautogui.FAILSAFE,
        "emergency_stopped": emergency_stop_event.is_set(),
    }


def desktop_screenshot(filename: Optional[str] = None) -> dict[str, Any]:
    cfg = get_settings()
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")[:19]
    safe_name = filename or f"desktop_{ts}.png"
    if not safe_name.endswith(".png"):
        safe_name += ".png"
    safe_name = safe_name.replace("/", "_").replace("\\", "_")
    target = cfg.screenshot_dir_path / safe_name

    try:
        img = pyautogui.screenshot()
        img.save(str(target))
        exists = target.exists() and target.stat().st_size > 0
        return {
            "ok": exists,
            "filename": safe_name,
            "path": str(target),
            "url": f"/api/desktop/screenshots/{safe_name}",
            "width": img.width,
            "height": img.height,
            "verified": exists,
        }
    except OSError as exc:
        return {
            "ok": False,
            "filename": safe_name,
            "verified": False,
            "error": f"Screen capture unavailable in current desktop session: {exc}",
        }


def desktop_click(x: int, y: int, button: str = "left") -> dict[str, Any]:
    _check_not_stopped()
    size = pyautogui.size()
    if x < 0 or y < 0 or x >= size.width or y >= size.height:
        return {
            "ok": False,
            "verified": False,
            "error": f"Coordinates ({x}, {y}) out of screen bounds ({size.width}x{size.height}).",
        }
    if button not in ("left", "right", "middle"):
        return {"ok": False, "verified": False, "error": f"Invalid mouse button: {button}"}
    pyautogui.click(x=x, y=y, button=button)
    return {"ok": True, "x": x, "y": y, "button": button, "verified": True}


def desktop_type(text: str, interval: float = 0.02) -> dict[str, Any]:
    _check_not_stopped()
    pyautogui.write(text, interval=interval)
    return {"ok": True, "typed_length": len(text), "verified": True}


def desktop_scroll(clicks: int = -300) -> dict[str, Any]:
    _check_not_stopped()
    pyautogui.scroll(clicks)
    return {"ok": True, "clicks": clicks, "verified": True}


def desktop_hotkey(keys: list[str]) -> dict[str, Any]:
    _check_not_stopped()
    if not keys or len(keys) > 4:
        return {"ok": False, "verified": False, "error": "Provide 1 to 4 keys for hotkey."}
    lowered = [k.lower().strip() for k in keys]
    # Block destructive/admin shortcuts
    if set(lowered) in ({"ctrl", "alt", "del"}, {"win", "r"}):
        return {
            "ok": False,
            "verified": False,
            "error": f"Hotkey {lowered} is blocked for safety.",
        }
    pyautogui.hotkey(*lowered)
    return {"ok": True, "keys": lowered, "verified": True}
