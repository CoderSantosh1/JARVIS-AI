import json
from unittest.mock import AsyncMock, patch
import pytest

from app.services.ollama_service import OllamaService


@pytest.mark.asyncio
async def test_ollama_offline_graceful_status():
    svc = OllamaService()
    status = await svc.check_status(base_url="http://127.0.0.1:59999", model="qwen3:4b")
    assert status["running"] is False
    assert status["model_available"] is False
    assert "instructions" in status
    assert status["instructions"]["pull_default_model"] == "ollama pull qwen3:4b"


@pytest.mark.asyncio
async def test_ollama_mocked_plan_generation():
    svc = OllamaService()
    mocked_json = json.dumps(
        {
            "intent": "open_google",
            "language": "hinglish",
            "reply": "Chrome aur Google open kar raha hoon.",
            "requires_tools": True,
            "steps": [
                {"step_index": 0, "tool": "open_application", "arguments": {"name": "chrome"}},
                {"step_index": 1, "tool": "browser_navigate", "arguments": {"url": "https://www.google.com"}},
            ],
        }
    )
    with patch.object(svc, "chat", new=AsyncMock(return_value=mocked_json)):
        plan = await svc.generate_plan_json("Chrome kholo aur Google open karo")
        assert plan["intent"] == "open_google"
        assert len(plan["steps"]) == 2
