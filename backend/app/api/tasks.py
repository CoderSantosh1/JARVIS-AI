from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agent.executor import task_executor, task_to_schema
from app.api.websocket import ws_manager
from app.database.database import get_db
from app.database.models import Task, TaskLog
from app.schemas.task import TaskConfirmRequest, TaskCreateRequest, TaskOut
from app.services import task_service

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskOut])
def get_tasks(limit: int = 50, db: Session = Depends(get_db)):
    return task_service.list_tasks(db, limit=limit)


@router.get("/{task_id}", response_model=TaskOut)
def get_task(task_id: str, db: Session = Depends(get_db)):
    task = task_service.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/{task_id}/logs")
def get_task_logs(task_id: str, db: Session = Depends(get_db)):
    logs = (
        db.query(TaskLog)
        .filter(TaskLog.task_id == task_id)
        .order_by(TaskLog.id.asc())
        .all()
    )
    return [
        {
            "id": l.id,
            "task_id": l.task_id,
            "level": l.level,
            "message": l.message,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


@router.post("", response_model=TaskOut)
async def create_task(req: TaskCreateRequest, db: Session = Depends(get_db)):
    task_out, _, _ = await task_service.create_and_optionally_run_task(
        db=db,
        user_input=req.user_input,
        conversation_id=req.conversation_id,
        auto_execute=req.auto_execute,
    )
    return task_out


@router.post("/{task_id}/cancel", response_model=TaskOut)
async def cancel_task(task_id: str, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task_executor.request_cancel(task_id)
    task.status = "cancelled"
    db.add(TaskLog(task_id=task_id, level="warning", message="Cancelled by user."))
    db.commit()
    db.refresh(task)
    await ws_manager.broadcast("task_cancelled", {"task_id": task_id})
    return task_to_schema(task)


@router.post("/{task_id}/pause", response_model=TaskOut)
def pause_task(task_id: str, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task.status = "paused"
    db.add(TaskLog(task_id=task_id, level="info", message="Paused by user."))
    db.commit()
    db.refresh(task)
    return task_to_schema(task)


@router.post("/{task_id}/confirm", response_model=TaskOut)
async def confirm_task_step(
    task_id: str, req: TaskConfirmRequest, db: Session = Depends(get_db)
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status != "awaiting_confirmation":
        raise HTTPException(
            status_code=400, detail=f"Task is not awaiting confirmation (status={task.status})."
        )

    if not req.approved:
        task.status = "cancelled"
        task.error = req.note or "User declined sensitive action."
        db.add(TaskLog(task_id=task_id, level="warning", message="User rejected confirmation."))
        db.commit()
        db.refresh(task)
        await ws_manager.broadcast("task_cancelled", {"task_id": task_id})
        return task_to_schema(task)

    step_idx = task.current_step
    db.add(TaskLog(task_id=task_id, level="info", message=f"User approved step {step_idx}."))
    db.commit()
    return await task_executor.execute_task(
        task_id, start_from_step=step_idx, approved_confirm_step=step_idx
    )
