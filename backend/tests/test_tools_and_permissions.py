from pathlib import Path
import tempfile

from app.agent.permissions import get_permission_level
from app.agent.tool_registry import tool_registry
from app.database.database import SessionLocal
from app.database.models import RegisteredProject
from app.tools import applications, files


def test_tool_registry_completeness():
    names = {t["name"] for t in tool_registry.list_tools()}
    expected = {
        "open_application",
        "close_application",
        "list_running_applications",
        "browser_start",
        "browser_navigate",
        "browser_screenshot",
        "browser_get_page_title",
        "browser_get_current_url",
        "browser_click",
        "browser_type",
        "browser_scroll",
        "desktop_screenshot",
        "desktop_click",
        "desktop_type",
        "desktop_scroll",
        "desktop_hotkey",
        "list_project_files",
        "read_project_file",
        "create_project_file",
        "edit_project_file",
        "run_approved_command",
        "get_terminal_output",
        "check_development_server",
        "create_task",
        "cancel_task",
        "pause_task",
        "get_task_status",
    }
    assert expected.issubset(names)


def test_permission_levels():
    db = SessionLocal()
    try:
        assert get_permission_level(db, "open_application", {"name": "chrome"}) == "auto"
        assert get_permission_level(db, "desktop_screenshot", {}) == "auto"
        assert get_permission_level(db, "edit_project_file", {}) == "confirm"
        assert get_permission_level(db, "desktop_type", {"text": "hello"}) == "confirm"
        assert get_permission_level(db, "open_application", {"name": "steal password"}) == "blocked"
        assert get_permission_level(db, "credential_extraction", {}) == "blocked"
    finally:
        db.close()


def test_project_file_sandboxing():
    db = SessionLocal()
    with tempfile.TemporaryDirectory() as tmpdir:
        p = Path(tmpdir) / "sample.txt"
        p.write_text("hello jarvis", encoding="utf-8")
        proj_name = "sandbox_test_proj"
        existing = db.query(RegisteredProject).filter(RegisteredProject.name == proj_name).first()
        if existing:
            db.delete(existing)
            db.commit()
        proj = RegisteredProject(name=proj_name, path=tmpdir, stack="Python", dev_command="python --version")
        db.add(proj)
        db.commit()
        try:
            ok_res = files.read_project_file(db, proj_name, "sample.txt")
            assert ok_res["ok"] is True
            assert ok_res["content"] == "hello jarvis"

            try:
                files.read_project_file(db, proj_name, "../../Windows/System32/drivers/etc/hosts")
                assert False, "Path traversal should have raised PermissionError"
            except PermissionError:
                pass
        finally:
            db.delete(proj)
            db.commit()
            db.close()


def test_unapproved_application_rejected():
    db = SessionLocal()
    try:
        res = applications.open_application(db, "malicious_unapproved_tool_xyz")
        assert res["ok"] is False
        assert res["verified"] is False

        running = applications.list_running_applications(limit=5)
        assert running["ok"] is True
        assert len(running["applications"]) > 0
    finally:
        db.close()
