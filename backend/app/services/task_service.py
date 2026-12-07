from typing import Optional
from sqlalchemy.orm import Session

from app.agent.executor import task_executor, task_to_schema
from app.agent.planner import create_execution_plan
from app.api.websocket import ws_manager
from app.database.models import Task
from app.schemas.task import TaskOut


async def create_and_optionally_run_task(
    db: Session,
    user_input: str,
    conversation_id: Optional[str] = None,
    auto_execute: bool = True,
) -> tuple[TaskOut, bool, Optional[str]]:
    await ws_manager.broadcast("agent_thinking", {"user_input": user_input})
    plan, ollama_used, fallback_note = await create_execution_plan(
        db=db, user_input=user_input, conversation_id=conversation_id
    )
    task = task_executor.create_task_record(
        db=db, user_input=user_input, plan=plan, conversation_id=conversation_id
    )
    await ws_manager.broadcast(
        "task_created",
        {
            "task_id": task.id,
            "title": task.title,
            "intent": task.intent,
            "total_steps": task.total_steps,
        },
    )

    if auto_execute and task.total_steps > 0:
        task_out = await task_executor.execute_task(task.id)
        return task_out, ollama_used, fallback_note

    return task_to_schema(task), ollama_used, fallback_note


def get_task(db: Session, task_id: str) -> Optional[TaskOut]:
    task = db.query(Task).filter(Task.id == task_id).first()
    return task_to_schema(task) if task else None


def list_tasks(db: Session, limit: int = 50) -> list[TaskOut]:
    tasks = db.query(Task).order_by(Task.created_at.desc()).limit(limit).all()
    return [task_to_schema(t) for t in tasks]
