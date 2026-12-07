from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agent.tool_registry import tool_registry
from app.database.database import get_db
from app.services.system_service import get_system_health
from app.voice.listener import voice_listener

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/health")
async def system_health(db: Session = Depends(get_db)):
    return await get_system_health(db, voice_status=voice_listener.status())


@router.get("/tools")
def list_tools():
    return tool_registry.list_tools()
