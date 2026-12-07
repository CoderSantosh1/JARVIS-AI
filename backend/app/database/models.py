import os
import json
import shutil
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Session, relationship

from app.config import get_settings
from app.database.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False, default="local_user")
    display_name = Column(String(150), nullable=False, default="Commander")
    preferred_language = Column(String(20), nullable=False, default="auto")
    created_at = Column(DateTime(timezone=True), default=utcnow)


class AppSetting(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(120), unique=True, nullable=False, index=True)
    value = Column(Text, nullable=False)
    category = Column(String(50), nullable=False, default="general")
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String(64), primary_key=True, index=True)
    title = Column(String(255), nullable=False, default="New Conversation")
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    messages = relationship(
        "Message", back_populates="conversation", cascade="all, delete-orphan"
    )


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(
        String(64), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False
    )
    role = Column(String(30), nullable=False)
    content = Column(Text, nullable=False)
    language = Column(String(20), nullable=True)
    task_id = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    conversation = relationship("Conversation", back_populates="messages")


class Task(Base):
    __tablename__ = "tasks"

    id = Column(String(64), primary_key=True, index=True)
    conversation_id = Column(String(64), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    intent = Column(String(120), nullable=False, default="general")
    user_input = Column(Text, nullable=False)
    status = Column(String(40), nullable=False, default="pending")
    progress = Column(Float, nullable=False, default=0.0)
    current_step = Column(Integer, nullable=False, default=0)
    total_steps = Column(Integer, nullable=False, default=0)
    error = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    steps = relationship(
        "TaskStep",
        back_populates="task",
        cascade="all, delete-orphan",
        order_by="TaskStep.step_index",
    )
    logs = relationship(
        "TaskLog",
        back_populates="task",
        cascade="all, delete-orphan",
        order_by="TaskLog.id",
    )


class TaskStep(Base):
    __tablename__ = "task_steps"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(
        String(64), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False
    )
    step_index = Column(Integer, nullable=False)
    tool_name = Column(String(100), nullable=False)
    arguments_json = Column(Text, nullable=False, default="{}")
    status = Column(String(40), nullable=False, default="pending")
    permission_level = Column(String(20), nullable=False, default="auto")
    result_json = Column(Text, nullable=True)
    verified = Column(Boolean, nullable=False, default=False)
    verification_note = Column(Text, nullable=True)
    error = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    task = relationship("Task", back_populates="steps")


class TaskLog(Base):
    __tablename__ = "task_logs"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(
        String(64), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False
    )
    level = Column(String(20), nullable=False, default="info")
    message = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    task = relationship("Task", back_populates="logs")


class RegisteredProject(Base):
    __tablename__ = "registered_projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), unique=True, nullable=False)
    path = Column(String(500), nullable=False)
    stack = Column(String(200), nullable=False, default="General")
    dev_command = Column(String(300), nullable=False, default="npm run dev")
    approved_commands_json = Column(
        Text, nullable=False, default='["npm run dev", "npm run build", "npm test"]'
    )
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ApprovedApplication(Base):
    __tablename__ = "approved_applications"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    aliases_json = Column(Text, nullable=False, default="[]")
    executable_path = Column(String(500), nullable=False)
    launch_args = Column(String(300), nullable=True)
    category = Column(String(60), nullable=False, default="utility")
    enabled = Column(Boolean, nullable=False, default=True)


class PermissionRule(Base):
    __tablename__ = "permissions"

    id = Column(Integer, primary_key=True, index=True)
    action_name = Column(String(120), unique=True, nullable=False)
    level = Column(String(20), nullable=False, default="confirm")
    description = Column(Text, nullable=False, default="")
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class VoiceSetting(Base):
    __tablename__ = "voice_settings"

    id = Column(Integer, primary_key=True, index=True)
    microphone_device = Column(String(200), nullable=False, default="default")
    wake_word_enabled = Column(Boolean, nullable=False, default=False)
    wake_word_phrase = Column(String(100), nullable=False, default="hey jarvis")
    stt_model = Column(String(60), nullable=False, default="small")
    stt_device = Column(String(20), nullable=False, default="cpu")
    stt_language = Column(String(20), nullable=False, default="auto")
    tts_voice = Column(String(120), nullable=False, default="en_US-lessac-medium")
    tts_speed = Column(Float, nullable=False, default=1.0)
    tts_volume = Column(Float, nullable=False, default=0.9)
    muted = Column(Boolean, nullable=False, default=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


def _detect_windows_apps() -> list[dict]:
    local_app = os.environ.get("LOCALAPPDATA", "")
    prog_files = os.environ.get("ProgramFiles", r"C:\Program Files")
    prog_files_x86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")

    chrome_candidates = [
        os.path.join(prog_files, "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(prog_files_x86, "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(local_app, "Google", "Chrome", "Application", "chrome.exe"),
    ]
    chrome_path = next((p for p in chrome_candidates if os.path.exists(p)), shutil.which("chrome") or "chrome.exe")

    vscode_candidates = [
        os.path.join(local_app, "Programs", "Microsoft VS Code", "Code.exe"),
        os.path.join(prog_files, "Microsoft VS Code", "Code.exe"),
    ]
    vscode_path = next((p for p in vscode_candidates if os.path.exists(p)), shutil.which("code") or "Code.exe")

    edge_candidates = [
        os.path.join(prog_files_x86, "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(prog_files, "Microsoft", "Edge", "Application", "msedge.exe"),
    ]
    edge_path = next((p for p in edge_candidates if os.path.exists(p)), "msedge.exe")

    return [
        {
            "name": "chrome",
            "aliases": ["google chrome", "chrome", "browser"],
            "executable_path": chrome_path,
            "category": "browser",
        },
        {
            "name": "vscode",
            "aliases": ["vs code", "vscode", "visual studio code", "code"],
            "executable_path": vscode_path,
            "category": "development",
        },
        {
            "name": "edge",
            "aliases": ["microsoft edge", "edge"],
            "executable_path": edge_path,
            "category": "browser",
        },
        {
            "name": "notepad",
            "aliases": ["notepad", "notes"],
            "executable_path": "notepad.exe",
            "category": "utility",
        },
        {
            "name": "calculator",
            "aliases": ["calculator", "calc"],
            "executable_path": "calc.exe",
            "category": "utility",
        },
        {
            "name": "explorer",
            "aliases": ["file explorer", "explorer", "files"],
            "executable_path": "explorer.exe",
            "category": "system",
        },
        {
            "name": "terminal",
            "aliases": ["powershell", "terminal", "cmd"],
            "executable_path": "powershell.exe",
            "category": "development",
        },
    ]


DEFAULT_PERMISSIONS = [
    ("open_application", "auto", "Launch an approved desktop application"),
    ("close_application", "auto", "Close an approved running application"),
    ("list_running_applications", "auto", "List currently running processes"),
    ("browser_start", "auto", "Start isolated Playwright browser session"),
    ("browser_navigate", "auto", "Navigate browser to a public URL"),
    ("browser_screenshot", "auto", "Capture screenshot of the active browser page"),
    ("browser_get_page_title", "auto", "Read current browser page title"),
    ("browser_get_current_url", "auto", "Read current browser page URL"),
    ("browser_click", "auto", "Click a visible element in the browser"),
    ("browser_type", "auto", "Type text into a browser input element"),
    ("browser_scroll", "auto", "Scroll the active browser page"),
    ("desktop_screenshot", "auto", "Capture a real screenshot of the desktop"),
    ("desktop_click", "confirm", "Click at desktop screen coordinates"),
    ("desktop_type", "confirm", "Type text on the active desktop window"),
    ("desktop_scroll", "auto", "Scroll on the desktop"),
    ("desktop_hotkey", "confirm", "Send keyboard shortcut to desktop"),
    ("list_project_files", "auto", "List files inside a registered project"),
    ("read_project_file", "auto", "Read a file inside a registered project"),
    ("create_project_file", "confirm", "Create a new file inside a registered project"),
    ("edit_project_file", "confirm", "Modify an existing file inside a registered project"),
    ("run_approved_command", "auto", "Run a pre-approved project dev/build/test command"),
    ("get_terminal_output", "auto", "Read output of an approved command process"),
    ("check_development_server", "auto", "Check status of a project dev server"),
    ("create_task", "auto", "Create a structured automation task"),
    ("cancel_task", "auto", "Cancel an active automation task"),
    ("pause_task", "auto", "Pause an active automation task"),
    ("get_task_status", "auto", "Inspect task execution status"),
    ("delete_file", "confirm", "Delete a file (always requires confirmation)"),
    ("install_package", "confirm", "Install dependencies (requires confirmation)"),
    ("send_message_external", "confirm", "Send emails or external messages (requires confirmation)"),
    ("submit_form", "confirm", "Submit online forms or applications (requires confirmation)"),
    ("credential_extraction", "blocked", "Extract passwords, cookies, or secrets (strictly blocked)"),
    ("security_bypass", "blocked", "Bypass authentication or CAPTCHA (strictly blocked)"),
    ("destructive_disk_op", "blocked", "Format or wipe disk/system directories (strictly blocked)"),
]


def seed_defaults(db: Session) -> None:
    cfg = get_settings()

    if not db.query(User).first():
        db.add(User(username="local_user", display_name="Commander", preferred_language="auto"))

    default_settings = [
        ("ollama_base_url", cfg.ollama_base_url, "ai"),
        ("ollama_model", cfg.ollama_model, "ai"),
        ("ollama_timeout_seconds", str(cfg.ollama_timeout_seconds), "ai"),
        ("browser_headless", str(cfg.jarvis_browser_headless).lower(), "automation"),
        ("confirm_sensitive_actions", str(cfg.jarvis_confirm_sensitive_actions).lower(), "security"),
        ("theme", "dark", "general"),
        ("startup_auto_launch", "false", "general"),
    ]
    for key, val, cat in default_settings:
        if not db.query(AppSetting).filter(AppSetting.key == key).first():
            db.add(AppSetting(key=key, value=val, category=cat))

    if not db.query(VoiceSetting).first():
        db.add(
            VoiceSetting(
                microphone_device="default",
                wake_word_enabled=False,
                wake_word_phrase=cfg.jarvis_wake_word,
                stt_model=cfg.jarvis_whisper_model,
                stt_device=cfg.jarvis_whisper_device,
                stt_language=cfg.jarvis_stt_language,
                tts_voice=cfg.jarvis_tts_voice,
                tts_speed=cfg.jarvis_tts_speed,
                tts_volume=cfg.jarvis_tts_volume,
                muted=False,
            )
        )

    for app_item in _detect_windows_apps():
        if not db.query(ApprovedApplication).filter(ApprovedApplication.name == app_item["name"]).first():
            db.add(
                ApprovedApplication(
                    name=app_item["name"],
                    aliases_json=json.dumps(app_item["aliases"]),
                    executable_path=app_item["executable_path"],
                    category=app_item["category"],
                    enabled=True,
                )
            )

    for action_name, level, desc in DEFAULT_PERMISSIONS:
        if not db.query(PermissionRule).filter(PermissionRule.action_name == action_name).first():
            db.add(PermissionRule(action_name=action_name, level=level, description=desc))

    db.commit()
