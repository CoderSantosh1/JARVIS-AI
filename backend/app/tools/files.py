import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.database.models import RegisteredProject


def _resolve_project(db: Session, project_name: str) -> Optional[RegisteredProject]:
    query = project_name.strip().lower()
    projects = db.query(RegisteredProject).all()
    for proj in projects:
        if proj.name.lower() == query or query in proj.name.lower():
            return proj
    return None


def _safe_project_path(project_root: Path, relative_path: str) -> Path:
    root_resolved = project_root.resolve()
    target = (root_resolved / relative_path).resolve()
    if target != root_resolved and root_resolved not in target.parents:
        raise PermissionError(
            f"Access denied: '{relative_path}' resolves outside registered project '{root_resolved}'."
        )
    return target


def list_project_files(
    db: Session, project_name: str, subpath: str = "", max_entries: int = 200
) -> dict[str, Any]:
    proj = _resolve_project(db, project_name)
    if not proj:
        return {"ok": False, "verified": False, "error": f"Registered project '{project_name}' not found."}

    root = Path(proj.path)
    if not root.exists():
        return {"ok": False, "verified": False, "error": f"Project path does not exist: {root}"}

    target_dir = _safe_project_path(root, subpath) if subpath else root.resolve()
    if not target_dir.is_dir():
        return {"ok": False, "verified": False, "error": f"Not a directory: {target_dir}"}

    entries: list[dict[str, Any]] = []
    ignore_dirs = {"node_modules", ".git", ".next", ".venv", "__pycache__", "dist", "build"}
    for item in sorted(target_dir.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
        if item.name in ignore_dirs:
            continue
        entries.append(
            {
                "name": item.name,
                "relative_path": item.relative_to(root.resolve()).as_posix(),
                "type": "directory" if item.is_dir() else "file",
                "size_bytes": item.stat().st_size if item.is_file() else None,
            }
        )
        if len(entries) >= max_entries:
            break

    return {
        "ok": True,
        "project": proj.name,
        "root": str(root),
        "entries": entries,
        "verified": True,
    }


def read_project_file(db: Session, project_name: str, relative_path: str) -> dict[str, Any]:
    proj = _resolve_project(db, project_name)
    if not proj:
        return {"ok": False, "verified": False, "error": f"Registered project '{project_name}' not found."}

    root = Path(proj.path)
    target = _safe_project_path(root, relative_path)
    if not target.is_file():
        return {"ok": False, "verified": False, "error": f"File not found: {relative_path}"}

    content = target.read_text(encoding="utf-8", errors="replace")
    return {
        "ok": True,
        "project": proj.name,
        "relative_path": relative_path,
        "content": content[:25000],
        "truncated": len(content) > 25000,
        "verified": True,
    }


def create_project_file(
    db: Session, project_name: str, relative_path: str, content: str
) -> dict[str, Any]:
    proj = _resolve_project(db, project_name)
    if not proj:
        return {"ok": False, "verified": False, "error": f"Registered project '{project_name}' not found."}

    root = Path(proj.path)
    target = _safe_project_path(root, relative_path)
    if target.exists():
        return {"ok": False, "verified": False, "error": f"File already exists: {relative_path}"}

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return {
        "ok": target.exists(),
        "project": proj.name,
        "relative_path": relative_path,
        "bytes_written": len(content.encode("utf-8")),
        "verified": target.exists(),
    }


def edit_project_file(
    db: Session, project_name: str, relative_path: str, old_text: str, new_text: str
) -> dict[str, Any]:
    proj = _resolve_project(db, project_name)
    if not proj:
        return {"ok": False, "verified": False, "error": f"Registered project '{project_name}' not found."}

    root = Path(proj.path)
    target = _safe_project_path(root, relative_path)
    if not target.is_file():
        return {"ok": False, "verified": False, "error": f"File not found: {relative_path}"}

    current = target.read_text(encoding="utf-8")
    if old_text not in current:
        return {"ok": False, "verified": False, "error": "Target text not found in file."}

    # Create backup before modifying
    backup_dir = root.resolve() / ".jarvis_backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"{target.name}.{ts}.bak"
    shutil.copy2(target, backup_path)

    updated = current.replace(old_text, new_text, 1)
    target.write_text(updated, encoding="utf-8")
    verified = new_text in target.read_text(encoding="utf-8")
    return {
        "ok": verified,
        "project": proj.name,
        "relative_path": relative_path,
        "backup_path": str(backup_path),
        "verified": verified,
    }
