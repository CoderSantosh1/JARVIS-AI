import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agent.executor import task_executor
from app.agent.planner import create_execution_plan
from app.api.websocket import ws_manager
from app.database.database import get_db
from app.database.models import Conversation, Message, VoiceSetting
from app.schemas.chat import ChatRequest, ChatResponse, ConversationOut, MessageOut
from app.voice.text_to_speech import tts_service

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations(db: Session = Depends(get_db)):
    convs = db.query(Conversation).order_by(Conversation.updated_at.desc()).all()
    out: list[ConversationOut] = []
    for c in convs:
        out.append(
            ConversationOut(
                id=c.id,
                title=c.title,
                created_at=c.created_at,
                updated_at=c.updated_at,
                message_count=len(c.messages),
            )
        )
    return out


@router.get("/conversations/{conversation_id}", response_model=list[MessageOut])
def get_conversation_messages(conversation_id: str, db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    msgs = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.id.asc())
        .all()
    )
    return [
        MessageOut(
            id=m.id,
            conversation_id=m.conversation_id,
            role=m.role,
            content=m.content,
            language=m.language,
            task_id=m.task_id,
            created_at=m.created_at,
        )
        for m in msgs
    ]


@router.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str, db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    db.delete(conv)
    db.commit()
    return {"ok": True, "deleted": conversation_id}


@router.delete("/conversations")
def clear_all_conversations(db: Session = Depends(get_db)):
    db.query(Message).delete()
    db.query(Conversation).delete()
    db.commit()
    return {"ok": True, "cleared": True}


@router.post("", response_model=ChatResponse)
async def send_chat_message(req: ChatRequest, db: Session = Depends(get_db)):
    conv_id = req.conversation_id or str(uuid.uuid4())
    conv = db.query(Conversation).filter(Conversation.id == conv_id).first()
    if not conv:
        conv = Conversation(
            id=conv_id,
            title=req.message[:60].strip() or "New Conversation",
        )
        db.add(conv)
        db.commit()
    else:
        conv.updated_at = datetime.now(timezone.utc)

    user_msg = Message(
        conversation_id=conv_id,
        role="user",
        content=req.message,
    )
    db.add(user_msg)
    db.commit()

    await ws_manager.broadcast("agent_thinking", {"conversation_id": conv_id, "message": req.message})

    plan, ollama_used, fallback_note = await create_execution_plan(
        db=db, user_input=req.message, conversation_id=conv_id
    )

    task_out = None
    reply_text = plan.reply

    if req.execute_tools and plan.requires_tools and plan.steps:
        task = task_executor.create_task_record(
            db=db, user_input=req.message, plan=plan, conversation_id=conv_id
        )
        await ws_manager.broadcast(
            "task_created",
            {
                "task_id": task.id,
                "title": task.title,
                "intent": task.intent,
                "total_steps": task.total_steps,
            },
        )
        task_out = await task_executor.execute_task(task.id)
        if task_out.status == "completed":
            notes = [s.verification_note for s in task_out.steps if s.verification_note]
            if notes:
                reply_text = f"{plan.reply}\n" + " | ".join(notes)
        elif task_out.status == "awaiting_confirmation":
            step = task_out.steps[task_out.current_step]
            reply_text = (
                f"Confirmation required before executing '{step.tool_name}' "
                f"with arguments {step.arguments}."
            )
        elif task_out.status == "failed":
            reply_text = f"Task failed: {task_out.error or 'Verification failed.'}"
        elif task_out.status == "cancelled":
            reply_text = "Task cancelled safely."

    assistant_msg = Message(
        conversation_id=conv_id,
        role="assistant",
        content=reply_text,
        language=plan.language,
        task_id=task_out.id if task_out else None,
    )
    db.add(assistant_msg)
    db.commit()

    if req.speak_response:
        vs = db.query(VoiceSetting).first()
        tts_res = tts_service.speak(
            reply_text,
            voice_id=vs.tts_voice if vs else "en_US-lessac-medium",
            speed=vs.tts_speed if vs else 1.0,
            volume=vs.tts_volume if vs else 0.9,
            language=plan.language,
        )
        if tts_res.get("ok"):
            await ws_manager.broadcast("agent_speaking", {"text": reply_text})

    return ChatResponse(
        conversation_id=conv_id,
        reply=reply_text,
        language=plan.language,
        task=task_out,
        ollama_used=ollama_used,
        fallback_note=fallback_note,
    )
