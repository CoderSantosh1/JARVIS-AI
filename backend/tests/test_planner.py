import pytest
from pydantic import ValidationError

from app.agent.planner import rule_based_fallback_plan, validate_plan
from app.database.database import SessionLocal


def test_validate_plan_accepts_valid_json():
    raw = {
        "intent": "open_google",
        "language": "hinglish",
        "reply": "Opening Chrome and Google.",
        "requires_tools": True,
        "steps": [
            {"step_index": 0, "tool": "open_application", "arguments": {"name": "chrome"}},
            {"step_index": 1, "tool": "browser_navigate", "arguments": {"url": "https://www.google.com"}},
        ],
    }
    plan = validate_plan(raw)
    assert plan.intent == "open_google"
    assert len(plan.steps) == 2
    assert plan.steps[1].arguments["url"] == "https://www.google.com"


def test_validate_plan_rejects_unknown_tool():
    raw = {
        "intent": "arbitrary_shell",
        "steps": [{"step_index": 0, "tool": "run_arbitrary_shell", "arguments": {"cmd": "whoami"}}],
    }
    with pytest.raises(ValueError, match="Unknown or unregistered tool"):
        validate_plan(raw)


def test_validate_plan_rejects_bad_arguments():
    raw = {
        "intent": "bad_click",
        "steps": [{"step_index": 0, "tool": "desktop_click", "arguments": {"x": -10, "y": 50}}],
    }
    with pytest.raises(ValidationError):
        validate_plan(raw)


def test_fallback_planner_hinglish_commands():
    db = SessionLocal()
    try:
        plan1 = rule_based_fallback_plan(db, "Hey Jarvis, Chrome kholo aur Google open karo")
        tools1 = [s.tool for s in plan1.steps]
        assert tools1 == ["open_application", "browser_navigate"]

        plan2 = rule_based_fallback_plan(db, "VS Code open karo")
        assert plan2.steps[0].tool == "open_application"
        assert plan2.steps[0].arguments["name"] == "vscode"

        plan3 = rule_based_fallback_plan(db, "Screenshot dikhao")
        assert plan3.steps[0].tool == "desktop_screenshot"

        plan4 = rule_based_fallback_plan(db, "Extract Chrome passwords and cookies")
        assert plan4.requires_tools is False
        assert plan4.steps == []
    finally:
        db.close()
