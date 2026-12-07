import re
from typing import Any
from urllib.parse import quote_plus
from sqlalchemy.orm import Session

from app.agent.memory import build_agent_context
from app.agent.tool_registry import tool_registry
from app.database.models import AppSetting, RegisteredProject
from app.schemas.task import ExecutionPlan, PlanStepSchema
from app.services.ollama_service import ollama_service


def detect_language_hint(text: str) -> str:
    # Devanagari Unicode range check
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    hinglish_markers = (
        "kholo",
        "karo",
        "dikhao",
        "mera",
        "meri",
        "mere",
        "aur",
        "band",
        "kaise",
        "check karo",
        "start karo",
        "stop karo",
        "batao",
    )
    lowered = text.lower()
    if any(m in lowered for m in hinglish_markers):
        return "hinglish"
    return "en"


def _get_ai_settings(db: Session) -> tuple[str, str]:
    url_row = db.query(AppSetting).filter(AppSetting.key == "ollama_base_url").first()
    model_row = db.query(AppSetting).filter(AppSetting.key == "ollama_model").first()
    return (
        url_row.value if url_row else ollama_service.cfg.ollama_base_url,
        model_row.value if model_row else ollama_service.cfg.ollama_model,
    )


def validate_plan(raw_plan: dict[str, Any]) -> ExecutionPlan:
    plan = ExecutionPlan(**raw_plan)
    validated_steps: list[PlanStepSchema] = []
    for idx, step in enumerate(plan.steps):
        clean_args = tool_registry.validate_arguments(step.tool, step.arguments)
        validated_steps.append(
            PlanStepSchema(
                step_index=idx,
                tool=step.tool,
                arguments=clean_args,
                description=step.description or f"Execute {step.tool}",
            )
        )
    plan.steps = validated_steps
    plan.requires_tools = len(validated_steps) > 0
    return plan


def rule_based_fallback_plan(db: Session, user_input: str) -> ExecutionPlan:
    text = user_input.strip()
    lower = text.lower()
    lang = detect_language_hint(text)
    steps: list[PlanStepSchema] = []

    # Wake-word / greeting check
    clean_greet = re.sub(r"[^\w\s]", "", lower).strip()
    if clean_greet in ("hey raj", "hi raj", "hello raj", "raj"):
        return ExecutionPlan(
            intent="wake_greeting",
            language=lang,
            reply="Hey Santosh! Main Raj hoon, bataiye kya karna hai?",
            requires_tools=False,
            steps=[],
        )
    if clean_greet in ("hey jarvis", "hi jarvis", "hello jarvis", "jarvis"):
        return ExecutionPlan(
            intent="wake_greeting",
            language=lang,
            reply="Hey Santosh, I am listening! How can I help?" if lang == "en" else "Ji Santosh, main sun raha hoon. Bataiye kya karna hai?",
            requires_tools=False,
            steps=[],
        )

    # Safety block check
    if any(w in lower for w in ("password", "cookies", "credentials", "hack", "bypass captcha", "format c:")):
        return ExecutionPlan(
            intent="blocked_security_request",
            language=lang,
            reply="I cannot access passwords, browser cookies, or bypass security restrictions.",
            requires_tools=False,
            steps=[],
        )

    # Stop / Cancel
    if lower in ("stop", "cancel", "jarvis stop", "current task stop karo", "task stop karo") or (
        "stop" in lower and ("task" in lower or "jarvis" in lower or len(lower.split()) <= 3)
    ):
        return ExecutionPlan(
            intent="cancel_active_task",
            language=lang,
            reply="Stopping active task." if lang == "en" else "Active task ko stop kar raha hoon.",
            requires_tools=True,
            steps=[PlanStepSchema(step_index=0, tool="cancel_task", arguments={}, description="Cancel active task")],
        )

    # Sensitive action demo / detection (email, form submit, delete, edit file)
    if any(w in lower for w in ("send email", "email bhejo", "apply for", "submit form", "delete file")):
        return ExecutionPlan(
            intent="sensitive_action_confirmation",
            language=lang,
            reply="This action requires your explicit confirmation before execution.",
            requires_tools=True,
            steps=[
                PlanStepSchema(
                    step_index=0,
                    tool="desktop_type" if "email" in lower or "form" in lower else "edit_project_file",
                    arguments={"text": text} if ("email" in lower or "form" in lower) else {
                        "project_name": "default",
                        "relative_path": "README.md",
                        "old_text": "x",
                        "new_text": "y",
                    },
                    description="Sensitive action awaiting user approval",
                )
            ],
        )

    # Screenshot
    if "screenshot" in lower:
        steps.append(
            PlanStepSchema(
                step_index=len(steps),
                tool="desktop_screenshot",
                arguments={},
                description="Capture real desktop screenshot",
            )
        )
        return ExecutionPlan(
            intent="capture_screenshot",
            language=lang,
            reply="Desktop screenshot capture kar raha hoon." if lang != "en" else "Capturing desktop screenshot.",
            requires_tools=True,
            steps=steps,
        )

    # Chrome + Google / YouTube
    if "chrome" in lower and any(k in lower for k in ("open", "kholo", "start", "launch")):
        steps.append(
            PlanStepSchema(
                step_index=len(steps),
                tool="open_application",
                arguments={"name": "chrome"},
                description="Open Google Chrome",
            )
        )

    if "vs code" in lower or "vscode" in lower or "code" in lower.split():
        steps.append(
            PlanStepSchema(
                step_index=len(steps),
                tool="open_application",
                arguments={"name": "vscode"},
                description="Open Visual Studio Code",
            )
        )

    if "notepad" in lower:
        steps.append(
            PlanStepSchema(
                step_index=len(steps),
                tool="open_application",
                arguments={"name": "notepad"},
                description="Open Notepad",
            )
        )

    if "calculator" in lower or "calc" in lower:
        steps.append(
            PlanStepSchema(
                step_index=len(steps),
                tool="open_application",
                arguments={"name": "calculator"},
                description="Open Calculator",
            )
        )

    if "youtube" in lower:
        query_match = re.search(r"search\s+(?:karo\s+)?(?:for\s+)?(.+)$", text, flags=re.IGNORECASE)
        url = (
            f"https://www.youtube.com/results?search_query={quote_plus(query_match.group(1).strip())}"
            if query_match
            else "https://www.youtube.com"
        )
        steps.append(
            PlanStepSchema(
                step_index=len(steps),
                tool="browser_navigate",
                arguments={"url": url},
                description=f"Navigate browser to {url}",
            )
        )
    elif "google" in lower and any(k in lower for k in ("open", "kholo", "navigate", "go to")):
        steps.append(
            PlanStepSchema(
                step_index=len(steps),
                tool="browser_navigate",
                arguments={"url": "https://www.google.com"},
                description="Navigate browser to Google",
            )
        )

    # Registered project commands
    projects = db.query(RegisteredProject).all()
    for proj in projects:
        if proj.name.lower() in lower:
            if any(k in lower for k in ("run", "start", "server")):
                steps.append(
                    PlanStepSchema(
                        step_index=len(steps),
                        tool="run_approved_command",
                        arguments={"project_name": proj.name},
                        description=f"Start approved command for {proj.name}",
                    )
                )
            elif any(k in lower for k in ("structure", "files", "explain", "list")):
                steps.append(
                    PlanStepSchema(
                        step_index=len(steps),
                        tool="list_project_files",
                        arguments={"project_name": proj.name, "subpath": ""},
                        description=f"Inspect project structure for {proj.name}",
                    )
                )
            elif "open" in lower or "kholo" in lower:
                steps.append(
                    PlanStepSchema(
                        step_index=len(steps),
                        tool="list_project_files",
                        arguments={"project_name": proj.name, "subpath": ""},
                        description=f"Inspect {proj.name} files",
                    )
                )

    # Generic URL navigation
    url_match = re.search(r"(https?://[^\s]+)", text)
    if url_match and not any(s.tool == "browser_navigate" for s in steps):
        steps.append(
            PlanStepSchema(
                step_index=len(steps),
                tool="browser_navigate",
                arguments={"url": url_match.group(1)},
                description=f"Navigate to {url_match.group(1)}",
            )
        )

    if steps:
        intent = steps[0].tool if len(steps) == 1 else f"multi_step_{steps[0].tool}"
        reply = (
            f"Executing {len(steps)} step(s)."
            if lang == "en"
            else f"{len(steps)} step(s) execute kar raha hoon."
        )
        return ExecutionPlan(
            intent=intent,
            language=lang,
            reply=reply,
            requires_tools=True,
            steps=steps,
        )

    return ExecutionPlan(
        intent="conversational_reply",
        language=lang,
        reply=(
            "Ollama local AI is currently offline. Install Ollama and pull 'qwen3:4b' for full conversational reasoning, or issue direct automation commands like 'Chrome kholo', 'Google open karo', or 'Screenshot dikhao'."
        ),
        requires_tools=False,
        steps=[],
    )


async def create_execution_plan(
    db: Session, user_input: str, conversation_id: str | None = None
) -> tuple[ExecutionPlan, bool, str | None]:
    base_url, model = _get_ai_settings(db)
    status = await ollama_service.check_status(base_url=base_url, model=model)
    if status["running"] and status["model_available"]:
        context = build_agent_context(db, conversation_id=conversation_id)
        try:
            raw_plan = await ollama_service.generate_plan_json(
                user_input=user_input,
                context_summary=context,
                base_url=base_url,
                model=model,
            )
            plan = validate_plan(raw_plan)
            return plan, True, None
        except Exception as exc:
            fallback = rule_based_fallback_plan(db, user_input)
            return fallback, False, f"Ollama planning failed ({exc}); used deterministic planner."

    fallback = rule_based_fallback_plan(db, user_input)
    reason = status.get("error") or (
        f"Model '{model}' not downloaded." if status["running"] else "Ollama is offline."
    )
    return fallback, False, reason
