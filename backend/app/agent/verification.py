from typing import Any


def verify_tool_result(tool_name: str, result: dict[str, Any]) -> tuple[bool, str]:
    """Verify actual execution outcome rather than assuming success."""
    if not isinstance(result, dict):
        return False, "Tool returned non-dict result."

    if not result.get("ok", False):
        return False, str(result.get("error") or result.get("message") or "Tool reported failure.")

    if "verified" in result and not bool(result["verified"]):
        return False, str(result.get("message") or f"{tool_name} failed post-execution verification.")

    if tool_name == "open_application":
        if not result.get("running_pids") and not result.get("pid"):
            return False, "Application launch did not produce a running process."
        return True, f"Verified process active for {result.get('application', 'application')}."

    if tool_name == "browser_navigate":
        url = result.get("current_url", "")
        if not str(url).startswith(("http://", "https://")):
            return False, f"Navigation did not reach an HTTP URL (got '{url}')."
        return True, f"Verified navigation to {url} (title: {result.get('title', '')})."

    if tool_name in ("desktop_screenshot", "browser_screenshot"):
        if not result.get("path"):
            return False, "Screenshot file path missing."
        return True, f"Verified screenshot saved at {result.get('filename')}."

    if tool_name == "run_approved_command":
        if not result.get("process_id"):
            return False, "Command did not produce a managed process ID."
        return True, f"Verified process {result.get('process_id')} started."

    return True, str(result.get("message") or f"{tool_name} verified.")
