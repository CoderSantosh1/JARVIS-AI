import subprocess
from typing import Any, Optional

import psutil
from sqlalchemy.orm import Session

from app.database.models import AppSetting, Task, VoiceSetting
from app.services.ollama_service import ollama_service
from app.tools.applications import list_running_applications
from app.tools.browser import browser_manager


def _detect_gpu_name() -> Optional[str]:
    try:
        import winreg

        key_path = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}\0000"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
            val, _ = winreg.QueryValueEx(key, "DriverDesc")
            if val:
                return str(val)
    except Exception:
        pass
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController | Select-Object -First 1 -ExpandProperty Name)"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=1.5,
        ).strip()
        return out or None
    except Exception:
        return None


_cached_gpu: Optional[str] = None
_gpu_checked: bool = False


async def get_system_health(db: Session, voice_status: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    global _cached_gpu, _gpu_checked
    if not _gpu_checked:
        _cached_gpu = _detect_gpu_name()
        _gpu_checked = True

    url_row = db.query(AppSetting).filter(AppSetting.key == "ollama_base_url").first()
    model_row = db.query(AppSetting).filter(AppSetting.key == "ollama_model").first()
    base_url = url_row.value if url_row else ollama_service.cfg.ollama_base_url
    selected_model = model_row.value if model_row else ollama_service.cfg.ollama_model

    ollama_info = await ollama_service.check_status(base_url=base_url, model=selected_model)
    browser_info = await browser_manager.get_state()

    vm = psutil.virtual_memory()
    cpu_pct = psutil.cpu_percent(interval=None)

    active_task = (
        db.query(Task)
        .filter(Task.status.in_(["running", "awaiting_confirmation", "paused"]))
        .order_by(Task.updated_at.desc())
        .first()
    )

    vs = db.query(VoiceSetting).first()
    mics = voice_status.get("microphones", []) if voice_status else []
    mic_available = len(mics) > 0
    mic_status = "muted" if (vs and vs.muted) else ("ready" if mic_available else "no_input_device")

    running_apps = list_running_applications(limit=15).get("applications", [])

    return {
        "backend_connected": True,
        "ollama_installed": ollama_info["installed"],
        "ollama_running": ollama_info["running"],
        "selected_model": selected_model,
        "model_available": ollama_info["model_available"],
        "available_models": ollama_info["available_models"],
        "ollama_error": ollama_info.get("error"),
        "ollama_instructions": ollama_info.get("instructions"),
        "microphone_available": mic_available,
        "microphone_status": mic_status,
        "wake_word_active": bool(voice_status.get("wake_word_active")) if voice_status else False,
        "browser_active": browser_info["active"],
        "browser_url": browser_info.get("url"),
        "cpu_percent": round(cpu_pct, 1),
        "ram_total_gb": round(vm.total / (1024**3), 2),
        "ram_used_gb": round(vm.used / (1024**3), 2),
        "ram_percent": round(vm.percent, 1),
        "gpu_name": _cached_gpu,
        "active_task_id": active_task.id if active_task else None,
        "active_task_title": active_task.title if active_task else None,
        "running_applications": running_apps,
    }
