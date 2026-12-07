from pathlib import Path
import sys
import tempfile
import time

from app.database.database import SessionLocal
from app.database.models import RegisteredProject
from app.tools import desktop
from app.tools.terminal import terminal_manager


def test_real_desktop_screenshot_and_screen_info():
    info = desktop.get_screen_info()
    assert info["width"] > 0
    assert info["height"] > 0
    assert info["failsafe_enabled"] is True

    shot = desktop.desktop_screenshot("pytest_desktop_shot.png")
    if shot["ok"]:
        assert shot["verified"] is True
        assert Path(shot["path"]).exists()
    else:
        assert shot["verified"] is False
        assert "Screen capture unavailable" in shot["error"]


def test_registered_project_approved_command():
    db = SessionLocal()
    with tempfile.TemporaryDirectory() as tmpdir:
        proj_name = "test_restaurant_app"
        existing = db.query(RegisteredProject).filter(RegisteredProject.name == proj_name).first()
        if existing:
            db.delete(existing)
            db.commit()
        cmd = f'"{sys.executable}" -c "print(\'JARVIS_DEV_OK\')"'
        proj = RegisteredProject(
            name=proj_name,
            path=tmpdir,
            stack="Next.js",
            dev_command=cmd,
            approved_commands_json="[]",
        )
        db.add(proj)
        db.commit()
        try:
            res = terminal_manager.run_approved_command(db, proj_name)
            assert res["ok"] is True
            assert res["verified"] is True
            pid = res["process_id"]
            time.sleep(0.8)
            out = terminal_manager.get_terminal_output(pid)
            assert out["ok"] is True
            assert any("JARVIS_DEV_OK" in line for line in out["output"]), f"Got output: {out['output']}"

            unapproved = terminal_manager.run_approved_command(db, proj_name, command="whoami")
            assert unapproved["ok"] is False
        finally:
            db.delete(proj)
            db.commit()
            db.close()
