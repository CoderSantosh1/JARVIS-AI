import asyncio
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.agent.permissions import get_permission_level
from app.agent.tool_registry import tool_registry
from app.agent.verification import verify_tool_result
from app.api.websocket import ws_manager
from app.database.database import SessionLocal
from app.database.models import Task, TaskLog, TaskStep
from app.schemas.task import ExecutionPlan, TaskOut, TaskStepOut
from app.tools.desktop import clear_emergency_stop, trigger_emergency_stop


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def task_to_schema(task: Task) -> TaskOut:
    steps_out: list[TaskStepOut] = []
    for s in task.steps:
        try:
            args = json.loads(s.arguments_json or "{}")
        except json.JSONDecodeError:
            args = {}
        try:
            res = json.loads(s.result_json) if s.result_json else None
        except json.JSONDecodeError:
            res = None
        steps_out.append(
            TaskStepOut(
                id=s.id,
                step_index=s.step_index,
                tool_name=s.tool_name,
                arguments=args,
                status=s.status,
                permission_level=s.permission_level,  # type: ignore[arg-type]
                result=res,
                verified=s.verified,
                verification_note=s.verification_note,
                error=s.error,
                started_at=s.started_at,
                completed_at=s.completed_at,
            )
        )
    return TaskOut(
        id=task.id,
        conversation_id=task.conversation_id,
        title=task.title,
        intent=task.intent,
        user_input=task.user_input,
        status=task.status,
        progress=task.progress,
        current_step=task.current_step,
        total_steps=task.total_steps,
        error=task.error,
        summary=task.summary,
        created_at=task.created_at,
        updated_at=task.updated_at,
        completed_at=task.completed_at,
        steps=steps_out,
    )


class TaskExecutor:
    def __init__(self) -> None:
        self._cancel_flags: set[str] = set()
        self._running_handles: dict[str, asyncio.Task] = {}

    def create_task_record(
        self,
        db: Session,
        user_input: str,
        plan: ExecutionPlan,
        conversation_id: Optional[str] = None,
    ) -> Task:
        task_id = str(uuid.uuid4())
        task = Task(
            id=task_id,
            conversation_id=conversation_id,
            title=plan.intent.replace("_", " ").title(),
            intent=plan.intent,
            user_input=user_input,
            status="pending",
            progress=0.0,
            current_step=0,
            total_steps=len(plan.steps),
            summary=plan.reply,
        )
        db.add(task)
        db.flush()

        for step in plan.steps:
            perm = get_permission_level(db, step.tool, step.arguments)
            db.add(
                TaskStep(
                    task_id=task_id,
                    step_index=step.step_index,
                    tool_name=step.tool,
                    arguments_json=json.dumps(step.arguments),
                    status="pending",
                    permission_level=perm,
                )
            )
        db.add(TaskLog(task_id=task_id, level="info", message=f"Task created with {len(plan.steps)} step(s)."))
        db.commit()
        db.refresh(task)
        return task

    def request_cancel(self, task_id: str) -> None:
        self._cancel_flags.add(task_id)
        handle = self._running_handles.get(task_id)
        if handle and not handle.done():
            handle.cancel()

    def emergency_stop_all(self, db: Session) -> list[str]:
        trigger_emergency_stop()
        active = (
            db.query(Task)
            .filter(Task.status.in_(["pending", "running", "awaiting_confirmation", "paused"]))
            .all()
        )
        cancelled_ids: list[str] = []
        for t in active:
            self.request_cancel(t.id)
            t.status = "cancelled"
            t.error = "Emergency stop triggered by user."
            t.completed_at = _utcnow()
            db.add(TaskLog(task_id=t.id, level="warning", message="Cancelled via emergency stop."))
            cancelled_ids.append(t.id)
        db.commit()
        return cancelled_ids

    async def execute_task(self, task_id: str, start_from_step: int = 0, approved_confirm_step: Optional[int] = None) -> TaskOut:
        clear_emergency_stop()
        db = SessionLocal()
        try:
            task = db.query(Task).filter(Task.id == task_id).first()
            if not task:
                raise ValueError(f"Task '{task_id}' not found.")

            task.status = "running"
            db.commit()
            await ws_manager.broadcast(
                "task_started",
                {"task_id": task.id, "title": task.title, "total_steps": task.total_steps},
            )

            steps = sorted(task.steps, key=lambda s: s.step_index)
            total = max(len(steps), 1)

            for step in steps:
                if step.step_index < start_from_step:
                    continue

                db.refresh(task)
                if task_id in self._cancel_flags or task.status == "cancelled":
                    task.status = "cancelled"
                    task.completed_at = _utcnow()
                    db.add(TaskLog(task_id=task.id, level="warning", message="Task cancelled."))
                    db.commit()
                    await ws_manager.broadcast("task_cancelled", {"task_id": task.id})
                    return task_to_schema(task)

                if task.status == "paused":
                    db.add(TaskLog(task_id=task.id, level="info", message="Task paused."))
                    db.commit()
                    return task_to_schema(task)

                args = json.loads(step.arguments_json or "{}")
                perm = get_permission_level(db, step.tool_name, args)
                step.permission_level = perm

                if perm == "blocked":
                    step.status = "failed"
                    step.error = f"Action '{step.tool_name}' is blocked by security policy."
                    task.status = "failed"
                    task.error = step.error
                    task.completed_at = _utcnow()
                    db.add(TaskLog(task_id=task.id, level="error", message=step.error))
                    db.commit()
                    await ws_manager.broadcast(
                        "tool_failed",
                        {"task_id": task.id, "step_index": step.step_index, "tool": step.tool_name, "error": step.error},
                    )
                    return task_to_schema(task)

                if perm == "confirm" and approved_confirm_step != step.step_index:
                    step.status = "awaiting_confirmation"
                    task.status = "awaiting_confirmation"
                    task.current_step = step.step_index
                    db.add(
                        TaskLog(
                            task_id=task.id,
                            level="warning",
                            message=f"Confirmation required for step {step.step_index}: {step.tool_name}",
                        )
                    )
                    db.commit()
                    await ws_manager.broadcast(
                        "confirmation_required",
                        {
                            "task_id": task.id,
                            "step_index": step.step_index,
                            "tool": step.tool_name,
                            "arguments": args,
                        },
                    )
                    return task_to_schema(task)

                # Execute tool (with 1 transient retry for safe read/navigation actions)
                step.status = "running"
                step.started_at = _utcnow()
                task.current_step = step.step_index
                db.commit()
                await ws_manager.broadcast(
                    "tool_started",
                    {"task_id": task.id, "step_index": step.step_index, "tool": step.tool_name, "arguments": args},
                )

                result: dict[str, Any] = {}
                verified = False
                note = ""
                attempts = 2 if step.tool_name in ("browser_navigate", "browser_get_page_title", "desktop_screenshot") else 1
                for attempt in range(attempts):
                    try:
                        result = await tool_registry.invoke(db, step.tool_name, args)
                        verified, note = verify_tool_result(step.tool_name, result)
                        if verified:
                            break
                    except Exception as exc:
                        result = {"ok": False, "error": str(exc)}
                        verified = False
                        note = str(exc)
                    if attempt + 1 < attempts:
                        await asyncio.sleep(0.5)

                step.completed_at = _utcnow()
                step.result_json = json.dumps(result)
                step.verified = verified
                step.verification_note = note

                if not verified:
                    step.status = "failed"
                    step.error = note or "Verification failed."
                    task.status = "failed"
                    task.error = step.error
                    task.completed_at = _utcnow()
                    db.add(TaskLog(task_id=task.id, level="error", message=f"Step {step.step_index} failed: {step.error}"))
                    db.commit()
                    await ws_manager.broadcast(
                        "tool_failed",
                        {
                            "task_id": task.id,
                            "step_index": step.step_index,
                            "tool": step.tool_name,
                            "error": step.error,
                        },
                    )
                    return task_to_schema(task)

                step.status = "completed"
                task.progress = round(((step.step_index + 1) / total) * 100.0, 1)
                db.add(TaskLog(task_id=task.id, level="info", message=f"Step {step.step_index} verified: {note}"))
                db.commit()

                await ws_manager.broadcast(
                    "tool_completed",
                    {
                        "task_id": task.id,
                        "step_index": step.step_index,
                        "tool": step.tool_name,
                        "verified": verified,
                        "note": note,
                        "result": result,
                    },
                )
                await ws_manager.broadcast(
                    "task_progress",
                    {
                        "task_id": task.id,
                        "progress": task.progress,
                        "current_step": step.step_index + 1,
                        "total_steps": task.total_steps,
                    },
                )

            task.status = "completed"
            task.progress = 100.0
            task.completed_at = _utcnow()
            db.add(TaskLog(task_id=task.id, level="info", message="All task steps completed and verified."))
            db.commit()
            await ws_manager.broadcast(
                "task_completed",
                {"task_id": task.id, "title": task.title, "progress": 100.0},
            )
            return task_to_schema(task)
        finally:
            self._cancel_flags.discard(task_id)
            self._running_handles.pop(task_id, None)
            db.close()


task_executor = TaskExecutor()
