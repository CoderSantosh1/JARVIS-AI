import asyncio
from dataclasses import dataclass
from typing import Any, Callable, Coroutine, Optional, Type

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.models import Task
from app.tools import applications, files
from app.tools.browser import browser_manager
from app.tools import desktop
from app.tools.terminal import terminal_manager


# --- Tool Input Schemas ---


class OpenAppArgs(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)


class CloseAppArgs(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)


class ListAppsArgs(BaseModel):
    limit: int = Field(default=30, ge=1, le=200)


class BrowserStartArgs(BaseModel):
    headless: Optional[bool] = None


class BrowserNavigateArgs(BaseModel):
    url: str = Field(..., min_length=3, max_length=1000)


class BrowserScreenshotArgs(BaseModel):
    filename: Optional[str] = None


class EmptyArgs(BaseModel):
    pass


class BrowserClickArgs(BaseModel):
    selector: str = Field(..., min_length=1, max_length=500)


class BrowserTypeArgs(BaseModel):
    selector: str = Field(..., min_length=1, max_length=500)
    text: str = Field(..., max_length=4000)


class BrowserScrollArgs(BaseModel):
    direction: str = Field(default="down")
    amount: int = Field(default=500, ge=10, le=10000)


class DesktopScreenshotArgs(BaseModel):
    filename: Optional[str] = None


class DesktopClickArgs(BaseModel):
    x: int = Field(..., ge=0)
    y: int = Field(..., ge=0)
    button: str = Field(default="left")


class DesktopTypeArgs(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)


class DesktopScrollArgs(BaseModel):
    clicks: int = Field(default=-300, ge=-5000, le=5000)


class DesktopHotkeyArgs(BaseModel):
    keys: list[str] = Field(..., min_length=1, max_length=4)


class ListProjectFilesArgs(BaseModel):
    project_name: str = Field(..., min_length=1, max_length=150)
    subpath: str = Field(default="")


class ReadProjectFileArgs(BaseModel):
    project_name: str = Field(..., min_length=1, max_length=150)
    relative_path: str = Field(..., min_length=1, max_length=400)


class CreateProjectFileArgs(BaseModel):
    project_name: str = Field(..., min_length=1, max_length=150)
    relative_path: str = Field(..., min_length=1, max_length=400)
    content: str = Field(...)


class EditProjectFileArgs(BaseModel):
    project_name: str = Field(..., min_length=1, max_length=150)
    relative_path: str = Field(..., min_length=1, max_length=400)
    old_text: str = Field(..., min_length=1)
    new_text: str = Field(...)


class RunApprovedCommandArgs(BaseModel):
    project_name: str = Field(..., min_length=1, max_length=150)
    command: Optional[str] = None


class GetTerminalOutputArgs(BaseModel):
    process_id: str = Field(..., min_length=1, max_length=64)


class CheckDevServerArgs(BaseModel):
    project_name: str = Field(..., min_length=1, max_length=150)
    port: int = Field(default=3000, ge=1, le=65535)


class TaskIdArgs(BaseModel):
    task_id: Optional[str] = None


class CreateTaskToolArgs(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    user_input: str = Field(..., min_length=1)


@dataclass
class RegisteredTool:
    name: str
    category: str
    description: str
    args_schema: Type[BaseModel]
    handler: Callable[..., Any]
    is_async: bool = False


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, RegisteredTool] = {}
        self._register_builtin_tools()

    def register(self, tool: RegisteredTool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[RegisteredTool]:
        return self._tools.get(name)

    def list_tools(self) -> list[dict[str, Any]]:
        return [
            {
                "name": t.name,
                "category": t.category,
                "description": t.description,
                "schema": t.args_schema.model_json_schema(),
            }
            for t in self._tools.values()
        ]

    def validate_arguments(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        tool = self.get(tool_name)
        if not tool:
            raise ValueError(f"Unknown or unregistered tool: '{tool_name}'")
        validated = tool.args_schema(**(arguments or {}))
        return validated.model_dump()

    async def invoke(
        self, db: Session, tool_name: str, arguments: dict[str, Any]
    ) -> dict[str, Any]:
        tool = self.get(tool_name)
        if not tool:
            return {"ok": False, "verified": False, "error": f"Unknown tool: {tool_name}"}

        clean_args = self.validate_arguments(tool_name, arguments)
        if tool.is_async:
            coro: Coroutine[Any, Any, dict[str, Any]] = tool.handler(db, clean_args)
            return await coro
        return await asyncio.to_thread(tool.handler, db, clean_args)

    def _register_builtin_tools(self) -> None:
        # Application tools
        self.register(
            RegisteredTool(
                name="open_application",
                category="application",
                description="Open an approved Windows application",
                args_schema=OpenAppArgs,
                handler=lambda db, a: applications.open_application(db, a["name"]),
            )
        )
        self.register(
            RegisteredTool(
                name="close_application",
                category="application",
                description="Close an approved running application",
                args_schema=CloseAppArgs,
                handler=lambda db, a: applications.close_application(db, a["name"]),
            )
        )
        self.register(
            RegisteredTool(
                name="list_running_applications",
                category="application",
                description="List currently running applications",
                args_schema=ListAppsArgs,
                handler=lambda db, a: applications.list_running_applications(a["limit"]),
            )
        )

        # Browser tools
        self.register(
            RegisteredTool(
                name="browser_start",
                category="browser",
                description="Start isolated Playwright Chromium browser",
                args_schema=BrowserStartArgs,
                handler=lambda db, a: browser_manager.start(headless=a.get("headless")),
                is_async=True,
            )
        )
        self.register(
            RegisteredTool(
                name="browser_navigate",
                category="browser",
                description="Navigate Playwright browser to URL",
                args_schema=BrowserNavigateArgs,
                handler=lambda db, a: browser_manager.navigate(a["url"]),
                is_async=True,
            )
        )
        self.register(
            RegisteredTool(
                name="browser_screenshot",
                category="browser",
                description="Take screenshot of active browser page",
                args_schema=BrowserScreenshotArgs,
                handler=lambda db, a: browser_manager.screenshot(a.get("filename")),
                is_async=True,
            )
        )
        self.register(
            RegisteredTool(
                name="browser_get_page_title",
                category="browser",
                description="Get current browser page title",
                args_schema=EmptyArgs,
                handler=lambda db, a: browser_manager.get_page_title(),
                is_async=True,
            )
        )
        self.register(
            RegisteredTool(
                name="browser_get_current_url",
                category="browser",
                description="Get current browser URL",
                args_schema=EmptyArgs,
                handler=lambda db, a: browser_manager.get_current_url(),
                is_async=True,
            )
        )
        self.register(
            RegisteredTool(
                name="browser_click",
                category="browser",
                description="Click an element on the active browser page",
                args_schema=BrowserClickArgs,
                handler=lambda db, a: browser_manager.click(a["selector"]),
                is_async=True,
            )
        )
        self.register(
            RegisteredTool(
                name="browser_type",
                category="browser",
                description="Type text into a browser input element",
                args_schema=BrowserTypeArgs,
                handler=lambda db, a: browser_manager.type_text(a["selector"], a["text"]),
                is_async=True,
            )
        )
        self.register(
            RegisteredTool(
                name="browser_scroll",
                category="browser",
                description="Scroll the active browser page",
                args_schema=BrowserScrollArgs,
                handler=lambda db, a: browser_manager.scroll(a["direction"], a["amount"]),
                is_async=True,
            )
        )

        # Desktop tools
        self.register(
            RegisteredTool(
                name="desktop_screenshot",
                category="desktop",
                description="Capture a screenshot of the Windows desktop",
                args_schema=DesktopScreenshotArgs,
                handler=lambda db, a: desktop.desktop_screenshot(a.get("filename")),
            )
        )
        self.register(
            RegisteredTool(
                name="desktop_click",
                category="desktop",
                description="Click at screen coordinates",
                args_schema=DesktopClickArgs,
                handler=lambda db, a: desktop.desktop_click(a["x"], a["y"], a["button"]),
            )
        )
        self.register(
            RegisteredTool(
                name="desktop_type",
                category="desktop",
                description="Type text onto the active desktop window",
                args_schema=DesktopTypeArgs,
                handler=lambda db, a: desktop.desktop_type(a["text"]),
            )
        )
        self.register(
            RegisteredTool(
                name="desktop_scroll",
                category="desktop",
                description="Scroll the active desktop window",
                args_schema=DesktopScrollArgs,
                handler=lambda db, a: desktop.desktop_scroll(a["clicks"]),
            )
        )
        self.register(
            RegisteredTool(
                name="desktop_hotkey",
                category="desktop",
                description="Press a keyboard shortcut on desktop",
                args_schema=DesktopHotkeyArgs,
                handler=lambda db, a: desktop.desktop_hotkey(a["keys"]),
            )
        )

        # File tools (scoped to registered projects)
        self.register(
            RegisteredTool(
                name="list_project_files",
                category="file",
                description="List files inside a registered project",
                args_schema=ListProjectFilesArgs,
                handler=lambda db, a: files.list_project_files(db, a["project_name"], a["subpath"]),
            )
        )
        self.register(
            RegisteredTool(
                name="read_project_file",
                category="file",
                description="Read a file inside a registered project",
                args_schema=ReadProjectFileArgs,
                handler=lambda db, a: files.read_project_file(db, a["project_name"], a["relative_path"]),
            )
        )
        self.register(
            RegisteredTool(
                name="create_project_file",
                category="file",
                description="Create a new file inside a registered project",
                args_schema=CreateProjectFileArgs,
                handler=lambda db, a: files.create_project_file(
                    db, a["project_name"], a["relative_path"], a["content"]
                ),
            )
        )
        self.register(
            RegisteredTool(
                name="edit_project_file",
                category="file",
                description="Edit a file inside a registered project with automatic backup",
                args_schema=EditProjectFileArgs,
                handler=lambda db, a: files.edit_project_file(
                    db, a["project_name"], a["relative_path"], a["old_text"], a["new_text"]
                ),
            )
        )

        # Terminal tools
        self.register(
            RegisteredTool(
                name="run_approved_command",
                category="terminal",
                description="Run a pre-approved command for a registered project",
                args_schema=RunApprovedCommandArgs,
                handler=lambda db, a: terminal_manager.run_approved_command(
                    db, a["project_name"], a.get("command")
                ),
            )
        )
        self.register(
            RegisteredTool(
                name="get_terminal_output",
                category="terminal",
                description="Read output from a managed project command",
                args_schema=GetTerminalOutputArgs,
                handler=lambda db, a: terminal_manager.get_terminal_output(a["process_id"]),
            )
        )
        self.register(
            RegisteredTool(
                name="check_development_server",
                category="terminal",
                description="Check if a project's development server is running",
                args_schema=CheckDevServerArgs,
                handler=lambda db, a: terminal_manager.check_development_server(
                    db, a["project_name"], a["port"]
                ),
            )
        )

        # Task control tools
        self.register(
            RegisteredTool(
                name="create_task",
                category="task",
                description="Record a tracked task entry",
                args_schema=CreateTaskToolArgs,
                handler=self._tool_create_task_info,
            )
        )
        self.register(
            RegisteredTool(
                name="cancel_task",
                category="task",
                description="Cancel the specified or latest active task",
                args_schema=TaskIdArgs,
                handler=self._tool_cancel_task,
            )
        )
        self.register(
            RegisteredTool(
                name="pause_task",
                category="task",
                description="Pause an active task",
                args_schema=TaskIdArgs,
                handler=self._tool_pause_task,
            )
        )
        self.register(
            RegisteredTool(
                name="get_task_status",
                category="task",
                description="Check status of a task",
                args_schema=TaskIdArgs,
                handler=self._tool_get_task_status,
            )
        )

    @staticmethod
    def _tool_create_task_info(db: Session, a: dict[str, Any]) -> dict[str, Any]:
        return {"ok": True, "title": a["title"], "user_input": a["user_input"], "verified": True}

    @staticmethod
    def _tool_cancel_task(db: Session, a: dict[str, Any]) -> dict[str, Any]:
        tid = a.get("task_id")
        query = db.query(Task)
        if tid:
            task = query.filter(Task.id == tid).first()
        else:
            task = (
                query.filter(Task.status.in_(["running", "pending", "awaiting_confirmation", "paused"]))
                .order_by(Task.created_at.desc())
                .first()
            )
        if not task:
            return {"ok": True, "message": "No active task to cancel.", "verified": True}
        task.status = "cancelled"
        db.commit()
        return {"ok": True, "task_id": task.id, "status": "cancelled", "verified": True}

    @staticmethod
    def _tool_pause_task(db: Session, a: dict[str, Any]) -> dict[str, Any]:
        tid = a.get("task_id")
        task = db.query(Task).filter(Task.id == tid).first() if tid else None
        if not task:
            return {"ok": False, "verified": False, "error": "Task not found."}
        task.status = "paused"
        db.commit()
        return {"ok": True, "task_id": task.id, "status": "paused", "verified": True}

    @staticmethod
    def _tool_get_task_status(db: Session, a: dict[str, Any]) -> dict[str, Any]:
        tid = a.get("task_id")
        task = (
            db.query(Task).filter(Task.id == tid).first()
            if tid
            else db.query(Task).order_by(Task.created_at.desc()).first()
        )
        if not task:
            return {"ok": False, "verified": False, "error": "No matching task found."}
        return {
            "ok": True,
            "task_id": task.id,
            "title": task.title,
            "status": task.status,
            "progress": task.progress,
            "verified": True,
        }


tool_registry = ToolRegistry()
