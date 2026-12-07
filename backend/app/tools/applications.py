import json
import os
import subprocess
import time
from typing import Any, Optional

import psutil
from sqlalchemy.orm import Session

from app.database.models import ApprovedApplication


def _resolve_approved_app(db: Session, name: str) -> Optional[ApprovedApplication]:
    query = name.strip().lower()
    apps = db.query(ApprovedApplication).filter(ApprovedApplication.enabled.is_(True)).all()
    for app in apps:
        if app.name.lower() == query:
            return app
        try:
            aliases = json.loads(app.aliases_json or "[]")
        except json.JSONDecodeError:
            aliases = []
        if any(str(a).lower() == query or query in str(a).lower() for a in aliases):
            return app
    return None


def _find_matching_processes(exe_path: str, app_name: str) -> list[psutil.Process]:
    exe_base = os.path.basename(exe_path).lower()
    stem = os.path.splitext(exe_base)[0]
    matches: list[psutil.Process] = []
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            pname = (proc.info.get("name") or "").lower()
            if pname == exe_base or pname == f"{app_name.lower()}.exe" or (stem and stem in pname):
                matches.append(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return matches


def open_application(db: Session, name: str) -> dict[str, Any]:
    app = _resolve_approved_app(db, name)
    if not app:
        return {
            "ok": False,
            "error": f"Application '{name}' is not in the approved applications list.",
            "verified": False,
        }

    exe = app.executable_path
    cmd: list[str] = [exe]
    if app.launch_args:
        cmd.extend(app.launch_args.split())

    try:
        creationflags = 0
        if os.name == "nt":
            creationflags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creationflags,
            shell=False,
        )
        time.sleep(0.8)
        running = _find_matching_processes(exe, app.name)
        verified = proc.poll() is None or len(running) > 0
        return {
            "ok": verified,
            "application": app.name,
            "executable_path": exe,
            "pid": proc.pid,
            "running_pids": [p.pid for p in running[:5]],
            "verified": verified,
            "message": f"Launched {app.name}" if verified else f"Attempted to launch {app.name}, process exited early.",
        }
    except FileNotFoundError:
        return {
            "ok": False,
            "application": app.name,
            "executable_path": exe,
            "verified": False,
            "error": f"Executable not found at '{exe}'. Update path in Settings -> Applications.",
        }
    except Exception as exc:
        return {
            "ok": False,
            "application": app.name,
            "verified": False,
            "error": str(exc),
        }


def close_application(db: Session, name: str) -> dict[str, Any]:
    app = _resolve_approved_app(db, name)
    if not app:
        return {
            "ok": False,
            "verified": False,
            "error": f"Application '{name}' is not in the approved applications list.",
        }
    matches = _find_matching_processes(app.executable_path, app.name)
    if not matches:
        return {
            "ok": True,
            "application": app.name,
            "closed_pids": [],
            "verified": True,
            "message": f"{app.name} is not currently running.",
        }

    closed: list[int] = []
    for proc in matches:
        try:
            proc.terminate()
            closed.append(proc.pid)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    time.sleep(0.5)
    remaining = _find_matching_processes(app.executable_path, app.name)
    return {
        "ok": len(closed) > 0,
        "application": app.name,
        "closed_pids": closed,
        "remaining_count": len(remaining),
        "verified": len(remaining) < len(matches) or len(remaining) == 0,
        "message": f"Terminated {len(closed)} process(es) for {app.name}.",
    }


def list_running_applications(limit: int = 30) -> dict[str, Any]:
    seen: dict[str, int] = {}
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            pname = proc.info.get("name")
            if not pname:
                continue
            if pname not in seen:
                seen[pname] = proc.info["pid"]
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    apps = [{"name": k, "pid": v} for k, v in sorted(seen.items(), key=lambda x: x[0].lower())][:limit]
    return {
        "ok": True,
        "count": len(apps),
        "applications": apps,
        "verified": True,
    }
