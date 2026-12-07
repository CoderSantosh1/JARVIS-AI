from typing import Literal
from sqlalchemy.orm import Session

from app.database.models import PermissionRule

PermissionLevel = Literal["auto", "confirm", "blocked"]

BLOCKED_PATTERNS = [
    "password",
    "credential",
    "cookies",
    "login_data",
    "bypass captcha",
    "format c:",
    "rm -rf",
    "del /s /q c:\\",
]


def get_permission_level(
    db: Session, tool_name: str, arguments: dict | None = None
) -> PermissionLevel:
    args_str = str(arguments or {}).lower()
    for pat in BLOCKED_PATTERNS:
        if pat in args_str:
            return "blocked"

    rule = (
        db.query(PermissionRule)
        .filter(PermissionRule.action_name == tool_name)
        .first()
    )
    if rule and rule.level in ("auto", "confirm", "blocked"):
        return rule.level  # type: ignore[return-value]

    # Unknown tools default to confirm for safety
    return "confirm"


def list_permission_rules(db: Session) -> list[dict]:
    rules = db.query(PermissionRule).order_by(PermissionRule.action_name).all()
    return [
        {
            "id": r.id,
            "action_name": r.action_name,
            "level": r.level,
            "description": r.description,
        }
        for r in rules
    ]
