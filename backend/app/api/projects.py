import json
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import RegisteredProject
from app.tools import files
from app.tools.terminal import terminal_manager

router = APIRouter(prefix="/api/projects", tags=["projects"])


class ProjectCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    path: str = Field(..., min_length=1, max_length=500)
    stack: str = "General"
    dev_command: str = "npm run dev"
    approved_commands: list[str] = ["npm run dev", "npm run build", "npm test"]
    description: Optional[str] = None


class RunProjectCommandRequest(BaseModel):
    command: Optional[str] = None


@router.get("")
def list_projects(db: Session = Depends(get_db)):
    projects = db.query(RegisteredProject).order_by(RegisteredProject.name).all()
    return [
        {
            "id": p.id,
            "name": p.name,
            "path": p.path,
            "stack": p.stack,
            "dev_command": p.dev_command,
            "approved_commands": json.loads(p.approved_commands_json or "[]"),
            "description": p.description,
            "exists": Path(p.path).exists(),
            "created_at": p.created_at.isoformat(),
        }
        for p in projects
    ]


@router.post("")
def register_project(req: ProjectCreateRequest, db: Session = Depends(get_db)):
    proj_path = Path(req.path)
    if not proj_path.exists() or not proj_path.is_dir():
        raise HTTPException(status_code=400, detail=f"Directory does not exist: {req.path}")

    existing = db.query(RegisteredProject).filter(RegisteredProject.name == req.name).first()
    if existing:
        existing.path = str(proj_path.resolve())
        existing.stack = req.stack
        existing.dev_command = req.dev_command
        existing.approved_commands_json = json.dumps(req.approved_commands)
        existing.description = req.description
        db.commit()
        db.refresh(existing)
        return {"ok": True, "id": existing.id, "updated": True}

    proj = RegisteredProject(
        name=req.name,
        path=str(proj_path.resolve()),
        stack=req.stack,
        dev_command=req.dev_command,
        approved_commands_json=json.dumps(req.approved_commands),
        description=req.description,
    )
    db.add(proj)
    db.commit()
    db.refresh(proj)
    return {"ok": True, "id": proj.id, "name": proj.name}


@router.delete("/{project_id}")
def delete_project(project_id: int, db: Session = Depends(get_db)):
    proj = db.query(RegisteredProject).filter(RegisteredProject.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete(proj)
    db.commit()
    return {"ok": True, "deleted": project_id}


@router.get("/{project_id}/files")
def get_project_files(project_id: int, subpath: str = "", db: Session = Depends(get_db)):
    proj = db.query(RegisteredProject).filter(RegisteredProject.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    return files.list_project_files(db, proj.name, subpath=subpath)


@router.get("/{project_id}/file")
def read_single_file(project_id: int, relative_path: str, db: Session = Depends(get_db)):
    proj = db.query(RegisteredProject).filter(RegisteredProject.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    return files.read_project_file(db, proj.name, relative_path=relative_path)


@router.post("/{project_id}/run")
def run_project_command(
    project_id: int, req: RunProjectCommandRequest, db: Session = Depends(get_db)
):
    proj = db.query(RegisteredProject).filter(RegisteredProject.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    return terminal_manager.run_approved_command(db, proj.name, command=req.command)


@router.get("/{project_id}/terminal/{process_id}")
def get_project_terminal(project_id: int, process_id: str):
    return terminal_manager.get_terminal_output(process_id)


@router.get("/{project_id}/server")
def check_project_server(project_id: int, port: int = 3000, db: Session = Depends(get_db)):
    proj = db.query(RegisteredProject).filter(RegisteredProject.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    return terminal_manager.check_development_server(db, proj.name, port=port)
