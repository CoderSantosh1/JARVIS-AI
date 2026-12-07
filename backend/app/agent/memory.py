from sqlalchemy.orm import Session

from app.database.models import Message, RegisteredProject


def build_agent_context(db: Session, conversation_id: str | None = None) -> str:
    lines: list[str] = []

    projects = db.query(RegisteredProject).all()
    if projects:
        lines.append("Registered Projects:")
        for p in projects:
            lines.append(
                f"- {p.name} (path: {p.path}, stack: {p.stack}, dev_command: {p.dev_command})"
            )
    else:
        lines.append("Registered Projects: none yet.")

    if conversation_id:
        recent = (
            db.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .order_by(Message.id.desc())
            .limit(6)
            .all()
        )
        if recent:
            lines.append("Recent conversation:")
            for msg in reversed(recent):
                lines.append(f"  {msg.role}: {msg.content[:240]}")

    return "\n".join(lines)
