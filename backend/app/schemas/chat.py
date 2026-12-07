from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

from app.schemas.task import TaskOut


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    conversation_id: Optional[str] = None
    execute_tools: bool = True
    speak_response: bool = False


class MessageOut(BaseModel):
    id: int
    conversation_id: str
    role: str
    content: str
    language: Optional[str] = None
    task_id: Optional[str] = None
    created_at: datetime


class ConversationOut(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    language: str = "en"
    task: Optional[TaskOut] = None
    ollama_used: bool = False
    fallback_note: Optional[str] = None
