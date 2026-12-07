import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import AppSetting, ApprovedApplication
from app.services.ollama_service import ollama_service

router = APIRouter(prefix="/api/settings", tags=["settings"])


class SettingsUpdateRequest(BaseModel):
    settings: dict[str, str]


class OllamaTestRequest(BaseModel):
    base_url: Optional[str] = None
    model: Optional[str] = None


class ApprovedAppCreate(BaseModel):
    name: str
    aliases: list[str] = []
    executable_path: str
    launch_args: Optional[str] = None
    category: str = "utility"
    enabled: bool = True


@router.get("")
def get_all_settings(db: Session = Depends(get_db)):
    rows = db.query(AppSetting).all()
    return {r.key: r.value for r in rows}


@router.put("")
def update_settings(req: SettingsUpdateRequest, db: Session = Depends(get_db)):
    for key, val in req.settings.items():
        row = db.query(AppSetting).filter(AppSetting.key == key).first()
        if row:
            row.value = str(val)
        else:
            db.add(AppSetting(key=key, value=str(val), category="general"))
    db.commit()
    return {"ok": True, "updated": list(req.settings.keys())}


@router.get("/ollama/status")
async def get_ollama_status(db: Session = Depends(get_db)):
    url_row = db.query(AppSetting).filter(AppSetting.key == "ollama_base_url").first()
    model_row = db.query(AppSetting).filter(AppSetting.key == "ollama_model").first()
    return await ollama_service.check_status(
        base_url=url_row.value if url_row else None,
        model=model_row.value if model_row else None,
    )


@router.post("/ollama/test")
async def test_ollama_connection(
    req: OllamaTestRequest, db: Session = Depends(get_db)
):
    url_row = db.query(AppSetting).filter(AppSetting.key == "ollama_base_url").first()
    model_row = db.query(AppSetting).filter(AppSetting.key == "ollama_model").first()
    return await ollama_service.test_connection(
        base_url=req.base_url or (url_row.value if url_row else None),
        model=req.model or (model_row.value if model_row else None),
    )


@router.get("/applications")
def list_approved_applications(db: Session = Depends(get_db)):
    apps = db.query(ApprovedApplication).order_by(ApprovedApplication.name).all()
    return [
        {
            "id": a.id,
            "name": a.name,
            "aliases": json.loads(a.aliases_json or "[]"),
            "executable_path": a.executable_path,
            "launch_args": a.launch_args,
            "category": a.category,
            "enabled": a.enabled,
        }
        for a in apps
    ]


@router.post("/applications")
def upsert_approved_application(req: ApprovedAppCreate, db: Session = Depends(get_db)):
    existing = db.query(ApprovedApplication).filter(ApprovedApplication.name == req.name.lower()).first()
    if existing:
        existing.aliases_json = json.dumps(req.aliases)
        existing.executable_path = req.executable_path
        existing.launch_args = req.launch_args
        existing.category = req.category
        existing.enabled = req.enabled
        db.commit()
        db.refresh(existing)
        return {"ok": True, "id": existing.id, "updated": True}

    app_row = ApprovedApplication(
        name=req.name.lower(),
        aliases_json=json.dumps(req.aliases),
        executable_path=req.executable_path,
        launch_args=req.launch_args,
        category=req.category,
        enabled=req.enabled,
    )
    db.add(app_row)
    db.commit()
    db.refresh(app_row)
    return {"ok": True, "id": app_row.id, "created": True}


@router.delete("/applications/{app_id}")
def delete_approved_application(app_id: int, db: Session = Depends(get_db)):
    row = db.query(ApprovedApplication).filter(ApprovedApplication.id == app_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Application not found")
    db.delete(row)
    db.commit()
    return {"ok": True, "deleted": app_id}
