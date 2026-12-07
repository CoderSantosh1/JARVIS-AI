from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agent.permissions import list_permission_rules
from app.database.database import get_db
from app.database.models import PermissionRule

router = APIRouter(prefix="/api/permissions", tags=["permissions"])


class PermissionUpdateRequest(BaseModel):
    level: Literal["auto", "confirm", "blocked"]


@router.get("")
def get_permissions(db: Session = Depends(get_db)):
    return list_permission_rules(db)


@router.put("/{action_name}")
def update_permission(
    action_name: str, req: PermissionUpdateRequest, db: Session = Depends(get_db)
):
    rule = db.query(PermissionRule).filter(PermissionRule.action_name == action_name).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Permission rule not found")
    # Never allow unblocking strictly dangerous actions via API
    if action_name in ("credential_extraction", "security_bypass", "destructive_disk_op") and req.level == "auto":
        raise HTTPException(
            status_code=400,
            detail=f"Action '{action_name}' cannot be set to auto-execute.",
        )
    rule.level = req.level
    db.commit()
    return {"ok": True, "action_name": action_name, "level": rule.level}
