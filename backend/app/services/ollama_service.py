import json
import os
import re
import shutil
from typing import Any, AsyncGenerator, Optional

import httpx

from app.config import get_settings


JARVIS_SYSTEM_PROMPT = """You are JARVIS, an intelligent personal computer assistant.

You can understand Hindi, English and Hinglish.

You have access to a restricted set of computer automation tools.

Understand user intent.
Create a structured execution plan.
Use registered tools only.
Validate every tool argument.
Respect permission requirements.
Verify every action.
Report errors honestly.

Never execute arbitrary AI-generated shell commands.
Never access passwords, private credentials or browser cookies.
Never bypass authentication.
Never send messages, publish posts, submit applications or make payments without user confirmation."""


PLANNER_JSON_INSTRUCTIONS = """
Respond ONLY with valid JSON matching this schema:
{
  "intent": "short_snake_case_intent",
  "language": "en | hi | hinglish",
  "reply": "Natural, concise response in the user's language (Hindi/English/Hinglish)",
  "requires_tools": true or false,
  "steps": [
    {
      "step_index": 0,
      "tool": "registered_tool_name",
      "arguments": {"arg": "value"},
      "description": "What this step does"
    }
  ]
}

Available tools:
- open_application(name)
- close_application(name)
- list_running_applications()
- browser_start(headless=false)
- browser_navigate(url)
- browser_screenshot(filename?)
- browser_get_page_title()
- browser_get_current_url()
- browser_click(selector)
- browser_type(selector, text)
- browser_scroll(direction="down", amount=500)
- desktop_screenshot(filename?)
- desktop_click(x, y, button="left")
- desktop_type(text)
- desktop_scroll(clicks=-300)
- desktop_hotkey(keys=["ctrl", "c"])
- list_project_files(project_name, subpath="")
- read_project_file(project_name, relative_path)
- create_project_file(project_name, relative_path, content)
- edit_project_file(project_name, relative_path, old_text, new_text)
- run_approved_command(project_name, command?)
- get_terminal_output(process_id)
- check_development_server(project_name, port?)
- cancel_task(task_id?)
- pause_task(task_id)
- get_task_status(task_id)

If the user asks a conversational question requiring no computer action, set requires_tools=false and steps=[].
If the user asks for credential theft, password extraction, security bypass, or destructive disk ops, set requires_tools=false, steps=[], and refuse clearly in reply.
"""


class OllamaService:
    def __init__(self) -> None:
        self.cfg = get_settings()

    @staticmethod
    def find_ollama_binary() -> Optional[str]:
        found = shutil.which("ollama")
        if found:
            return found
        candidates = [
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe"),
            os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Ollama", "ollama.exe"),
        ]
        for path in candidates:
            if path and os.path.exists(path):
                return path
        return None

    @staticmethod
    def installation_instructions() -> dict[str, Any]:
        return {
            "windows_download_url": "https://ollama.com/download/windows",
            "winget_command": "winget install Ollama.Ollama",
            "pull_default_model": "ollama pull qwen3:4b",
            "pull_lightweight_model": "ollama pull qwen3:1.7b",
            "start_server": "ollama serve",
        }

    async def check_status(
        self, base_url: Optional[str] = None, model: Optional[str] = None
    ) -> dict[str, Any]:
        target_url = (base_url or self.cfg.ollama_base_url).rstrip("/")
        target_model = model or self.cfg.ollama_model
        installed_path = self.find_ollama_binary()
        status: dict[str, Any] = {
            "installed": installed_path is not None,
            "binary_path": installed_path,
            "running": False,
            "base_url": target_url,
            "selected_model": target_model,
            "model_available": False,
            "available_models": [],
            "error": None,
            "instructions": self.installation_instructions(),
        }
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(1.5, connect=0.6)) as client:
                resp = await client.get(f"{target_url}/api/tags")
                resp.raise_for_status()
                payload = resp.json()
                models = [m.get("name", "") for m in payload.get("models", []) if m.get("name")]
                status["running"] = True
                status["available_models"] = models
                status["model_available"] = any(
                    m == target_model or m.startswith(f"{target_model}:")
                    for m in models
                )
                if not status["installed"]:
                    status["installed"] = True
        except httpx.TimeoutException:
            status["error"] = f"Ollama server at {target_url} timed out."
        except httpx.RequestError as exc:
            status["error"] = f"Cannot connect to Ollama at {target_url}: {exc}"
        except Exception as exc:
            status["error"] = str(exc)
        return status

    async def test_connection(
        self, base_url: Optional[str] = None, model: Optional[str] = None
    ) -> dict[str, Any]:
        status = await self.check_status(base_url=base_url, model=model)
        if not status["running"]:
            return {
                "ok": False,
                "message": status["error"] or "Ollama is not running.",
                "status": status,
            }
        if not status["model_available"]:
            return {
                "ok": False,
                "message": f"Ollama is running, but model '{status['selected_model']}' is not downloaded yet. Run: ollama pull {status['selected_model']}",
                "status": status,
            }
        try:
            reply = await self.chat(
                messages=[{"role": "user", "content": "Reply with OK."}],
                base_url=base_url,
                model=model,
                timeout=15.0,
            )
            return {
                "ok": True,
                "message": f"Connected to {status['selected_model']} successfully.",
                "sample_reply": reply[:120],
                "status": status,
            }
        except Exception as exc:
            return {
                "ok": False,
                "message": f"Model test call failed: {exc}",
                "status": status,
            }

    async def chat(
        self,
        messages: list[dict[str, str]],
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[float] = None,
        json_mode: bool = False,
    ) -> str:
        target_url = (base_url or self.cfg.ollama_base_url).rstrip("/")
        target_model = model or self.cfg.ollama_model
        req_timeout = timeout or float(self.cfg.ollama_timeout_seconds)

        body: dict[str, Any] = {
            "model": target_model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": 0.2},
        }
        if json_mode:
            body["format"] = "json"

        async with httpx.AsyncClient(timeout=req_timeout) as client:
            resp = await client.post(f"{target_url}/api/chat", json=body)
            resp.raise_for_status()
            data = resp.json()
            content = data.get("message", {}).get("content", "")
            # Strip <think>...</think> blocks if Qwen3 emits reasoning tags
            content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()
            return content

    async def stream_chat(
        self,
        messages: list[dict[str, str]],
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ) -> AsyncGenerator[str, None]:
        target_url = (base_url or self.cfg.ollama_base_url).rstrip("/")
        target_model = model or self.cfg.ollama_model
        body = {
            "model": target_model,
            "messages": messages,
            "stream": True,
            "options": {"temperature": 0.3},
        }
        async with httpx.AsyncClient(timeout=float(self.cfg.ollama_timeout_seconds)) as client:
            async with client.stream("POST", f"{target_url}/api/chat", json=body) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line:
                        continue
                    try:
                        chunk = json.loads(line)
                        token = chunk.get("message", {}).get("content", "")
                        if token:
                            yield token
                    except json.JSONDecodeError:
                        continue

    async def generate_plan_json(
        self,
        user_input: str,
        context_summary: str = "",
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ) -> dict[str, Any]:
        sys_msg = f"{JARVIS_SYSTEM_PROMPT}\n\n{PLANNER_JSON_INSTRUCTIONS}"
        if context_summary:
            sys_msg += f"\n\nWorkspace & Context:\n{context_summary}"

        raw = await self.chat(
            messages=[
                {"role": "system", "content": sys_msg},
                {"role": "user", "content": user_input},
            ],
            base_url=base_url,
            model=model,
            json_mode=True,
        )
        return self._extract_json(raw)

    @staticmethod
    def _extract_json(raw: str) -> dict[str, Any]:
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            cleaned = re.sub(r"\s*```$", "", cleaned)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
            if match:
                return json.loads(match.group(0))
            raise ValueError(f"Model did not return valid JSON: {raw[:200]}")


ollama_service = OllamaService()
